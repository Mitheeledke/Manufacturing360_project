# Snowflake Infrastructure — Execution Playbook

This directory contains **9 SQL scripts** that build and operate the entire Snowflake
infrastructure for the Manufacturing360 project.  Run them **in numerical order**; each
script's header states the required role and tool (Snowsight vs SnowSQL).

---

## Prerequisites

| Requirement | Detail |
|-------------|--------|
| Snowflake account | Trial account is sufficient (AWS, Azure, or GCP region) |
| A user with `ACCOUNTADMIN` or `SECURITYADMIN` + `SYSADMIN` | Needed only for scripts 01, 07, 08, 09 |
| SnowSQL CLI | Required **only** for script 03 (PUT command); [install guide](https://docs.snowflake.com/en/user-guide/snowsql-install-config) |
| Project root on disk | `Datasets/generatedus/batch1/` must contain the 5 CSV files |

---

## Script-by-Script Execution Guide

---

### Script 01 — Roles, Warehouse, Database & Schemas
**File:** `01_setup_roles_wh_db.sql`  
**Tool:** Snowsight worksheet  
**Run as:** A user that has been granted `ACCOUNTADMIN` (or both `SECURITYADMIN` and `SYSADMIN`)

**What it does:**
- Creates roles `ROLE_ENGINEER` (read/write) and `ROLE_ANALYST` (read-only on MARTS).
- Creates warehouse `WH_MANUFACTURING360` (X-Small, auto-suspend 60 s).
- Creates database `MANUFACTURING360` with four schemas: `RAW`, `STAGING`, `INTERMEDIATE`, `MARTS`.
- Grants privileges: `ROLE_ENGINEER` gets full control of all schemas; `ROLE_ANALYST` gets
  `SELECT` on `MARTS` only.

**How to run:**
1. Open a new worksheet in Snowsight.
2. Paste the full contents of `01_setup_roles_wh_db.sql`.
3. Click **Run All**.
4. Verify: the final `SHOW SCHEMAS` returns all four schemas.

**Expected outcome:** `SHOW SCHEMAS IN DATABASE MANUFACTURING360` lists `RAW`, `STAGING`,
`INTERMEDIATE`, and `MARTS`.

---

### Script 02 — File Format, Stage & RAW Tables
**File:** `02_file_formats_stage_raw.sql`  
**Tool:** Snowsight worksheet  
**Run as:** `ROLE_ENGINEER`

**What it does:**
- Creates file format `FF_CSV` (comma-delimited, header skip, null handling).
- Creates internal stage `@STG_MANUFACTURING360` with directory enabled.
- Creates all 5 RAW tables with every CSV column stored as `VARCHAR` (typed later in dbt):
  `PRODUCTS` (7 data cols), `MACHINES` (8), `SUPPLIERS` (6), `PRODUCTION_ORDERS` (10),
  `SUPPLIER_DELIVERIES` (9).  Each table also has `_source_file` and `_loaded_at` metadata columns.
- Creates `AUDIT_LOG` table.

**How to run:**
1. Open a new Snowsight worksheet.
2. Set context: `ROLE_ENGINEER` / `WH_MANUFACTURING360` / `MANUFACTURING360` / `RAW`.
3. Paste and run `02_file_formats_stage_raw.sql`.
4. Verify: `SHOW TABLES IN SCHEMA RAW` lists all 5 tables plus `AUDIT_LOG`.

**Column mapping (CSV → RAW table):**

| CSV file | Columns (in order) | Positional refs in COPY |
|----------|--------------------|-------------------------|
| products.csv | product_id, name, category, unit_cost, stock_quantity, reorder_level, maximum_stock_level | $1–$7 |
| machines.csv | machine_id, production_line, type, capacity_units_per_hour, installation_date, last_maintenance_date, maintenance_interval_days, status | $1–$8 |
| suppliers.csv | supplier_id, name, country, material_category, contracted_lead_time_days, rating | $1–$6 |
| production_orders.csv | production_order_id, product_id, machine_id, planned_quantity, produced_quantity, defective_quantity, start_time, end_time, downtime_minutes, status | $1–$10 |
| supplier_deliveries.csv | delivery_id, supplier_id, product_id, ordered_quantity, received_quantity, defective_quantity, promised_date, actual_date, status | $1–$9 |

---

### Script 03 — Upload CSV Files to Stage (PUT)
**File:** `03_put_files.sql`  
**Tool:** SnowSQL CLI  _(cannot be run in Snowsight — PUT requires a local client)_  
**Run as:** `ROLE_ENGINEER`

**What it does:**
- Uploads every `*.csv` in `Datasets/generatedus/batch1/` to `@STG_MANUFACTURING360/batch1/`.
- `AUTO_COMPRESS=FALSE` preserves the original file names (required for PATTERN matching in
  the stored procedure).

**How to run (PowerShell from the project root):**

```powershell
# 1. Set password securely — never hardcode
$env:SNOWSQL_PWD = Read-Host "Snowflake password" -AsSecureString | `
    ConvertFrom-SecureString -AsPlainText

# 2. Resolve the absolute path of the data directory
$dataDir = (Resolve-Path "Datasets/generatedus").Path -replace '\\', '/'

# 3. Run the script
snowsql `
  -a <account_identifier> `
  -u <username> `
  -r ROLE_ENGINEER `
  -D "data_dir=$dataDir" `
  -o variable_substitution=true `
  -f snowflake/03_put_files.sql
```

> **Note:** `<account_identifier>` is the value shown in your Snowflake URL, e.g.
> `xy12345.us-east-1`.  Find it under **Admin → Accounts** in Snowsight.

**Verify:** After the command completes, run `LIST @STG_MANUFACTURING360;` in Snowsight
and confirm 5 files appear under `batch1/`.

**Expected stage listing:**

```
batch1/machines.csv
batch1/production_orders.csv
batch1/products.csv
batch1/supplier_deliveries.csv
batch1/suppliers.csv
```

---

### Script 04 — Manual First Load: COPY INTO RAW
**File:** `04_copy_into_raw.sql`  
**Tool:** Snowsight worksheet  
**Run as:** `ROLE_ENGINEER`

**What it does:**
- Performs the initial `COPY INTO` for each of the 5 RAW tables from `batch1/`.
- Uses `ON_ERROR = ABORT_STATEMENT` so any parsing error surfaces immediately.
- Runs a row-count verification query.

> **Note:** Script 05 (the stored procedure) wraps identical logic and is what you use for
> all subsequent loads.  Run script 04 only once to seed the RAW tables for the first time.

**How to run:**
1. Open a new Snowsight worksheet; set context to `ROLE_ENGINEER` / `WH_MANUFACTURING360`.
2. Run `04_copy_into_raw.sql` in full.

**Expected row counts after load:**

| Table | Expected rows |
|-------|--------------|
| PRODUCTS | 200 |
| MACHINES | 100 |
| SUPPLIERS | 50 |
| PRODUCTION_ORDERS | 3,000 |
| SUPPLIER_DELIVERIES | 1,650 |

**Re-run safety:** Snowflake tracks load history for 64 days.  Running COPY INTO on a
previously loaded file results in 0 rows loaded — not a duplicate insert.

---

### Script 05 — Stored Procedure SP_LOAD_RAW
**File:** `05_sp_load_raw.sql`  
**Tool:** Snowsight worksheet  
**Run as:** `ROLE_ENGINEER`

**What it does:**
- Creates (or replaces) the `SP_LOAD_RAW(STAGE_PATH VARCHAR DEFAULT '')` stored procedure.
- The procedure loops over all 5 entities, generates a `COPY INTO` statement dynamically,
  executes it, queries `INFORMATION_SCHEMA.COPY_HISTORY` for load results, and writes one
  `AUDIT_LOG` row per file.
- A missing-new-files run logs `SKIPPED`; a partial load logs `PARTIAL`; an exception logs
  `FAILED` and processing continues with the next table.
- The `STAGE_PATH` argument is validated against `[A-Za-z0-9_/]*` before concatenation
  (SQL-injection prevention).

**Call signatures:**

```sql
-- Load everything in the stage (all sub-folders):
CALL SP_LOAD_RAW();

-- Load a specific batch folder only:
CALL SP_LOAD_RAW('batch2');
```

**How to run:**
1. Open a Snowsight worksheet as `ROLE_ENGINEER`.
2. Run the full script to create the procedure.
3. Because batch1 was already loaded in step 04, the built-in test at the bottom
   (`CALL SP_LOAD_RAW()`) should log `SKIPPED` for every table — confirming the
   duplicate-prevention works.
4. Inspect the audit output:

```sql
SELECT table_name, file_name, rows_loaded, rows_rejected, status, error_message, load_time
FROM MANUFACTURING360.RAW.AUDIT_LOG
ORDER BY load_time DESC;
```

---

### Script 06 — Time Travel & Zero-Copy Clone Demo
**File:** `06_time_travel_clone.sql`  
**Tool:** Snowsight worksheet  
**Run as:** `ROLE_ENGINEER`

**What it does:**
- **Part A (Time Travel):** Simulates a bad `UPDATE` on `PRODUCTS`, queries the table
  *before* the offending statement using `BEFORE (STATEMENT => ...)`, then recovers the
  original value.
- **Part B (Zero-Copy Clone):** Creates `PRODUCTS_CLONE` as an instant, storage-shared
  copy of `PRODUCTS`, demonstrates that changes to the clone do not affect the source,
  then drops the clone.

**How to run:**
Run each statement block individually (not Run All), so you can observe the intermediate
results after each step — particularly the before/after values in Part A.

**Project usage notes (embedded in the script):**
- **Time Travel:** undo a bad load or faulty dbt run; compare MARTS KPIs before/after a
  refresh.
- **Zero-copy clone:** test Batch 2 refresh or dbt changes against a free copy of the
  database; use as a restore point before risky backfills.

---

### Script 07 — Scheduled Task & Monitoring
**File:** `07_task_and_monitoring.sql`  
**Tool:** Snowsight worksheet  
**Run as:** Starts as `ACCOUNTADMIN`, then switches to `ROLE_ENGINEER`

**What it does:**
- Grants `EXECUTE TASK`, `MONITOR EXECUTION`, and `IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE`
  to `ROLE_ENGINEER` (one-time, run as `ACCOUNTADMIN`).
- Creates task `TSK_LOAD_RAW_DAILY` scheduled daily at 06:00 UTC, calling `SP_LOAD_RAW()`.
- Provides monitoring queries: task history, audit trail, recent warehouse queries, and
  credit consumption.

**How to run:**
1. Run the first block (lines 7–10) as `ACCOUNTADMIN`.
2. Switch to `ROLE_ENGINEER` and run the rest.
3. Test the task manually with `EXECUTE TASK TSK_LOAD_RAW_DAILY`.
4. Enable the daily schedule when ready: `ALTER TASK TSK_LOAD_RAW_DAILY RESUME;`

> **Cost note:** Tasks consume credits only when they execute.  The task calls
> `SP_LOAD_RAW()`, which completes in seconds at X-Small.  Suspend the task when you are
> not actively running the pipeline: `ALTER TASK TSK_LOAD_RAW_DAILY SUSPEND;`

---

### Script 08 — SNAPSHOTS Schema (for dbt)
**File:** `08_snapshots_schema.sql`  
**Tool:** Snowsight worksheet  
**Run as:** Starts as `SYSADMIN`, then `SECURITYADMIN`

**What it does:**
- Creates schema `MANUFACTURING360.SNAPSHOTS` for dbt SCD Type 2 snapshot tables.
- Grants `ROLE_ENGINEER` full control (needed by dbt to create/replace snapshot tables).
- Grants `ROLE_ANALYST` `USAGE` + `SELECT` on future tables (read cost-change history).

**How to run:**
1. Open a Snowsight worksheet.
2. Run the full script.
3. Verify: `SHOW SCHEMAS IN DATABASE MANUFACTURING360` now lists 5 schemas
   (`RAW`, `STAGING`, `INTERMEDIATE`, `MARTS`, `SNAPSHOTS`).

> **Timing:** Run this **before** executing `dbt build` or `dbt snapshot` for the first
> time; dbt will fail if the schema does not exist.

---

### Script 09 — APP Schema (for Streamlit in Snowflake)
**File:** `09_streamlit_app_schema.sql`  
**Tool:** Snowsight worksheet  
**Run as:** Starts as `SYSADMIN`, then `SECURITYADMIN`

**What it does:**
- Creates schema `MANUFACTURING360.APP` to host the Streamlit dashboard.
- Grants `ROLE_ENGINEER` `CREATE STREAMLIT` and `CREATE STAGE` on the schema.
- Grants `ROLE_ANALYST` `USAGE` on the schema (they access the app through its UI, never
  directly querying underlying tables).

**How to run:**
1. Open a Snowsight worksheet.
2. Run the full script.
3. Verify: `SHOW SCHEMAS IN DATABASE MANUFACTURING360` lists 6 schemas total (including
   `APP`).

**Post-script step (after creating the Streamlit app in Sub-Task 7):**
```sql
GRANT USAGE ON STREAMLIT MANUFACTURING360.APP.MANUFACTURING360_DASHBOARD TO ROLE ROLE_ANALYST;
```

---

## Full Execution Order Summary

| Order | Script | Role | Tool | Purpose |
|-------|--------|------|------|---------|
| 1 | `01_setup_roles_wh_db.sql` | ACCOUNTADMIN / SYSADMIN / SECURITYADMIN | Snowsight | Roles, WH, DB, schemas, grants |
| 2 | `02_file_formats_stage_raw.sql` | ROLE_ENGINEER | Snowsight | FF_CSV, stage, RAW tables, AUDIT_LOG |
| 3 | `03_put_files.sql` | ROLE_ENGINEER | **SnowSQL CLI** | Upload batch1 CSVs to stage |
| 4 | `04_copy_into_raw.sql` | ROLE_ENGINEER | Snowsight | Initial COPY INTO RAW (batch1 seed) |
| 5 | `05_sp_load_raw.sql` | ROLE_ENGINEER | Snowsight | Create SP_LOAD_RAW + verify SKIPPED |
| 6 | `06_time_travel_clone.sql` | ROLE_ENGINEER | Snowsight | Demo Time Travel & Zero-Copy Clone |
| 7 | `07_task_and_monitoring.sql` | ACCOUNTADMIN → ROLE_ENGINEER | Snowsight | Scheduled task + monitoring queries |
| 8 | `08_snapshots_schema.sql` | SYSADMIN / SECURITYADMIN | Snowsight | SNAPSHOTS schema for dbt |
| 9 | `09_streamlit_app_schema.sql` | SYSADMIN / SECURITYADMIN | Snowsight | APP schema for Streamlit |

---

## Verification Checklist

After running all 9 scripts, confirm the following in Snowsight:

```sql
-- All 6 schemas present
SHOW SCHEMAS IN DATABASE MANUFACTURING360;
-- Expected: RAW, STAGING, INTERMEDIATE, MARTS, SNAPSHOTS, APP

-- All RAW tables + AUDIT_LOG
SHOW TABLES IN SCHEMA MANUFACTURING360.RAW;
-- Expected: PRODUCTS, MACHINES, SUPPLIERS, PRODUCTION_ORDERS, SUPPLIER_DELIVERIES, AUDIT_LOG

-- Row counts match the generated batch1 data
SELECT 'PRODUCTS'            AS tbl, COUNT(*) AS rows FROM MANUFACTURING360.RAW.PRODUCTS
UNION ALL SELECT 'MACHINES',           COUNT(*) FROM MANUFACTURING360.RAW.MACHINES
UNION ALL SELECT 'SUPPLIERS',          COUNT(*) FROM MANUFACTURING360.RAW.SUPPLIERS
UNION ALL SELECT 'PRODUCTION_ORDERS',  COUNT(*) FROM MANUFACTURING360.RAW.PRODUCTION_ORDERS
UNION ALL SELECT 'SUPPLIER_DELIVERIES',COUNT(*) FROM MANUFACTURING360.RAW.SUPPLIER_DELIVERIES;
-- Expected: 200 / 100 / 50 / 3000 / 1650

-- Stored procedure exists
SHOW PROCEDURES IN SCHEMA MANUFACTURING360.RAW;
-- Expected: SP_LOAD_RAW listed

-- Stage has files
LIST @MANUFACTURING360.RAW.STG_MANUFACTURING360;
-- Expected: 5 files under batch1/

-- Audit log populated from the batch1 load
SELECT table_name, file_name, rows_loaded, status FROM MANUFACTURING360.RAW.AUDIT_LOG
ORDER BY load_time DESC;
-- Expected: 5 rows with status = SUCCESS
```

---

## Batch 2 Refresh (Sub-Task 8)

When ready to simulate the incremental load:

```powershell
# Upload batch2 CSVs (SnowSQL)
$dataDir = (Resolve-Path "Datasets/generatedus").Path -replace '\\', '/'
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D "data_dir=$dataDir" `
  -o variable_substitution=true `
  -f snowflake/03_put_files.sql
```

Uncomment the batch2 `PUT` line in `03_put_files.sql` before running, then in Snowsight:

```sql
-- Load only batch2 files
CALL MANUFACTURING360.RAW.SP_LOAD_RAW('batch2');

-- Check audit log for new run
SELECT * FROM MANUFACTURING360.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 10;
```

Then run `dbt build` to refresh all models and snapshots.

---

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|-------------|-----|
| `Object 'WH_MANUFACTURING360' does not exist` | Script 01 not yet run | Run script 01 first |
| `PUT` fails with file not found | Wrong `data_dir` path | Confirm `Datasets/generatedus/batch1/` exists in project root |
| COPY INTO loads 0 rows on re-run | File already in load history | Expected — Snowflake deduplicates by file name + ETag (64-day window) |
| `SP_LOAD_RAW` returns `COMPLETED WITH ERRORS` | A CSV column count mismatch or bad value | Query `AUDIT_LOG` for `error_message`; use `SELECT $SYSTEM$STREAM_HAS_DATA(...)` or the `COPY_HISTORY` view to inspect rejected rows |
| dbt snapshot fails: schema not found | Script 08 not run | Run `08_snapshots_schema.sql` before `dbt build` |
| Streamlit creation fails: insufficient privileges | Script 09 not run | Run `09_streamlit_app_schema.sql` before creating the app in Snowsight |
