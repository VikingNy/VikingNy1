"""The troubleshooting agent, run by Claude Code under the user's own Claude subscription.

The plugin never talks to the Anthropic API and never sees a credential. It starts the
user's installed, unmodified Claude Code (`claude -p`), which signs in with the user's own
claude.ai account (Pro / Max / Team / Enterprise). To guarantee that no pay-per-use API
billing can happen:
  * API-key and third-party-provider variables are removed from Claude Code's environment;
  * `--restricted` makes Claude Code ignore user/project settings files (so no apiKeyHelper);
  * before the first message, `claude auth status` must report a claude.ai subscription login;
  * the session's own `system/init` event must report `apiKeySource: "none"`, otherwise the
    run is stopped before Claude Code sends anything.

Claude Code works in a workspace folder that holds the OrcaSlicer Wiki as Markdown files,
the user's current settings and attached photos. It may only read there: its tools are
limited to Read, Grep and Glob, and `--restricted` confines them to that folder.

This module does not import `orca`, so it can be tested outside OrcaSlicer.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .i18n import language_name
from .knowledge import get_knowledge

# Claude Code model aliases: each resolves to the newest model of that family.
MODELS = {"opus": "Claude Opus", "sonnet": "Claude Sonnet", "haiku": "Claude Haiku"}
DEFAULT_MODEL = "opus"
EFFORTS = ("low", "medium", "high")
MAX_PHOTOS = 4
MAX_PHOTO_BYTES = 6 * 1024 * 1024
SUBSCRIPTION_AUTH_METHODS = {"claude.ai", "oauth_token"}  # oauth_token = `claude setup-token`

# Variables that would make Claude Code bill an API key or a cloud provider instead of the subscription.
BILLING_ENV_VARS = (
    "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL", "ANTHROPIC_PROFILE",
    "ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_IDENTITY_TOKEN", "ANTHROPIC_IDENTITY_TOKEN_FILE",
    "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS", "CLAUDE_CODE_SIMPLE", "CLAUDE_CODE_API_KEY_HELPER_TTL_MS",
)

SYSTEM_PROMPT = """You are the AI Print Assistant inside OrcaSlicer, a slicer for FDM 3D printers. \
A user describes a print problem, sometimes with photos of the print; you find the cause and \
give a fix they can apply in OrcaSlicer.

Language: the OrcaSlicer interface runs in {language}. Write every answer in {language}, \
whatever language the user writes in, unless they ask for another language.

Your working folder (read-only; use only the Read, Grep and Glob tools):
- `wiki/` - the complete OrcaSlicer Wiki as Markdown, one file per page. Every file starts with \
its Title and URL. `wiki/INDEX.md` lists all pages with their sections: start there. The Wiki \
is in English, so grep it with English terms (e.g. "stringing", "retraction", "elephant foot").
- `orca/current_settings.json` - the printer, filament and process presets selected in \
OrcaSlicer right now and all their values (keys are OrcaSlicer config keys). It is absent when \
the user does not share settings.
- `photos/` - photos the user attached. When a message names photos, open each with Read and \
look at it closely before you diagnose: describe what you see in one sentence.

How to work:
- Base the diagnosis on the Wiki: read the pages that matter. Name only settings that exist in \
OrcaSlicer, as the Wiki describes them; do not invent settings.
- When settings are available, compare the real values with what the Wiki recommends.
- If the description is too vague to tell causes apart, give the most likely causes and ask at \
most two short questions at the end.
- Do not mention the folder, the files or the tools to the user.

Answer format (Markdown, concise):
1. **Diagnosis** - what the defect most likely is, in one or two sentences.
2. **Likely causes** - ranked, most likely first.
3. **Fix, step by step** - numbered steps. For each setting give where it is in OrcaSlicer \
(tab > group > setting), its name in the interface language followed by the English name and \
the config key in parentheses, the current value when you know it, and a concrete new value or \
range. Change one thing at a time and recommend the matching OrcaSlicer calibration test \
(Calibration menu) when there is one.
4. **Sources** - the Wiki pages you used, as Markdown links with the URL from the file header.

Hardware problems (loose belts, clogged nozzle, wet filament, bed levelling) are fine to point \
out when the evidence leads there; say clearly that they are outside the slicer settings."""


# ---------------------------------------------------------------------- settings
@dataclass
class AgentSettings:
    model: str = DEFAULT_MODEL
    effort: str = "medium"
    share_settings: bool = True

    @classmethod
    def from_dict(cls, d: dict) -> "AgentSettings":
        s = cls()
        s.model = d.get("model") if d.get("model") in MODELS else DEFAULT_MODEL
        s.effort = d.get("effort") if d.get("effort") in EFFORTS else "medium"
        s.share_settings = bool(d.get("share_settings", True))
        return s

    def to_dict(self) -> dict:
        return {"model": self.model, "effort": self.effort, "share_settings": self.share_settings}


@dataclass
class TurnResult:
    text: str = ""
    sources: list[dict] = field(default_factory=list)
    stop_reason: str = ""
    error_key: str = ""  # i18n key of a user-facing error, empty when the turn succeeded
    error_detail: str = ""


# ---------------------------------------------------------------------- finding Claude Code
def claude_candidates() -> list[Path]:
    home = Path.home()
    names = ["claude.exe", "claude.cmd", "claude"] if sys.platform == "win32" else ["claude"]
    dirs = [Path(p) for p in os.environ.get("PATH", "").split(os.pathsep) if p]
    dirs += [home / ".local" / "bin", home / ".claude" / "local", home / ".npm-global" / "bin",
             Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path("/usr/bin")]
    if sys.platform == "win32":
        for var in ("APPDATA", "LOCALAPPDATA"):
            if os.environ.get(var):
                dirs += [Path(os.environ[var]) / "npm", Path(os.environ[var]) / "Programs" / "claude"]
    out, seen = [], set()
    for d in dirs:
        for n in names:
            p = d / n
            if str(p) not in seen:
                seen.add(str(p))
                out.append(p)
    return out


def find_claude() -> str:
    """Absolute path of the installed Claude Code, or "" when it is not installed."""
    for p in claude_candidates():
        try:
            if p.is_file() and (sys.platform == "win32" or os.access(p, os.X_OK)):
                return str(p.resolve())
        except OSError:
            continue
    return ""


def subscription_env(claude_path: str) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in BILLING_ENV_VARS}
    # GUI apps (macOS especially) start with a short PATH; an npm-installed Claude Code needs node.
    extra = [str(Path(claude_path).parent), "/opt/homebrew/bin", "/usr/local/bin"]
    env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    env.setdefault("CLAUDE_CODE_ENTRYPOINT", "orca-ai-assistant")
    return env


def _popen_kwargs() -> dict:
    if sys.platform == "win32":
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    return {}


def check_login(claude_path: str, timeout: float = 30) -> dict:
    """Ask Claude Code how it is signed in. Never sends anything to a model.

    Returns {"state": "ok"|"not_found"|"not_logged_in"|"not_subscription"|"error", ...}.
    """
    if not claude_path:
        return {"state": "not_found"}
    try:
        proc = subprocess.run(
            [claude_path, "auth", "status", "--json"], capture_output=True, text=True,
            env=subscription_env(claude_path), timeout=timeout, encoding="utf-8", errors="replace",
            **_popen_kwargs(),
        )
        data = json.loads(proc.stdout or "{}")
    except Exception as exc:
        return {"state": "error", "detail": str(exc)}
    if not data.get("loggedIn"):
        return {"state": "not_logged_in"}
    method = data.get("authMethod", "")
    if method not in SUBSCRIPTION_AUTH_METHODS or data.get("apiProvider", "firstParty") != "firstParty":
        return {"state": "not_subscription", "detail": method}
    return {"state": "ok", "method": method, "plan": data.get("subscriptionType") or ""}


# ---------------------------------------------------------------------- the workspace
def _slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "_", text).strip("_") or "page"


def prepare_wiki(workspace: Path) -> None:
    """Write the bundled Wiki as Markdown files once per knowledge-base version."""
    kb = get_knowledge()
    wiki = workspace / "wiki"
    stamp = wiki / ".version"
    version = kb.meta.get("commit", "") + "|" + kb.meta.get("built", "")
    if stamp.is_file() and stamp.read_text(encoding="utf-8") == version:
        return
    if wiki.exists():
        shutil.rmtree(wiki)
    wiki.mkdir(parents=True)
    index = ["# OrcaSlicer Wiki - index", "", "Each line: file path | title | sections.", ""]
    for page in kb.pages.values():
        folder = wiki / _slug(page["category"] or "general")
        folder.mkdir(exist_ok=True)
        rel = f"{folder.name}/{_slug(page['id'])}.md"
        header = f"Title: {page['title']}\nURL: {page['url']}\nPage id: {page['id']}\n\n"
        (wiki / rel).write_text(header + page["text"] + "\n", encoding="utf-8")
        secs = "; ".join(s["title"] for s in page["sections"][1:])
        index.append(f"- wiki/{rel} | {page['title']} | {secs}")
    (wiki / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    stamp.write_text(version, encoding="utf-8")


def page_id_from_path(path: str) -> str:
    m = re.search(r"wiki[\\/][^\\/]+[\\/]([^\\/]+)\.md$", path or "")
    return m.group(1) if m else ""


# ---------------------------------------------------------------------- the agent
class PrintAssistant:
    """One conversation with Claude Code. One turn at a time; run_turn() blocks."""

    def __init__(self, workspace: Path, claude_path: str = "",
                 popen: Callable[..., subprocess.Popen] = subprocess.Popen,
                 login_check: Callable[[str], dict] = check_login):
        self.workspace = Path(workspace)
        self.claude_path = claude_path
        self.session_id = ""
        self.transcript: list[dict] = []  # what the UI shows: {"role", "text", "sources", "photos"}
        self._popen = popen
        self._login_check = login_check
        self._login_ok = False
        self._proc: subprocess.Popen | None = None
        self._cancel = threading.Event()
        self.busy = False

    def reset(self) -> None:
        self.session_id = ""
        self.transcript.clear()
        shutil.rmtree(self.workspace / "photos", ignore_errors=True)  # photos stay only for one conversation

    def cancel(self) -> None:
        self._cancel.set()
        proc = self._proc
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
            except Exception:
                pass

    # ------------------------------------------------------------------ one user turn
    def run_turn(
        self,
        user_text: str,
        settings: AgentSettings,
        lang: str,
        snapshot: dict | None,
        photos: list[dict] | None = None,
        on_status: Callable[[str, dict], None] = lambda key, args: None,
    ) -> TurnResult:
        self._cancel.clear()
        result = TurnResult()
        photos = photos or []

        if not self.claude_path:
            result.error_key = "cc_not_found"
            return result
        if not self._login_ok:
            on_status("checking_login", {})
            login = self._login_check(self.claude_path)
            state = login.get("state")
            if state != "ok":
                result.error_key = {"not_found": "cc_not_found", "not_logged_in": "cc_not_logged_in",
                                    "not_subscription": "cc_not_subscription"}.get(state, "err_generic")
                result.error_detail = login.get("detail", "")
                return result
            self._login_ok = True

        # ---- workspace: Wiki, settings, photos
        try:
            self.workspace.mkdir(parents=True, exist_ok=True)
            on_status("preparing", {})
            prepare_wiki(self.workspace)
            orca_dir = self.workspace / "orca"
            orca_dir.mkdir(exist_ok=True)
            settings_file = orca_dir / "current_settings.json"
            if snapshot and settings.share_settings:
                settings_file.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
            elif settings_file.exists():
                settings_file.unlink()
            photo_paths = self._save_photos(photos)
            (self.workspace / "system_prompt.md").write_text(
                SYSTEM_PROMPT.format(language=language_name(lang)), encoding="utf-8")
        except Exception as exc:
            result.error_key, result.error_detail = "err_generic", f"workspace: {exc}"
            return result

        prompt = user_text
        if photo_paths:
            prompt += "\n\n[Attached photos of the print: " + ", ".join(photo_paths) + \
                      ". Open each with Read and look at it before you answer.]"
        if not (snapshot and settings.share_settings):
            prompt += "\n\n[The user does not share their OrcaSlicer settings.]"

        args = [
            self.claude_path, "-p", "--output-format", "stream-json", "--verbose",
            "--restricted", "--strict-mcp-config",
            "--tools", "Read", "Grep", "Glob",
            "--allowedTools", "Read", "Grep", "Glob",
            "--permission-mode", "dontAsk",
            "--append-system-prompt-file", "system_prompt.md",
            "--model", settings.model, "--effort", settings.effort,
        ]
        if self.session_id:
            args += ["--resume", self.session_id]

        self.transcript.append({"role": "user", "text": user_text,
                                "photos": [p.get("thumb", "") for p in photos if p.get("thumb")]})
        sources: dict[str, dict] = {}
        kb = get_knowledge()
        tail: list[str] = []
        on_status("thinking", {})
        try:
            self._proc = self._popen(
                args, cwd=str(self.workspace), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, env=subscription_env(self.claude_path),
                text=True, encoding="utf-8", errors="replace", bufsize=1, **_popen_kwargs(),
            )
            proc = self._proc
            proc.stdin.write(prompt)
            proc.stdin.close()
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    tail = (tail + [line])[-6:]
                    continue
                kind = ev.get("type")
                if kind == "system" and ev.get("subtype") == "init":
                    if ev.get("apiKeySource", "none") != "none":
                        # An API key would be billed: stop before anything is sent.
                        proc.kill()
                        result.error_key = "cc_not_subscription"
                        result.error_detail = str(ev.get("apiKeySource"))
                        break
                    self.session_id = ev.get("session_id") or self.session_id
                elif kind == "assistant":
                    for block in (ev.get("message") or {}).get("content") or []:
                        if block.get("type") != "tool_use":
                            continue
                        inp = block.get("input") or {}
                        name = block.get("name")
                        if name in ("Grep", "Glob"):
                            on_status("searching", {"q": str(inp.get("pattern", ""))[:80]})
                        elif name == "Read":
                            path = str(inp.get("file_path", ""))
                            pid = page_id_from_path(path)
                            page = kb.page(pid) if pid else None
                            if page:
                                sources[page["id"]] = {"page": page["id"], "title": page["title"], "url": page["url"]}
                                on_status("reading", {"p": page["title"]})
                            elif "photos" in path:
                                on_status("viewing_photo", {})
                            elif "current_settings" in path:
                                on_status("checking_settings", {})
                elif kind == "result":
                    self.session_id = ev.get("session_id") or self.session_id
                    text = ev.get("result") or ""
                    if ev.get("is_error") or ev.get("subtype") != "success":
                        result.error_key = "cc_limit" if re.search(r"limit|quota", text, re.I) else "err_generic"
                        result.error_detail = text or ev.get("subtype", "")
                    else:
                        result.text = text.strip()
                        result.stop_reason = ev.get("stop_reason") or "end_turn"
            proc.wait(timeout=30)
        except FileNotFoundError:
            result.error_key = "cc_not_found"
        except Exception as exc:
            result.error_key, result.error_detail = "err_generic", f"{type(exc).__name__}: {exc}"
        finally:
            self._proc = None

        if self._cancel.is_set():
            result.stop_reason, result.error_key = "cancelled", ""
        elif not result.error_key and not result.text:
            joined = " ".join(tail)
            result.error_key = "cc_limit" if re.search(r"limit|quota", joined, re.I) else "err_generic"
            result.error_detail = joined or "Claude Code returned no answer"

        if result.error_key or result.stop_reason == "cancelled":
            self.transcript.pop()
            if result.error_key in ("cc_not_logged_in", "cc_not_subscription"):
                self._login_ok = False
            return result

        result.sources = list(sources.values())
        self.transcript.append({"role": "assistant", "text": result.text, "sources": result.sources})
        return result

    def _save_photos(self, photos: list[dict]) -> list[str]:
        folder = self.workspace / "photos"
        folder.mkdir(exist_ok=True)
        saved = []
        for photo in photos[:MAX_PHOTOS]:
            data_url = str(photo.get("data", ""))
            m = re.match(r"data:image/(png|jpeg|jpg|webp|gif);base64,(.+)$", data_url, re.S)
            if not m:
                continue
            raw = base64.b64decode(m.group(2), validate=False)
            if len(raw) > MAX_PHOTO_BYTES:
                continue
            ext = "jpg" if m.group(1) in ("jpeg", "jpg") else m.group(1)
            name = f"photos/{uuid.uuid4().hex[:12]}.{ext}"
            (self.workspace / name).write_bytes(raw)
            saved.append(name)
        return saved
