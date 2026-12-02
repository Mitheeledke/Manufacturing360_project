# Manufacturing360 – Phase 1 Summary: Data and Snowflake

Status: data generated and profiled, Snowflake foundation built, batch 1 loaded into RAW.
Not started: dbt, Streamlit dashboard, batch 2 simulation, final README.

## 1. What was built

| # | Deliverable | File | Status |
|---|---|---|---|
| 1 | Synthetic data generator (repeatable, seeded) | `scripts/generate_data.py` | Done |
| 2 | Data profiler (nulls, duplicates, ranges, keys, realism) | `scripts/profile_data.py` | Done |
| 3 | Data model, ERD, keys, metric definitions | `docs/data_model.md` | Done |
| 4 | Profile reports | `docs/data_profile_report_batch1.md`, `docs/data_profile_report_batch2.md` | Done |
| 5 | Roles, warehouse, database, schemas, grants | `snowflake/01_setup_roles_wh_db.sql` | Run |
| 6 | File format, stage, RAW tables, AUDIT_LOG | `snowflake/02_file_formats_stage_raw.sql` | Run |
| 7 | Upload CSVs to stage (SnowSQL `PUT`) | `snowflake/03_put_files.sql` | Run |
| 8 | `COPY INTO` batch 1 into RAW | `snowflake/04_copy_into_raw.sql` | Run |
| 9 | Load stored procedure with audit logging | `snowflake/05_sp_load_raw.sql` | Written, to run |
| 10 | Time Travel and zero-copy clone demo | `snowflake/06_time_travel_clone.sql` | Written, to run |
| 11 | Daily task and monitoring queries | `snowflake/07_task_and_monitoring.sql` | Written, to run |

## 2. Data

- **Method:** `python scripts/generate_data.py --out Datasets/igenerated --seed 42`. The same seed gives identical files. Batch 2 comes from the same run.
- **Column names:** `capacity_units_per_hour` and `reorder_level` replace the originals. Dates are ISO.

| Dataset | Batch 1 rows | Batch 2 rows |
|---|---|---|
| products | 240 | 240 (18 unit-cost changes, 4 category changes) |
| machines | 30 | none |
| suppliers | 50 | 50 (8 rating changes, 3 lead-time changes) |
| production_orders | 10,011 (Mar–Oct 2026) | 1,159 (Nov 2026) |
| supplier_deliveries | 3,000 | 375 |

### Realism results (batch 1)

| Requirement | Result |
|---|---|
| Utilization varies by machine / line | machines 10–72%, lines 24–54% |
| Downtime | average per order 6–94 min by machine |
| Maintenance overdue | 6 of 30 machines |
| Low stock / overstock | 40 and 26 of 240 products |
| Late deliveries | 13.0%; 5 weak suppliers (SUP8, SUP9, SUP13, SUP32, SUP45) |
| Defect rate differs | machines 0.8–9.8%, suppliers 0.6–8.8% |

Both batches pass all profiler checks: 0 duplicate keys, 0 orphan foreign keys, and quantity and date rules respected.

## 3. Snowflake architecture

```mermaid
flowchart LR
    CSV[Local CSV files] -->|SnowSQL PUT| STG["@STG_MANUFACTURING360<br/>batch1/ batch2/"]
    STG -->|"COPY INTO via SP_LOAD_RAW"| RAW[RAW tables, all VARCHAR]
    TSK[TSK_LOAD_RAW_DAILY] -.->|calls| SP[SP_LOAD_RAW]
    SP --> RAW
    SP --> AUD[RAW.AUDIT_LOG]
    RAW --> STGS[STAGING]
    STGS --> INT[INTERMEDIATE]
    INT --> MARTS[MARTS]
    style STGS stroke-dasharray: 5 5
    style INT stroke-dasharray: 5 5
    style MARTS stroke-dasharray: 5 5
```

The dashed layers are built by dbt in the next phase.

### Objects

| Type | Name | Notes |
|---|---|---|
| Database | `MANUFACTURING360` | schemas `RAW`, `STAGING`, `INTERMEDIATE`, `MARTS` |
| Warehouse | `WH_MANUFACTURING360` | X-Small, auto-suspend 60 s, auto-resume |
| Roles | `ROLE_ENGINEER` | read/write on all schemas |
| | `ROLE_ANALYST` | read-only on `MARTS` |
| File format | `RAW.FF_CSV` | comma-delimited, 1 header row, empty string becomes NULL |
| Stage | `RAW.STG_MANUFACTURING360` | internal; sub-folders `batch1/`, `batch2/` |
| RAW tables | `PRODUCTS`, `MACHINES`, `SUPPLIERS`, `PRODUCTION_ORDERS`, `SUPPLIER_DELIVERIES` | all columns VARCHAR plus `_source_file`, `_loaded_at` |
| Audit | `RAW.AUDIT_LOG` | table, file, rows loaded, rows rejected, status, load time |
| Procedure | `RAW.SP_LOAD_RAW(stage_path)` | loads new files, per-table error handling, writes audit rows |
| Task | `RAW.TSK_LOAD_RAW_DAILY` | daily at 06:00 UTC; created suspended |

### Design decisions

- **RAW is all VARCHAR.** It holds the data as-is. A bad value cannot fail the load, and dbt staging does the type casting.
- **Safe re-runs.** `COPY INTO` skips files it has already loaded. A scheduled run with nothing new logs `SKIPPED`.
- **Error isolation.** `ON_ERROR = CONTINUE` skips bad rows and counts them as `rows_rejected`. A failing table is logged `FAILED` and the others still load.
- **Input validation.** The stage-path argument is checked against `[A-Za-z0-9_/]*` before use in dynamic SQL, so it can't be used for injection.
- **Least privilege.** Analysts can only read `MARTS`. Credentials are never stored in files. SnowSQL reads the password from `SNOWSQL_PWD`, and `.gitignore` excludes `profiles.yml`, `.env` and keys.

### Time Travel and zero-copy clone

These are demonstrated in `06_time_travel_clone.sql`.

- **Time Travel:** query a table `BEFORE (STATEMENT => ...)` a bad change. Use it to recover from a faulty load or dbt run, and to compare MARTS before and after a refresh.
- **Zero-copy clone:** create an instant copy that costs no extra storage until it changes. Use it to test dbt changes and the batch 2 refresh safely, and as a restore point before risky backfills.

## 4. How to reproduce

```powershell
# 1. Generate and profile data
python scripts/generate_data.py --out Datasets/igenerated --seed 42
python scripts/profile_data.py --dir Datasets/igenerated/batch1

# 2. Snowsight: run snowflake/01 and 02, in order
# 3. SnowSQL: upload files
$env:SNOWSQL_PWD = Read-Host "Snowflake password"
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D data_dir="$((Resolve-Path Datasets/igenerated).Path -replace '\\','/')" `
  -o variable_substitution=true -f snowflake/03_put_files.sql
# 4. Snowsight: run snowflake/04, then 05, 06 and 07
```

## 5. Remaining work

| Phase | Work |
|---|---|
| Snowflake | Run `05`, `06` and `07`; resume the task |
| dbt | sources, `stg_*`, `int_*`, `dim_*`/`fct_*`, snapshots, tests (two custom), docs |
| Dashboard | Streamlit in Snowflake, 4 pages with filters |
| Refresh simulation | Upload batch 2, run `SP_LOAD_RAW`, `dbt build`, show the snapshots changed |
| Final docs | README, data dictionary, final ERD and project structure |
