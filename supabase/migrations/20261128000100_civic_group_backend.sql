-- Initial additive Supabase schema for InCittà GRUPPO. Review README before applying.
create extension if not exists pgcrypto with schema extensions;
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;
grant usage on schema private to anon, authenticated;

create type public.territorial_unit_type as enum ('region','province','municipality','district','fraction','local_zone');
create type public.territorial_status as enum ('active','suppressed');
create type public.app_role as enum ('user','moderator','admin');
create type public.report_moderation_status as enum ('pending','approved','rejected','changes_requested');
create type public.report_operational_status as enum ('active','resolved','archived');
create type public.attachment_status as enum ('reserved','uploaded');
create type public.moderation_action_type as enum ('approved','rejected','changes_requested','operational_status_changed','importance_changed');

create table public.territorial_units (
  id uuid primary key default gen_random_uuid(), istat_code text unique,
  unit_type public.territorial_unit_type not null,
  name text not null check (length(btrim(name)) between 1 and 160), slug text unique,
  parent_istat_code text references public.territorial_units(istat_code) on update cascade on delete restrict,
  status public.territorial_status not null default 'active', previous_istat_code text,
  valid_from date, valid_to date, latitude double precision, longitude double precision,
  coordinates_source text, coordinates_method text,
  coordinates_status text not null default 'unverified' check (coordinates_status in ('unverified','verified','missing')),
  coordinates_verified boolean not null default false, is_active_in_incitta boolean not null default false,
  source_id text, created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  constraint territorial_code_by_type check (istat_code is null or
    (unit_type = 'region' and istat_code ~ '^[0-9]{2}$') or
    (unit_type = 'province' and istat_code ~ '^[0-9]{3}$') or
    (unit_type = 'municipality' and istat_code ~ '^[0-9]{6}$') or unit_type in ('district','fraction','local_zone')),
  constraint territorial_lat_lon_pair check ((latitude is null) = (longitude is null)),
  constraint territorial_lat_range check (latitude is null or latitude between -90 and 90),
  constraint territorial_lon_range check (longitude is null or longitude between -180 and 180),
  constraint territorial_verified_coords check (not coordinates_verified or (latitude is not null and coordinates_status = 'verified')),
  constraint territorial_validity check (valid_to is null or valid_from is null or valid_to >= valid_from)
);
create index territorial_parent_idx on public.territorial_units(parent_istat_code);
create index territorial_active_municipality_idx on public.territorial_units(name) where unit_type = 'municipality' and is_active_in_incitta;

create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  display_name text check (display_name is null or length(btrim(display_name)) between 1 and 80),
  primary_municipality_istat_code text references public.territorial_units(istat_code) on update cascade on delete set null,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now()
);
create table public.user_roles (
  user_id uuid not null references auth.users(id) on delete cascade,
  role public.app_role not null default 'user', created_at timestamptz not null default now(),
  granted_by uuid references auth.users(id) on delete set null, primary key(user_id, role)
);
create index user_roles_role_idx on public.user_roles(role,user_id);
create table public.followed_territories (
  user_id uuid not null references auth.users(id) on delete cascade,
  territorial_unit_id uuid not null references public.territorial_units(id) on delete cascade,
  created_at timestamptz not null default now(), primary key(user_id,territorial_unit_id)
);
create table public.report_categories (
  id text primary key check (id ~ '^[a-z][a-z0-9_]{1,39}$'),
  name text not null check (length(btrim(name)) between 1 and 100), icon text,
  is_active boolean not null default true, display_order smallint not null default 0,
  created_at timestamptz not null default now()
);
insert into public.report_categories(id,name,icon,display_order) values
 ('traffic','Viabilità e traffico','↗',1),('hazard','Incidenti e pericoli','!',2),
 ('roadworks','Lavori stradali','⚒',3),('weather','Allagamenti e maltempo','☂',4),
 ('power','Interruzioni di corrente','ϟ',5),('utilities','Acqua e servizi pubblici','≈',6),
 ('waste','Rifiuti e degrado','♻',7),('safety','Sicurezza','＋',8),('other','Altro','•',9);

create table public.reports (
  id uuid primary key default gen_random_uuid(),
  title text not null check (length(btrim(title)) between 8 and 100),
  description text not null check (length(btrim(description)) between 20 and 2000),
  municipality_istat_code text not null references public.territorial_units(istat_code) on update cascade on delete restrict,
  category_id text not null references public.report_categories(id) on update cascade on delete restrict,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  moderation_status public.report_moderation_status not null default 'pending',
  operational_status public.report_operational_status not null default 'active',
  author_user_id uuid default auth.uid() references auth.users(id) on delete set null,
  important boolean not null default false, latitude double precision, longitude double precision,
  moderation_reason text, published_at timestamptz, is_demo boolean not null default false,
  constraint reports_lat_lon_pair check ((latitude is null) = (longitude is null)),
  constraint reports_lat_range check (latitude is null or latitude between -90 and 90),
  constraint reports_lon_range check (longitude is null or longitude between -180 and 180),
  constraint reports_approved_published check (moderation_status <> 'approved' or published_at is not null),
  constraint reports_demo_not_public check (not is_demo or moderation_status <> 'approved')
);
create index reports_public_feed_idx on public.reports(municipality_istat_code,created_at desc) where moderation_status='approved' and not is_demo;
create index reports_author_idx on public.reports(author_user_id,created_at desc);
create index reports_category_idx on public.reports(category_id,created_at desc);

create table public.report_attachments (
  id uuid primary key default gen_random_uuid(), report_id uuid not null references public.reports(id) on delete cascade,
  owner_user_id uuid not null references auth.users(id) on delete cascade,
  storage_path text not null unique,
  mime_type text not null check (mime_type in ('image/jpeg','image/png','image/webp')),
  byte_size integer not null check (byte_size between 1 and 5242880),
  status public.attachment_status not null default 'reserved', created_at timestamptz not null default now(), uploaded_at timestamptz,
  constraint attachment_path_owner check (storage_path like owner_user_id::text || '/' || report_id::text || '/%')
);
create index report_attachments_report_idx on public.report_attachments(report_id);
create table public.favorites (
  user_id uuid not null references auth.users(id) on delete cascade,
  report_id uuid not null references public.reports(id) on delete cascade,
  created_at timestamptz not null default now(), primary key(user_id,report_id)
);
create table public.moderation_actions (
  id uuid primary key default gen_random_uuid(), report_id uuid not null references public.reports(id) on delete restrict,
  moderator_user_id uuid references auth.users(id) on delete set null,
  action public.moderation_action_type not null,
  previous_moderation_status public.report_moderation_status, new_moderation_status public.report_moderation_status,
  previous_operational_status public.report_operational_status, new_operational_status public.report_operational_status,
  reason text, created_at timestamptz not null default now()
);
create index moderation_actions_report_idx on public.moderation_actions(report_id,created_at desc);
create table public.notification_preferences (
  user_id uuid primary key references auth.users(id) on delete cascade,
  enabled boolean not null default true, followed_territories_only boolean not null default true,
  category_ids text[] not null default '{}', updated_at timestamptz not null default now(),
  constraint notification_categories_count check (cardinality(category_ids) <= 9)
);

create function private.set_updated_at() returns trigger language plpgsql set search_path = '' as $$
begin new.updated_at := now(); return new; end; $$;
create function private.validate_profile_municipality() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if new.primary_municipality_istat_code is not null and not exists(
    select 1 from public.territorial_units t where t.istat_code=new.primary_municipality_istat_code and t.unit_type='municipality' and t.status='active'
  ) then raise exception 'primary territory must be an active municipality'; end if;
  return new;
end; $$;
create function private.validate_report_municipality() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if not exists(select 1 from public.territorial_units t where t.istat_code=new.municipality_istat_code and t.unit_type='municipality' and t.status='active')
  then raise exception 'reports must reference an active municipality'; end if;
  return new;
end; $$;
revoke all on function private.validate_profile_municipality(),private.validate_report_municipality() from public,anon,authenticated;
create trigger profiles_municipality_valid before insert or update of primary_municipality_istat_code on public.profiles for each row execute function private.validate_profile_municipality();
create trigger reports_municipality_valid before insert or update of municipality_istat_code on public.reports for each row execute function private.validate_report_municipality();
create trigger profiles_updated_at before update on public.profiles for each row execute function private.set_updated_at();
create trigger territorial_updated_at before update on public.territorial_units for each row execute function private.set_updated_at();
create trigger reports_updated_at before update on public.reports for each row execute function private.set_updated_at();
create trigger preferences_updated_at before update on public.notification_preferences for each row execute function private.set_updated_at();

-- Serializza tutte le modifiche ai ruoli admin e protegge anche SQL diretto.
create function private.guard_last_admin() returns trigger
language plpgsql security definer set search_path = '' as $$
declare v_remaining bigint;
begin
  if (tg_op='INSERT' and new.role='admin') or
     (tg_op='DELETE' and old.role='admin') or
     (tg_op='UPDATE' and (old.role='admin' or new.role='admin')) then
    perform pg_catalog.pg_advisory_xact_lock(73618421, 1);
  end if;
  if tg_op='DELETE' and old.role='admin' then
    select count(*) into v_remaining from public.user_roles ur
      where ur.role='admin' and ur.user_id<>old.user_id;
    if v_remaining=0 then raise exception 'cannot remove last administrator' using errcode='23514'; end if;
    return old;
  elsif tg_op='UPDATE' and old.role='admin' and new.role<>'admin' then
    select count(*) into v_remaining from public.user_roles ur
      where ur.role='admin' and ur.user_id<>old.user_id;
    if v_remaining=0 then raise exception 'cannot remove last administrator' using errcode='23514'; end if;
    return new;
  end if;
  if tg_op='DELETE' then return old; end if;
  return new;
end; $$;
revoke all on function private.guard_last_admin() from public,anon,authenticated;
create trigger user_roles_last_admin_guard before insert or update or delete on public.user_roles
  for each row execute function private.guard_last_admin();

create function private.has_any_role(p_roles public.app_role[]) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from public.user_roles ur where ur.user_id=(select auth.uid()) and ur.role=any(p_roles))
$$;
revoke all on function private.has_any_role(public.app_role[]) from public,anon,authenticated;
grant execute on function private.has_any_role(public.app_role[]) to authenticated;
create function private.create_profile_for_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles(id) values(new.id) on conflict(id) do nothing;
  insert into public.user_roles(user_id,role) values(new.id,'user') on conflict do nothing;
  return new;
end; $$;
revoke all on function private.create_profile_for_new_user() from public,anon,authenticated;
create trigger auth_user_created_profile after insert on auth.users for each row execute function private.create_profile_for_new_user();

create function public.admin_set_user_role(p_user_id uuid,p_role public.app_role,p_grant boolean) returns void
language plpgsql security definer set search_path = '' as $$
declare v_admins bigint;
begin
  if not private.has_any_role(array['admin']::public.app_role[]) then raise exception 'admin role required' using errcode='42501'; end if;
  if p_user_id is null or p_role is null or p_grant is null then raise exception 'role operation fields are required'; end if;
  if p_role='user' then raise exception 'base user role is assigned automatically'; end if;
  if p_role='admin' then perform pg_catalog.pg_advisory_xact_lock(73618421, 1); end if;
  if p_grant then
    insert into public.user_roles(user_id,role,granted_by) values(p_user_id,p_role,(select auth.uid())) on conflict do nothing;
  else
    if p_role='admin' then
      select count(*) into v_admins from public.user_roles where role='admin';
      if v_admins<=1 and exists(select 1 from public.user_roles where user_id=p_user_id and role='admin') then raise exception 'cannot remove last administrator'; end if;
    end if;
    delete from public.user_roles where user_id=p_user_id and role=p_role;
  end if;
end; $$;

create function public.moderate_report(p_report_id uuid,p_decision public.report_moderation_status,p_reason text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare v_report public.reports%rowtype;
begin
  if not private.has_any_role(array['moderator','admin']::public.app_role[]) then raise exception 'moderator role required' using errcode='42501'; end if;
  if p_decision not in ('approved','rejected','changes_requested') then raise exception 'invalid moderation decision'; end if;
  if p_decision is null then raise exception 'moderation decision required'; end if;
  if p_decision in ('rejected','changes_requested') and length(btrim(coalesce(p_reason,'')))<3 then raise exception 'reason required'; end if;
  select * into v_report from public.reports where id=p_report_id for update;
  if not found or v_report.is_demo or v_report.moderation_status not in ('pending','changes_requested') then raise exception 'report is not awaiting moderation'; end if;
  insert into public.moderation_actions(report_id,moderator_user_id,action,previous_moderation_status,new_moderation_status,reason)
    values(p_report_id,(select auth.uid()),p_decision::text::public.moderation_action_type,v_report.moderation_status,p_decision,nullif(btrim(p_reason),''));
  update public.reports set moderation_status=p_decision,
    moderation_reason=case when p_decision='approved' then null else nullif(btrim(p_reason),'') end,
    published_at=case when p_decision='approved' then coalesce(published_at,now()) else null end, updated_at=now()
    where id=p_report_id;
end; $$;

create function public.set_report_operational_status(p_report_id uuid,p_status public.report_operational_status,p_reason text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare v_previous public.report_operational_status; v_moderation public.report_moderation_status;
begin
  if not private.has_any_role(array['moderator','admin']::public.app_role[]) then raise exception 'moderator role required' using errcode='42501'; end if;
  select operational_status,moderation_status into v_previous,v_moderation from public.reports where id=p_report_id for update;
  if not found or v_moderation<>'approved' then raise exception 'only approved reports can change operational status'; end if;
  insert into public.moderation_actions(report_id,moderator_user_id,action,previous_operational_status,new_operational_status,reason)
    values(p_report_id,(select auth.uid()),'operational_status_changed',v_previous,p_status,nullif(btrim(p_reason),''));
  update public.reports set operational_status=p_status,updated_at=now() where id=p_report_id;
end; $$;

create function public.set_report_importance(p_report_id uuid,p_important boolean,p_reason text default null) returns void
language plpgsql security definer set search_path = '' as $$
declare v_previous boolean;
begin
  if not private.has_any_role(array['moderator','admin']::public.app_role[]) then raise exception 'moderator role required' using errcode='42501'; end if;
  select important into v_previous from public.reports where id=p_report_id and moderation_status='approved' for update;
  if not found then raise exception 'approved report not found'; end if;
  insert into public.moderation_actions(report_id,moderator_user_id,action,reason)
    values(p_report_id,(select auth.uid()),'importance_changed',concat(v_previous,' -> ',p_important,case when p_reason is null then '' else ': '||btrim(p_reason) end));
  update public.reports set important=p_important,updated_at=now() where id=p_report_id;
end; $$;

create function public.resubmit_report(p_report_id uuid,p_title text,p_description text,p_category_id text,p_municipality_istat_code text) returns uuid
language plpgsql security definer set search_path = '' as $$
declare v_id uuid;
begin
  if length(btrim(p_title)) not between 8 and 100 or length(btrim(p_description)) not between 20 and 2000 then raise exception 'invalid title or description'; end if;
  if not exists(select 1 from public.report_categories c where c.id=p_category_id and c.is_active) then raise exception 'invalid category'; end if;
  if not exists(select 1 from public.territorial_units t where t.istat_code=p_municipality_istat_code and t.unit_type='municipality' and t.status='active') then raise exception 'invalid municipality'; end if;
  update public.reports r set title=btrim(p_title),description=btrim(p_description),category_id=p_category_id,
    municipality_istat_code=p_municipality_istat_code,moderation_status='pending',moderation_reason=null,updated_at=now()
    where r.id=p_report_id and r.author_user_id=(select auth.uid()) and r.moderation_status='changes_requested' returning r.id into v_id;
  if v_id is null then raise exception 'report cannot be resubmitted'; end if;
  return v_id;
end; $$;

create function private.can_upload_attachment(p_path text,p_user uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from public.report_attachments a join public.reports r on r.id=a.report_id
   where a.storage_path=p_path and a.owner_user_id=p_user and a.status='reserved' and r.author_user_id=p_user and r.moderation_status='pending')
$$;
create function private.can_read_attachment(p_path text,p_user uuid) returns boolean
language sql stable security definer set search_path = '' as $$
  select exists(select 1 from public.report_attachments a join public.reports r on r.id=a.report_id
   where a.storage_path=p_path and
   ((a.status='uploaded' and r.moderation_status='approved' and not r.is_demo)
    or (p_user is not null and a.owner_user_id=p_user)
    or (a.status='uploaded' and p_user is not null and private.has_any_role(array['moderator','admin']::public.app_role[]))))
$$;
create function public.reserve_report_attachment(p_report_id uuid,p_mime text,p_bytes integer) returns table(attachment_id uuid,object_path text)
language plpgsql security definer set search_path = '' as $$
declare v_id uuid:=gen_random_uuid(); v_owner uuid:=(select auth.uid()); v_path text; v_ext text;
begin
  if v_owner is null then raise exception 'authentication required' using errcode='42501'; end if;
  if p_mime not in ('image/jpeg','image/png','image/webp') or p_bytes not between 1 and 5242880 then raise exception 'unsupported image or size'; end if;
  if not exists(select 1 from public.reports r where r.id=p_report_id and r.author_user_id=v_owner and r.moderation_status='pending') then raise exception 'owned pending report required'; end if;
  if (select count(*) from public.report_attachments a where a.report_id=p_report_id)>=3 then raise exception 'maximum three attachments'; end if;
  v_ext:=case p_mime when 'image/jpeg' then 'jpg' when 'image/png' then 'png' else 'webp' end;
  v_path:=v_owner::text||'/'||p_report_id::text||'/'||v_id::text||'.'||v_ext;
  insert into public.report_attachments(id,report_id,owner_user_id,storage_path,mime_type,byte_size) values(v_id,p_report_id,v_owner,v_path,p_mime,p_bytes);
  return query select v_id,v_path;
end; $$;
create function public.confirm_report_attachment(p_attachment_id uuid) returns void
language plpgsql security definer set search_path = '' as $$
declare v_attachment public.report_attachments%rowtype; v_metadata jsonb; v_name text; v_size bigint; v_mime text; v_expected text;
begin
  select * into v_attachment from public.report_attachments where id=p_attachment_id and owner_user_id=(select auth.uid()) and status='reserved' for update;
  if not found then raise exception 'attachment reservation not found'; end if;
  if not exists(select 1 from public.reports r where r.id=v_attachment.report_id and r.author_user_id=(select auth.uid()) and r.moderation_status='pending') then raise exception 'owned pending report required'; end if;
  v_expected:=v_attachment.owner_user_id::text||'/'||v_attachment.report_id::text||'/'||v_attachment.id::text||'.'||
    case v_attachment.mime_type when 'image/jpeg' then 'jpg' when 'image/png' then 'png' when 'image/webp' then 'webp' else '' end;
  if v_attachment.storage_path<>v_expected then raise exception 'reserved storage path mismatch'; end if;
  select so.name,so.metadata into v_name,v_metadata from storage.objects so where so.bucket_id='report-images' and so.name=v_expected;
  if not found then raise exception 'uploaded object not found'; end if;
  if coalesce(jsonb_typeof(v_metadata),'')<>'object' or coalesce(jsonb_typeof(v_metadata->'size'),'') not in ('string','number')
     or coalesce(v_metadata->>'size','') !~ '^[0-9]{1,10}$' or coalesce(jsonb_typeof(v_metadata->'mimetype'),'')<>'string' then
    raise exception 'file metadata is missing or malformed';
  end if;
  begin v_size:=(v_metadata->>'size')::bigint;
  exception when invalid_text_representation or numeric_value_out_of_range then raise exception 'invalid uploaded file size'; end;
  v_mime:=v_metadata->>'mimetype';
  if v_name<>v_expected or v_size<>v_attachment.byte_size or v_size not between 1 and 5242880
     or v_attachment.mime_type not in ('image/jpeg','image/png','image/webp') or v_mime<>v_attachment.mime_type then
    raise exception 'file metadata mismatch';
  end if;
  update public.report_attachments set status='uploaded',uploaded_at=now() where id=p_attachment_id;
end; $$;

alter table public.territorial_units enable row level security;
alter table public.profiles enable row level security;
alter table public.user_roles enable row level security;
alter table public.followed_territories enable row level security;
alter table public.report_categories enable row level security;
alter table public.reports enable row level security;
alter table public.report_attachments enable row level security;
alter table public.favorites enable row level security;
alter table public.moderation_actions enable row level security;
alter table public.notification_preferences enable row level security;

create policy territorial_public_read on public.territorial_units for select to anon,authenticated using(status='active');
create policy profiles_self_read on public.profiles for select to authenticated using(id=(select auth.uid()));
create policy profiles_self_update on public.profiles for update to authenticated using(id=(select auth.uid())) with check(id=(select auth.uid()));
create policy roles_self_read on public.user_roles for select to authenticated using(user_id=(select auth.uid()));
create policy followed_owner_all on public.followed_territories for all to authenticated using(user_id=(select auth.uid())) with check(
 user_id=(select auth.uid()) and exists(select 1 from public.territorial_units t where t.id=territorial_unit_id and t.status='active'));
create policy categories_read on public.report_categories for select to anon,authenticated using(is_active);
create policy reports_public_read on public.reports for select to anon,authenticated using(moderation_status='approved' and not is_demo);
create policy reports_owner_read on public.reports for select to authenticated using(author_user_id=(select auth.uid()));
create policy reports_moderator_read on public.reports for select to authenticated using(private.has_any_role(array['moderator','admin']::public.app_role[]));
create policy reports_owner_insert on public.reports for insert to authenticated with check(
 author_user_id=(select auth.uid()) and moderation_status='pending' and operational_status='active' and not important and not is_demo
 and exists(select 1 from public.territorial_units t where t.istat_code=municipality_istat_code and t.unit_type='municipality' and t.status='active')
 and exists(select 1 from public.report_categories c where c.id=category_id and c.is_active));
create policy attachments_read on public.report_attachments for select to anon,authenticated using(private.can_read_attachment(storage_path,(select auth.uid())));
create policy favorites_owner_all on public.favorites for all to authenticated using(user_id=(select auth.uid())) with check(
 user_id=(select auth.uid()) and exists(select 1 from public.reports r where r.id=report_id and r.moderation_status='approved' and not r.is_demo));
create policy moderation_read on public.moderation_actions for select to authenticated using(private.has_any_role(array['moderator','admin']::public.app_role[]));
create policy preferences_owner_all on public.notification_preferences for all to authenticated using(user_id=(select auth.uid())) with check(user_id=(select auth.uid()));

revoke all on public.territorial_units,public.profiles,public.user_roles,public.followed_territories,
 public.report_categories,public.reports,public.report_attachments,public.favorites,
 public.moderation_actions,public.notification_preferences from public,anon,authenticated;
grant select on public.territorial_units,public.report_categories to anon,authenticated;
grant select(id,display_name,primary_municipality_istat_code,created_at,updated_at),update(display_name,primary_municipality_istat_code) on public.profiles to authenticated;
grant select(user_id,role,created_at) on public.user_roles to authenticated;
grant select,insert,delete on public.followed_territories to authenticated;
grant select on public.report_categories to anon,authenticated;
grant select(id,title,description,municipality_istat_code,category_id,created_at,updated_at,moderation_status,operational_status,important,latitude,longitude,moderation_reason,published_at,is_demo),
 insert(title,description,municipality_istat_code,category_id,latitude,longitude) on public.reports to authenticated;
grant select(id,title,description,municipality_istat_code,category_id,created_at,updated_at,moderation_status,operational_status,important,latitude,longitude,published_at,is_demo) on public.reports to anon;
grant select(id,report_id,storage_path,mime_type,byte_size,status,created_at,uploaded_at) on public.report_attachments to anon,authenticated;
grant select,insert,delete on public.favorites to authenticated;
grant select on public.moderation_actions to authenticated;
grant select,insert,update on public.notification_preferences to authenticated;
create view public.approved_reports with(security_invoker=true) as
 select id,title,description,municipality_istat_code,category_id,created_at,updated_at,operational_status,important,latitude,longitude,published_at
 from public.reports where moderation_status='approved' and not is_demo;
revoke all on public.approved_reports from public;
grant select on public.approved_reports to anon,authenticated;

revoke all on function public.admin_set_user_role(uuid,public.app_role,boolean) from public,anon;
grant execute on function public.admin_set_user_role(uuid,public.app_role,boolean) to authenticated;
revoke all on function public.moderate_report(uuid,public.report_moderation_status,text) from public,anon;
grant execute on function public.moderate_report(uuid,public.report_moderation_status,text) to authenticated;
revoke all on function public.set_report_operational_status(uuid,public.report_operational_status,text) from public,anon;
grant execute on function public.set_report_operational_status(uuid,public.report_operational_status,text) to authenticated;
revoke all on function public.set_report_importance(uuid,boolean,text) from public,anon;
grant execute on function public.set_report_importance(uuid,boolean,text) to authenticated;
revoke all on function public.resubmit_report(uuid,text,text,text,text) from public,anon;
grant execute on function public.resubmit_report(uuid,text,text,text,text) to authenticated;
revoke all on function public.reserve_report_attachment(uuid,text,integer) from public,anon;
grant execute on function public.reserve_report_attachment(uuid,text,integer) to authenticated;
revoke all on function public.confirm_report_attachment(uuid) from public,anon;
grant execute on function public.confirm_report_attachment(uuid) to authenticated;
revoke all on function private.can_upload_attachment(text,uuid),private.can_read_attachment(text,uuid) from public,anon,authenticated;
grant execute on function private.can_upload_attachment(text,uuid) to authenticated;
grant execute on function private.can_read_attachment(text,uuid) to anon,authenticated;

insert into storage.buckets(id,name,public,file_size_limit,allowed_mime_types)
 values('report-images','report-images',false,5242880,array['image/jpeg','image/png','image/webp'])
 on conflict(id) do nothing;
do $$ begin
  if not exists(select 1 from storage.buckets where id='report-images' and public=false and file_size_limit<=5242880
    and allowed_mime_types @> array['image/jpeg','image/png','image/webp']) then
    raise exception 'Existing report-images bucket is not private with the required limits; inspect it before proceeding';
  end if;
end $$;
create policy report_image_upload_reserved on storage.objects for insert to authenticated
 with check(bucket_id='report-images' and (select private.can_upload_attachment(name,auth.uid())));
create policy report_image_read_approved_or_owner on storage.objects for select to anon,authenticated
 using(bucket_id='report-images' and storage.allow_only_operation('object.get_authenticated') and (select private.can_read_attachment(name,auth.uid())));
create policy report_image_update_denied on storage.objects as restrictive for update to anon,authenticated
 using(bucket_id<>'report-images') with check(bucket_id<>'report-images');
create policy report_image_delete_denied on storage.objects as restrictive for delete to anon,authenticated
 using(bucket_id<>'report-images');
