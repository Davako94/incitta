begin;
create extension if not exists pgtap with schema extensions;
select plan(31);

insert into public.territorial_units(istat_code,unit_type,name,status,coordinates_status)
values ('03','region','Lombardia','active','unverified'),
       ('012','province','Varese','active','unverified'),
       ('012089','municipality','Lonate Ceppino','active','unverified');

insert into auth.users(id,aud,role,email,encrypted_password,email_confirmed_at,raw_app_meta_data,raw_user_meta_data,created_at,updated_at)
values
 ('10000000-0000-4000-8000-000000000001','authenticated','authenticated','rls-user-one@example.invalid','',now(),'{}','{}',now(),now()),
 ('10000000-0000-4000-8000-000000000002','authenticated','authenticated','rls-user-two@example.invalid','',now(),'{}','{}',now(),now()),
 ('10000000-0000-4000-8000-000000000003','authenticated','authenticated','rls-moderator@example.invalid','',now(),'{}','{}',now(),now()),
 ('10000000-0000-4000-8000-000000000004','authenticated','authenticated','rls-admin@example.invalid','',now(),'{}','{}',now(),now());
insert into public.user_roles(user_id,role) values
 ('10000000-0000-4000-8000-000000000003','moderator'),
 ('10000000-0000-4000-8000-000000000004','admin');

insert into public.reports(id,title,description,municipality_istat_code,category_id,author_user_id,moderation_status,published_at)
values
 ('20000000-0000-4000-8000-000000000001','Pending personale','Descrizione valida per segnalazione privata.','012089','traffic','10000000-0000-4000-8000-000000000001','pending',null),
 ('20000000-0000-4000-8000-000000000002','Pending altrui','Descrizione valida per segnalazione privata.','012089','traffic','10000000-0000-4000-8000-000000000002','pending',null),
 ('20000000-0000-4000-8000-000000000003','Avviso pubblicato','Descrizione valida per segnalazione approvata.','012089','traffic','10000000-0000-4000-8000-000000000002','approved',now());
insert into public.favorites(user_id,report_id) values ('10000000-0000-4000-8000-000000000001','20000000-0000-4000-8000-000000000003');
insert into public.notification_preferences(user_id,enabled) values ('10000000-0000-4000-8000-000000000002',true);
insert into public.report_attachments(id,report_id,owner_user_id,storage_path,mime_type,byte_size,status)
values ('30000000-0000-4000-8000-000000000001','20000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000001',
 '10000000-0000-4000-8000-000000000001/20000000-0000-4000-8000-000000000001/30000000-0000-4000-8000-000000000001.jpg','image/jpeg',1024,'reserved');

set local role anon;
select set_config('request.jwt.claim.role','anon',true);
select is((select count(*)::integer from public.reports),1,'anon sees only the approved report');
select is((select count(*)::integer from public.reports where id='20000000-0000-4000-8000-000000000001'),0,'anon cannot see pending report');
select is((select count(*)::integer from public.approved_reports),1,'approved view returns approved report');
select ok(not private.can_read_attachment('10000000-0000-4000-8000-000000000001/20000000-0000-4000-8000-000000000001/30000000-0000-4000-8000-000000000001.jpg',null),'anon cannot read pending attachment');
reset role;

set local role authenticated;
select set_config('request.jwt.claim.role','authenticated',true);
select set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000001',true);
select is((select count(*)::integer from public.reports),2,'author sees own pending and published public report');
select is((select count(*)::integer from public.reports where id='20000000-0000-4000-8000-000000000002'),0,'author cannot see another user pending report');
select is((select count(*)::integer from public.favorites),1,'owner sees own favorite');
select is((select count(*)::integer from public.favorites where user_id='10000000-0000-4000-8000-000000000002'),0,'favorites of other users remain private');
select is((select count(*)::integer from public.notification_preferences),0,'notification preferences of other users remain private');
select is((select count(*)::integer from public.report_attachments where status='reserved'),1,'owner can see own unpublished attachment reservation');
select ok(not private.can_read_attachment('10000000-0000-4000-8000-000000000002/20000000-0000-4000-8000-000000000002/30000000-0000-4000-8000-000000000099.jpg','10000000-0000-4000-8000-000000000001'),'user cannot read another author unpublished attachment');
select set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000002',true);
select throws_ok($$select public.confirm_report_attachment('30000000-0000-4000-8000-000000000001')$$,'P0001','attachment reservation not found','other user cannot confirm attachment');
select set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000001',true);
select throws_ok($$update public.reports set moderation_status='rejected',moderation_reason='fake' where id='20000000-0000-4000-8000-000000000001'$$,'42501',null,'owner cannot directly change moderation data');
select throws_ok($$update public.reports set operational_status='resolved' where id='20000000-0000-4000-8000-000000000001'$$,'42501',null,'owner cannot directly change operational status');
select ok(not has_table_privilege('authenticated','public.user_roles','INSERT'),'authenticated users cannot insert roles directly');
select throws_ok($$select public.moderate_report('20000000-0000-4000-8000-000000000002','approved',null)$$,'42501',null,'ordinary user cannot approve a report');
select throws_ok($$select public.admin_set_user_role('10000000-0000-4000-8000-000000000001','admin',true)$$,'42501',null,'ordinary user cannot assign admin role');
reset role;

set local role authenticated;
select set_config('request.jwt.claim.role','authenticated',true);
select set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000003',true);
select throws_ok($$select public.admin_set_user_role('10000000-0000-4000-8000-000000000002','moderator',true)$$,'42501',null,'moderator cannot modify roles');
select ok(not has_table_privilege('authenticated','public.user_roles','UPDATE'),'moderator cannot update role assignments directly');
select lives_ok($$select public.moderate_report('20000000-0000-4000-8000-000000000002','approved',null)$$,'moderator can approve a pending report');
select is((select count(*)::integer from public.moderation_actions where report_id='20000000-0000-4000-8000-000000000002' and action='approved'),1,'moderation decision is recorded');
reset role;

select ok((select relrowsecurity from pg_class where oid='public.reports'::regclass),'reports has row-level security enabled');
select ok((select relrowsecurity from pg_class where oid='public.report_attachments'::regclass),'attachments have row-level security enabled');
select ok(exists(select 1 from pg_policies where schemaname='storage' and tablename='objects' and policyname='report_image_update_denied' and permissive='RESTRICTIVE' and qual like '%bucket_id <>%report-images%'),'storage update is restricted for report images');
select ok(exists(select 1 from pg_policies where schemaname='storage' and tablename='objects' and policyname='report_image_delete_denied' and permissive='RESTRICTIVE' and qual like '%bucket_id <>%report-images%'),'storage delete is restricted for report images');
select ok(not has_function_privilege('anon','public.admin_set_user_role(uuid,public.app_role,boolean)','EXECUTE'),'anonymous cannot execute role administration');
select ok(not has_function_privilege('anon','public.confirm_report_attachment(uuid)','EXECUTE'),'anonymous cannot confirm uploads');
select ok(not has_function_privilege('authenticated','private.guard_last_admin()','EXECUTE'),'users cannot invoke role guard');
select throws_ok($$insert into public.reports(title,description,municipality_istat_code,category_id,author_user_id,is_demo,moderation_status,published_at) values('Esempio demo','Descrizione sufficientemente lunga per validare la richiesta.','012089','traffic','10000000-0000-4000-8000-000000000001',true,'approved',now())$$,'23514',null,'demo report cannot be inserted as published');
select throws_ok($$delete from public.user_roles where user_id='10000000-0000-4000-8000-000000000004' and role='admin'$$,'23514','cannot remove last administrator','direct SQL cannot remove last administrator');
set local role authenticated;
select set_config('request.jwt.claim.role','authenticated',true);
select set_config('request.jwt.claim.sub','10000000-0000-4000-8000-000000000004',true);
select throws_ok($$select public.admin_set_user_role('10000000-0000-4000-8000-000000000004','admin',false)$$,'P0001','cannot remove last administrator','admin RPC cannot remove last administrator');
reset role;
select * from finish();
rollback;
