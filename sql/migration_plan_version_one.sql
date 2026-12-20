-- ===========================================================================
-- Crescopus: a CrescoPlan's first save is version 1
-- Run in the Supabase SQL editor. Safe to re-run.
--
-- Every plan starts as a blank version 1. The original save_plan (in
-- "New design/migration_plan_ledger.sql") always added 1, so the first real
-- save became version 2. migration_nov_fixes.sql fixed this, but the old
-- function was still in the database (the November fix wasn't run, or the
-- plan_ledger migration was re-run after it). This file holds just the fixed
-- save_plan. Plans already saved keep their numbers.
-- ===========================================================================

create or replace function public.save_plan(
  p_plan_id uuid, p_needs_html text, p_offers_html text, p_actions jsonb, p_measures jsonb
) returns integer
language plpgsql security definer set search_path = public as $$
declare
  v_version integer;
  v_first   boolean;
begin
  if not is_plan_party(p_plan_id) then
    raise exception 'Not a party to this plan';
  end if;

  v_first := not exists (select 1 from plan_versions where plan_id = p_plan_id);
  if v_first then
    delete from plan_signoffs where plan_id = p_plan_id;
  end if;

  update cresco_plans
     set agreed_needs_html  = p_needs_html,
         agreed_offers_html = p_offers_html,
         version            = case when v_first then version else version + 1 end,
         updated_by         = auth.uid(),
         updated_at         = now()
   where id = p_plan_id
  returning version into v_version;

  delete from plan_actions where plan_id = p_plan_id;
  insert into plan_actions (plan_id, position, title, owner_role, due_date, status)
  select p_plan_id, x.ord, x.title, x.owner_role, x.due_date, coalesce(x.status, 'not_started')
    from rows from (jsonb_to_recordset(coalesce(p_actions, '[]'::jsonb))
                    as (title text, owner_role text, due_date date, status text))
         with ordinality as x(title, owner_role, due_date, status, ord)
   where coalesce(trim(x.title), '') <> '';

  delete from plan_measures where plan_id = p_plan_id;
  insert into plan_measures (plan_id, position, measure, target, evidence, review_date, owner_role)
  select p_plan_id, x.ord, x.measure, x.target, x.evidence, x.review_date, x.owner_role
    from rows from (jsonb_to_recordset(coalesce(p_measures, '[]'::jsonb))
                    as (measure text, target text, evidence text, review_date date, owner_role text))
         with ordinality as x(measure, target, evidence, review_date, owner_role, ord)
   where coalesce(trim(x.measure), '') <> '';

  insert into plan_versions (plan_id, version, snapshot, created_by)
  select p_plan_id, v_version,
         jsonb_build_object(
           'agreed_needs_html',  p_needs_html,
           'agreed_offers_html', p_offers_html,
           'actions',  (select coalesce(jsonb_agg(to_jsonb(a) order by a.position), '[]'::jsonb)
                          from plan_actions a where a.plan_id = p_plan_id),
           'measures', (select coalesce(jsonb_agg(to_jsonb(m) order by m.position), '[]'::jsonb)
                          from plan_measures m where m.plan_id = p_plan_id)
         ),
         auth.uid();

  return v_version;
end;
$$;

revoke execute on function public.save_plan(uuid, text, text, jsonb, jsonb) from public, anon;
grant  execute on function public.save_plan(uuid, text, text, jsonb, jsonb) to authenticated;
