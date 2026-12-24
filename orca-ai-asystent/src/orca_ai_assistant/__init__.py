"""AI Print Assistant: an OrcaSlicer plugin that troubleshoots print problems.

It adds:
  * a tab in OrcaSlicer's top bar ("AI Assistant", a Pages capability) with the chat, and
  * a script capability that opens the same chat as a separate window; it is listed in the
    Speed Dial (Space), where it can be pinned to the favourites bar (Alt+1).

The user describes a problem, optionally with photos of the print. The user's own installed
Claude Code, signed in with their Claude subscription, searches the bundled OrcaSlicer Wiki and
the web (forums, printing guides, YouTube),
can read the current printer/filament/process settings and answers in OrcaSlicer's UI language.
No Anthropic API key is used and no API usage is billed (see agent.py).
"""
from __future__ import annotations

import json
import threading
from importlib import resources
from pathlib import Path

import orca

from .agent import (EFFORTS, MAX_PHOTOS, MODELS, AgentSettings, PrintAssistant, check_login, find_claude,
                    permission_targets)
from .i18n import normalize_language, strings_for
from .knowledge import get_knowledge

PAGE_NAME = "AI Assistant"
WINDOW_NAME = "AI Assistant window"
SETTINGS_FILE = "assistant_settings.json"
VALUES_MAX_CHARS = 300

# Resolved once, when OrcaSlicer loads the plugin, so the permission request can name it.
CLAUDE_PATH = find_claude()


def _ui_html() -> str:
    pkg = resources.files(__package__)
    logo = pkg.joinpath("logo.svg").read_text(encoding="utf-8")
    return pkg.joinpath("ui.html").read_text(encoding="utf-8").replace("<!--LOGO-->", logo)


def _icon_path() -> str:
    try:
        path = Path(str(resources.files(__package__).joinpath("logo.svg")))
        return str(path) if path.is_file() else ""
    except Exception:
        return ""


def _short(value) -> object:
    """Make a config value JSON-friendly and short (G-code blocks can be kilobytes long)."""
    if isinstance(value, (bool, int, float)) or value is None:
        return value
    if isinstance(value, (list, tuple)):
        items = [_short(v) for v in value[:16]]
        return items if len(value) <= 16 else items + ["…"]
    text = str(value)
    return text if len(text) <= VALUES_MAX_CHARS else text[:VALUES_MAX_CHARS] + "…"


class Hub:
    """State shared by the tab and the window: one conversation, shown in every open view."""

    def __init__(self):
        self._assistant: PrintAssistant | None = None
        self.cc_status: dict = {}
        self.views: dict[str, object] = {}  # view id -> callable(dict) that posts to that page
        self.lang = "en"
        self._settings: AgentSettings | None = None
        self.window = None
        self._worker: threading.Thread | None = None

    @property
    def assistant(self) -> PrintAssistant:
        # plugin.storage() works only inside a plugin callback: first used from on_message.
        if self._assistant is None:
            workspace = Path(orca.host.plugin.storage()) / "workspace"
            self._assistant = PrintAssistant(workspace, CLAUDE_PATH)
        return self._assistant

    @assistant.setter
    def assistant(self, value: PrintAssistant) -> None:
        self._assistant = value

    # ------------------------------------------------------------------ helpers (UI thread)
    def detect_language(self) -> None:
        code = ""
        try:
            code = orca.host.app_language()
        except Exception:
            try:
                code = orca.host.app_info().get("language", "")
            except Exception:
                code = ""
        self.lang = normalize_language(code)

    def _settings_path(self) -> Path:
        return Path(orca.host.plugin.storage()) / SETTINGS_FILE

    @property
    def settings(self) -> AgentSettings:
        if self._settings is None:
            data = {}
            try:
                path = self._settings_path()
                if path.is_file():
                    data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                print(f"[AI Assistant] cannot read settings: {exc}")
            self._settings = AgentSettings.from_dict(data)
        return self._settings

    def save_settings(self, data: dict) -> None:
        s = self.settings
        if data.get("model") in MODELS:
            s.model = data["model"]
        if data.get("effort") in EFFORTS:
            s.effort = data["effort"]
        s.share_settings = bool(data.get("share_settings", True))
        s.web_search = bool(data.get("web_search", True))
        try:
            self._settings_path().write_text(json.dumps(s.to_dict(), indent=2), encoding="utf-8")
        except Exception as exc:
            print(f"[AI Assistant] cannot save settings: {exc}")
        self.broadcast({"type": "settings_saved", "settings": self.public_settings()})

    def public_settings(self) -> dict:
        return self.settings.to_dict()

    def refresh_login(self) -> dict:
        """Ask Claude Code how it is signed in (worker thread; sends nothing to a model)."""
        self.cc_status = check_login(CLAUDE_PATH, self.assistant.workspace)
        return self.cc_status

    def snapshot(self) -> dict | None:
        """Read the selected presets on the UI thread; the worker only sees this plain copy."""
        if not self.settings.share_settings:
            return None
        snap: dict = {}
        try:
            bundle = orca.host.preset_bundle()
            printer = bundle.current_printer_preset()
            process = bundle.current_process_preset()
            snap["printer"] = printer.name
            snap["process"] = process.name
            snap["filaments"] = list(bundle.current_filament_preset_names())
            snap["unsaved_changes"] = {
                "printer": bool(printer.is_dirty),
                "process": bool(process.is_dirty),
                "filaments": [bool(p.is_dirty) for p in bundle.current_filament_presets() if p is not None],
            }
            values = {}
            for key in bundle.full_config_keys():
                try:
                    values[key] = _short(bundle.full_config_value(key))
                except Exception:
                    pass
            snap["values"] = values
        except Exception as exc:
            snap["error"] = f"settings unavailable: {exc}"
        try:
            objects = []
            for obj in list(orca.host.model().objects())[:20]:
                entry = {"name": obj.name, "instances": obj.instance_count(), "volumes": obj.volume_count()}
                try:
                    vol = obj.volume(0)
                    bb = vol.bounding_box()
                    entry["size_mm"] = [round(v, 1) for v in bb.size]
                    entry["manifold"] = bool(vol.is_manifold())
                except Exception:
                    pass
                objects.append(entry)
            snap["objects"] = objects
        except Exception:
            pass
        return snap

    def broadcast(self, data: dict) -> None:
        for view_id, post in list(self.views.items()):
            try:
                post(data)
            except Exception as exc:
                print(f"[AI Assistant] dropping view {view_id}: {exc}")
                self.views.pop(view_id, None)

    def kb_info(self) -> dict:
        kb = get_knowledge()
        return {"date": kb.meta.get("commit", "").split(" ")[-1] or kb.meta.get("built", ""), "pages": len(kb.pages)}

    # ------------------------------------------------------------------ page messages (UI thread)
    def on_message(self, view_id: str, mode: str, post, data) -> None:
        if not isinstance(data, dict):
            return
        kind = data.get("type")
        T = strings_for(self.lang)
        if kind == "hello":
            self.views[view_id] = post
            self.detect_language()
            _ = self.settings, self.assistant  # plugin.storage() works only in a callback, not in the thread
            # Loading the Wiki index takes a moment: do it off the UI thread, then answer.
            threading.Thread(target=self._send_init, args=(post, mode), daemon=True).start()
        elif kind == "send":
            text = str(data.get("text", "")).strip()
            photos = [p for p in (data.get("photos") or []) if isinstance(p, dict)][:MAX_PHOTOS]
            if (not text and not photos) or self.assistant.busy:
                return
            if not text:
                text = T["photo_only"]
            self.assistant.busy = True
            thumbs = [p.get("thumb", "") for p in photos if p.get("thumb")]
            self.broadcast({"type": "user", "text": text, "photos": thumbs})
            self.broadcast({"type": "busy", "value": True})
            snap = self.snapshot()
            settings = AgentSettings.from_dict(self.settings.to_dict())
            self._worker = threading.Thread(target=self._run, args=(text, photos, settings, snap), daemon=True)
            self._worker.start()
        elif kind == "check_login":
            _ = self.assistant  # storage() works only here, not in the thread
            threading.Thread(target=lambda: post({"type": "cc_status", "cc": self.refresh_login()}),
                             daemon=True).start()
        elif kind == "stop":
            self.assistant.cancel()
        elif kind == "reset":
            if not self.assistant.busy:
                self.assistant.reset()
                self.broadcast({"type": "cleared"})
        elif kind == "save_settings":
            self.save_settings(data)
        elif kind == "open_wiki":
            page = str(data.get("page", ""))
            threading.Thread(target=self._send_wiki, args=(post, page), daemon=True).start()
        elif kind == "popout":
            self.open_window()

    def _send_init(self, post, mode: str) -> None:
        try:
            kb = self.kb_info()
        except Exception as exc:
            kb = {"date": "?", "pages": 0}
            print(f"[AI Assistant] knowledge base failed to load: {exc}")
        cc = self.cc_status if self.cc_status.get("state") == "ok" else self.refresh_login()
        post({
            "type": "init", "mode": mode, "lang": self.lang, "strings": strings_for(self.lang),
            "models": MODELS, "settings": self.public_settings(), "kb": kb, "cc": cc,
            "max_photos": MAX_PHOTOS,
            "transcript": self.assistant.transcript, "busy": self.assistant.busy,
        })

    def _send_wiki(self, post, page_id: str) -> None:
        page = get_knowledge().read(page_id, max_chars=60000)
        post({"type": "wiki_page", **page})

    def _run(self, text: str, photos: list, settings: AgentSettings, snap: dict | None) -> None:
        T = strings_for(self.lang)
        try:
            result = self.assistant.run_turn(
                text, settings, self.lang, snap, photos,
                on_status=lambda key, args: self.broadcast({"type": "status", "key": key, "args": args}),
            )
            if result.stop_reason == "cancelled":
                self.broadcast({"type": "error", "text": T["stopped"], "restore": text})
            elif result.error_key:
                msg = T.get(result.error_key, T["err_generic"]).replace("{e}", result.error_detail)
                if result.error_detail and result.error_key not in ("err_generic", "refusal"):
                    print(f"[AI Assistant] {result.error_key}: {result.error_detail}")
                if result.error_key.startswith("cc_not"):
                    self.cc_status = {"state": result.error_key[3:]}
                    self.broadcast({"type": "cc_status", "cc": self.cc_status})
                self.broadcast({"type": "error", "text": msg, "restore": text,
                                "open_settings": result.error_key.startswith("cc_not")})
            else:
                self.broadcast({"type": "assistant", "text": result.text, "sources": result.sources})
        except Exception as exc:
            self.broadcast({"type": "error", "text": T["err_generic"].replace("{e}", str(exc)), "restore": text})
        finally:
            self.assistant.busy = False
            self.broadcast({"type": "busy", "value": False})

    # ------------------------------------------------------------------ the pop-up window
    def open_window(self) -> None:
        if self.window is not None:
            try:
                if self.window.is_open():
                    self.window.close()  # there is no "raise": reopen it so it comes to the front
            except Exception:
                pass
            self.views.pop("window", None)
        title = strings_for(self.lang)["title"]
        holder: dict = {}

        def on_message(data):
            win = holder.get("win")
            if win is not None:
                self.on_message("window", "window", win.post, data)

        def on_close():
            self.views.pop("window", None)
            self.window = None

        win = orca.host.ui.create_window(html=_ui_html(), title=title, width=760, height=820,
                                         on_message=on_message, on_close=on_close)
        holder["win"] = win
        self.window = win


HUB = Hub()


class AssistantPage(orca.pages.PagesPluginCapabilityBase):
    """The tab in OrcaSlicer's top bar."""

    def get_name(self):
        return PAGE_NAME

    def get_icon(self):
        return _icon_path()

    def get_ui(self):
        return _ui_html()

    def on_message(self, data):
        HUB.on_message("page", "tab", self.post_message, data)

    def on_unload(self):
        HUB.views.pop("page", None)


class AssistantWindow(orca.script.ScriptPluginCapabilityBase):
    """Opens the chat as a separate window (Speed Dial, Plugins window > Run)."""

    def get_name(self):
        return WINDOW_NAME

    def execute(self):
        HUB.detect_language()
        HUB.open_window()
        return orca.ExecutionResult.success("")

    def on_unload(self):
        HUB.views.pop("window", None)
        HUB.window = None


@orca.plugin
class AIPrintAssistantPlugin(orca.base):
    def register_capabilities(self):
        # One prompt at install. The plugin itself goes online nowhere: it runs the user's
        # installed Claude Code (signed in with their Claude subscription), in a worker thread so
        # OrcaSlicer stays responsive. Without Claude Code it asks only for the thread.
        if CLAUDE_PATH:
            # OrcaSlicer compares the whole command line, so every one used is listed.
            orca.request_permissions(process=permission_targets(CLAUDE_PATH), threading=True)
        else:
            orca.request_permissions(threading=True)
        orca.register_capability(AssistantPage)
        orca.register_capability(AssistantWindow)
