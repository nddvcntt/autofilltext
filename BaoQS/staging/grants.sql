-- Run with the database owner using psql -v app_role=baoqs_app -f grants.sql.
-- The application role must not inherit maillocal's database-owner role.
GRANT USAGE ON SCHEMA public,baoqs TO :"app_role";
GRANT SELECT(id,username,full_name,unit_id,role,sso_sub,is_active) ON public.users TO :"app_role";
GRANT SELECT(id,code,name,parent_id,is_active,sort_order) ON public.units TO :"app_role";
GRANT SELECT,INSERT ON baoqs.identities TO :"app_role";
GRANT SELECT,INSERT,UPDATE ON baoqs.reports TO :"app_role";
GRANT SELECT,INSERT,DELETE ON baoqs.entries TO :"app_role";
GRANT SELECT ON baoqs.admins TO :"app_role";
