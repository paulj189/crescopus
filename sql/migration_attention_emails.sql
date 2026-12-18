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

-- ---------------------------------------------------------------------
-- One pending connection request per app and grower, whoever sent it.
-- Stops a fast double-click on Send creating two requests (and two emails).
-- Any duplicates already pending: keep the newest, mark older ones withdrawn.
-- ---------------------------------------------------------------------
update connection_requests c set status = 'withdrawn'
where c.status = 'pending'
  and exists (select 1 from connection_requests n
              where n.listing_id = c.listing_id and n.grower_id = c.grower_id
                and n.status = 'pending'
                and (n.created_at, n.id) > (c.created_at, c.id));

create unique index if not exists connection_requests_one_pending
  on connection_requests (listing_id, grower_id) where status = 'pending';
