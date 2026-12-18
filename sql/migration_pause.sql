-- Phase 7 (Dec 2026): pausing a CrescoPlan.
--
-- Either partner asks to pause; the plan pauses only when the other agrees. While a plan
-- is 'paused', messages stay open but goals, revenue and ledger are frozen. Either partner
-- can resume it, and it goes back to the state it was in ('exploring' or 'formalised').
-- Paused plans don't count as active (badge on app cards, and the plan limit in phase 9).
--
-- Run once in the Supabase SQL editor (test project first), BEFORE deploying the code:
-- the pause buttons write the new columns. Safe to run again.

begin;

-- 1. Pause columns on partnerships.
alter table public.partnerships
  add column if not exists pause_requested_by uuid references public.profiles(id) on delete set null,
  add column if not exists pause_requested_at timestamptz,
  add column if not exists pause_reason       text,
  add column if not exists paused_from        text,
  add column if not exists paused_at          timestamptz,
  add column if not exists resumed_at         timestamptz;

-- 2. Drop any CHECK constraint on partnerships.status that lists the states but not 'paused'.
do $$
declare c record;
begin
  for c in
    select conname from pg_constraint
    where conrelid = 'public.partnerships'::regclass and contype = 'c'
      and pg_get_constraintdef(oid) like '%status%'
      and pg_get_constraintdef(oid) like '%''formalised''%'
      and pg_get_constraintdef(oid) not like '%''paused''%'
  loop
    execute format('alter table public.partnerships drop constraint %I', c.conname);
  end loop;
end $$;

-- 3. Withdrawing a card also ends that card's paused plans.
do $$
declare f record;
begin
  for f in
    select p.oid from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and p.proname = 'withdraw_card'
      and pg_get_functiondef(p.oid) like '%(''exploring'', ''formalised'', ''trial'')%'
  loop
    execute replace(pg_get_functiondef(f.oid), '(''exploring'', ''formalised'', ''trial'')',
                    '(''exploring'', ''formalised'', ''trial'', ''paused'')');
  end loop;
end $$;

-- 4. Freeze: while a plan is paused, its goals, revenue terms and ledger can't be added
--    to or changed, whichever route the change comes by. Most plan/ledger functions
--    already refuse plans that aren't active; this trigger covers the rest.
create or replace function public.paused_plan_guard()
returns trigger language plpgsql as $$
declare
  r   jsonb := to_jsonb(new);
  pid uuid;
begin
  if r ? 'partnership_id' then
    pid := (r->>'partnership_id')::uuid;
  elsif r ? 'plan_id' then
    select partnership_id into pid from public.cresco_plans where id = (r->>'plan_id')::uuid;
  elsif r ? 'dispute_id' then
    select partnership_id into pid from public.ledger_disputes where id = (r->>'dispute_id')::uuid;
  elsif r ? 'settlement_id' then
    select partnership_id into pid from public.recovery_settlements where id = (r->>'settlement_id')::uuid;
  elsif r ? 'entry_id' then
    select partnership_id into pid from public.ledger_entries where id = (r->>'entry_id')::uuid;
  elsif r ? 'agreement_id' then
    select partnership_id into pid from public.revenue_agreements where id = (r->>'agreement_id')::uuid;
  end if;
  if pid is not null and exists (select 1 from public.partnerships where id = pid and status = 'paused') then
    raise exception 'This CrescoPlan is paused, so it can''t be changed until one of you resumes it';
  end if;
  return new;
end;
$$;

do $$
declare t text;
begin
  foreach t in array array[
    'cresco_plans', 'plan_actions', 'plan_signoffs',
    'revenue_agreements', 'revenue_versions', 'revenue_signoffs',
    'ledger_entries', 'ledger_entry_events', 'plan_rates',
    'recovery_settlements', 'recovery_settlement_entries',
    'ledger_disputes', 'ledger_dispute_entries', 'ledger_dispute_messages', 'ledger_dispute_proposals']
  loop
    if to_regclass('public.' || t) is not null then
      execute format('drop trigger if exists paused_plan_guard on public.%I', t);
      execute format('create trigger paused_plan_guard before insert or update on public.%I
                      for each row execute function public.paused_plan_guard()', t);
    end if;
  end loop;
end $$;

commit;

-- Check: the new columns exist and the trigger is on each table.
--   select column_name from information_schema.columns
--    where table_name = 'partnerships' and column_name like 'pause%';
--   select event_object_table from information_schema.triggers where trigger_name = 'paused_plan_guard';
