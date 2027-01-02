-- Index items by fetched_at so the "newest item" and "oldest unembedded" reads stop scanning the table.
--
-- WHY. From 2026-12-15 the hourly ingest and the morning build began failing on Postgres 57014
-- ("canceling statement due to statement timeout"): PostgREST runs with an 8 s statement_timeout,
-- and `items` (about 143k rows, ~1 GB with embeddings and TOAST) had no index on fetched_at except
-- the partial untranslated one. So `run.py --corpus-age` -- "ORDER BY fetched_at DESC LIMIT 1" over
-- this newsroom's sources -- was a full seq scan plus sort, and it ran first in both workflows. On a
-- warm cache it squeaked in under 8 s; on a cold one it did not, which is why runs failed on and off.
--
-- Additive only. Both indexes are plain btree; dropping them restores the previous state exactly.

-- Serves corpus_age_hours(): walk backwards from the newest row, stop at the first own source.
create index if not exists items_fetched_at_desc_idx
  on items (fetched_at desc);

-- Serves the embed queue (run.py: embedding IS NULL ORDER BY fetched_at LIMIT 64). Partial, so it
-- shrinks to nothing once the backlog is drained, like items_untranslated_idx.
create index if not exists items_unembedded_idx
  on items (fetched_at) where embedding is null;

-- Serves the "translated" count on the explainer page (reports_export.export_pipeline).
create index if not exists items_translated_idx
  on items (id) where title_en is not null;
