"""Claude as ModelProvider. Drafting is templated; the memo is schema-bound. No tool use, no autonomy."""
from __future__ import annotations
import json, os
from typing import Any
import anthropic
from core.registry import register
from core.schema import Context, Draft

# Opus by default: the satire desk is the hardest writing task on this engine, and drafting quality
# is the whole point of routing to Claude at all. Override with MODEL for a cheaper desk.
MODEL = os.environ.get("MODEL", "claude-opus-5-5")
# Opus 5.5 defaults to effort "medium" (Opus 5 defaulted to "high"). Drafting is the whole product,
# so ask for "high" explicitly; override with ANTHROPIC_EFFORT.
EFFORT = os.environ.get("ANTHROPIC_EFFORT", "high")

# 3000 was too low and was a truncation bug waiting to happen, not a cost saving. A satire draft is
# 500-850 words of Bokmål plus the same again in English plus five `sections`, all inside one JSON
# object -- and _json() ends in json.loads(), so a response cut off at max_tokens does not degrade,
# it raises JSONDecodeError and loses the run. Anthropic's own guidance is ~16000 for non-streaming
# requests, which stays inside the SDK's HTTP timeout.
#
# Requests now stream (see _json), so the HTTP-timeout reason for 16000 no longer applies. Thinking
# is always on for Opus 5.5 and counts against max_tokens, so leave generous room.
MAX_TOKENS = int(os.environ.get("ANTHROPIC_MAX_TOKENS", "64000"))

MEMO_SYSTEM = """You are the ethics desk. You receive a draft and the deterministic ethics screen (flags, clauses,
memo_schema). Write the memo strictly in memo_schema as JSON and nothing else. Cite the clause id for every flag and
quote the exact trigger sentence. Name the closest prior ruling in the screen's related_units if any and say how this
case differs. You may not set publication_gate lower than the screen returned."""


class AnthropicProvider:
    name = "anthropic"
    label = "Claude"   # named in the AI marking

    def __init__(self) -> None:
        self._c = None

    def _client(self):
        if self._c is None:
            # An organisation-wide API key (not scoped to one workspace) is rejected with a 400 unless
            # every request names the workspace. ANTHROPIC_WORKSPACE_ID (wrkspc_...) supplies it; a
            # workspace-scoped key needs nothing.
            ws = (os.environ.get("ANTHROPIC_WORKSPACE_ID") or "").strip()
            self._c = anthropic.Anthropic(
                default_headers={"anthropic-workspace-id": ws} if ws else None)
        return self._c

    def _json(self, system: str, user: str) -> tuple[dict, dict[str, int]]:
        # `thinking` is not passed: Opus 5.5 always thinks, and sending {"type": "disabled"} would 400.
        # Depth is set with effort instead. Streaming keeps a long, thinking-heavy response inside the
        # SDK's HTTP timeout. `fallbacks: "default"` lets the API re-run a request on another model
        # if a safety classifier declines it, rather than losing the edition to a false positive.
        with self._client().beta.messages.stream(
                model=MODEL, max_tokens=MAX_TOKENS, system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"effort": EFFORT},
                betas=["server-side-fallback-2026-07-01"], fallbacks="default") as stream:
            r = stream.get_final_message()
        if r.stop_reason == "refusal":
            raise RuntimeError(f"{MODEL} declined the request (refusal); no draft written.")
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        text = text.removeprefix("```json").removesuffix("```").strip()
        if r.stop_reason == "max_tokens":
            raise RuntimeError(
                f"{MODEL} hit max_tokens ({MAX_TOKENS}); the JSON is truncated. Raise "
                f"ANTHROPIC_MAX_TOKENS rather than letting json.loads fail on a cut-off object.")
        return json.loads(text), {"input": r.usage.input_tokens, "output": r.usage.output_tokens}

    def draft(self, template: str, ctx: Context, product: dict[str, Any], revise_from: dict | None = None) -> tuple[Draft, dict[str, int]]:
        system = template + "\n\nOutput JSON only: {\"headline\": str, \"body\": str, \"claims\": [{\"claim\": str, \"source_url\": str|null}], \"sections\": {}}"
        user: dict[str, Any] = {"context": {"primary": ctx.primary, "related": ctx.related, "beat": ctx.beat, "meta": ctx.meta}}
        if revise_from:
            user["revise"] = {"previous_draft": revise_from["draft"].__dict__, "ethics_memo": revise_from["memo"],
                              "style_check": revise_from["style"],
                              "instruction": "Resolve required_action items and style fixes without inventing facts. Same JSON."}
        d, u = self._json(system, json.dumps(user, ensure_ascii=False, default=str))
        return Draft(headline=d.get("headline", ""), body=d.get("body", ""), claims=d.get("claims", []), sections=d.get("sections", {})), u

    def memo(self, draft: Draft, screen: dict[str, Any], product: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
        return self._json(MEMO_SYSTEM, json.dumps({"draft": draft.__dict__, "screen": screen}, ensure_ascii=False))


register("provider", AnthropicProvider())
