-- Model calls answered by a scheduled Claude session instead of the API.
--
-- The pipeline (core/pipeline.py) asks its provider for JSON at each step: draft, ethics memo,
-- revision, cited-title translation. With DRAFT_PROVIDER=claude-session the provider does not call
-- an API. It looks the call up here: an answered row is returned, an unanswered one is written
-- (or left) here and the product is reported as pending. A Claude session in the project answers
-- the open rows and re-runs the workflow; each re-run gets one step further. See SESSION_DRAFTING.md.
--
-- Additive only.
create table if not exists relay_calls (
  key          text primary key,          -- product/date scope + step + hash of the step's input
  kind         text not null,             -- draft | memo | translate
  scope        text,                      -- e.g. nord-norge/daily-digest/2026-12-16
  system       text not null,             -- the instructions the model would have received
  user_msg     text not null,             -- the JSON input the model would have received
  answer       jsonb,                     -- the JSON reply; null until a session answers
  created_at   timestamptz not null default now(),
  answered_at  timestamptz
);

create index if not exists relay_calls_open_idx on relay_calls (created_at) where answer is null;

-- Server-side only, like the rest of the pipeline's tables: no anon or authenticated access.
alter table relay_calls enable row level security;
