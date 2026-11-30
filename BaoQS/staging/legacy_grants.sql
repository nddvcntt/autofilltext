-- Run as a deployment administrator. Set psql variable app_role to the BaoQS runtime role.
GRANT USAGE ON SCHEMA baoqs TO :app_role;
GRANT SELECT, INSERT, DELETE ON baoqs.leave_request, baoqs.duty_request, baoqs.outing_request TO :app_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON baoqs.holiday TO :app_role;
GRANT USAGE, SELECT ON SEQUENCE baoqs.leave_request_id_seq, baoqs.duty_request_id_seq, baoqs.outing_request_id_seq TO :app_role;
