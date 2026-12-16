# Drafting with a scheduled Claude session (no API)

Since 2026-12-16 the pieces are written by a scheduled Claude session in the Claude project,
using the owner's Claude plan, not by an API key. The pipeline itself is unchanged: GitHub Actions
still loads the material, runs the ethics screen and style check, stores the report, builds and
deploys the site. Only the model calls are answered differently.

## How it works

`DRAFT_PROVIDER=claude-session` (the default in `morning.yml`) makes every product use
`plugins/providers/session_provider.py`. Each model step the pipeline needs (first draft, ethics
memo, revision, memo of the revision) becomes a row in the `relay_calls` table:

| column | meaning |
| --- | --- |
| `key` | which step this is; stable across re-runs |
| `kind` | `draft`, `memo` or `translate` |
| `system` | the instructions the model would have been given |
| `user_msg` | the JSON input the model would have been given |
| `answer` | the JSON reply; `null` until a session answers |

If the row has an answer, the pipeline uses it and moves on. If not, the product is logged as
`PENDING:` (not failed) and the run still deploys. Each re-run of the workflow gets one step
further. A product usually needs two or four rounds: draft, memo, and if the memo blocks
publication, a revision and a second memo.

To go back to the API, set the repository variable `DRAFT_PROVIDER` to `anthropic`.

## The session's runbook

The scheduled task runs at 05:07 and 14:07 Oslo time (the morning block is due from 05:00, the
international brief at 14:00). Each run:

1. **Start a round.** Dispatch `morning.yml` on `main`
   (`gh api -X POST repos/Coleman-Associates/nn-news-agent/actions/workflows/morning.yml/dispatches -f ref=main`)
   and wait for it to finish (poll `actions/workflows/morning.yml/runs?per_page=1`).
2. **Answer the open calls.** With the Supabase connector, project `dimpgtuyfdcazdrqfutk`:
   `select key, kind, system, user_msg from relay_calls where answer is null order by created_at`.
   For each row, do exactly what `system` says with the input in `user_msg`, as the model would
   have: write the piece or the memo yourself, in the languages and format it asks for, using only
   facts in the input. Reply with the JSON object only. Store it with dollar quoting so quotes
   need no escaping:
   `update relay_calls set answer = $relay$<json>$relay$::jsonb, answered_at = now() where key = '<key>';`
   Check it parses (`select answer is not null from relay_calls where key = '<key>'`).
3. **Repeat** steps 1 and 2 until a round logs no `PENDING:` line and no row is open. Stop after
   six rounds and report what is still open.
4. **Translate titles.** Up to 200 recent items with no English title:
   `select id, title from items where title_en is null and fetched_at > now() - interval '3 days' order by fetched_at desc limit 200`.
   Set `title_en` (English), `lang` (the source language code: nb, nn, se, ru, fi, en, de, sv, ...)
   and, when `lang` is not nb or nn, `title_nb` (Bokmål), with dollar-quoted `update` statements.
   Titles only; bodies stay untranslated on this route.
5. **Publish once more** if anything was translated after the last round:
   dispatch `morning.yml` with `-f 'inputs[skip_draft]=true'`.
6. **Report** in one short paragraph: what was drafted, the publication gate of each piece, and
   anything still open or failed.

Never change the ethics memo's `publication_gate` to something lower than the screen returned;
the pipeline overrides it anyway. Never invent facts, quotes or sources that are not in the input.
