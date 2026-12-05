# Manufacturing360 – End-to-End Manufacturing Analytics Pipeline

A data-engineering capstone that models, loads, transforms, tests, snapshots and visualises
manufacturing operations on **Snowflake + dbt + Python + Streamlit**.

Five source entities (**Products, Machines, Production Orders, Suppliers, Supplier Deliveries**) flow
from synthetic CSV files into Snowflake `RAW`, through dbt `STAGING` → `INTERMEDIATE` → `MARTS`
layers (plus SCD Type 2 `SNAPSHOTS`), and are served by a **Streamlit in Snowflake** dashboard.

> **Verification status.** All code was syntax-checked and compiled locally (`dbt parse` / `dbt compile`:
> 14 models, 2 snapshots, 101 tests, 5 sources; Streamlit `AppTest` with sample data; a full
> `--dry-run` of the simulation script). **Nothing has been executed against a live Snowflake account
> yet.** Row counts and "expected" outputs in the docs are derived from the generated CSV files.
> Treat your first live run as the real verification.

---

## Contents

1. [Business objectives and KPIs](#1-business-objectives-and-kpis)
2. [Architecture](#2-architecture)
3. [Repository structure](#3-repository-structure)
4. [Quickstart](#4-quickstart)
5. [End-to-end execution workflow](#5-end-to-end-execution-workflow)
6. [Testing and data quality](#6-testing-and-data-quality)
7. [Naming conventions](#7-naming-conventions)
8. [Security notes](#8-security-notes)
9. [Deliverables checklist (CapstoneD.pdf)](#9-deliverables-checklist-capstonedpdf)
10. [Known limitations](#10-known-limitations)
11. [Documentation index](#11-documentation-index)

---

## 1. Business objectives and KPIs

| Objective | KPIs | Where it is computed |
|-----------|------|----------------------|
| **Production efficiency** | Efficiency % (produced ÷ planned), yield %, defect rate % | `int_production_efficiency`, `fct_production_orders` |
| **Machine utilization and downtime** | Run hours, downtime hours, utilization %, maintenance-overdue / due-soon alerts | `int_machine_utilization`, `dim_machines` |
| **Inventory management** | `LOW_STOCK` / `OVERSTOCK` / `OK` flag, units to reorder, stock value, stock health score | `int_stock_status`, `dim_products` |
| **Supplier performance** | On-time delivery %, average delay days, lead-time variance, defect rate, score, rank, tier | `int_supplier_performance`, `dim_suppliers`, `fct_supplier_deliveries` |
| **Quality control** | Defect analysis by product and by machine / line | `fct_production_orders` joined to `dim_products` / `dim_machines` |

Formulas for every metric are in [`docs/data_dictionary.md`](docs/data_dictionary.md#7-metric-formulas-reference).
The summary:

| KPI | Formula |
|-----|---------|
| Efficiency % | `produced_quantity × 100 ÷ planned_quantity` |
| Yield % | `(produced − defective) × 100 ÷ produced` |
| Defect rate % | `defective_quantity × 100 ÷ produced_quantity` |
| Utilization % | `(scheduled hours − downtime hours) × 100 ÷ scheduled hours` |
| Units to reorder | `maximum_stock_level − stock_quantity` when `stock_quantity <= reorder_level`, else 0 |
| Delay days | `DATEDIFF('day', promised_date, actual_date)`; supplier KPIs floor it at 0 |
| On-time delivery % | `deliveries with actual_date <= promised_date × 100 ÷ total deliveries` |
| Supplier score | `0.5 × on-time % + 0.3 × (100 − min(defect % × 10, 100)) + 0.2 × (100 − min(avg delay × 10, 100))` |

The supplier score weights and the tier thresholds (`PREFERRED` ≥ 90, `STANDARD` ≥ 75, `AT_RISK` below)
are project choices; the brief does not define them.

---

## 2. Architecture

```mermaid
flowchart LR
    subgraph GEN[Data generation]
        PY["scripts/generate_datasets.py<br/>seed 42"]
        B1["batch1 CSVs<br/>baseline"]
        B2["batch2 CSVs<br/>refresh + SCD changes"]
        PY --> B1
        PY --> B2
    end

    subgraph SF["Snowflake - MANUFACTURING360 database, WH_MANUFACTURING360 warehouse"]
        STG[("STG_MANUFACTURING360<br/>internal stage + FF_CSV")]
        SP["SP_LOAD_RAW<br/>COPY INTO + error handling"]
        TSK["TSK_LOAD_RAW_DAILY<br/>daily 06:00 UTC"]
        RAW[("RAW<br/>5 tables + AUDIT_LOG")]
        STGL["STAGING<br/>stg_ views"]
        INT["INTERMEDIATE<br/>int_ views"]
        MART[("MARTS<br/>dim_ and fct_ tables")]
        SNAP[("SNAPSHOTS<br/>snap_products, snap_suppliers")]
        APP["APP<br/>Streamlit in Snowflake"]
        TSK --> SP
    end

    B1 -- "SnowSQL PUT" --> STG
    B2 -- "SnowSQL PUT" --> STG
    STG --> SP --> RAW
    RAW -- "dbt build" --> STGL --> INT --> MART
    STGL -- "dbt snapshot (SCD2)" --> SNAP
    MART --> APP
    MART -.-> BI[Optional BI tool]
```

| Layer | Schema | Built by | Materialization | Purpose |
|-------|--------|----------|-----------------|---------|
| Source files | – | `scripts/generate_datasets.py` | CSV | Repeatable synthetic datasets, two batches |
| RAW | `RAW` | `snowflake/02`–`05` | Tables (all `VARCHAR`) | Original CSV data loaded as-is, plus `_source_file`, `_loaded_at` |
| Staging | `STAGING` | dbt | Views | Typed, trimmed, standardised, de-duplicated (latest load wins) |
| Intermediate | `INTERMEDIATE` | dbt | Views | Business metrics and flags |
| Marts | `MARTS` | dbt | Tables | Final dimensions and facts for analytics |
| Snapshots | `SNAPSHOTS` | dbt | Tables (SCD Type 2) | History of product cost / category and supplier lead time / rating |
| App | `APP` | `snowflake/09` | Streamlit app | Dashboard hosting |

Snowflake objects: roles `ROLE_ENGINEER` (read/write) and `ROLE_ANALYST` (read-only on `MARTS` and
`SNAPSHOTS`); warehouse `WH_MANUFACTURING360` (X-Small, auto-suspend 60 s); file format `FF_CSV`; stage
`STG_MANUFACTURING360`; procedure `SP_LOAD_RAW`; task `TSK_LOAD_RAW_DAILY`; table `AUDIT_LOG`.

Data model details (ERD, conceptual / logical / physical models, grain, join paths) are in
[`docs/ERD.md`](docs/ERD.md).

---

## 3. Repository structure

```text
Manufacturing360_project/
├── README.md                              # this file
├── CapstoneD.pdf                          # project brief (requirements)
├── manufacturing360-project-plan.md       # sub-task plan and completion log
├── .python-version                        # 3.12
│
├── Datasets/
│   └── generatedus/
│       ├── batch1/                        # baseline: products 200, machines 100, suppliers 50,
│       │                                  #   production_orders 3,000, supplier_deliveries 1,650
│       └── batch2/                        # refresh: products 200 (38 changed), machines 100,
│                                          #   suppliers 50 (16 changed), orders 1,000, deliveries 550
│
├── scripts/
│   ├── generate_datasets.py               # repeatable data generator (seeded) + validation
│   └── run_pipeline_simulation.py         # automated batch1 → batch2 → SCD → time travel → monitoring
│
├── snowflake/                             # run in numerical order (see snowflake/README.md)
│   ├── 01_setup_roles_wh_db.sql           # roles, warehouse, database, schemas, grants
│   ├── 02_file_formats_stage_raw.sql      # FF_CSV, stage, RAW tables, AUDIT_LOG
│   ├── 03_put_files.sql                   # SnowSQL PUT of CSVs to the stage
│   ├── 04_copy_into_raw.sql               # first manual COPY INTO
│   ├── 05_sp_load_raw.sql                 # SP_LOAD_RAW stored procedure
│   ├── 06_time_travel_clone.sql           # Time Travel + zero-copy clone demo
│   ├── 07_task_and_monitoring.sql         # TSK_LOAD_RAW_DAILY + monitoring queries
│   ├── 08_snapshots_schema.sql            # SNAPSHOTS schema and grants
│   ├── 09_streamlit_app_schema.sql        # APP schema and grants
│   └── README.md                          # per-script playbook and verification checklist
│
├── dbt_manufacturing360/
│   ├── dbt_project.yml                    # layer schemas / materializations
│   ├── packages.yml                       # dbt_utils >=1.3.0,<2.0.0
│   ├── profiles.yml.example               # connection template (env-var based)
│   ├── .env.example                       # variable names only, no secrets
│   ├── models/
│   │   ├── staging/                       # sources.yml, stg_*.sql, stg_models.yml
│   │   ├── intermediate/                  # int_*.sql, int_models.yml
│   │   └── marts/                         # dim_*.sql, fct_*.sql, marts_models.yml
│   ├── snapshots/                         # snap_products.sql, snap_suppliers.sql, snapshots.yml
│   └── tests/                             # 4 custom business-rule tests
│
├── streamlit/
│   ├── streamlit_app.py                   # dashboard (Snowsight and local)
│   ├── environment.yml                    # Snowsight package list
│   └── README.md                          # deploy and troubleshooting guide
│
└── docs/
    ├── ERD.md                             # ERD, conceptual / logical / physical model, grain, joins
    ├── data_dictionary.md                 # every column in every layer + metric formulas
    └── pipeline_simulation_and_monitoring.md   # refresh simulation and monitoring runbook
```

Generated or local-only paths (**do not commit**): `.venv/`, `dbt_manufacturing360/target/`,
`dbt_manufacturing360/dbt_packages/`, `dbt_manufacturing360/logs/`, `dbt_manufacturing360/profiles.yml`,
`dbt_manufacturing360/.user.yml`, `.env`, `streamlit/.streamlit/secrets.toml`,
`scripts/.pipeline_simulation_state.json`.

> **No `.gitignore` is included.** The authoring tool refused to write one, so create it yourself before the first
> `git init` / commit, with one line per path above.

---

## 4. Quickstart

### 4.1 Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python **3.12** | Pinned in `.python-version` |
| [`uv`](https://docs.astral.sh/uv/) | Environment and package manager |
| Snowflake account | A trial account is enough. You need a user who can use `ACCOUNTADMIN` (or `SECURITYADMIN` + `SYSADMIN`) for the setup scripts |
| SnowSQL CLI | Needed **only** for the `PUT` upload (`snowflake/03`). [Install guide](https://docs.snowflake.com/en/user-guide/snowsql-install-config) |

### 4.2 Python environment (uv, Python 3.12)

```powershell
# from the project root
uv venv --python 3.12                       # creates .venv using the pinned version
.\.venv\Scripts\Activate.ps1

# dbt for Snowflake, the Snowflake connector (simulation script), and the dashboard libraries
uv pip install dbt-snowflake snowflake-connector-python streamlit pandas numpy
```

Install the latest stable releases and re-check them before a release: the project was built with
`dbt-core 1.12.8`, `dbt-snowflake 1.12.6`, `snowflake-connector-python 5.2.0`, `pandas 3.1.2`, `numpy 2.5.5`.
The dbt package `dbt_utils` is installed by `dbt deps` (step 4.4).

### 4.3 Generate the datasets

The CSVs are already in `Datasets/generatedus/`. To regenerate them (deterministic, seed 42) and validate
row counts, key uniqueness, foreign-key integrity, batch ID overlap and SCD deltas:

```powershell
python scripts/generate_datasets.py --batch all --validate
# options: --batch batch1|batch2|all   --output-dir <dir>   --seed <int>   --recreate-batch1
```

### 4.4 Snowflake setup

Run the scripts **in order**. Details, expected output and troubleshooting are in
[`snowflake/README.md`](snowflake/README.md).

| Step | Script | Tool | Role |
|------|--------|------|------|
| 1 | `01_setup_roles_wh_db.sql` | Snowsight | `ACCOUNTADMIN` |
| 2 | `02_file_formats_stage_raw.sql` | Snowsight | `ROLE_ENGINEER` |
| 3 | `03_put_files.sql` | **SnowSQL** | `ROLE_ENGINEER` |
| 4 | `04_copy_into_raw.sql` | Snowsight | `ROLE_ENGINEER` |
| 5 | `05_sp_load_raw.sql` | Snowsight | `ROLE_ENGINEER` |
| 6 | `06_time_travel_clone.sql` | Snowsight | `ROLE_ENGINEER` |
| 7 | `07_task_and_monitoring.sql` | Snowsight | `ACCOUNTADMIN` → `ROLE_ENGINEER` |
| 8 | `08_snapshots_schema.sql` | Snowsight | `SYSADMIN` / `SECURITYADMIN` |
| 9 | `09_streamlit_app_schema.sql` | Snowsight | `SYSADMIN` / `SECURITYADMIN` |

Upload batch 1 with SnowSQL (the password is read from an environment variable, never typed into the script):

```powershell
$env:SNOWSQL_PWD = Read-Host "Snowflake password" -MaskInput
$dataDir = (Resolve-Path "Datasets/generatedus").Path -replace '\\', '/'
snowsql -a <account_identifier> -u <username> -r ROLE_ENGINEER `
  -D "data_dir=$dataDir" -o variable_substitution=true -f snowflake/03_put_files.sql
```

Expected RAW counts after batch 1: `PRODUCTS` 200, `MACHINES` 100, `SUPPLIERS` 50,
`PRODUCTION_ORDERS` 3,000, `SUPPLIER_DELIVERIES` 1,650.

### 4.5 dbt setup

```powershell
cd dbt_manufacturing360

# credentials come from environment variables only (see .env.example)
$env:SNOWFLAKE_ACCOUNT  = "<account_identifier>"          # e.g. xy12345.eu-west-1
$env:SNOWFLAKE_USER     = "<username>"
$env:SNOWFLAKE_PASSWORD = Read-Host "Snowflake password" -MaskInput
# SSO instead of a password: remove `password` in profiles.yml and set `authenticator: externalbrowser`
$env:DBT_PROFILES_DIR   = "$PWD"

Copy-Item profiles.yml.example profiles.yml       # profiles.yml is git-ignored
dbt deps                                          # installs dbt_utils
dbt debug                                         # verify the connection
dbt build                                         # models + tests + snapshots, in dependency order
dbt docs generate                                 # catalog + manifest
dbt docs serve --host 127.0.0.1                   # browse the lineage graph locally
```

Run `snowflake/08_snapshots_schema.sql` **before** the first `dbt build`; dbt fails if `SNAPSHOTS` does not exist.

### 4.6 Streamlit deployment

Full steps and troubleshooting: [`streamlit/README.md`](streamlit/README.md).

**In Snowsight (Streamlit in Snowflake):**

1. Switch to `ROLE_ENGINEER`, open **Projects → Streamlit → + Streamlit App**.
2. Title `MANUFACTURING360_DASHBOARD`, location `MANUFACTURING360.APP`, warehouse `WH_MANUFACTURING360`.
3. Paste the contents of `streamlit/streamlit_app.py`; add `pandas` and `numpy` in **Packages** (or upload `environment.yml`).
4. Click **Run**. The caption should read `Data source: Snowflake MANUFACTURING360.MARTS`.
5. Share with analysts:

```sql
GRANT USAGE ON STREAMLIT MANUFACTURING360.APP.MANUFACTURING360_DASHBOARD TO ROLE ROLE_ANALYST;
```

**Locally (no Snowflake needed, sample data):**

```powershell
$env:MANUFACTURING360_USE_MOCK = "1"
streamlit run streamlit/streamlit_app.py --server.address 127.0.0.1
```

Dashboard tabs: **Production Efficiency**, **Machines & Maintenance**, **Inventory & Reorder**,
**Supplier Scorecard**. Sidebar filters: date range, product category, production line, machine, supplier.

---

## 5. End-to-end execution workflow

```mermaid
flowchart TD
    A["Step 1: Generate CSVs<br/>generate_datasets.py"] --> B["Step 2: Snowflake scripts 01-02<br/>roles, WH, DB, schemas, RAW tables"]
    B --> C["Step 3: Script 03<br/>PUT batch1 to stage"]
    C --> D["Step 4: Scripts 04-05<br/>COPY INTO RAW, SP_LOAD_RAW, AUDIT_LOG"]
    D --> E["Step 5: Scripts 08-09<br/>SNAPSHOTS and APP schemas"]
    E --> F["Step 6: dbt build<br/>staging, intermediate, marts, snapshots, tests"]
    F --> G["Step 7: Streamlit dashboard"]
    F --> H["Step 8: Batch 2 refresh<br/>PUT batch2, SP_LOAD_RAW batch2, dbt build"]
    H --> I["Step 9: Snapshot validation<br/>old vs new records"]
    I --> J["Step 10: Time Travel and zero-copy clone"]
    J --> K["Step 11: Task and credit monitoring<br/>scripts 06-07"]
```

### 5.1 Scripts 01–09 (infrastructure and first load)

Follow the table in [4.4](#44-snowflake-setup). In short: roles, warehouse, database and schemas (01) →
file format, stage, RAW tables, `AUDIT_LOG` (02) → `PUT` (03) → first `COPY INTO` (04) → `SP_LOAD_RAW` (05) →
Time Travel / clone demo (06) → task and monitoring (07) → `SNAPSHOTS` schema (08) → `APP` schema (09).

### 5.2 First dbt build (batch 1)

```powershell
cd dbt_manufacturing360
dbt build           # runs staging → intermediate → marts, tests and snapshots together
```

Review the test results before the marts are used. Failed tests are listed at the end of the run; to inspect one:
`dbt test --select <test_name> --store-failures`.

Expected after batch 1: `snap_products` 200 rows and `snap_suppliers` 50 rows, each with exactly one current row
per key (`dbt_valid_to IS NULL`).

### 5.3 Batch 2 refresh

```powershell
# 1. Upload batch 2: uncomment the batch2 PUT line in snowflake/03_put_files.sql, then re-run it with SnowSQL (see 4.4)
```

```sql
-- 2. Snowsight (ROLE_ENGINEER): load only the batch2 files and check the audit trail
CALL MANUFACTURING360.RAW.SP_LOAD_RAW('batch2');
SELECT table_name, file_name, rows_loaded, rows_rejected, status, load_time
FROM MANUFACTURING360.RAW.AUDIT_LOG ORDER BY load_time DESC LIMIT 10;
```

```powershell
# 3. Rebuild everything (new orders and deliveries, plus snapshot updates)
cd dbt_manufacturing360
dbt build
```

Expected after batch 2: RAW 400 / 200 / 100 / 4,000 / 2,200 rows (products / machines / suppliers / orders / deliveries);
`MARTS` 200 / 100 / 50 / 4,000 / 2,200 rows.

### 5.4 Snapshot validation (SCD Type 2)

```sql
-- Closed (historical) versions: expected 38 products and 16 suppliers
SELECT COUNT(*) FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS  WHERE dbt_valid_to IS NOT NULL;
SELECT COUNT(*) FROM MANUFACTURING360.SNAPSHOTS.SNAP_SUPPLIERS WHERE dbt_valid_to IS NOT NULL;

-- Old vs new version of one changed product
SELECT product_id, unit_cost, category, dbt_valid_from, dbt_valid_to
FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
WHERE product_id IN (SELECT product_id FROM MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
                     GROUP BY product_id HAVING COUNT(*) > 1)
ORDER BY product_id, dbt_valid_from;
```

Expected row totals: `SNAP_PRODUCTS` 200 → **238**, `SNAP_SUPPLIERS` 50 → **66**.

### 5.5 Time Travel and zero-copy clone

Run `snowflake/06_time_travel_clone.sql` statement by statement (not Run All):

* **Time Travel** – query `PRODUCTS` as it was before a bad `UPDATE` (`BEFORE (STATEMENT => …)`) and restore the value.
  Project use: undo a bad load or a faulty dbt run, and compare MARTS KPIs before and after a refresh.
* **Zero-copy clone** – `CREATE TABLE PRODUCTS_CLONE CLONE PRODUCTS`; changes to the clone do not touch the source.
  Project use: rehearse a batch refresh or a dbt change on a free copy, and keep a restore point before a risky backfill.

### 5.6 Task scheduling and monitoring

```sql
-- script 07 (grants run once as ACCOUNTADMIN)
EXECUTE TASK TSK_LOAD_RAW_DAILY;            -- manual test
ALTER TASK TSK_LOAD_RAW_DAILY RESUME;       -- enable the daily 06:00 UTC schedule
ALTER TASK TSK_LOAD_RAW_DAILY SUSPEND;      -- stop it when idle to save credits
```

Script 07 also contains the task history, audit trail, query history and `WAREHOUSE_METERING_HISTORY`
(credits used) queries.

The task only loads files into RAW. `dbt build` is run **after** each load from the command line, and its test
results are reviewed before the marts are published.

### 5.7 One-command automated simulation

[`scripts/run_pipeline_simulation.py`](scripts/run_pipeline_simulation.py) performs steps 5.2–5.6 and prints
PASS / FAIL checks with expected values computed from the CSVs. It exits with `0` when every check passes.

```powershell
$env:SNOWFLAKE_ACCOUNT = "<account_identifier>"; $env:SNOWFLAKE_USER = "<username>"
$env:SNOWFLAKE_PASSWORD = Read-Host "Snowflake password" -MaskInput
$env:DBT_PROFILES_DIR = "$PWD\dbt_manufacturing360"

python scripts/run_pipeline_simulation.py --dry-run --skip-dbt     # preview, no connection
python scripts/run_pipeline_simulation.py                          # batch1 → batch2 → time-travel → monitoring
python scripts/run_pipeline_simulation.py --phase verify-scd       # one phase only
python scripts/run_pipeline_simulation.py --phase reset --confirm-reset   # start over
```

Phases: `batch1`, `batch2`, `verify-scd`, `time-travel`, `monitoring`, `reset`, `all`. The manual playbook,
monitoring query templates, a screenshot checklist and troubleshooting are in
[`docs/pipeline_simulation_and_monitoring.md`](docs/pipeline_simulation_and_monitoring.md).

---

## 6. Testing and data quality

| Test type | Coverage |
|-----------|----------|
| `unique`, `not_null` | Every primary key in staging, intermediate, marts; required columns in staging |
| `relationships` | Fact → dimension FKs in MARTS; order → product / machine in INTERMEDIATE |
| `accepted_values` | Machine, order and delivery statuses; stock status; maintenance status; supplier tier |
| `dbt_utils.accepted_range` | Utilization 0–100, on-time % 0–100, units to reorder ≥ 0, health score 0–100, delay ≥ 0 |
| Custom business rules (`tests/`) | `defective_quantity <= produced_quantity`; `reorder_level <= maximum_stock_level`; `received >= 0` and `defective <= received` on deliveries; `start_time <= end_time` |

Totals: **101 tests** (97 generic + 4 singular), 14 models, 2 snapshots, 5 sources. All models and columns are
documented in the `*.yml` files; `dbt docs generate` builds the documentation site.

---

## 7. Naming conventions

| Object type | Prefix | Examples |
|-------------|--------|----------|
| Roles | `ROLE_` | `ROLE_ENGINEER`, `ROLE_ANALYST` |
| Warehouses | `WH_` | `WH_MANUFACTURING360` |
| File formats | `FF_` | `FF_CSV` |
| Stages | `STG_` | `STG_MANUFACTURING360` |
| Stored procedures | `SP_` | `SP_LOAD_RAW` |
| Tasks | `TSK_` | `TSK_LOAD_RAW_DAILY` |
| Audit table | `AUDIT_LOG` | `RAW.AUDIT_LOG` |
| dbt staging / intermediate | `stg_` / `int_` | `stg_products`, `int_stock_status` |
| dbt marts | `dim_` / `fct_` | `dim_machines`, `fct_supplier_deliveries` |
| dbt snapshots | `snap_` | `snap_products`, `snap_suppliers` |

---

## 8. Security notes

* **No secrets in the repository.** Credentials are read from environment variables (`SNOWFLAKE_*`, `SNOWSQL_PWD`);
  `profiles.yml`, `.env` and `streamlit/.streamlit/secrets.toml` must stay out of version control (add them to a
  `.gitignore`, see section 3). Prefer SSO (`authenticator: externalbrowser`) over passwords.
* **Least privilege.** `ROLE_ANALYST` is read-only on `MARTS` (and `SNAPSHOTS`) and reaches the dashboard through
  `USAGE` on the Streamlit app only; `ROLE_ENGINEER` owns the pipeline objects.
* **Cost control.** The warehouse is X-Small with a 60-second auto-suspend; suspend `TSK_LOAD_RAW_DAILY` when not in use.
* **Injection safety.** The `STAGE_PATH` argument of `SP_LOAD_RAW` is validated against `[A-Za-z0-9_/]*` before use.
* **Local services bind to `127.0.0.1`** (Streamlit and `dbt docs serve`).

---

## 9. Deliverables checklist (CapstoneD.pdf)

### 9.1 Section 8 – Project deliverables

| # | Deliverable (CapstoneD.pdf) | Status | Location |
|---|------------------------------|:------:|----------|
| 1 | **Datasets** – Products, Machines, Production Orders, Suppliers, Supplier Deliveries, with the generating script | Done | `Datasets/generatedus/batch1`, `batch2`; `scripts/generate_datasets.py` |
| 2 | **Snowflake scripts** – roles and grants, warehouse, database, schemas, file formats, stages, tables, stored procedures, audit table, tasks | Done | `snowflake/01`–`09`, `snowflake/README.md` |
| 3 | **dbt project** – staging, intermediate, marts, snapshots, tests, sources, packages | Done | `dbt_manufacturing360/` |
| 4 | **Dashboards** – Streamlit in Snowflake with key KPIs and interactive filters | Done (built, not yet deployed live) | `streamlit/` |
| 5 | **Documentation** – ERD, project structure, data dictionary, README | Done | `docs/ERD.md`, `docs/data_dictionary.md`, this README |

### 9.2 Requirement-by-requirement traceability

| CapstoneD.pdf § | Requirement | Status | Evidence |
|:---:|-------------|:------:|----------|
| 1 | Domain: Products and Inventory, Machines, Production Orders, Suppliers, Supplier Deliveries | Done | [§1](#1-business-objectives-and-kpis), `docs/ERD.md` |
| 1 | Metrics: efficiency, yield, defect rate; utilization, downtime, maintenance alerts; low / overstock, units to reorder; on-time %, lead-time variance, supplier defect rate; defect analysis by product and machine | Done | `int_*` models, `docs/data_dictionary.md` §7 |
| 2 | Five entities with the listed attributes | Done | `docs/ERD.md` §2.1, `docs/data_dictionary.md` §2 |
| 2 | ERD with relationships and dependencies | Done | `docs/ERD.md` §2 (Mermaid) |
| 2 | Primary and foreign keys for joins | Done | `docs/ERD.md` §5, §7 |
| 3 | Source datasets as CSV (synthetic) | Done | `Datasets/generatedus/` |
| 3 | Repeatable method; second batch for the refresh | Done | `generate_datasets.py --batch all` |
| 3 | Profile files before loading (counts, nulls, duplicates, ranges) | Partly | `generate_datasets.py --validate` checks row counts, PK uniqueness, FK integrity, batch ID overlap and SCD deltas. Null and value-range profiling is not scripted; dbt `not_null` and `accepted_range` tests cover it after loading |
| 3 | Realistic distributions: varied utilization, overdue maintenance, low / over stock, 10–20 % late deliveries with weak suppliers, defect rates varying by machine and supplier | Done (partly verified) | Generator design per Sub-Task 2; only the figures below were re-measured here (weak-supplier and per-machine defect patterns were not re-checked). Measured on the files: late deliveries 13.2 % (batch 1) and 16.2 % (batch 2); batch 1 has 24 low-stock and 20 overstock products |
| 4 | Database `MANUFACTURING360` with `RAW`, `STAGING`, `INTERMEDIATE`, `MARTS` | Done | `snowflake/01` (plus `SNAPSHOTS`, `APP`) |
| 4 | Naming conventions `ROLE_`, `WH_`, `FF_`, `STG_`, `SP_`, `TSK_`, `AUDIT_LOG` | Done | [§7](#7-naming-conventions) |
| 4 | File formats, stage, `COPY INTO` into RAW | Done | `snowflake/02`–`04` |
| 4 | Snowflake Scripting stored procedure with error handling and audit (table, file, rows loaded, rows rejected, status, load time) | Done | `snowflake/05_sp_load_raw.sql`, `RAW.AUDIT_LOG` |
| 4 | X-Small warehouse with auto-suspend; at least two roles (engineering read/write, analyst read-only on MARTS) | Done | `snowflake/01` |
| 4 | Time Travel query and zero-copy clone, with project usage notes | Done | `snowflake/06`, [§5.5](#55-time-travel-and-zero-copy-clone) |
| 5 | dbt project with `dbt_utils`; folders per layer; `sources.yml` on RAW | Done | `dbt_manufacturing360/` |
| 5 | Layer-prefixed model names | Done | [§7](#7-naming-conventions) |
| 5 | Staging: types, casing, nulls, duplicates, status values | Done | `models/staging/` |
| 5 | Intermediate: `int_production_efficiency`, `int_machine_utilization`, `int_stock_status`, `int_supplier_performance` | Done | `models/intermediate/` |
| 5 | Marts: `dim_products`, `dim_machines`, `dim_suppliers`, `fct_production_orders`, `fct_supplier_deliveries` | Done | `models/marts/` |
| 5 | Snapshots: products (cost, category), suppliers (lead time, rating) | Done | `snapshots/` |
| 5 | Tests: `unique`, `not_null`, `relationships`, `accepted_values` + at least two custom business rules | Done (4 custom) | `*.yml`, `tests/` |
| 5 | Document models and columns; generate dbt docs | Done (docs generated with `dbt docs generate` once connected) | `*.yml`, [§4.5](#45-dbt-setup) |
| 6 | Streamlit in Snowflake reading from MARTS | Done (built; deploy per §4.6) | `streamlit/streamlit_app.py` |
| 6 | Pages: production efficiency, machine utilization, inventory and stock alerts, supplier performance | Done (4 tabs) | `streamlit/` |
| 6 | Filters: date range, product category, line / machine, supplier | Done | `streamlit/` |
| 6 | Optional: Power BI | **Not done** (optional) | – |
| 7 | Scheduled refresh with a Task calling the load procedure | Done | `snowflake/07_task_and_monitoring.sql` |
| 7 | `dbt build` after each load; review test results before publishing | Done | [§5.2](#52-first-dbt-build-batch-1), [§5.6](#56-task-scheduling-and-monitoring) |
| 7 | Second batch (new orders and deliveries, cost and rating changes); show snapshots captured the changes | Done | [§5.3](#53-batch-2-refresh), [§5.4](#54-snapshot-validation-scd-type-2) |
| 7 | Monitor: task history, query history, warehouse credits | Done | `snowflake/07`, `docs/pipeline_simulation_and_monitoring.md` |

"Done" means the artifact exists and was validated locally. Live-account runs and screenshots are a final
manual step (see the screenshot checklist in `docs/pipeline_simulation_and_monitoring.md`).

---

## 10. Known limitations

* **Not yet run on a live Snowflake account.** SQL, dbt models, the Streamlit app and the simulation script were
  validated by parsing / compiling / dry-run only.
* **Run-date-dependent metrics.** `is_maintenance_overdue` and `maintenance_status` use `CURRENT_DATE()` at dbt run time
  and the generated dates are fixed, so the number of overdue machines depends on when you run `dbt build`
  (checked on 2026-12-04: 99 of the 100 batch-1 machines would be overdue, so the "overdue" alert is not very selective).
* **PowerShell 7.** `Read-Host -MaskInput` in the examples needs PowerShell 7+; on Windows PowerShell 5.1 use
  `Read-Host -AsSecureString` as in `snowflake/README.md`.
* **No `.gitignore`** is included (the authoring tool refused to write one); create it before committing.
* **Snowflake does not enforce PK / FK constraints** on standard tables; integrity is enforced by dbt tests.
* **Batch semantics.** RAW is append-only (one row per batch per key); staging keeps the latest load per key.
* **Scoring weights and tier thresholds** are project choices, not part of the brief.
* **Power BI** (optional in the brief) is not included.
* `pyproject.toml` is not provided; dependencies are installed with `uv pip install` (see §4.2).

---

## 11. Documentation index

| Document | Content |
|----------|---------|
| [`docs/ERD.md`](docs/ERD.md) | ERD, conceptual / logical / physical models, grain, join paths, lineage |
| [`docs/data_dictionary.md`](docs/data_dictionary.md) | Columns, types, nullability, lineage and formulas for RAW, STAGING, INTERMEDIATE, MARTS, SNAPSHOTS |
| [`docs/pipeline_simulation_and_monitoring.md`](docs/pipeline_simulation_and_monitoring.md) | Batch 2 refresh, SCD check, Time Travel, clone, task and credit monitoring |
| [`snowflake/README.md`](snowflake/README.md) | Script-by-script Snowflake playbook |
| [`streamlit/README.md`](streamlit/README.md) | Dashboard deployment and troubleshooting |
| [`manufacturing360-project-plan.md`](manufacturing360-project-plan.md) | Sub-task plan and completion log |
