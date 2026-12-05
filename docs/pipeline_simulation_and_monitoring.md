# Pipeline Simulation & Monitoring Playbook (Sub-Task 8)

End-to-end runbook for the Manufacturing360 refresh simulation: Batch 1 baseline, Batch 2
incremental refresh, SCD Type 2 verification, Time Travel, zero-copy clone, Snowflake Task and
warehouse credit monitoring.

Everything here can be run in two ways:

| Mode | How | Use it when |
|------|-----|-------------|
| **Automated** | `scripts/run_pipeline_simulation.py` | You want one command that loads, builds and checks every number |
| **Manual** | SnowSQL / Snowsight / dbt commands in this document | You want to demonstrate or screenshot each step |

> **Status note.** The commands and SQL below were written against the project's scripts and
> generated data. The script's syntax and a full `--dry-run` were checked locally, but nothing has
> been executed against a live Snowflake account yet. The "expected output" blocks are derived from
> the CSV files (counts, the changed products and suppliers) or are illustrative (timestamps,
> query ids, credits). Treat the first live run as the real verification.

---

## 1. Prerequisites

| Item | Check |
|------|-------|
| Snowflake objects from `snowflake/01` to `09` exist (roles, warehouse, 6 schemas, stage, RAW tables, `SP_LOAD_RAW`, `TSK_LOAD_RAW_DAILY`) | See `snowflake/README.md` verification checklist |
| Datasets generated | `Datasets/generatedus/batch1/` and `batch2/` each hold 5 CSVs (`python scripts/generate_datasets.py`) |
| dbt project configured | `dbt_manufacturing360/profiles.yml` from `profiles.yml.example`, `dbt deps` done |
| Python env | `.venv` (Python 3.12) with `dbt-snowflake` and `snowflake-connector-python` |
| Role | `ROLE_ENGINEER` (task grants from `07_task_and_monitoring.sql` applied once as `ACCOUNTADMIN`) |

Credentials come from environment variables only (never commit them):

```powershell
# From the project root. Prompt for the password instead of typing it into history.
$env:SNOWFLAKE_ACCOUNT  = "<account_identifier>"        # e.g. xy12345.eu-west-1
$env:SNOWFLAKE_USER     = "<username>"
$env:SNOWFLAKE_PASSWORD = Read-Host "Snowflake password" -MaskInput
# SSO instead of a password:
# $env:SNOWFLAKE_AUTHENTICATOR = "externalbrowser"

$env:DBT_PROFILES_DIR = "$PWD\dbt_manufacturing360"
.\.venv\Scripts\Activate.ps1
```

---

## 2. Automated run

```powershell
# Preview every SQL / dbt step without connecting
python scripts/run_pipeline_simulation.py --dry-run --skip-dbt

# Full simulation: batch1 -> batch2 -> time-travel -> monitoring
python scripts/run_pipeline_simulation.py

# One phase at a time
python scripts/run_pipeline_simulation.py --phase batch1
python scripts/run_pipeline_simulation.py --phase batch2
python scripts/run_pipeline_simulation.py --phase verify-scd
python scripts/run_pipeline_simulation.py --phase time-travel
python scripts/run_pipeline_simulation.py --phase monitoring

# Start over (truncates RAW + AUDIT_LOG, clears batch1/batch2 stage files, drops snapshot tables)
python scripts/run_pipeline_simulation.py --phase reset --confirm-reset
```

| Phase | What it does | Checks (PASS / FAIL) |
|-------|--------------|----------------------|
| `batch1` | `PUT` batch 1 CSVs, `CALL SP_LOAD_RAW('batch1')`, `dbt build`, SCD baseline | RAW and MARTS row counts, 1 current row per key, no closed rows |
| `batch2` | Records timestamps, `PUT` batch 2, `CALL SP_LOAD_RAW('batch2')`, `dbt build`, SCD verification with old vs new rows | Cumulative RAW counts, MARTS counts, closed snapshot rows, no gaps or overlaps |
| `verify-scd` | Re-runs only the SCD verification | Snapshot totals, current/closed rows, version continuity |
| `time-travel` | Before/after Batch 2 queries, accident and recovery on a clone, zero-copy clone demo | Row counts before Batch 2, bad value recovered, source untouched by clone |
| `monitoring` | `EXECUTE TASK`, `TASK_HISTORY`, audit trail, query history, credits | Manual task run `SUCCEEDED` |

The script exits with code `0` when all checks pass and `1` otherwise, and prints a `SUMMARY`
listing each failed check. Expected values are computed from the CSV files, so they stay correct
if you regenerate the data. The `batch2` phase stores its timestamps in
`scripts/.pipeline_simulation_state.json` (used by `time-travel`; this file contains no secrets).

Options: `--skip-dbt` (dbt was already run elsewhere), `--dry-run`, `--confirm-reset`.

---

## 3. Manual playbook

### Step 1 - Batch 1 baseline

```powershell
# Upload (SnowSQL, as in snowflake/README.md Script 03)
$dataDir = (Resolve-Path "Datasets/generatedus").Path -replace '\\', '/'
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D "data_dir=$dataDir" -o variable_substitution=true -f snowflake/03_put_files.sql
```

```sql
CALL MANUFACTURING360.RAW.SP_LOAD_RAW('batch1');
```

If you already ran `snowflake/04_copy_into_raw.sql`, every table logs `SKIPPED` (no new files).
That is correct: Snowflake does not load the same file twice.

```powershell
cd dbt_manufacturing360
dbt deps
dbt build        # staging + intermediate + marts + snapshots + all tests
```

**Expected:** RAW and MARTS counts

| Table | RAW | MARTS |
|-------|-----|-------|
| PRODUCTS / `DIM_PRODUCTS` | 200 | 200 |
| MACHINES / `DIM_MACHINES` | 100 | 100 |
| SUPPLIERS / `DIM_SUPPLIERS` | 50 | 50 |
| PRODUCTION_ORDERS / `FCT_PRODUCTION_ORDERS` | 3,000 | 3,000 |
| SUPPLIER_DELIVERIES / `FCT_SUPPLIER_DELIVERIES` | 1,650 | 1,650 |

```sql
SELECT 'SNAP_PRODUCTS' AS snapshot, COUNT(*) AS total_rows,
       COUNT_IF(dbt_valid_to IS NULL) AS current_rows FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
UNION ALL
SELECT 'SNAP_SUPPLIERS', COUNT(*), COUNT_IF(dbt_valid_to IS NULL) FROM MANUFACTURING360.SNAPSHOTS.SNAP_SUPPLIERS;
```

| snapshot | total_rows | current_rows |
|----------|-----------:|-------------:|
| SNAP_PRODUCTS | 200 | 200 |
| SNAP_SUPPLIERS | 50 | 50 |

### Step 2 - Batch 2 incremental refresh

Batch 2 holds 1,000 new production orders, 550 new deliveries, and re-delivers all products,
machines and suppliers. 38 products changed `unit_cost` and 16 suppliers changed
`contracted_lead_time_days` or `rating`.

```powershell
# Edit snowflake/03_put_files.sql: un-comment the batch2 PUT line, then re-run it
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D "data_dir=$dataDir" -o variable_substitution=true -f snowflake/03_put_files.sql
```

```sql
LIST @MANUFACTURING360.RAW.STG_MANUFACTURING360/batch2/;   -- 5 files

-- Note the time: needed for the Time Travel comparison in Step 4
SELECT CURRENT_TIMESTAMP() AS before_batch2_load;

CALL MANUFACTURING360.RAW.SP_LOAD_RAW('batch2');
```

Expected return value (run id differs):

```
COMPLETED | run_id=<uuid> | files_loaded=5 | problems=0
```

```sql
SELECT table_name, file_name, rows_loaded, rows_rejected, status
FROM MANUFACTURING360.RAW.AUDIT_LOG
WHERE run_id = '<run_id from the CALL>' ORDER BY table_name;
```

| table_name | file_name (as reported by COPY_HISTORY, ends with) | rows_loaded | rows_rejected | status |
|------------|------------------------------------------------------|------------:|--------------:|--------|
| MANUFACTURING360.RAW.MACHINES | batch2/machines.csv | 100 | 0 | SUCCESS |
| MANUFACTURING360.RAW.PRODUCTION_ORDERS | batch2/production_orders.csv | 1000 | 0 | SUCCESS |
| MANUFACTURING360.RAW.PRODUCTS | batch2/products.csv | 200 | 0 | SUCCESS |
| MANUFACTURING360.RAW.SUPPLIER_DELIVERIES | batch2/supplier_deliveries.csv | 550 | 0 | SUCCESS |
| MANUFACTURING360.RAW.SUPPLIERS | batch2/suppliers.csv | 50 | 0 | SUCCESS |

```powershell
cd dbt_manufacturing360
dbt build        # incremental refresh: staging dedup picks batch2 rows, snapshots close changed rows
```

**Expected:** RAW is cumulative (400 / 200 / 100 / 4,000 / 2,200); staging deduplicates on the
primary key, so dimensions stay at 200 / 100 / 50 and facts grow to 4,000 and 2,200.

### Step 3 - Verify SCD Type 2 (old vs new records)

Snapshots use the `check` strategy: when a tracked column differs, dbt closes the old row (sets
`dbt_valid_to`) and inserts a new current row whose `dbt_valid_from` equals the old row's
`dbt_valid_to`.

**Row summary** (`SNAP_PRODUCTS` tracks `unit_cost`, `category`; `SNAP_SUPPLIERS` tracks
`contracted_lead_time_days`, `rating`):

```sql
SELECT 'SNAP_PRODUCTS' AS snapshot, COUNT(*) AS total_rows,
       COUNT_IF(dbt_valid_to IS NULL) AS current_rows,
       COUNT_IF(dbt_valid_to IS NOT NULL) AS closed_rows
FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
UNION ALL
SELECT 'SNAP_SUPPLIERS', COUNT(*), COUNT_IF(dbt_valid_to IS NULL), COUNT_IF(dbt_valid_to IS NOT NULL)
FROM MANUFACTURING360.SNAPSHOTS.SNAP_SUPPLIERS;
```

| snapshot | total_rows | current_rows | closed_rows |
|----------|-----------:|-------------:|------------:|
| SNAP_PRODUCTS | 238 | 200 | 38 |
| SNAP_SUPPLIERS | 66 | 50 | 16 |

**Products: old vs new**

```sql
SELECT o.product_id,
       o.unit_cost AS old_unit_cost, n.unit_cost AS new_unit_cost,
       o.dbt_valid_from AS old_valid_from, o.dbt_valid_to AS old_valid_to,
       n.dbt_valid_from AS new_valid_from, n.dbt_valid_to AS new_valid_to
FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS o
JOIN MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS n
  ON o.product_id = n.product_id AND n.dbt_valid_to IS NULL
WHERE o.dbt_valid_to IS NOT NULL
ORDER BY o.product_id LIMIT 5;
```

| product_id | old_unit_cost | new_unit_cost | old_valid_from | old_valid_to | new_valid_from | new_valid_to |
|------------|--------------:|--------------:|----------------|--------------|----------------|--------------|
| P0001 | 79.36 | 107.14 | T1 (batch 1 build) | T2 (batch 2 build) | T2 | NULL |
| P0002 | 22.42 | 24.21 | T1 | T2 | T2 | NULL |
| P0008 | 74.11 | 70.40 | T1 | T2 | T2 | NULL |

**Suppliers: old vs new**

```sql
SELECT o.supplier_id,
       o.rating AS old_rating, n.rating AS new_rating,
       o.contracted_lead_time_days AS old_lead_days, n.contracted_lead_time_days AS new_lead_days,
       o.dbt_valid_from AS old_valid_from, o.dbt_valid_to AS old_valid_to,
       n.dbt_valid_from AS new_valid_from, n.dbt_valid_to AS new_valid_to
FROM MANUFACTURING360.SNAPSHOTS.SNAP_SUPPLIERS o
JOIN MANUFACTURING360.SNAPSHOTS.SNAP_SUPPLIERS n
  ON o.supplier_id = n.supplier_id AND n.dbt_valid_to IS NULL
WHERE o.dbt_valid_to IS NOT NULL
ORDER BY o.supplier_id LIMIT 5;
```

| supplier_id | old_rating | new_rating | old_lead_days | new_lead_days | valid_to / valid_from |
|-------------|-----------:|-----------:|--------------:|--------------:|-----------------------|
| SUP003 | 3.8 | 4.1 | 30 | 27 | old `dbt_valid_to` = new `dbt_valid_from` = T2 |
| SUP005 | 4.9 | 5.0 | 25 | 29 | same |
| SUP008 | 2.1 | 2.8 | 20 | 17 | same |

**Integrity checks** - each query must return `0`:

```sql
-- every key has exactly one current row
SELECT COUNT(*) FROM (
  SELECT product_id FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
  GROUP BY product_id HAVING COUNT_IF(dbt_valid_to IS NULL) <> 1);

-- no gap or overlap between consecutive versions
SELECT COUNT(*) FROM (
  SELECT dbt_valid_to,
         LEAD(dbt_valid_from) OVER (PARTITION BY product_id ORDER BY dbt_valid_from) AS next_from
  FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS)
WHERE dbt_valid_to IS NOT NULL AND dbt_valid_to <> next_from;
```

(Repeat with `supplier_id` / `SNAP_SUPPLIERS`.)

**Full history of one record** (what an analyst sees):

```sql
SELECT product_id, unit_cost, dbt_valid_from, dbt_valid_to,
       IFF(dbt_valid_to IS NULL, 'CURRENT', 'HISTORICAL') AS record_state
FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
WHERE product_id = 'P0001' ORDER BY dbt_valid_from;
```

### Step 4 - Time Travel and zero-copy clone

Default Time Travel retention is 1 day (Standard edition), so run this within a day of Batch 2.

**A. Compare before and after Batch 2**

```sql
-- Use the timestamps captured in Step 2 (or AT(OFFSET => -60*30) for "30 minutes ago")
SELECT 'before batch 2' AS point_in_time, COUNT(*) AS rows
FROM MANUFACTURING360.RAW.PRODUCTS AT (TIMESTAMP => '<before_batch2_load>'::TIMESTAMP_LTZ)
UNION ALL
SELECT 'now', COUNT(*) FROM MANUFACTURING360.RAW.PRODUCTS;
```

| point_in_time | rows |
|---------------|-----:|
| before batch 2 | 200 |
| now | 400 |

Run the same pattern on `SNAPSHOTS.SNAP_PRODUCTS` using a timestamp taken just before the
Batch 2 `dbt build`: 200 rows before, 238 now.

**B. Accident and recovery** (full script: `snowflake/06_time_travel_clone.sql`; the automated run
does it on a throw-away clone so `RAW.PRODUCTS` is never modified)

```sql
USE ROLE ROLE_ENGINEER; USE WAREHOUSE WH_MANUFACTURING360; USE SCHEMA MANUFACTURING360.RAW;

CREATE OR REPLACE TABLE PRODUCTS_TT_DEMO CLONE PRODUCTS;
UPDATE PRODUCTS_TT_DEMO SET unit_cost = '0.01' WHERE product_id = 'P0001';   -- the accident
SET bad_query_id = LAST_QUERY_ID();

SELECT product_id, unit_cost, _source_file FROM PRODUCTS_TT_DEMO
  BEFORE (STATEMENT => $bad_query_id) WHERE product_id = 'P0001';   -- original values

UPDATE PRODUCTS_TT_DEMO d SET unit_cost = h.unit_cost
FROM (SELECT product_id, _source_file, unit_cost FROM PRODUCTS_TT_DEMO BEFORE (STATEMENT => $bad_query_id)) h
WHERE d.product_id = h.product_id AND d._source_file = h._source_file AND d.product_id = 'P0001';
```

| Stage | P0001 `unit_cost` (batch1 row / batch2 row) |
|-------|---------------------------------------------|
| Original | 79.36 / 107.14 |
| After the accident | 0.01 / 0.01 |
| `BEFORE (STATEMENT => ...)` | 79.36 / 107.14 |
| After recovery | 79.36 / 107.14 |

**C. Zero-copy clone**

```sql
CREATE OR REPLACE TABLE PRODUCTS_CLONE CLONE PRODUCTS;           -- instant, no extra storage yet
SELECT (SELECT COUNT(*) FROM PRODUCTS) AS source_rows, (SELECT COUNT(*) FROM PRODUCTS_CLONE) AS clone_rows;

UPDATE PRODUCTS_CLONE SET unit_cost = '999' WHERE product_id = 'P0002';
SELECT 'source' AS tbl, unit_cost FROM PRODUCTS WHERE product_id = 'P0002'
UNION ALL SELECT 'clone', unit_cost FROM PRODUCTS_CLONE WHERE product_id = 'P0002';

DROP TABLE IF EXISTS PRODUCTS_TT_DEMO;
DROP TABLE IF EXISTS PRODUCTS_CLONE;
```

Expected: `source_rows = clone_rows = 400`; the source keeps its original `unit_cost`
values (22.42 and 24.21 for P0002), while the clone shows `999`.

Clone the whole database as a safe test copy before risky dbt changes:
`CREATE DATABASE MANUFACTURING360_DEV CLONE MANUFACTURING360;` (drop it afterwards).

### Step 5 - Task scheduling and monitoring

Task `TSK_LOAD_RAW_DAILY` calls `SP_LOAD_RAW()` daily at 06:00 UTC and is created `SUSPENDED`.
Full script: `snowflake/07_task_and_monitoring.sql`.

```sql
USE ROLE ROLE_ENGINEER; USE WAREHOUSE WH_MANUFACTURING360;

SHOW TASKS LIKE 'TSK_LOAD_RAW_DAILY' IN SCHEMA MANUFACTURING360.RAW;   -- state = suspended
EXECUTE TASK MANUFACTURING360.RAW.TSK_LOAD_RAW_DAILY;                  -- manual test run

SELECT name, state, scheduled_time, completed_time, error_message
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => 'TSK_LOAD_RAW_DAILY'))
ORDER BY scheduled_time DESC LIMIT 10;
```

| name | state | error_message |
|------|-------|---------------|
| TSK_LOAD_RAW_DAILY | SUCCEEDED | NULL |

Because batch 1 and batch 2 are already loaded, this run logs `SKIPPED` rows in `AUDIT_LOG`
(no new files), which proves the load is idempotent.

```sql
ALTER TASK MANUFACTURING360.RAW.TSK_LOAD_RAW_DAILY RESUME;    -- enable the daily schedule
ALTER TASK MANUFACTURING360.RAW.TSK_LOAD_RAW_DAILY SUSPEND;   -- stop it when not needed
```

> The task only loads RAW data. dbt is not scheduled by Snowflake in this project; run
> `dbt build` after new files arrive (or from your own scheduler).

---

## 4. Monitoring query templates

Run as `ROLE_ENGINEER`. These are the screenshot-ready queries for the project report.

**4.1 Load audit trail**

```sql
SELECT run_id, table_name, file_name, rows_loaded, rows_rejected, status, error_message, load_time
FROM MANUFACTURING360.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 50;

SELECT status, COUNT(*) AS audit_rows, SUM(rows_loaded) AS rows_loaded
FROM MANUFACTURING360.RAW.AUDIT_LOG GROUP BY status ORDER BY status;
```

Expected statuses after the full simulation: `SUCCESS` (10 rows: 5 tables x 2 batches, from
`SP_LOAD_RAW`; fewer if batch 1 was seeded by script 04, which does not write to the audit log)
and `SKIPPED` for later runs with no new files.

**4.2 Query history on the project warehouse** (dbt sets `query_tag = dbt_manufacturing360`)

```sql
SELECT query_tag, COUNT(*) AS queries, ROUND(SUM(total_elapsed_time)/1000, 1) AS elapsed_s,
       COUNT_IF(execution_status <> 'SUCCESS') AS not_success
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.QUERY_HISTORY_BY_WAREHOUSE(
       WAREHOUSE_NAME => 'WH_MANUFACTURING360',
       END_TIME_RANGE_START => DATEADD('hour', -24, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000))
GROUP BY query_tag ORDER BY queries DESC;

SELECT query_id, LEFT(query_text, 70) AS query_text, ROUND(total_elapsed_time/1000, 1) AS seconds
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.QUERY_HISTORY_BY_WAREHOUSE(
       WAREHOUSE_NAME => 'WH_MANUFACTURING360',
       END_TIME_RANGE_START => DATEADD('hour', -24, CURRENT_TIMESTAMP()), RESULT_LIMIT => 10000))
ORDER BY total_elapsed_time DESC LIMIT 5;
```

**4.3 Warehouse credit consumption**

```sql
-- No latency, last 7 days only
SELECT TO_DATE(start_time) AS day,
       ROUND(SUM(credits_used_compute), 4) AS compute_credits,
       ROUND(SUM(credits_used_cloud_services), 4) AS cloud_services_credits,
       ROUND(SUM(credits_used), 4) AS total_credits
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.WAREHOUSE_METERING_HISTORY(
       DATE_RANGE_START => DATEADD('day', -7, CURRENT_TIMESTAMP()),
       WAREHOUSE_NAME => 'WH_MANUFACTURING360'))
GROUP BY 1 ORDER BY 1 DESC;

-- Long history, up to ~3 hours latency (needs IMPORTED PRIVILEGES on SNOWFLAKE, granted in script 07)
SELECT TO_DATE(start_time) AS day, ROUND(SUM(credits_used), 4) AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE warehouse_name = 'WH_MANUFACTURING360'
GROUP BY 1 ORDER BY 1 DESC LIMIT 14;
```

Expected magnitude: `WH_MANUFACTURING360` is X-Small (1 credit/hour, billed per second after
a 60-second minimum on each resume) with `AUTO_SUSPEND = 60`. The whole simulation (two loads,
two `dbt build` runs and the checks) typically uses a fraction of one credit, and an idle
warehouse uses none.

**4.4 Task failures and storage of Time Travel history**

```sql
SELECT name, state, error_message, scheduled_time
FROM TABLE(MANUFACTURING360.INFORMATION_SCHEMA.TASK_HISTORY(TASK_NAME => 'TSK_LOAD_RAW_DAILY'))
WHERE state <> 'SUCCEEDED' ORDER BY scheduled_time DESC LIMIT 20;

SELECT table_schema, table_name, ROUND(active_bytes/1024/1024, 2) AS active_mb,
       ROUND(time_travel_bytes/1024/1024, 2) AS time_travel_mb,
       ROUND(failsafe_bytes/1024/1024, 2) AS failsafe_mb
FROM MANUFACTURING360.INFORMATION_SCHEMA.TABLE_STORAGE_METRICS
WHERE table_schema IN ('RAW', 'MARTS', 'SNAPSHOTS') AND NOT deleted ORDER BY active_bytes DESC;
```

**4.5 Optional guard rail: resource monitor** (`ACCOUNTADMIN`)

```sql
CREATE RESOURCE MONITOR RM_MANUFACTURING360 WITH CREDIT_QUOTA = 5
  TRIGGERS ON 80 PERCENT DO NOTIFY ON 100 PERCENT DO SUSPEND;
ALTER WAREHOUSE WH_MANUFACTURING360 SET RESOURCE_MONITOR = RM_MANUFACTURING360;
```

### Screenshot checklist for the report

| # | Where | Capture |
|---|-------|---------|
| 1 | Terminal | `run_pipeline_simulation.py` `SUMMARY` with "All checks passed" |
| 2 | Snowsight worksheet | `AUDIT_LOG` after the Batch 2 load (Step 2) |
| 3 | Terminal | `dbt build` result for Batch 2 (all models, snapshots and tests green) |
| 4 | Snowsight worksheet | Snapshot row summary and old-vs-new tables (Step 3) |
| 5 | Snowsight worksheet | Time Travel `BEFORE (STATEMENT => ...)` result and clone comparison (Step 4) |
| 6 | Snowsight > Monitoring > Tasks | `TSK_LOAD_RAW_DAILY` run history |
| 7 | Snowsight > Admin > Cost Management (or query 4.3) | Warehouse credits |

---

## 5. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Missing environment variable(s)` | Credentials not set | Set `SNOWFLAKE_ACCOUNT` / `SNOWFLAKE_USER` and password or authenticator |
| `SP_LOAD_RAW` returns `COMPLETED WITH ERRORS` | Bad CSV or missing stage files | Query `AUDIT_LOG.error_message`; confirm `LIST @...STG_MANUFACTURING360/batch2/` shows 5 files |
| Batch 2 audit rows all `SKIPPED` | Batch 2 already loaded (64-day load history) | Expected on a re-run; use `--phase reset --confirm-reset` to start over |
| RAW count check fails (e.g. 400 expected, 200 found) | Batch 2 files not uploaded | Re-run the batch2 `PUT` (script does this automatically) |
| Snapshot closed-row check fails | `dbt build` was run before batch 2 was loaded, or twice on batch 1 | Re-run `dbt snapshot` after the load; use `reset` to rebuild from scratch |
| `dbt snapshot` fails: schema not found | Script 08 not run | Run `snowflake/08_snapshots_schema.sql` |
| Time Travel: `Time travel data is not available` | Older than the retention window (1 day) or table created after the timestamp | Use a more recent timestamp; run the simulation again |
| `EXECUTE TASK` privilege error | Grants from script 07 missing | Run the `ACCOUNTADMIN` block of `07_task_and_monitoring.sql` |
| `ACCOUNT_USAGE` query is empty or denied | Up to ~3 h latency, or no imported privileges | Use the `INFORMATION_SCHEMA` credit query (4.3) and apply the grant |
| `reset` leaves `dbt build` failing on snapshots | Snapshot tables dropped | Normal: the next `dbt build` recreates them |
