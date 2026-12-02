# Manufacturing360 Data Engineering Project

An end-to-end manufacturing analytics pipeline on Snowflake: synthetic data, a RAW load with audit logging, dbt transformations, and a Streamlit dashboard.

**Status:** Phase 1 (data and Snowflake) is done. dbt, the dashboard and the refresh simulation are still to do.

## Business objectives
- Production efficiency: planned vs produced, yield, defect rate
- Machine utilization and downtime, with maintenance-due alerts
- Inventory: low stock, overstock, units to reorder
- Supplier performance: on-time %, lead-time variance, defect rate
- Quality control: defects by product and machine

## Architecture

```mermaid
flowchart LR
    GEN[generate_data.py] --> CSV[CSV files]
    CSV -->|SnowSQL PUT| STG["@STG_MANUFACTURING360"]
    STG -->|"SP_LOAD_RAW (COPY INTO)"| RAW
    RAW --> STAGING --> INTERMEDIATE --> MARTS
    MARTS --> APP[Streamlit in Snowflake]
    TSK[TSK_LOAD_RAW_DAILY] -.-> STG
```

Schemas in `MANUFACTURING360`: `RAW` (as loaded), `STAGING` (cleaned), `INTERMEDIATE` (metrics), `MARTS` (dims and facts). The last three are built by dbt in the next phase.

## Project structure

```
Manufacturing360_project/
├── Datasets/
│   ├── igenerated/batch1/        generated data, initial load
│   ├── igenerated/batch2/        generated data, refresh simulation
│   └── *.csv                     original source files (not used by the pipeline)
├── scripts/
│   ├── generate_data.py          repeatable synthetic data generator
│   └── profile_data.py           data profiler and realism checks
├── snowflake/
│   ├── 01_setup_roles_wh_db.sql  roles, warehouse, database, schemas, grants
│   ├── 02_file_formats_stage_raw.sql  FF_CSV, stage, RAW tables, AUDIT_LOG
│   ├── 03_put_files.sql          upload files (SnowSQL)
│   ├── 04_copy_into_raw.sql      first COPY INTO load
│   ├── 05_sp_load_raw.sql        SP_LOAD_RAW stored procedure
│   ├── 06_time_travel_clone.sql  Time Travel and zero-copy clone demo
│   └── 07_task_and_monitoring.sql  TSK_LOAD_RAW_DAILY and monitoring queries
├── docs/
│   ├── data_model.md             ERD, keys, join paths, metrics
│   ├── data_dictionary.md        column-level dictionary
│   ├── data_profile_report_batch1.md / _batch2.md
│   └── phase1_snowflake_summary.md  what was built and why
├── dbt/                          (next phase)
└── streamlit/                    (next phase)
```

## Quick start

Prerequisites: Python 3.12, SnowSQL, a Snowflake trial account. The `.venv` contains dbt-core and dbt-snowflake.

```powershell
# 1. Generate and profile the data
python scripts/generate_data.py --out Datasets/igenerated --seed 42
python scripts/profile_data.py --dir Datasets/igenerated/batch1

# 2. In Snowsight, run snowflake/01 and then 02

# 3. Upload the files (set the password in the session only; never write it into a file)
$env:SNOWSQL_PWD = Read-Host "Snowflake password"
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D data_dir="$((Resolve-Path Datasets/igenerated).Path -replace '\\','/')" `
  -o variable_substitution=true -f snowflake/03_put_files.sql

# 4. In Snowsight, run snowflake/04 to 07
```

Expected batch 1 row counts in RAW: products 240, machines 30, suppliers 50, production_orders 10,011, supplier_deliveries 3,000.

## Snowflake objects

| Type | Name |
|---|---|
| Database | `MANUFACTURING360` |
| Warehouse | `WH_MANUFACTURING360` (X-Small, auto-suspend 60 s) |
| Roles | `ROLE_ENGINEER` (read/write), `ROLE_ANALYST` (read-only on MARTS) |
| File format | `FF_CSV` |
| Stage | `STG_MANUFACTURING360` |
| Procedure | `SP_LOAD_RAW` |
| Task | `TSK_LOAD_RAW_DAILY` |
| Audit table | `AUDIT_LOG` |

## Security
- No credentials in files. SnowSQL reads `SNOWSQL_PWD` from the session. dbt will read credentials from environment variables.
- `.gitignore` excludes `profiles.yml`, `.env`, key files, `.venv` and dbt artifacts.
- Analysts get read-only access to MARTS. Stored-procedure input is validated before it is used in dynamic SQL.

## Documentation
- [Data model and ERD](docs/data_model.md)
- [Data dictionary](docs/data_dictionary.md)
- [Phase 1 summary](docs/phase1_snowflake_summary.md)
- [Profile report, batch 1](docs/data_profile_report_batch1.md)
- [Profile report, batch 2](docs/data_profile_report_batch2.md)
