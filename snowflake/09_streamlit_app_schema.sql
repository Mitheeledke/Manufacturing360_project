-- =====================================================================
-- 09_streamlit_app_schema.sql
-- Home for the Streamlit app (kept out of MARTS so MARTS stays tables-only
-- and read-only for analysts). Run once in Snowsight.
-- =====================================================================
USE ROLE SYSADMIN;
USE DATABASE MANUFACTURING360;
CREATE SCHEMA IF NOT EXISTS APP COMMENT = 'Streamlit in Snowflake dashboard objects';

USE ROLE SECURITYADMIN;
GRANT USAGE ON SCHEMA MANUFACTURING360.APP TO ROLE ROLE_ENGINEER;
GRANT CREATE STREAMLIT ON SCHEMA MANUFACTURING360.APP TO ROLE ROLE_ENGINEER;
GRANT CREATE STAGE     ON SCHEMA MANUFACTURING360.APP TO ROLE ROLE_ENGINEER;
GRANT USAGE ON SCHEMA MANUFACTURING360.APP TO ROLE ROLE_ANALYST;

-- A Streamlit app runs with its OWNER's rights, so analysts only need USAGE on the app
-- itself and never get direct access beyond what the dashboard shows.
-- After creating the app in Snowsight (as ROLE_ENGINEER), run:
--   GRANT USAGE ON STREAMLIT MANUFACTURING360.APP.MANUFACTURING360_DASHBOARD TO ROLE ROLE_ANALYST;
