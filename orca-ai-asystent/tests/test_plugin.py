"""Offline tests: `python -m pytest tests` from orca-ai-asystent/. No Claude Code, no network."""
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import pytest  # noqa: E402

import fake_orca  # noqa: E402  (installs the fake `orca` module)
import orca_ai_assistant as plugin  # noqa: E402
from orca_ai_assistant import agent, i18n  # noqa: E402
from orca_ai_assistant.knowledge import get_knowledge  # noqa: E402

PNG_1PX = "data:image/png;base64," + base64.b64encode(
    bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                  "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")).decode()


# ---------------------------------------------------------------- a scripted Claude Code process
def init_event(source="none"):
    return {"type": "system", "subtype": "init", "apiKeySource": source, "session_id": "sess-1",
            "model": "claude-opus", "tools": ["Read", "Grep", "Glob"]}


def tool_event(name, **inp):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": inp}]}}


def result_event(text="## Diagnoza\nTo stringing.", error=False):
    return {"type": "result", "subtype": "error_during_execution" if error else "success",
            "is_error": error, "result": text, "session_id": "sess-1"}


class FakeProc:
    def __init__(self, events, stdin, stdout):
        self.prompt = stdin.read().decode("utf-8")
        self.killed = False
        for e in events:
            stdout.write((json.dumps(e, ensure_ascii=False) + "\n").encode("utf-8"))

    def poll(self):
        return -9 if self.killed else 0 if self.prompt is not None else None

    def kill(self):
        self.killed = True


class FakePopen:
    def __init__(self, *scripts):
        self.scripts = list(scripts)
        self.calls = []

    def __call__(self, args, **kw):
        proc = FakeProc(self.scripts.pop(0), kw["stdin"], kw["stdout"])
        self.calls.append({"args": args, "kw": kw, "proc": proc})
        return proc


def standard_run():
    return [init_event(),
            tool_event("Grep", pattern="stringing", path="wiki"),
            tool_event("Read", file_path="wiki/calibration/retraction_calib.md"),
            tool_event("Read", file_path="photos/abc.jpg"),
            tool_event("Read", file_path="orca/current_settings.json"),
            result_event()]


def make_assistant(popen, login=None):
    ws = Path(tempfile.mkdtemp(prefix="orca_ai_ws_"))
    return agent.PrintAssistant(ws, "/usr/bin/claude", popen=popen,
                                login_check=login or (lambda p, w: {"state": "ok", "plan": "max"})), ws


# ---------------------------------------------------------------- knowledge and languages
def test_wiki_search_finds_relevant_pages():
    kb = get_knowledge()
    assert len(kb.pages) > 100
    pages = [r["page"] for r in kb.search("stringing retraction", 5)]
    assert "printer_extruder_retraction" in pages or "retraction_calib" in pages
    assert kb.read("retraction calib")["page"] == "retraction_calib"


def test_language_mapping_and_complete_translations():
    assert i18n.normalize_language("pl_PL") == "pl"
    assert i18n.normalize_language("zh_TW") == "zh_TW"
    assert i18n.normalize_language("xx") == "en"
    en = set(i18n.STRINGS["en"])
    assert all(set(v) == en for v in i18n.STRINGS.values())
    assert i18n.strings_for("th")["send"] == "Send"


# ---------------------------------------------------------------- subscription-only guarantees
def test_billing_variables_are_removed(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-secret")
    monkeypatch.setenv("CLAUDE_CODE_USE_BEDROCK", "1")
    env = agent.subscription_env("/usr/bin/claude")
    assert "ANTHROPIC_API_KEY" not in env and "CLAUDE_CODE_USE_BEDROCK" not in env


def test_api_key_session_is_stopped_before_answering():
    popen = FakePopen([init_event(source="ANTHROPIC_API_KEY"), result_event()])
    a, _ = make_assistant(popen)
    res = a.run_turn("x", agent.AgentSettings(), "pl", None)
    assert res.error_key == "cc_not_subscription"
    assert res.text == "" and a.transcript == []


def test_login_must_be_a_subscription():
    for state, key in [("not_logged_in", "cc_not_logged_in"), ("not_subscription", "cc_not_subscription"),
                       ("not_found", "cc_not_found")]:
        popen = FakePopen()
        a, _ = make_assistant(popen, login=lambda p, w, s=state: {"state": s})
        assert a.run_turn("x", agent.AgentSettings(), "en", None).error_key == key
        assert popen.calls == []  # Claude Code was never started for a model call


def test_check_login_parses_auth_status(monkeypatch, tmp_path):
    reply = {}
    popen = lambda args, **kw: (kw["stdout"].write(json.dumps(reply, indent=1).encode()),  # noqa: E731
                                FakeProc([], kw["stdin"], kw["stdout"]))[1]
    monkeypatch.setattr(agent.ClaudeRun.__init__, "__defaults__", ("", popen))
    reply = {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty", "subscriptionType": "max"}
    assert agent.check_login("/x/claude", tmp_path) == {"state": "ok", "method": "claude.ai", "plan": "max"}
    reply = {"loggedIn": True, "authMethod": "api_key"}
    assert agent.check_login("/x/claude", tmp_path)["state"] == "not_subscription"
    reply = {"loggedIn": False}
    assert agent.check_login("/x/claude", tmp_path)["state"] == "not_logged_in"
    assert agent.check_login("", tmp_path)["state"] == "not_found"
    assert list((tmp_path / "run").iterdir()) == []


def limits(overage="rejected", using=False, used=0.2, resets=None):
    return {"type": "rate_limit_event", "rate_limit_info": {
        "status": "allowed", "overageStatus": overage, "isUsingOverage": using,
        "unifiedWindows": {"five_hour": {"utilization": used, "resetsAt": resets or time.time() + 600},
                           "seven_day": {"utilization": 0.1, "resetsAt": time.time() + 9999}}}}


@pytest.mark.parametrize("event", [limits("allowed", True, 1.0), limits("allowed", False, 0.96), limits(using=True)])
def test_paid_usage_credits_are_never_used(event):
    popen = FakePopen([init_event(), event, result_event()])
    a, _ = make_assistant(popen)
    res = a.run_turn("x", agent.AgentSettings(), "pl", None)
    assert res.error_key == "cc_credits" and res.text == "" and a.transcript == []
    assert a.run_turn("again", agent.AgentSettings(), "pl", None).error_key == "cc_credits"
    assert len(popen.calls) == 1  # blocked until the limit resets: Claude Code is not even started


@pytest.mark.parametrize("event", [limits("rejected", False, 0.97), limits("allowed", False, 0.5)])
def test_included_usage_is_not_blocked(event):
    a, _ = make_assistant(FakePopen([init_event(), event, result_event()]))
    assert a.run_turn("x", agent.AgentSettings(), "pl", None).error_key == ""


# ---------------------------------------------------------------- what OrcaSlicer lets a plugin do
@pytest.mark.skipif(sys.platform == "win32" or not shutil.which("python3.12"),
                    reason="needs Python 3.12, the version inside OrcaSlicer")
def test_works_under_orcaslicer_permission_rules():
    run = subprocess.run(["python3.12", str(Path(__file__).parent / "audit_check.py")],
                         capture_output=True, text=True, timeout=120)
    assert run.returncode == 0, run.stdout + run.stderr


def test_permission_targets_are_the_audited_command_lines():
    exe = r"C:\Users\Jan Nowak\.local\bin\claude.exe"
    assert agent.permission_target(agent.auth_command(exe), "win32") == f'"{exe}" auth status --json'
    assert agent.permission_target(["/b/claude", "-p"], "linux") == "['/b/claude', '-p']"
    assert len(set(agent.permission_targets("/b/claude"))) == 5


# ---------------------------------------------------------------- one conversation
def test_turn_runs_claude_code_read_only_with_photos():
    popen = FakePopen(standard_run(), [init_event(), result_event("Druga odpowiedź")])
    a, ws = make_assistant(popen)
    statuses = []
    snap = {"printer": "Voron", "values": {"retraction_length": [0.8]}}
    res = a.run_turn("Nitki na PETG", agent.AgentSettings(model="sonnet", effort="high"), "pl", snap,
                     photos=[{"data": PNG_1PX, "thumb": PNG_1PX}], on_status=lambda k, args: statuses.append(k))
    assert res.error_key == "" and "Diagnoza" in res.text
    assert [s["page"] for s in res.sources] == ["retraction_calib"]
    assert {"searching", "reading", "viewing_photo", "checking_settings"} <= set(statuses)

    call = popen.calls[0]
    args = call["args"]
    assert args[:2] == ["/usr/bin/claude", "-p"]
    assert "--restricted" in args and "--strict-mcp-config" in args and "--bare" not in args
    assert args[args.index("--tools") + 1] == args[args.index("--allowedTools") + 1] == \
        "Read,Grep,Glob,WebSearch,WebFetch"
    env = call["kw"]["env"]
    assert env["ANTHROPIC_MODEL"] == "sonnet" and env["CLAUDE_CODE_EFFORT_LEVEL"] == "high"
    assert "--continue" not in args
    assert call["kw"]["cwd"] == str(ws) and "ANTHROPIC_API_KEY" not in call["kw"]["env"]

    prompt = call["proc"].prompt
    assert prompt.startswith("Nitki na PETG") and "photos/" in prompt
    assert len(list((ws / "photos").iterdir())) == 1
    assert json.loads((ws / "orca" / "current_settings.json").read_text())["printer"] == "Voron"
    assert (ws / "wiki" / "INDEX.md").is_file() and (ws / "wiki" / "calibration" / "retraction_calib.md").is_file()
    prompt_file = (ws / "system_prompt.md").read_text()
    assert "Polish" in prompt_file and "YouTube" in prompt_file and "{" not in prompt_file

    # The next turn continues the same Claude Code session.
    res2 = a.run_turn("A jeśli PLA?", agent.AgentSettings(share_settings=False, web_search=False), "pl", snap)
    args2 = popen.calls[1]["args"]
    assert args2[-1] == "--continue" and res2.text == "Druga odpowiedź"
    assert args2[args2.index("--tools") + 1] == "Read,Grep,Glob"
    assert "turned web search off" in (ws / "system_prompt.md").read_text()
    assert all(c["args"] in agent.all_commands("/usr/bin/claude") for c in popen.calls)
    assert not (ws / "orca" / "current_settings.json").exists()
    assert len(a.transcript) == 4

    a.reset()
    assert a.session_id == "" and not (ws / "photos").exists()


def test_web_sources_are_only_pages_opened_or_cited():
    def tool(name, call_id, **inp):
        ev = tool_event(name, **inp)
        ev["message"]["content"][0]["id"] = call_id
        return ev

    def answer(call_id, text, error=False):
        return {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": call_id, "content": text, "is_error": error}]}}
    hits = [{"title": "PETG stringing [solved]", "url": "https://forum.bambulab.com/t/1"},
            {"title": "Fix stringing - YouTube", "url": "https://www.youtube.com/watch?v=abc"},
            {"title": "Not used", "url": "https://example.com/x"}]
    popen = FakePopen([
        init_event(), tool("WebSearch", "1", query="PETG stringing"),
        answer("1", 'Web search results for query: "x"\n\nLinks: ' + json.dumps(hits) + "\n\nText"),
        tool("WebFetch", "2", url="https://forum.bambulab.com/t/1"), answer("2", "They dried the filament."),
        tool("WebFetch", "3", url="https://github.com/a"), answer("3", "The server returned HTTP 403 Forbidden."),
        tool("WebFetch", "4", url="https://down.example"), answer("4", "refused", True),
        result_event("Zobacz [film](https://www.youtube.com/watch?v=abc)")])
    a, _ = make_assistant(popen)
    seen = []
    res = a.run_turn("x", agent.AgentSettings(), "pl", None, on_status=lambda k, args: seen.append((k, args)))
    assert res.sources == [
        {"url": "https://forum.bambulab.com/t/1", "title": "PETG stringing [solved] (forum.bambulab.com)"},
        {"url": "https://www.youtube.com/watch?v=abc", "title": "Fix stringing - YouTube (youtube.com)"}]
    assert ("web_searching", {"q": "PETG stringing"}) in seen
    assert ("web_reading", {"p": "forum.bambulab.com"}) in seen


def test_limit_and_errors_are_rolled_back():
    popen = FakePopen([init_event(), result_event("Claude usage limit reached", error=True)])
    a, _ = make_assistant(popen)
    res = a.run_turn("x", agent.AgentSettings(), "en", None)
    assert res.error_key == "cc_limit" and a.transcript == []


# ---------------------------------------------------------------- the OrcaSlicer glue
def wait_for(pred, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.02)
    return False


def test_plugin_registration_asks_only_for_claude_code_and_a_thread(monkeypatch):
    fake_orca.orca.permissions.clear()
    pkg = [c for k, c in fake_orca.orca.registered if k == "package"][0]
    monkeypatch.setattr(plugin, "CLAUDE_PATH", "/home/u/.local/bin/claude")
    pkg().register_capabilities()
    assert fake_orca.orca.permissions == {
        "process": agent.permission_targets("/home/u/.local/bin/claude"), "threading": True}
    fake_orca.orca.permissions.clear()
    monkeypatch.setattr(plugin, "CLAUDE_PATH", "")
    pkg().register_capabilities()
    assert fake_orca.orca.permissions == {"threading": True}
    caps = [c for k, c in fake_orca.orca.registered if k == "capability"]
    assert plugin.AssistantPage in caps and plugin.AssistantWindow in caps


def test_page_chat_flow_in_polish(monkeypatch):
    monkeypatch.setattr(plugin, "check_login", lambda p, w: {"state": "ok", "plan": "max"})
    popen = FakePopen(standard_run())
    a, _ = make_assistant(popen)
    plugin.HUB.assistant = a
    page = plugin.AssistantPage()
    html = page.get_ui()
    assert "<svg" in html and "<!--LOGO-->" not in html and page.get_icon().endswith("logo.svg")
    page.on_message({"type": "hello"})
    assert wait_for(lambda: any(m["type"] == "init" for m in page.posted))
    init = [m for m in page.posted if m["type"] == "init"][0]
    assert init["lang"] == "pl" and init["strings"]["attach"] == "Dołącz zdjęcie"
    assert init["cc"]["state"] == "ok" and init["kb"]["pages"] > 100 and "api_key" not in init["settings"]

    page.on_message({"type": "save_settings", "model": "haiku", "effort": "low", "share_settings": True, "web_search": False})
    saved = json.loads((Path(fake_orca._storage) / plugin.SETTINGS_FILE).read_text())
    assert saved == {"model": "haiku", "effort": "low", "share_settings": True, "web_search": False}

    page.on_message({"type": "send", "text": "", "photos": [{"data": PNG_1PX, "thumb": PNG_1PX}]})
    assert wait_for(lambda: any(m["type"] == "assistant" for m in page.posted))
    assert wait_for(lambda: not plugin.HUB.assistant.busy)
    user = [m for m in page.posted if m["type"] == "user"][0]
    assert user["text"] == i18n.strings_for("pl")["photo_only"] and user["photos"] == [PNG_1PX]
    assert popen.calls[0]["kw"]["env"]["ANTHROPIC_MODEL"] == "haiku"

    page.on_message({"type": "check_login"})
    assert wait_for(lambda: any(m["type"] == "cc_status" for m in page.posted))

    page.on_message({"type": "popout"})
    win = fake_orca.orca.windows[-1]
    win.on_message({"type": "hello"})
    assert wait_for(lambda: any(m["type"] == "init" for m in win.posted))
    assert len([m for m in win.posted if m["type"] == "init"][0]["transcript"]) == 2

    page.on_message({"type": "reset"})
    assert plugin.HUB.assistant.transcript == [] and {"type": "cleared"} in win.posted


def test_snapshot_is_short_and_plain():
    snap = plugin.HUB.snapshot()
    assert snap["printer"] == "Voron 2.4 0.4 nozzle" and snap["unsaved_changes"]["process"] is True
    assert len(snap["values"]["machine_start_gcode"]) <= plugin.VALUES_MAX_CHARS + 1
    json.dumps(snap)


def test_script_capability_opens_window():
    n = len(fake_orca.orca.windows)
    assert plugin.AssistantWindow().execute().ok and len(fake_orca.orca.windows) == n + 1
