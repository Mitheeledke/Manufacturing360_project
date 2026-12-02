-- =====================================================================
-- 07_task_and_monitoring.sql
-- Daily scheduled load (TSK_) and pipeline monitoring queries.
-- =====================================================================

-- ---------- 1. One-time privilege for running tasks ----------
USE ROLE ACCOUNTADMIN;
GRANT EXECUTE TASK ON ACCOUNT TO ROLE ROLE_ENGINEER;
GRANT MONITOR EXECUTION ON ACCOUNT TO ROLE ROLE_ENGINEER;
GRANT IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE TO ROLE ROLE_ENGINEER;   -- for ACCOUNT_USAGE views

-- ---------- 2. Task: daily call of the load procedure ----------
USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

CREATE OR REPLACE TASK TSK_LOAD_RAW_DAILY
  WAREHOUSE = WH_MANUFACTURING360
  SCHEDULE  = 'USING CRON 0 6 * * * UTC'
  COMMENT   = 'Daily: load newly arrived stage files into RAW and log to AUDIT_LOG'
AS
  CALL MANUFACTURING360.RAW.SP_LOAD_RAW();

-- Tasks are created SUSPENDED. Test once manually, then enable the schedule.
EXECUTE TASK TSK_LOAD_RAW_DAILY;
-- ALTER TASK TSK_LOAD_RAW_DAILY RESUME;    -- enable the daily schedule
-- ALTER TASK TSK_LOAD_RAW_DAILY SUSPEND;   -- stop it (saves credits when idle)

-- ---------- 3. Monitoring ----------
-- Task runs
SELECT name, state, scheduled_time, completed_time, error_message
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => 'TSK_LOAD_RAW_DAILY'))
ORDER BY scheduled_time DESC LIMIT 20;

-- Load audit trail
SELECT run_id, table_name, file_name, rows_loaded, rows_rejected, status, load_time
FROM MANUFACTURING360.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 50;

-- Recent queries on our warehouse
SELECT query_id, query_text, execution_status, total_elapsed_time / 1000 AS seconds, start_time
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.QUERY_HISTORY_BY_WAREHOUSE(
       WAREHOUSE_NAME => 'WH_MANUFACTURING360', RESULT_LIMIT => 50))
ORDER BY start_time DESC;

-- Warehouse credits used (ACCOUNT_USAGE has up to ~3 hours latency)
SELECT TO_DATE(start_time) AS day, SUM(credits_used) AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE warehouse_name = 'WH_MANUFACTURING360'
GROUP BY 1 ORDER BY 1 DESC;
