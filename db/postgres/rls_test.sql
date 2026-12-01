-- Run after schema_rls.sql:  psql -v ON_ERROR_STOP=1 -f db/postgres/rls_test.sql
INSERT INTO documents VALUES
  ('acme', 'leave', 'Acme leave', 'general'),
  ('globex', 'leave', 'Globex leave', 'general');

SET ROLE policydesk_app;

\echo 'no tenant set: expect 0'
SELECT count(*) FROM documents;

BEGIN;
SET LOCAL app.tenant_id = 'acme';
\echo 'tenant acme: expect only Acme leave'
SELECT title FROM documents;
\echo 'try to change another tenant: expect UPDATE 0'
UPDATE documents SET title = 'hacked' WHERE tenant_id = 'globex';
\echo 'try to insert for another tenant: expect an error'
\set ON_ERROR_STOP off
INSERT INTO documents VALUES ('globex', 'x', 'x', 'general');
\set ON_ERROR_STOP on
ROLLBACK;
