-- Phases 9 and 10 (Dec 2026): founder period, the 30-day account trial, plan limits by
-- active CrescoPlans, and Paddle subscriptions for builders.
--
-- billing_accounts: one row per builder, created by the server the first time it's needed.
--   founder         flagged while FOUNDER_OPEN is on, for the first FOUNDER_LIMIT builders
--   trial_*         the 30-day no-card trial, started by the builder's first paid-for CrescoPlan
--   paddle_* / sub_status / plan / paid_until / cancel_at   from Paddle's signed webhooks
-- partnerships.free_for_life: a CrescoPlan a founder started during the founder period.
--   It never counts towards the plan limit and never becomes read-only.
--
-- Only the server (secret key) writes these. Members can read their own billing row.
-- Run once in the Supabase SQL editor (test project first), BEFORE deploying the code.
-- Safe to run again.

begin;

create table if not exists public.billing_accounts (
  profile_id             uuid primary key references public.profiles(id) on delete cascade,
  founder                boolean not null default false,
  founder_at             timestamptz,
  trial_started_at       timestamptz,
  trial_ends_at          timestamptz,
  paddle_customer_id     text,
  paddle_subscription_id text,
  sub_status             text,          -- Paddle's status: active, trialing, past_due, paused, canceled
  plan                   text,          -- solo_monthly, studio_yearly, unlimited_monthly ...
  paid_until             timestamptz,
  cancel_at              timestamptz,
  billing_updated_at     timestamptz,   -- occurred_at of the newest Paddle event applied
  created_at             timestamptz not null default now()
);

create index if not exists billing_accounts_subscription on public.billing_accounts (paddle_subscription_id);
create index if not exists billing_accounts_founder on public.billing_accounts (founder) where founder;

alter table public.billing_accounts enable row level security;
drop policy if exists "Own billing visible" on public.billing_accounts;
create policy "Own billing visible" on public.billing_accounts for select using (profile_id = auth.uid());
revoke insert, update, delete on public.billing_accounts from anon, authenticated;

alter table public.partnerships add column if not exists free_for_life boolean not null default false;

-- Members can't set free_for_life themselves: only the server (service role) can.
create or replace function public.free_for_life_guard()
returns trigger language plpgsql as $$
begin
  if coalesce(auth.role(), '') <> 'service_role'
     and (tg_op = 'INSERT' and new.free_for_life
          or tg_op = 'UPDATE' and new.free_for_life is distinct from old.free_for_life) then
    new.free_for_life := case when tg_op = 'UPDATE' then old.free_for_life else false end;
  end if;
  return new;
end;
$$;
drop trigger if exists free_for_life_guard on public.partnerships;
create trigger free_for_life_guard before insert or update on public.partnerships
  for each row execute function public.free_for_life_guard();

commit;

-- Check:
--   select count(*) from public.billing_accounts;
--   select column_name from information_schema.columns
--    where table_name = 'partnerships' and column_name = 'free_for_life';
