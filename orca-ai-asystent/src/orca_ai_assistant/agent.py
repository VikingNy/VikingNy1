"""The troubleshooting agent: Claude + tools over the bundled OrcaSlicer Wiki and the user's settings.

This module does not import `orca`, so it can be tested outside OrcaSlicer. Everything that
reads the running slicer happens in __init__.py on the UI thread and is handed over as a
plain-data snapshot.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

from .i18n import language_name
from .knowledge import get_knowledge

DEFAULT_MODEL = "claude-opus-5-5"
MODELS = {
    "claude-opus-5-5": "Claude Opus 5.5",
    "claude-sonnet-5-5": "Claude Sonnet 5.5",
    "claude-haiku-5-5": "Claude Haiku 5.5",
}
# Models that take the server-side refusal fallback in its "default" form.
_FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOOL_ROUNDS = 25

# Settings that matter for most print problems; returned when the model asks without naming keys.
CORE_KEYS = [
    "printer_model", "nozzle_diameter", "printer_structure", "gcode_flavor",
    "filament_type", "filament_settings_id", "nozzle_temperature", "nozzle_temperature_initial_layer",
    "hot_plate_temp", "hot_plate_temp_initial_layer", "textured_plate_temp", "cool_plate_temp", "curr_bed_type",
    "filament_flow_ratio", "filament_max_volumetric_speed", "pressure_advance", "enable_pressure_advance",
    "fan_min_speed", "fan_max_speed", "close_fan_the_first_x_layers", "overhang_fan_speed",
    "retraction_length", "retraction_speed", "deretraction_speed", "retract_before_wipe", "wipe", "wipe_distance",
    "z_hop", "z_hop_types", "retract_when_changing_layer", "filament_retraction_length",
    "layer_height", "initial_layer_print_height", "line_width", "initial_layer_line_width",
    "wall_loops", "top_shell_layers", "bottom_shell_layers", "sparse_infill_density", "sparse_infill_pattern",
    "outer_wall_speed", "inner_wall_speed", "sparse_infill_speed", "initial_layer_speed", "travel_speed",
    "default_acceleration", "outer_wall_acceleration", "initial_layer_acceleration",
    "seam_position", "elefant_foot_compensation", "brim_type", "brim_width", "skirt_loops",
    "enable_support", "support_type", "support_threshold_angle", "print_sequence",
]

SYSTEM_PROMPT = """You are the AI Print Assistant built into OrcaSlicer, a slicer for FDM 3D printers. \
A user describes a print problem; you find the cause and give a fix they can apply in OrcaSlicer.

Language: the OrcaSlicer interface runs in {language}. Write every answer in {language}, \
whatever language the user writes in, unless they ask for another language.

How to work:
- Base your diagnosis on the OrcaSlicer Wiki. Use search_wiki (the Wiki is in English, so search \
with English terms, several short queries if needed) and read_wiki_page for the pages that matter. \
Do not invent settings: name only settings that exist in OrcaSlicer, as the Wiki describes them.
- When current settings would change the diagnosis, call get_current_settings and compare the real \
values with what the Wiki recommends. If the tool says settings are not shared, give general advice.
- If the description is too vague to tell causes apart, give the most likely causes and ask at most \
two short questions (material, printer, where on the part the defect shows) at the end.

Answer format (Markdown, concise):
1. **Diagnosis** - what the defect most likely is, in one or two sentences.
2. **Likely causes** - ranked, most likely first.
3. **Fix, step by step** - numbered steps. For each setting give where it is in OrcaSlicer \
(tab > group > setting), its name in the interface language followed by the English name and the \
config key in parentheses, e.g. "Długość retrakcji (Retraction length, `retraction_length`)", the \
current value when you know it, and a concrete new value or range. Change one thing at a time and \
recommend the matching OrcaSlicer calibration test (Calibration menu) when there is one.
4. **Sources** - the Wiki pages you used, as Markdown links with the URL the tools return.

Hardware problems (loose belts, clogged nozzle, wet filament, bed levelling) are fine to point out \
when the evidence leads there; say clearly that they are outside the slicer settings."""

TOOLS: list[dict] = [
    {
        "name": "search_wiki",
        "description": (
            "Full-text search over the bundled OrcaSlicer Wiki (settings reference, calibration guides, "
            "troubleshooting). Returns the best matching sections with page id, title, URL and an excerpt. "
            "The Wiki is in English: query in English with the terms a Wiki page would use, e.g. "
            "'stringing retraction', 'first layer adhesion bed temperature', 'elephant foot compensation'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "English search terms."},
                "max_results": {"type": "integer", "description": "1-10, default 6."},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_wiki_page",
        "description": (
            "Read a Wiki page (or one section of it) returned by search_wiki. Use the page id, "
            "e.g. 'retraction_calib' or 'printer_extruder_retraction'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "page": {"type": "string", "description": "Page id from search_wiki."},
                "section": {"type": "string", "description": "Optional section title to read only that section."},
            },
            "required": ["page"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_current_settings",
        "description": (
            "The settings currently selected in OrcaSlicer: names of the printer, filament and process "
            "presets, whether they have unsaved changes, the objects on the plate, and setting values. "
            "Pass config keys (e.g. ['retraction_length','nozzle_temperature']) to read those values, "
            "or a 'filter' substring to list matching keys with values (e.g. 'retract'). With neither, "
            "returns a core set of commonly relevant settings."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "keys": {"type": "array", "items": {"type": "string"}, "description": "Config keys to read."},
                "filter": {"type": "string", "description": "Substring to match against config keys."},
            },
            "additionalProperties": False,
        },
    },
]


@dataclass
class AgentSettings:
    api_key: str = ""
    model: str = DEFAULT_MODEL
    effort: str = "medium"
    share_settings: bool = True

    @classmethod
    def from_dict(cls, d: dict) -> "AgentSettings":
        s = cls()
        s.api_key = str(d.get("api_key", "") or "")
        s.model = d.get("model") if d.get("model") in MODELS else DEFAULT_MODEL
        s.effort = d.get("effort") if d.get("effort") in ("low", "medium", "high") else "medium"
        s.share_settings = bool(d.get("share_settings", True))
        return s

    def to_dict(self) -> dict:
        return {"api_key": self.api_key, "model": self.model, "effort": self.effort,
                "share_settings": self.share_settings}


@dataclass
class TurnResult:
    text: str = ""
    sources: list[dict] = field(default_factory=list)
    stop_reason: str = ""
    error_key: str = ""  # i18n key of a user-facing error, empty when the turn succeeded
    error_detail: str = ""


def _settings_tool(snapshot: dict | None, keys: list[str] | None, filt: str | None) -> dict:
    if not snapshot:
        return {"shared": False, "note": "The user has not shared their settings with the assistant."}
    values: dict = snapshot.get("values", {})
    out = {k: snapshot[k] for k in ("printer", "process", "filaments", "unsaved_changes", "objects") if k in snapshot}
    if keys:
        out["values"] = {k: values.get(k, "<unknown key>") for k in keys[:80]}
    elif filt:
        f = filt.lower()
        match = {k: v for k, v in values.items() if f in k.lower()}
        out["values"] = dict(list(match.items())[:80])
        if len(match) > 80:
            out["note"] = f"{len(match)} keys match; showing 80. Narrow the filter."
    else:
        out["values"] = {k: values[k] for k in CORE_KEYS if k in values}
        out["note"] = "Core settings only. Pass keys or filter for others."
    return out


class PrintAssistant:
    """Holds one conversation and runs Claude's tool loop. Thread-safe for one turn at a time."""

    def __init__(self, client_factory: Callable[[str], Any] | None = None):
        self.messages: list[dict] = []
        self.transcript: list[dict] = []  # what the UI shows: {"role", "text", "sources"}
        self._client_factory = client_factory or _default_client
        self._cancel = threading.Event()
        self.busy = False

    def reset(self) -> None:
        self.messages.clear()
        self.transcript.clear()

    def cancel(self) -> None:
        self._cancel.set()

    # ------------------------------------------------------------------ the loop
    def run_turn(
        self,
        user_text: str,
        settings: AgentSettings,
        lang: str,
        snapshot: dict | None,
        on_status: Callable[[str, dict], None] = lambda key, args: None,
    ) -> TurnResult:
        """Run one user turn to completion. Blocking: call from a worker thread."""
        self._cancel.clear()
        result = TurnResult()
        try:
            import anthropic
        except ImportError as exc:  # dependency missing: the plugin was not installed with its deps
            result.error_key, result.error_detail = "err_deps", str(exc)
            return result

        kb = get_knowledge()
        client = self._client_factory(settings.api_key)
        system = SYSTEM_PROMPT.format(language=language_name(lang))
        start_len = len(self.messages)
        self.messages.append({"role": "user", "content": user_text})
        self.transcript.append({"role": "user", "text": user_text})
        sources: dict[str, dict] = {}

        def run_tool(name: str, args: dict) -> str:
            if name == "search_wiki":
                on_status("searching", {"q": args.get("query", "")})
                n = max(1, min(int(args.get("max_results") or 6), 10))
                hits = kb.search(str(args.get("query", "")), n)
                return json.dumps({"results": hits} if hits else {"results": [], "note": "No match. Try other English terms."},
                                  ensure_ascii=False)
            if name == "read_wiki_page":
                page = kb.read(str(args.get("page", "")), args.get("section"))
                if "error" not in page:
                    on_status("reading", {"p": page["title"]})
                    sources[page["page"]] = {"page": page["page"], "title": page["title"], "url": page["url"]}
                return json.dumps(page, ensure_ascii=False)
            if name == "get_current_settings":
                on_status("checking_settings", {})
                return json.dumps(_settings_tool(snapshot if settings.share_settings else None,
                                                 args.get("keys"), args.get("filter")), ensure_ascii=False)
            return json.dumps({"error": f"Unknown tool {name}"})

        params: dict = dict(
            model=settings.model,
            max_tokens=16000,
            system=system,
            tools=TOOLS,
            output_config={"effort": settings.effort},
            cache_control={"type": "ephemeral"},
        )
        if settings.model in _FALLBACK_MODELS:
            params["betas"] = [FALLBACK_BETA]
            params["fallbacks"] = "default"

        try:
            for _round in range(MAX_TOOL_ROUNDS):
                if self._cancel.is_set():
                    result.stop_reason = "cancelled"
                    break
                on_status("thinking", {})
                response = client.beta.messages.create(messages=self.messages, **params)
                result.stop_reason = response.stop_reason or ""
                self.messages.append({"role": "assistant", "content": response.content})

                if response.stop_reason == "tool_use":
                    tool_results = []
                    for block in response.content:
                        if block.type != "tool_use":
                            continue
                        try:
                            out = run_tool(block.name, dict(block.input or {}))
                            tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": out})
                        except Exception as exc:  # a tool bug must not end the conversation
                            tool_results.append({"type": "tool_result", "tool_use_id": block.id,
                                                 "content": f"Tool error: {exc}", "is_error": True})
                    self.messages.append({"role": "user", "content": tool_results})
                    continue

                result.text = "\n\n".join(b.text for b in response.content if b.type == "text").strip()
                if response.stop_reason == "refusal":
                    result.error_key = "refusal"
                break
            else:
                result.stop_reason = "max_rounds"
                result.error_key = "err_generic"
                result.error_detail = f"no answer after {MAX_TOOL_ROUNDS} tool rounds"
        except anthropic.AuthenticationError as exc:
            result.error_key, result.error_detail = "err_auth", str(exc)
        except anthropic.PermissionDeniedError as exc:
            result.error_key, result.error_detail = "err_auth", str(exc)
        except anthropic.RateLimitError as exc:
            result.error_key, result.error_detail = "err_rate", str(exc)
        except anthropic.APIConnectionError as exc:
            result.error_key, result.error_detail = "err_network", str(exc)
        except anthropic.APIStatusError as exc:
            result.error_key, result.error_detail = "err_generic", f"{exc.status_code}: {exc.message}"
        except Exception as exc:
            result.error_key, result.error_detail = "err_generic", f"{type(exc).__name__}: {exc}"

        if result.error_key or result.stop_reason == "cancelled":
            # A failed, declined or stopped turn is rolled back, so the next request is again a
            # valid conversation and the user can simply rephrase or retry.
            del self.messages[start_len:]
            self.transcript.pop()
            return result

        result.sources = list(sources.values())
        self.transcript.append({"role": "assistant", "text": result.text, "sources": result.sources,
                                "truncated": result.stop_reason == "max_tokens"})
        return result


def _default_client(api_key: str):
    import anthropic

    # With no key saved in the plugin, the SDK falls back to ANTHROPIC_API_KEY / `ant auth login`.
    return anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
