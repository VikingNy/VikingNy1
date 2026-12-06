"""Offline tests: run with `python -m pytest tests` from orca-ai-asystent/ (needs `anthropic` installed)."""
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import fake_orca  # noqa: E402  (installs the fake `orca` module)
import orca_ai_assistant as plugin  # noqa: E402
from orca_ai_assistant import agent, i18n  # noqa: E402
from orca_ai_assistant.knowledge import get_knowledge  # noqa: E402


# ---------------------------------------------------------------- a scripted Claude
def block(kind, **kw):
    return NS(type=kind, **kw)


class FakeMessages:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def create(self, **kw):
        self.calls.append(json.loads(json.dumps(kw, default=lambda o: o.__dict__)))
        return self.script.pop(0)


def fake_client(script):
    messages = FakeMessages(script)
    client = NS(beta=NS(messages=messages))
    return client, messages


def tool_turn():
    return NS(stop_reason="tool_use", content=[
        block("thinking", thinking=""),
        block("tool_use", id="t1", name="search_wiki", input={"query": "stringing retraction"}),
        block("tool_use", id="t2", name="read_wiki_page", input={"page": "retraction_calib"}),
        block("tool_use", id="t3", name="get_current_settings", input={"keys": ["retraction_length"]}),
    ])


def final_turn(text="**Diagnoza**: stringing.\n\n1. Zwiększ retrakcję"):
    return NS(stop_reason="end_turn", content=[block("text", text=text)])


# ---------------------------------------------------------------- knowledge
def test_wiki_search_finds_relevant_pages():
    kb = get_knowledge()
    assert len(kb.pages) > 100
    pages = [r["page"] for r in kb.search("stringing retraction", 5)]
    assert "printer_extruder_retraction" in pages or "retraction_calib" in pages
    assert kb.search("elephant foot", 3)[0]["page"] == "quality_settings_precision"
    assert "error" in kb.read("no_such_page")
    assert kb.read("retraction calib")["page"] == "retraction_calib"  # fuzzy id


def test_language_mapping():
    assert i18n.normalize_language("pl_PL") == "pl"
    assert i18n.normalize_language("zh_TW") == "zh_TW"
    assert i18n.normalize_language("pt_BR") == "pt_BR"
    assert i18n.normalize_language("xx") == "en"
    assert i18n.strings_for("th")["send"] == "Send"  # untranslated UI falls back to English


# ---------------------------------------------------------------- agent loop
def test_agent_runs_tools_and_answers():
    client, messages = fake_client([tool_turn(), final_turn()])
    a = agent.PrintAssistant(client_factory=lambda key: client)
    statuses = []
    snap = {"printer": "P", "values": {"retraction_length": [0.8]}}
    res = a.run_turn("Nitki na PETG", agent.AgentSettings(api_key="k"), "pl", snap,
                     on_status=lambda k, args: statuses.append(k))
    assert res.error_key == "" and "Diagnoza" in res.text
    assert [s["page"] for s in res.sources] == ["retraction_calib"]
    assert {"thinking", "searching", "reading", "checking_settings"} <= set(statuses)
    first = messages.calls[0]
    assert "Polish" in first["system"]
    assert first["model"] == "claude-opus-5-5" and first["fallbacks"] == "default"
    assert first["output_config"] == {"effort": "medium"}
    results = {r["tool_use_id"]: json.loads(r["content"]) for r in messages.calls[1]["messages"][-1]["content"]}
    assert results["t3"]["values"] == {"retraction_length": [0.8]}
    assert results["t1"]["results"]
    assert [m["role"] for m in a.transcript] == ["user", "assistant"]


def test_settings_not_shared_and_haiku_has_no_fallback():
    client, messages = fake_client([tool_turn(), final_turn()])
    a = agent.PrintAssistant(client_factory=lambda key: client)
    s = agent.AgentSettings(api_key="k", model="claude-haiku-5-5", share_settings=False)
    a.run_turn("x", s, "en", {"values": {"retraction_length": 1}})
    assert "fallbacks" not in messages.calls[0]
    results = {r["tool_use_id"]: json.loads(r["content"]) for r in messages.calls[1]["messages"][-1]["content"]}
    assert results["t3"]["shared"] is False


def test_failed_turn_is_rolled_back():
    import anthropic

    class Boom:
        def create(self, **kw):
            raise anthropic.APIConnectionError(request=NS(method="POST", url="x", headers={}))

    a = agent.PrintAssistant(client_factory=lambda key: NS(beta=NS(messages=Boom())))
    res = a.run_turn("x", agent.AgentSettings(api_key="k"), "en", None)
    assert res.error_key == "err_network"
    assert a.messages == [] and a.transcript == []


def test_refusal_is_reported():
    client, _ = fake_client([NS(stop_reason="refusal", content=[])])
    a = agent.PrintAssistant(client_factory=lambda key: client)
    res = a.run_turn("x", agent.AgentSettings(api_key="k"), "en", None)
    assert res.error_key == "refusal" and a.messages == []


# ---------------------------------------------------------------- the OrcaSlicer glue
def wait_for(pred, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if pred():
            return True
        time.sleep(0.02)
    return False


def test_plugin_registration():
    kinds = [k for k, _ in fake_orca.orca.registered]
    assert kinds.count("package") == 1
    pkg = [c for k, c in fake_orca.orca.registered if k == "package"][0]
    pkg().register_capabilities()
    caps = [c for k, c in fake_orca.orca.registered if k == "capability"]
    assert plugin.AssistantPage in caps and plugin.AssistantWindow in caps
    assert fake_orca.orca.permissions == {"network_http": ["https://api.anthropic.com"], "threading": True}
    assert ";" not in plugin.PAGE_NAME and ";" not in plugin.WINDOW_NAME


def test_page_chat_flow_in_polish():
    client, _ = fake_client([tool_turn(), final_turn()])
    plugin.HUB.assistant = agent.PrintAssistant(client_factory=lambda key: client)
    page = plugin.AssistantPage()
    assert "<html" in page.get_ui() and page.get_icon().endswith("icon.svg")
    page.on_message({"type": "hello"})
    assert wait_for(lambda: any(m["type"] == "init" for m in page.posted))
    init = [m for m in page.posted if m["type"] == "init"][0]
    assert init["lang"] == "pl" and init["strings"]["send"] == "Wyślij"
    assert init["settings"]["has_key"] in (False, True) and init["kb"]["pages"] > 100

    page.on_message({"type": "save_settings", "api_key": "sk-test", "model": "claude-sonnet-5-5",
                     "effort": "high", "share_settings": True})
    saved = json.loads((Path(fake_orca._storage) / plugin.SETTINGS_FILE).read_text())
    assert saved["api_key"] == "sk-test" and saved["model"] == "claude-sonnet-5-5"

    page.on_message({"type": "send", "text": "Nitki między elementami"})
    assert wait_for(lambda: any(m["type"] == "assistant" for m in page.posted))
    assert wait_for(lambda: not plugin.HUB.assistant.busy)
    kinds = [m["type"] for m in page.posted]
    assert "user" in kinds and "status" in kinds
    answer = [m for m in page.posted if m["type"] == "assistant"][0]
    assert answer["sources"][0]["page"] == "retraction_calib"

    page.on_message({"type": "open_wiki", "page": "retraction_calib"})
    assert wait_for(lambda: any(m["type"] == "wiki_page" for m in page.posted))

    # The pop-out window shares the conversation.
    page.on_message({"type": "popout"})
    win = fake_orca.orca.windows[-1]
    win.on_message({"type": "hello"})
    assert wait_for(lambda: any(m["type"] == "init" for m in win.posted))
    init_w = [m for m in win.posted if m["type"] == "init"][0]
    assert init_w["mode"] == "window" and len(init_w["transcript"]) == 2

    page.on_message({"type": "reset"})
    assert plugin.HUB.assistant.transcript == []
    assert {"type": "cleared"} in win.posted


def test_snapshot_is_short_and_plain():
    snap = plugin.HUB.snapshot()
    assert snap["printer"] == "Voron 2.4 0.4 nozzle" and snap["unsaved_changes"]["process"] is True
    assert len(snap["values"]["machine_start_gcode"]) <= plugin.VALUES_MAX_CHARS + 1
    assert snap["objects"][0]["name"] == "cube.stl"
    json.dumps(snap)


def test_script_capability_opens_window():
    n = len(fake_orca.orca.windows)
    res = plugin.AssistantWindow().execute()
    assert res.ok and len(fake_orca.orca.windows) == n + 1
