-- Founder member badge for growers (Dec 2026).
--
-- billing_accounts.grower_founder: flagged by the server while FOUNDER_OPEN is on, for the
--   first FOUNDER_LIMIT growers with a filled-in grower card. Counted separately from builder
--   founders (billing_accounts.founder). It is only a badge: it never affects plans or limits.
--
-- Needs sql/migration_billing.sql first. Members still can't write this table (see there).
-- Run once in the Supabase SQL editor (test project first). Until it runs, growers simply
-- don't get the badge. Safe to run again.

begin;

alter table public.billing_accounts add column if not exists grower_founder boolean not null default false;
alter table public.billing_accounts add column if not exists grower_founder_at timestamptz;
create index if not exists billing_accounts_grower_founder on public.billing_accounts (grower_founder) where grower_founder;

commit;

-- Check:
--   select count(*) from public.billing_accounts where grower_founder;
