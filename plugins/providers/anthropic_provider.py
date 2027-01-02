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
# English/Norwegian translation of every ingested item: high volume, simple work. Haiku 5.5 is
# about 40x cheaper per token than Opus 5.5. Override with ANTHROPIC_TRANSLATE_MODEL.
TRANSLATE_MODEL = os.environ.get("ANTHROPIC_TRANSLATE_MODEL", "claude-haiku-5-5")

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


def _discover_workspace() -> str:
    """The workspace to bill an organisation-wide key to, or "" to send no header.

    A workspace-scoped key is refused by the organisation endpoint, which is fine: it needs no
    header, so "" is the right answer for it too. Prefers the Default Workspace, then the only
    active one, then the oldest.
    """
    try:
        page = anthropic.Anthropic().beta.organization.workspaces.list(include_default=True, limit=100)
        live = [w for w in page.data if not w.archived_at]
    except Exception as ex:  # noqa: BLE001
        print(f"anthropic: no workspace lookup ({type(ex).__name__}); sending no workspace header")
        return ""
    if not live:
        return ""
    pick = next((w for w in live if (w.name or "").strip().lower() in ("default", "default workspace")), None)
    pick = pick or sorted(live, key=lambda w: str(w.created_at))[0]
    print(f"anthropic: using workspace {pick.name!r} ({pick.id}) for an organisation-wide key")
    return pick.id


class AnthropicProvider:
    name = "anthropic"
    label = "Claude"   # named in the AI marking

    def __init__(self) -> None:
        self._c = None

    def _client(self):
        if self._c is None:
            # An organisation-wide API key (not scoped to one workspace) is rejected with a 400 unless
            # every request names the workspace. ANTHROPIC_WORKSPACE_ID (wrkspc_...) supplies it; a
            # workspace-scoped key needs nothing. With neither, ask the organisation which
            # workspaces exist and use the default one, so nobody has to go and look up an ID.
            ws = (os.environ.get("ANTHROPIC_WORKSPACE_ID") or "").strip() or _discover_workspace()
            self._c = anthropic.Anthropic(
                default_headers={"anthropic-workspace-id": ws} if ws else None)
        return self._c

    def _json(self, system: str, user: str, max_output_tokens: int | None = None,
              fast: bool = False, model: str | None = None) -> tuple[dict, dict[str, int]]:
        # Same keyword shape as the Gemini provider, so core/translate.py can route here unchanged.
        # fast=True is translation: nothing to reason about, so the lowest effort, and on Haiku
        # thinking off entirely (Opus 5.5 cannot turn it off; effort is its only control).
        use = model or (TRANSLATE_MODEL if fast else MODEL)
        kw: dict[str, Any] = {"output_config": {"effort": "low" if fast else EFFORT}}
        if fast and use.startswith("claude-haiku"):
            kw["thinking"] = {"type": "disabled"}
        if not use.startswith("claude-haiku"):
            # `fallbacks: "default"` re-runs a request on another model if a safety classifier
            # declines it, rather than losing the edition to a false positive. Haiku 5.5 has no
            # server-side fallback, so it is only sent to the models that support it.
            kw["betas"] = ["server-side-fallback-2026-07-01"]
            kw["fallbacks"] = "default"
        # Streaming keeps a long, thinking-heavy response inside the SDK's HTTP timeout. Thinking
        # is not passed for Opus 5.5: it always thinks, and {"type": "disabled"} would 400.
        cap = max_output_tokens or MAX_TOKENS
        if not fast:
            cap = max(cap, MAX_TOKENS)
        with self._client().beta.messages.stream(
                model=use, max_tokens=cap, system=system,
                messages=[{"role": "user", "content": user}], **kw) as stream:
            r = stream.get_final_message()
        if r.stop_reason == "refusal":
            raise RuntimeError(f"{use} declined the request (refusal); nothing written.")
        text = "".join(b.text for b in r.content if b.type == "text").strip()
        text = text.removeprefix("```json").removesuffix("```").strip()
        if r.stop_reason == "max_tokens":
            raise RuntimeError(
                f"{use} hit max_tokens ({cap}); the JSON is truncated. Raise "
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
