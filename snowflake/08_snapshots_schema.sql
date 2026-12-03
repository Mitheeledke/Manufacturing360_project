-- =====================================================================
-- 08_snapshots_schema.sql
-- Schema for dbt snapshots (SCD history). Run once in Snowsight before `dbt build`.
-- =====================================================================
USE ROLE SYSADMIN;
USE DATABASE MANUFACTURING360;
CREATE SCHEMA IF NOT EXISTS SNAPSHOTS COMMENT = 'dbt snapshots: slowly changing dimension history';

USE ROLE SECURITYADMIN;
GRANT ALL PRIVILEGES ON SCHEMA MANUFACTURING360.SNAPSHOTS TO ROLE ROLE_ENGINEER;
GRANT ALL PRIVILEGES ON FUTURE TABLES IN SCHEMA MANUFACTURING360.SNAPSHOTS TO ROLE ROLE_ENGINEER;

-- dbt needs to create the STAGING / INTERMEDIATE / MARTS objects it owns and to
-- replace tables on every run; ROLE_ENGINEER already has ALL on those schemas (script 01).
-- Analysts also read snapshot history, e.g. for cost-change reporting:
GRANT USAGE  ON SCHEMA MANUFACTURING360.SNAPSHOTS TO ROLE ROLE_ANALYST;
GRANT SELECT ON FUTURE TABLES IN SCHEMA MANUFACTURING360.SNAPSHOTS TO ROLE ROLE_ANALYST;

SHOW SCHEMAS IN DATABASE MANUFACTURING360;
