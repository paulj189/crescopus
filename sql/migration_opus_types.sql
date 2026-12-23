-- =====================================================================
-- Crescopus: "List your Opus" (an app, product, service or business)
-- Run in the Supabase SQL editor BEFORE deploying the code. Safe to re-run.
--
--   1. Listings get a type. Everything already listed becomes an app.
--      Products, services and businesses also say where they sell, and
--      services and businesses can give a location.
--   2. New Needs / Offers tags for work that isn't an app.
--   3. Messages from the card functions say "Opus" instead of "app". This edits
--      the functions as they are now, so later fixes to them are kept.
-- =====================================================================
begin;

-- 1. The type and its fields.
alter table public.listings add column if not exists listing_type text not null default 'app';
alter table public.listings add column if not exists sells_where text;
alter table public.listings add column if not exists location text;

alter table public.listings drop constraint if exists listings_listing_type_check;
alter table public.listings add constraint listings_listing_type_check
  check (listing_type in ('app', 'product', 'service', 'business'));

create index if not exists listings_type_idx on public.listings (listing_type) where withdrawn_at is null;

-- 2. Tags. Labels you've already changed are left alone.
insert into public.tag_options (slug, label, tag_group, position) values
  ('local_marketing', 'Local marketing',     'growth', 80),
  ('email_marketing', 'Email marketing',     'growth', 90),
  ('sales_leads',     'Sales and leads',     'growth', 100),
  ('pr',              'PR',                  'growth', 110),
  ('marketplaces',    'Online marketplaces', 'growth', 120)
on conflict (slug) do nothing;

-- Equity is switched off: offering it may be regulated in the UK. Cards that have it keep it.
update public.tag_options set active = false where slug = 'equity';

-- 3. Wording inside the card functions.
do $$
declare
  f   record;
  def text;
begin
  for f in
    select p.oid from pg_proc p join pg_namespace n on n.oid = p.pronamespace
     where n.nspname = 'public'
       and p.proname in ('withdraw_card', 'delete_listing', 'block_requests_to_withdrawn')
  loop
    def := pg_get_functiondef(f.oid);
    def := replace(def, 'Only the app''''s builder', 'Only the builder of this Opus');
    def := replace(def, 'has withdrawn this app from', 'has withdrawn this Opus from');
    def := replace(def, 'This app has been withdrawn', 'This Opus has been withdrawn');
    execute def;
  end loop;
end $$;

commit;

-- Check: every listing has a type.
--   select listing_type, count(*) from listings group by 1;
