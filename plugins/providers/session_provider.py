"""Claude, answered by a scheduled Claude session instead of the API. No API key, no API bill.

Each model call the pipeline makes becomes a row in `relay_calls` (see the migration
20261216202801_relay_calls_for_session_drafting.sql and SESSION_DRAFTING.md). If the row already
has an answer, it is returned exactly as an API reply would be; if not, the call is recorded and
RelayPending is raised, which run.py reports as "pending" rather than failed. A Claude session
answers the open rows and re-runs the workflow, which then gets one step further: draft, memo,
possibly a revision and its memo, then the cited-title translations.

Keys are chosen so a re-run asks the SAME question again:
- a first draft is keyed by product, Oslo date and job payload, not by its context, because the
  loader reads live data and the context can drift between runs by a few items;
- a memo or revision is keyed by a hash of its input, which is fully determined by earlier
  answers (the ethics screen and style check are deterministic code);
- a translation batch is keyed by a hash of its input.
"""
from __future__ import annotations
import hashlib, json
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

from core.registry import register
from core.schema import Context, Draft
from plugins.loaders.db import sb
from plugins.providers.anthropic_provider import AnthropicProvider


class RelayPending(RuntimeError):
    """The call is recorded in relay_calls and waits for a Claude session to answer it."""


def _h(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:20]


class SessionProvider(AnthropicProvider):
    name = "claude-session"
    label = "Claude"   # the AI marking names the model family that actually wrote it

    def __init__(self) -> None:
        super().__init__()
        self._next: tuple[str, str, str] | None = None   # (key, kind, scope) for the next _json
        self.last_model = "claude (scheduled session)"

    @staticmethod
    def _scope(product: dict[str, Any]) -> str:
        day = datetime.now(ZoneInfo("Europe/Oslo")).date().isoformat()
        job = product.get("_relay_job") or ""
        return f"{product.get('newsroom_id', '')}/{product.get('id', '')}/{day}" + (f"/{_h(job)}" if job else "")

    def draft(self, template: str, ctx: Context, product: dict[str, Any],
              revise_from: dict | None = None) -> tuple[Draft, dict[str, int]]:
        scope = self._scope(product)
        step = "revise-" + _h(json.dumps(revise_from["memo"], sort_keys=True, default=str)) if revise_from else "first"
        self._next = (f"{scope}/draft/{step}", "draft", scope)
        return super().draft(template, ctx, product, revise_from)

    def memo(self, draft: Draft, screen: dict[str, Any], product: dict[str, Any]) -> tuple[dict[str, Any], dict[str, int]]:
        scope = self._scope(product)
        self._next = (f"{scope}/memo/{_h(json.dumps(draft.__dict__, sort_keys=True, default=str))}", "memo", scope)
        return super().memo(draft, screen, product)

    def _json(self, system: str, user: str, max_output_tokens: int | None = None,
              fast: bool = False, model: str | None = None) -> tuple[dict, dict[str, int]]:
        key, kind, scope = self._next or (f"translate/{_h(system + chr(0) + user)}", "translate", None)
        self._next = None
        rows = sb().table("relay_calls").select("answer").eq("key", key).limit(1).execute().data
        if rows and rows[0].get("answer") is not None:
            ans = rows[0]["answer"]
            return (json.loads(ans) if isinstance(ans, str) else ans), {"input": 0, "output": 0}
        if not rows:
            sb().table("relay_calls").upsert({"key": key, "kind": kind, "scope": scope,
                                              "system": system, "user_msg": user},
                                             on_conflict="key", ignore_duplicates=True).execute()
        raise RelayPending(f"waiting for a Claude session to answer {kind} {key}")


register("provider", SessionProvider())
