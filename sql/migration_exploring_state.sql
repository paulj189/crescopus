-- Phase 2 (Dec 2026): the CrescoPlan state "trial" is renamed "exploring",
-- so it doesn't clash with the account billing trial.
--
-- Run once in the Supabase SQL editor (test project first). Safe to run again.
-- The app accepts both names, so this can run before or after the deploy.

begin;

-- 1. Drop any CHECK constraint on partnerships.status that still lists 'trial'.
do $$
declare c record;
begin
  for c in
    select conname from pg_constraint
    where conrelid = 'public.partnerships'::regclass and contype = 'c'
      and pg_get_constraintdef(oid) like '%''trial''%'
  loop
    execute format('alter table public.partnerships drop constraint %I', c.conname);
  end loop;
end $$;

-- 2. Rename the stored state and the default for new rows.
update public.partnerships set status = 'exploring' where status = 'trial';
alter table public.partnerships alter column status set default 'exploring';

-- 3. Database functions that check for an active plan with ('trial', 'formalised')
--    (save_revenue_agreement, withdraw_card, propose_rate, ...) are rewritten in place
--    to accept ('exploring', 'formalised', 'trial').
do $$
declare f record; def text;
begin
  for f in
    select p.oid from pg_proc p join pg_namespace n on n.oid = p.pronamespace
    where n.nspname = 'public' and p.prokind = 'f'
      and pg_get_functiondef(p.oid) like '%''trial'', ''formalised''%'
  loop
    def := replace(pg_get_functiondef(f.oid), '''trial'', ''formalised''',
                   '''exploring'', ''formalised'', ''trial''');
    execute def;
  end loop;
end $$;

commit;

-- Check: both should return no rows.
--   select status, count(*) from partnerships where status = 'trial' group by status;
--   select proname from pg_proc p join pg_namespace n on n.oid = p.pronamespace
--   where n.nspname = 'public' and pg_get_functiondef(p.oid) like '%''trial'', ''formalised''%';
