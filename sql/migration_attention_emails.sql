-- =====================================================================
-- Crescopus: attention emails (phase 5)
-- Run once in the Supabase SQL editor. Safe to re-run.
--
-- profiles.attention_emails: the Settings switch for "something needs your
--   attention" emails. On by default.
-- message_email_notices: when we last emailed someone about new messages in
--   a CrescoPlan, so they get at most one email per conversation until they
--   read it (compared with message_reads.last_read_at). Written only by the
--   server's secret-key client, so members get no access to it.
-- =====================================================================

alter table profiles add column if not exists attention_emails boolean not null default true;

create table if not exists message_email_notices (
  partnership_id uuid not null references partnerships(id) on delete cascade,
  profile_id uuid not null references profiles(id) on delete cascade,
  emailed_at timestamptz not null default now(),
  primary key (partnership_id, profile_id)
);

alter table message_email_notices enable row level security;
-- No policies: only the secret-key (service role) client reads or writes it.
