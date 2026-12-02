-- =====================================================================
-- 02_file_formats_stage_raw.sql
-- File format, internal stage, RAW tables and AUDIT_LOG.
-- Run as ROLE_ENGINEER (created in step 1).
-- RAW tables keep every CSV column as VARCHAR ("loaded as-is");
-- type casting and cleaning happen later in dbt staging.
-- =====================================================================

USE ROLE ROLE_ENGINEER;
USE WAREHOUSE WH_MANUFACTURING360;
USE DATABASE MANUFACTURING360;
USE SCHEMA RAW;

-- ---------- 1. File format ----------
CREATE FILE FORMAT IF NOT EXISTS FF_CSV
  TYPE                         = CSV
  FIELD_DELIMITER              = ','
  SKIP_HEADER                  = 1
  FIELD_OPTIONALLY_ENCLOSED_BY = '"'
  TRIM_SPACE                   = TRUE
  NULL_IF                      = ('', 'NULL', 'null')
  EMPTY_FIELD_AS_NULL          = TRUE
  ERROR_ON_COLUMN_COUNT_MISMATCH = TRUE
  COMMENT = 'Standard CSV format for Manufacturing360 files';

-- ---------- 2. Internal stage ----------
-- Layout: @STG_MANUFACTURING360/batch1/*.csv, @STG_MANUFACTURING360/batch2/*.csv
CREATE STAGE IF NOT EXISTS STG_MANUFACTURING360
  FILE_FORMAT      = FF_CSV
  DIRECTORY        = (ENABLE = TRUE)
  COMMENT = 'Internal stage for Manufacturing360 source CSV files';

-- ---------- 3. RAW tables (all VARCHAR + load metadata) ----------
CREATE TABLE IF NOT EXISTS PRODUCTS (
    product_id           VARCHAR,
    name                 VARCHAR,
    category             VARCHAR,
    unit_cost            VARCHAR,
    stock_quantity       VARCHAR,
    reorder_level        VARCHAR,
    maximum_stock_level  VARCHAR,
    _source_file         VARCHAR,
    _loaded_at           TIMESTAMP_NTZ
);

CREATE TABLE IF NOT EXISTS MACHINES (
    machine_id                 VARCHAR,
    production_line            VARCHAR,
    type                       VARCHAR,
    capacity_units_per_hour    VARCHAR,
    installation_date          VARCHAR,
    last_maintenance_date      VARCHAR,
    maintenance_interval_days  VARCHAR,
    status                     VARCHAR,
    _source_file               VARCHAR,
    _loaded_at                 TIMESTAMP_NTZ
);

CREATE TABLE IF NOT EXISTS PRODUCTION_ORDERS (
    production_order_id  VARCHAR,
    product_id           VARCHAR,
    machine_id           VARCHAR,
    planned_quantity     VARCHAR,
    produced_quantity    VARCHAR,
    defective_quantity   VARCHAR,
    start_time           VARCHAR,
    end_time             VARCHAR,
    downtime_minutes     VARCHAR,
    status               VARCHAR,
    _source_file         VARCHAR,
    _loaded_at           TIMESTAMP_NTZ
);

CREATE TABLE IF NOT EXISTS SUPPLIERS (
    supplier_id                VARCHAR,
    name                       VARCHAR,
    country                    VARCHAR,
    material_category          VARCHAR,
    contracted_lead_time_days  VARCHAR,
    rating                     VARCHAR,
    _source_file               VARCHAR,
    _loaded_at                 TIMESTAMP_NTZ
);

CREATE TABLE IF NOT EXISTS SUPPLIER_DELIVERIES (
    delivery_id         VARCHAR,
    supplier_id         VARCHAR,
    product_id          VARCHAR,
    ordered_quantity    VARCHAR,
    received_quantity   VARCHAR,
    defective_quantity  VARCHAR,
    promised_date       VARCHAR,
    actual_date         VARCHAR,
    status              VARCHAR,
    _source_file        VARCHAR,
    _loaded_at          TIMESTAMP_NTZ
);

-- ---------- 4. Audit table (one row per table/file per load run) ----------
CREATE TABLE IF NOT EXISTS AUDIT_LOG (
    audit_id       NUMBER AUTOINCREMENT,
    run_id         VARCHAR,
    table_name     VARCHAR,
    file_name      VARCHAR,
    rows_loaded    NUMBER,
    rows_rejected  NUMBER,
    status         VARCHAR,          -- SUCCESS / PARTIAL / FAILED / SKIPPED
    error_message  VARCHAR,
    load_time      TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

-- ---------- 5. Verify ----------
SHOW FILE FORMATS IN SCHEMA RAW;
SHOW STAGES       IN SCHEMA RAW;
SHOW TABLES       IN SCHEMA RAW;
