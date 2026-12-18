-- =====================================================================
-- Crescopus: close an account without taking the partner's records
-- Run once in the Supabase SQL editor. Safe to re-run.
--
-- Before: deleting a user in Supabase cascaded from auth.users to profiles
-- and on to their partnerships, so the other person lost the shared
-- CrescoPlan, ledger and messages.
--
-- Now: close_account(profile_id) keeps every CrescoPlan for the partner and
-- anonymises the person who left:
--   - their app cards and grower card are withdrawn (hidden from browsing)
--   - pending connection requests to or from them are declined
--   - their active CrescoPlans are ended, read-only for the partner
--   - their profile becomes "Former member": every optional detail is cleared
--   - their badges are removed
--   - their sign-in (auth.users) is deleted, so the email can sign up again
-- Shared records (plan versions, ledger entries, messages) stay, shown as
-- from "Former member".
--
-- Usage (SQL editor):  select public.close_account('<profile uuid>');
-- Do NOT delete the user from Authentication > Users any more: use this.
-- =====================================================================

alter table profiles add column if not exists closed_at timestamptz;

-- Deleting the sign-in must no longer delete the profile (and with it the
-- partnerships). The profile id stays a plain uuid once the login is gone.
alter table profiles drop constraint if exists profiles_id_fkey;


create or replace function public.close_account(p_profile_id uuid)
returns jsonb
language plpgsql security definer set search_path = public as $$
declare
  v_note text := 'This member has closed their Crescopus account.';
  v_cols text;
  v_declined integer;
  v_ended integer;
begin
  if not exists (select 1 from profiles where id = p_profile_id) then
    raise exception 'No profile with id %', p_profile_id;
  end if;

  -- Cards: hide them, but keep the rows the partner's CrescoPlans point to.
  update listings set withdrawn_at = coalesce(withdrawn_at, now()), revenuecat_project_key = null
   where developer_id = p_profile_id;
  update profiles set grower_withdrawn_at = coalesce(grower_withdrawn_at, now())
   where id = p_profile_id and is_grower;

  update connection_requests
     set status = 'rejected', reject_reason = v_note, responded_at = now()
   where status = 'pending'
     and (grower_id = p_profile_id
          or initiated_by = p_profile_id
          or listing_id in (select id from listings where developer_id = p_profile_id));
  get diagnostics v_declined = row_count;

  update partnerships
     set status = 'ended', ended_at = now(), ended_by = p_profile_id, end_reason = v_note
   where (developer_id = p_profile_id or grower_id = p_profile_id)
     and status in ('exploring', 'formalised', 'trial', 'paused');
  get diagnostics v_ended = row_count;

  -- Anonymise: clear every optional text / json column on the profile, whatever
  -- columns exist today, then set the name.
  select string_agg(format('%I = null', column_name), ', ')
    into v_cols
    from information_schema.columns
   where table_schema = 'public' and table_name = 'profiles'
     and is_nullable = 'YES'
     and data_type in ('text', 'character varying', 'jsonb', 'json', 'ARRAY');
  if v_cols is not null then
    execute format('update profiles set %s where id = $1', v_cols) using p_profile_id;
  end if;
  update profiles set full_name = 'Former member', closed_at = coalesce(closed_at, now())
   where id = p_profile_id;

  if to_regclass('public.profile_verifications') is not null then
    execute 'delete from profile_verifications where profile_id = $1' using p_profile_id;
  end if;

  -- Remove the sign-in itself (email, password, social identities).
  delete from auth.users where id = p_profile_id;

  return jsonb_build_object('declined', v_declined, 'ended', v_ended);
end;
$$;

-- Only the service role (SQL editor, and later the admin panel) may run it.
revoke execute on function public.close_account(uuid) from public, anon, authenticated;

-- Check: any other table that points at auth.users would lose rows when a
-- sign-in is deleted. This should return no rows; if it does, tell Claude.
select conrelid::regclass as table_pointing_at_auth_users, conname
  from pg_constraint
 where contype = 'f' and confrelid = 'auth.users'::regclass
   and connamespace = 'public'::regnamespace;
