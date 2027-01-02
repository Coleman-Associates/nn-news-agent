-- Export and the cited-title translation look items up by url alone (url=in.(...)).
-- The only url index is the unique (source_id, url), which cannot serve that, so each
-- lookup scanned ~1 GB of items and hit the 8s PostgREST statement timeout (57014),
-- failing the morning publish step on 2026-12-21.
create index concurrently if not exists items_url_idx on public.items (url);
