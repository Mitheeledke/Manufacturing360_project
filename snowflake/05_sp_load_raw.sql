-- =====================================================================
-- 05_sp_load_raw.sql
-- SP_LOAD_RAW: loads NEW files from the stage into the RAW tables,
-- handles errors per table, and writes one AUDIT_LOG row per file.
--
--   CALL SP_LOAD_RAW();             -- scan the whole stage (all sub-folders)
--   CALL SP_LOAD_RAW('batch2');     -- scan only one sub-folder
--
-- Design notes
--  * COPY INTO skips files already loaded (64-day load history), so the
--    procedure is safe to re-run or schedule; a run with nothing new logs SKIPPED.
--  * ON_ERROR = CONTINUE: bad rows are skipped and counted as rows_rejected.
--  * A failure in one table is caught and logged as FAILED; the others still load.
--  * The stage path is checked against an allow-list pattern before it is
--    concatenated into dynamic SQL (no SQL injection through the argument).
-- Run as ROLE_ENGINEER.
-- =====================================================================

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

CREATE OR REPLACE PROCEDURE SP_LOAD_RAW(STAGE_PATH VARCHAR DEFAULT '')
RETURNS VARCHAR
LANGUAGE SQL
AS
$$
DECLARE
  run_id      VARCHAR DEFAULT UUID_STRING();
  run_start   TIMESTAMP_LTZ DEFAULT CURRENT_TIMESTAMP();
  path_ok     NUMBER DEFAULT 0;
  stmt        VARCHAR;
  full_name   VARCHAR;
  n_problems  NUMBER DEFAULT 0;
  n_loaded    NUMBER DEFAULT 0;
  cfg CURSOR FOR
    SELECT $1 AS tbl_name, $2 AS file_pattern, $3 AS col_list, $4 AS sel_list
    FROM VALUES
      ('PRODUCTS', '(.*/)?products[.]csv',
       'product_id, name, category, unit_cost, stock_quantity, reorder_level, maximum_stock_level, _source_file, _loaded_at',
       '$1, $2, $3, $4, $5, $6, $7, METADATA$FILENAME, CURRENT_TIMESTAMP()'),
      ('MACHINES', '(.*/)?machines[.]csv',
       'machine_id, production_line, type, capacity_units_per_hour, installation_date, last_maintenance_date, maintenance_interval_days, status, _source_file, _loaded_at',
       '$1, $2, $3, $4, $5, $6, $7, $8, METADATA$FILENAME, CURRENT_TIMESTAMP()'),
      ('SUPPLIERS', '(.*/)?suppliers[.]csv',
       'supplier_id, name, country, material_category, contracted_lead_time_days, rating, _source_file, _loaded_at',
       '$1, $2, $3, $4, $5, $6, METADATA$FILENAME, CURRENT_TIMESTAMP()'),
      ('PRODUCTION_ORDERS', '(.*/)?production_orders[.]csv',
       'production_order_id, product_id, machine_id, planned_quantity, produced_quantity, defective_quantity, start_time, end_time, downtime_minutes, status, _source_file, _loaded_at',
       '$1, $2, $3, $4, $5, $6, $7, $8, $9, $10, METADATA$FILENAME, CURRENT_TIMESTAMP()'),
      ('SUPPLIER_DELIVERIES', '(.*/)?supplier_deliveries[.]csv',
       'delivery_id, supplier_id, product_id, ordered_quantity, received_quantity, defective_quantity, promised_date, actual_date, status, _source_file, _loaded_at',
       '$1, $2, $3, $4, $5, $6, $7, $8, $9, METADATA$FILENAME, CURRENT_TIMESTAMP()');
BEGIN
  -- 1. Validate the argument (allow-list: letters, digits, underscore, slash; empty = whole stage)
  SELECT IFF(RLIKE(:STAGE_PATH, '[A-Za-z0-9_/]*'), 1, 0) INTO :path_ok;
  IF (path_ok = 0) THEN
    INSERT INTO AUDIT_LOG (run_id, table_name, status, error_message)
      VALUES (:run_id, 'N/A', 'FAILED', 'Invalid stage path argument');
    RETURN 'FAILED: invalid stage path';
  END IF;

  -- 2. Load each table; one failure must not stop the others
  FOR rec IN cfg DO
    full_name := 'MANUFACTURING360.RAW.' || rec.tbl_name;
    stmt := 'COPY INTO ' || full_name || ' (' || rec.col_list || ')'
         || ' FROM (SELECT ' || rec.sel_list
         || ' FROM @MANUFACTURING360.RAW.STG_MANUFACTURING360/'
         || IFF(STAGE_PATH = '', '', STAGE_PATH || '/') || ')'
         || ' PATTERN = ''' || rec.file_pattern || ''''
         || ' FILE_FORMAT = (FORMAT_NAME = ''MANUFACTURING360.RAW.FF_CSV'')'
         || ' ON_ERROR = CONTINUE';
    BEGIN
      EXECUTE IMMEDIATE :stmt;

      -- 3. Audit: one row per file loaded in this run
      INSERT INTO AUDIT_LOG (run_id, table_name, file_name, rows_loaded, rows_rejected, status, error_message)
        SELECT :run_id, :full_name, file_name, row_count, rows_parsed - row_count,
               CASE WHEN error_count = 0 AND UPPER(status) = 'LOADED' THEN 'SUCCESS'
                    WHEN row_count > 0 THEN 'PARTIAL'
                    ELSE 'FAILED' END,
               first_error_message
        FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.COPY_HISTORY(
               TABLE_NAME => :rec.tbl_name, START_TIME => :run_start));

      IF (SQLROWCOUNT = 0) THEN
        INSERT INTO AUDIT_LOG (run_id, table_name, rows_loaded, rows_rejected, status, error_message)
          VALUES (:run_id, :full_name, 0, 0, 'SKIPPED', 'No new files');
      END IF;
    EXCEPTION
      WHEN OTHER THEN
        INSERT INTO AUDIT_LOG (run_id, table_name, rows_loaded, rows_rejected, status, error_message)
          VALUES (:run_id, :full_name, 0, 0, 'FAILED', :SQLERRM);
    END;
  END FOR;

  -- 4. Summary for the caller / task history
  SELECT COUNT_IF(status IN ('FAILED', 'PARTIAL')), COUNT_IF(status IN ('SUCCESS', 'PARTIAL'))
    INTO :n_problems, :n_loaded
    FROM AUDIT_LOG WHERE run_id = :run_id;

  RETURN IFF(n_problems > 0, 'COMPLETED WITH ERRORS', 'COMPLETED')
         || ' | run_id=' || run_id || ' | files_loaded=' || n_loaded || ' | problems=' || n_problems;
END;
$$;

-- ---------- Test 1: batch1 was already loaded in step 04 -> every table logs SKIPPED ----------
CALL SP_LOAD_RAW();

SELECT table_name, file_name, rows_loaded, rows_rejected, status, error_message, load_time
FROM AUDIT_LOG
WHERE run_id = (SELECT run_id FROM AUDIT_LOG ORDER BY load_time DESC LIMIT 1)
ORDER BY table_name;

-- ---------- Test 2: error handling - an invalid path is rejected and logged ----------
CALL SP_LOAD_RAW('batch1; DROP TABLE PRODUCTS');
SELECT * FROM AUDIT_LOG ORDER BY audit_id DESC LIMIT 3;
