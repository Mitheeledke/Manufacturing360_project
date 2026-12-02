-- =====================================================================
-- 04_copy_into_raw.sql
-- First manual load of batch 1 from the stage into RAW with COPY INTO.
-- (Step 5 wraps this same logic in the SP_ stored procedure.)
-- Run in Snowsight as ROLE_ENGINEER after the files are uploaded.
-- =====================================================================

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

COPY INTO PRODUCTS (product_id, name, category, unit_cost, stock_quantity, reorder_level, maximum_stock_level, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, $7, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @STG_MANUFACTURING360/batch1/)
FILES = ('products.csv') FILE_FORMAT = (FORMAT_NAME = FF_CSV) ON_ERROR = ABORT_STATEMENT;

COPY INTO MACHINES (machine_id, production_line, type, capacity_units_per_hour, installation_date, last_maintenance_date, maintenance_interval_days, status, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, $7, $8, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @STG_MANUFACTURING360/batch1/)
FILES = ('machines.csv') FILE_FORMAT = (FORMAT_NAME = FF_CSV) ON_ERROR = ABORT_STATEMENT;

COPY INTO SUPPLIERS (supplier_id, name, country, material_category, contracted_lead_time_days, rating, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @STG_MANUFACTURING360/batch1/)
FILES = ('suppliers.csv') FILE_FORMAT = (FORMAT_NAME = FF_CSV) ON_ERROR = ABORT_STATEMENT;

COPY INTO PRODUCTION_ORDERS (production_order_id, product_id, machine_id, planned_quantity, produced_quantity, defective_quantity, start_time, end_time, downtime_minutes, status, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @STG_MANUFACTURING360/batch1/)
FILES = ('production_orders.csv') FILE_FORMAT = (FORMAT_NAME = FF_CSV) ON_ERROR = ABORT_STATEMENT;

COPY INTO SUPPLIER_DELIVERIES (delivery_id, supplier_id, product_id, ordered_quantity, received_quantity, defective_quantity, promised_date, actual_date, status, _source_file, _loaded_at)
FROM (SELECT $1, $2, $3, $4, $5, $6, $7, $8, $9, METADATA$FILENAME, CURRENT_TIMESTAMP()
      FROM @STG_MANUFACTURING360/batch1/)
FILES = ('supplier_deliveries.csv') FILE_FORMAT = (FORMAT_NAME = FF_CSV) ON_ERROR = ABORT_STATEMENT;

-- ---------- Verify: expected 240 / 30 / 50 / 10011 / 3000 ----------
SELECT 'PRODUCTS' AS tbl, COUNT(*) AS row_count FROM PRODUCTS
UNION ALL SELECT 'MACHINES',            COUNT(*) FROM MACHINES
UNION ALL SELECT 'SUPPLIERS',           COUNT(*) FROM SUPPLIERS
UNION ALL SELECT 'PRODUCTION_ORDERS',   COUNT(*) FROM PRODUCTION_ORDERS
UNION ALL SELECT 'SUPPLIER_DELIVERIES', COUNT(*) FROM SUPPLIER_DELIVERIES;

-- Re-running a COPY on an already-loaded file loads 0 rows (Snowflake tracks load history
-- for 64 days). That is what makes the stored procedure safe to run on a schedule.
SELECT * FROM TABLE(INFORMATION_SCHEMA.COPY_HISTORY(
    TABLE_NAME => 'PRODUCTION_ORDERS', START_TIME => DATEADD(hour, -1, CURRENT_TIMESTAMP())));
