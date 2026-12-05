# Manufacturing360 End-to-End Data Engineering Project Plan

> **Plan status: all 9 sub-tasks completed.** Remaining manual steps are outside the repository: run the pipeline on a live Snowflake account, deploy the Streamlit app, capture the screenshots listed in `docs/pipeline_simulation_and_monitoring.md`, and create a `.gitignore`.

## Top-Level Overview
The Manufacturing360 project is an end-to-end data engineering analytics pipeline built on Snowflake, dbt, Python, and Streamlit. It models, ingests, transforms, tests, snapshots, and visualizes manufacturing operations across five core domains: Products & Inventory, Machines, Production Orders, Suppliers, and Supplier Deliveries.

The architecture comprises:
- **Raw Storage & Orchestration:** Snowflake stage `@STG_MANUFACTURING360`, RAW schema tables, and stored procedure `SP_LOAD_RAW()` with audit logging and Snowflake scheduled tasks.
- **ELT & Data Modeling (dbt):** Layered dbt transformations with Staging (`stg_`), Intermediate (`int_`), Dimension (`dim_`), and Fact (`fct_`) models, alongside slowly changing dimension snapshots (`snap_`) and comprehensive data testing.
- **Analytics & BI:** Streamlit in Snowflake dashboard embedded in the `APP` schema delivering executive and operational KPIs.
- **Verification & Automation:** Simulated incremental refresh with Batch 2 data, verifying snapshot SCD Type 2 tracking, Time Travel recovery, zero-copy cloning, and warehouse cost monitoring.

---

## Sub-Tasks

### Sub-Task 1: Environment & Project Scaffolding
- **Intent:** Configure Python 3.12 virtual environment using `uv`, install `dbt-snowflake` and project dependencies, and initialize the dbt project structure.
- **Expected Outcomes:** A clean, reproducible Python 3.12 environment with `dbt-snowflake` working, `dbt_project.yml`, `profiles.yml` template, and `packages.yml` (`dbt_utils`) configured.
- **Todo List:**
  1. Pin Python 3.12 using `.python-version` and configure `pyproject.toml` with `uv`.
  2. Initialize dbt project folder `dbt_manufacturing360` with `dbt_project.yml` targeting database `MANUFACTURING360`.
  3. Create `packages.yml` referencing `dbt-labs/dbt_utils` and install packages via `dbt deps`.
  4. Create `profiles.yml.example` and documentation for Snowflake connection.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:57), Snowflake connection parameters (`WH_MANUFACTURING360`, `ROLE_ENGINEER`, `MANUFACTURING360`).
- **Status:** `[x] completed` (dbt project in `dbt_manufacturing360/`; `dbt deps` installed dbt_utils 1.4.2; `dbt parse` verified. Note: `pyproject.toml` was not created, since the existing `.venv` already has Python 3.12 and dbt-snowflake 1.12.6. The tooling blocked writing `.gitignore`, so add `.env`, `profiles.yml`, `target/`, `dbt_packages/` and `logs/` to it manually.)

---

### Sub-Task 2: Data Generation & Batch 2 Refresh Dataset Creation
- **Intent:** Establish a repeatable Python script to generate synthetic datasets for Batch 1 (baseline) and Batch 2 (delta/update for SCD and pipeline simulation) adhering to realistic manufacturing business logic.
- **Expected Outcomes:** `scripts/generate_datasets.py` that generates all 5 entities (`products.csv`, `machines.csv`, `suppliers.csv`, `production_orders.csv`, `supplier_deliveries.csv`) for both `batch1` and `batch2` with realistic anomalies (overdue maintenance, late deliveries, stock alerts, cost/rating shifts).
- **Todo List:**
  1. Create `scripts/generate_datasets.py` with reproducible seeds and realistic statistical distributions.
  2. Generate `Datasets/generatedus/batch2/` containing incremental production orders, new supplier deliveries, and updated product costs & supplier ratings.
  3. Validate row counts, primary key uniqueness, foreign key integrity, and column schemas against `Datasets/generatedus/batch1/`.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:25), [Datasets/generatedus/batch1/products.csv](Datasets/generatedus/batch1/products.csv:1).
- **Status:** `[x] completed` (`scripts/generate_datasets.py` implemented and verified; Batch 1 and Batch 2 generated in `Datasets/generatedus/` with 100% PK uniqueness, 100% FK integrity, 0 ID collision across transactions, and verified SCD Type 2 shifts for 38 products and 16 suppliers.)

---

### Sub-Task 3: Snowflake Infrastructure & Raw Ingestion Verification
- **Intent:** Review, validate, and execute Snowflake database objects, RBAC, stages, RAW tables, and stored procedure ingestion.
- **Expected Outcomes:** Fully deployed Snowflake environment with `ROLE_ENGINEER`, `ROLE_ANALYST`, `WH_MANUFACTURING360`, schemas (`RAW`, `STAGING`, `INTERMEDIATE`, `MARTS`, `SNAPSHOTS`, `APP`), `@STG_MANUFACTURING360`, and verified `SP_LOAD_RAW()` procedure logging to `AUDIT_LOG`.
- **Todo List:**
  1. Validate SQL scripts in `snowflake/` ([01_setup_roles_wh_db.sql](snowflake/01_setup_roles_wh_db.sql:1) to [09_streamlit_app_schema.sql](snowflake/09_streamlit_app_schema.sql:1)).
  2. Verify PUT/Upload commands and verify raw table schemas in `RAW`.
  3. Verify `SP_LOAD_RAW()` loads CSV files with `COPY INTO` and populates `AUDIT_LOG`.
- **Relevant Context:** [snowflake/01_setup_roles_wh_db.sql](snowflake/01_setup_roles_wh_db.sql:1), [snowflake/02_file_formats_stage_raw.sql](snowflake/02_file_formats_stage_raw.sql:1), [snowflake/05_sp_load_raw.sql](snowflake/05_sp_load_raw.sql:1).
- **Status:** `[x] completed` (All 9 SQL scripts audited and verified against CapstoneD.pdf requirements and CSV column schemas. Three bugs fixed: (1) `03_put_files.sql` — typo `Datasets/igenerated` corrected to `Datasets/generatedus`; (2) `04_copy_into_raw.sql` — expected row-count comment corrected to `200 / 100 / 50 / 3000 / 1650` matching actual generated data; (3) `05_sp_load_raw.sql` — `COPY_HISTORY` call fixed: `TABLE_NAME` now passes the unqualified table name `rec.tbl_name` instead of the fully-qualified `full_name`, and column `row_parsed` corrected to `rows_parsed`. All 5 RAW table column definitions verified to match CSV headers exactly. `snowflake/README.md` execution playbook created with per-script instructions, role/tool matrix, full verification checklist, and batch-2 refresh guide.)

---

### Sub-Task 4: dbt Sources & Staging Layer Implementation
- **Intent:** Define RAW sources in dbt and build clean, standardized staging models for all 5 entities with proper type casting, renaming, and null handling.
- **Expected Outcomes:** `models/staging/sources.yml` and staging models (`stg_products.sql`, `stg_machines.sql`, `stg_suppliers.sql`, `stg_production_orders.sql`, `stg_supplier_deliveries.sql`) that compile and run cleanly.
- **Todo List:**
  1. Define `sources.yml` mapping to `MANUFACTURING360.RAW` tables.
  2. Implement `stg_products.sql`: cast types (unit cost to numeric, stock quantities to integer), trim strings, standardize category names.
  3. Implement `stg_machines.sql`: cast dates, capacities, maintenance intervals, standardize status.
  4. Implement `stg_suppliers.sql`: cast lead times, ratings to numeric, standardize country names.
  5. Implement `stg_production_orders.sql`: cast timestamps, quantities, calculate durations, standardize order statuses.
  6. Implement `stg_supplier_deliveries.sql`: cast dates, ordered/received/defective counts, standardize delivery statuses.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:63), [snowflake/02_file_formats_stage_raw.sql](snowflake/02_file_formats_stage_raw.sql:34).
- **Status:** `[x] completed` (Created `models/staging/sources.yml` (source `raw` → `MANUFACTURING360.RAW`, 5 tables), the 5 `stg_` models and `models/staging/stg_models.yml` (column docs plus `unique`, `not_null` and `accepted_values` tests, 48 tests in total). All models use `try_cast` and trim/collapse whitespace. Every model deduplicates on its primary key by latest `_loaded_at`, since batch 2 re-delivers rows. Status columns are title-cased and `accepted_values` checks them. Countries and categories are title-cased, but machine type and supplier material category are not, to avoid mangling "CNC" and "and". Verified with `dbt parse` and `dbt compile --no-populate-cache` using placeholder credentials: 5 models, 48 tests and 5 sources compile, exit 0. A plain `dbt compile` needs a real Snowflake login, so run `dbt run -s staging` and `dbt test -s staging` once real credentials are set. Note: the `dbt_project.yml` unused-path warnings go away as the later layers are added.)

---

### Sub-Task 5: dbt Intermediate & Marts Layer Transformations
- **Intent:** Build business logic calculations in intermediate models and deliver star-schema dimension and fact tables in the MARTS layer.
- **Expected Outcomes:** Fully functional intermediate models (`int_production_efficiency.sql`, `int_machine_utilization.sql`, `int_stock_status.sql`, `int_supplier_performance.sql`) and marts models (`dim_products.sql`, `dim_machines.sql`, `dim_suppliers.sql`, `fct_production_orders.sql`, `fct_supplier_deliveries.sql`).
- **Todo List:**
  1. Implement `int_production_efficiency.sql`: calculate planned vs produced units, production efficiency %, yield %, defect rate per order.
  2. Implement `int_machine_utilization.sql`: calculate operating hours, downtime hours, utilization %, and `is_maintenance_overdue` flag.
  3. Implement `int_stock_status.sql`: evaluate stock levels (`LOW_STOCK`, `OVERSTOCK`, `OK`) and calculate `units_to_reorder`.
  4. Implement `int_supplier_performance.sql`: calculate on-time delivery %, average lead time variance (delay in days), defect rate, and performance rating/rank.
  5. Implement `dim_products.sql`, `dim_machines.sql`, `dim_suppliers.sql` joining staging and intermediate insights.
  6. Implement `fct_production_orders.sql` and `fct_supplier_deliveries.sql` with enriched metrics and surrogate/foreign keys.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:66-78).
- **Status:** `[x] completed` (Created 4 `int_` views in `models/intermediate/` plus `int_models.yml`, and 3 `dim_` and 2 `fct_` tables in `models/marts/` plus `marts_models.yml`. Intermediate logic: efficiency % = produced / planned, yield % = (produced − defective) / produced, defect rate % = defective / produced, `duration_hours` from start/end time. Machine utilization = (scheduled hours − downtime) / scheduled hours, and `is_maintenance_overdue` = last maintenance + interval < today. Stock status is `LOW_STOCK` when stock ≤ reorder level and `OVERSTOCK` when stock > maximum level, otherwise `OK`. `units_to_reorder` refills a LOW_STOCK product to its maximum level, and `stock_health_score` runs 0–100. Supplier on-time % counts `actual_date <= promised_date`, with delay days floored at 0 and defect rate based on received units. Performance score is 50% on-time, 30% quality and 20% punctuality; the rank is a dense rank and the tier is `PREFERRED` (≥ 90), `STANDARD` (≥ 75) or `AT_RISK`. Division uses `dbt_utils.safe_divide`. Facts carry FKs to the dims, covered by `relationships` tests, and every PK has `unique` and `not_null`. Verified with `dbt parse` and `dbt compile --no-populate-cache` using placeholder credentials: 14 models and 97 tests compile, exit 0. The SQL has not been run against Snowflake. Run `dbt run -s intermediate marts` and `dbt test -s intermediate marts` once real credentials are set. Note: tier thresholds and score weights are my own choices, since the brief doesn't define them.)

---

### Sub-Task 6: Slowly Changing Dimensions (Snapshots) & dbt Testing
- **Intent:** Track historical dimension changes (SCD Type 2) and enforce data quality and business rule constraints across all models.
- **Expected Outcomes:** Snapshots `snap_products.sql` and `snap_suppliers.sql` configured in schema `SNAPSHOTS`, generic dbt tests (`unique`, `not_null`, `relationships`, `accepted_values`), and at least two custom singular/generic business rule tests.
- **Todo List:**
  1. Create `snapshots/snap_products.sql` targeting `unit_cost` and `category` changes using timestamp/check strategy.
  2. Create `snapshots/snap_suppliers.sql` targeting `contracted_lead_time_days` and `rating` changes.
  3. Configure schema tests in `models/schema.yml` for all staging, intermediate, and marts models.
  4. Write custom business rule tests (e.g. `assert_defective_le_produced.sql`, `assert_actual_date_valid.sql`).
  5. Run `dbt test` and generate dbt documentation (`dbt docs generate`).
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:79-85), [snowflake/08_snapshots_schema.sql](snowflake/08_snapshots_schema.sql:1).
- **Status:** `[x] completed` (Created SCD Type 2 snapshots `snapshots/snap_products.sql` (tracking `unit_cost`, `category` with check strategy) and `snapshots/snap_suppliers.sql` (tracking `contracted_lead_time_days`, `rating` with check strategy) configured for `SNAPSHOTS` schema, documented in `snapshots/snapshots.yml`. Implemented 4 custom singular business rule tests in `tests/`: `assert_defective_le_produced.sql` (defective_quantity <= produced_quantity), `assert_reorder_le_max_stock.sql` (reorder_level <= maximum_stock_level), `assert_delivery_quantities_valid.sql` (received_quantity >= 0 and defective_quantity <= received_quantity), and `assert_production_order_dates_valid.sql` (start_time <= end_time). Verified with `dbt compile --no-populate-cache --profiles-dir .`: 14 models, 2 snapshots, 101 tests (97 generic + 4 singular), and 5 sources compile cleanly with exit 0.)

---

### Sub-Task 7: Streamlit in Snowflake Analytics Dashboard
- **Intent:** Build an interactive multi-page Streamlit application deployed inside Snowflake (`MANUFACTURING360.APP`) querying the `MARTS` schema.
- **Expected Outcomes:** `streamlit/app.py` and modular visual components providing executive KPI summaries, production efficiency trends, machine utilization & downtime alerts, inventory reorder recommendations, and supplier performance metrics with interactive filters.
- **Todo List:**
  1. Build multi-tab / multi-page Streamlit dashboard in `streamlit/app.py`.
  2. Implement global sidebar filters: Date Range, Product Category, Production Line / Machine, Supplier.
  3. Implement Page 1: Production Efficiency & Yield Analytics (efficiency %, defect rate by machine/product).
  4. Implement Page 2: Machine Utilization & Maintenance Alerts (downtime breakdown, maintenance overdue list).
  5. Implement Page 3: Inventory & Stock Alerts (low-stock warning cards, overstock items, reorder quantity planner).
  6. Implement Page 4: Supplier Scorecards (on-time delivery %, delay distribution, supplier defect leaderboard).
  7. Prepare Snowflake deployment script for Streamlit in Snowsight.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:86-95), [snowflake/09_streamlit_app_schema.sql](snowflake/09_streamlit_app_schema.sql:1).
- **Status:** `[x] completed` (Created `streamlit/streamlit_app.py` (the plan said `app.py`; renamed to the Snowsight default `streamlit_app.py`), `streamlit/environment.yml` and `streamlit/README.md`. The app reads `MANUFACTURING360.MARTS` (`DIM_PRODUCTS`, `DIM_MACHINES`, `DIM_SUPPLIERS`, `FCT_PRODUCTION_ORDERS`, `FCT_SUPPLIER_DELIVERIES`) through the active Snowpark session in Snowsight, or `st.connection("snowflake")` locally, and falls back to deterministic sample data when Snowflake is unreachable or `MANUFACTURING360_USE_MOCK=1`. Sidebar filters: date range, product category, production line, machine, supplier. Four tabs, built as tabs rather than separate pages: Production Efficiency (planned vs produced, efficiency/yield/defect trends by line and machine), Machines & Maintenance (utilization, run vs downtime, overdue/due-soon badges with day countdowns), Inventory & Reorder (low-stock/overstock cards, inventory value, units-to-reorder table) and Supplier Scorecard (on-time %, delay and lead-time variance, defect rate, tier ranking). KPIs are recomputed on the filtered data with the same formulas as the dbt marts, so the supplier score and tier reuse my own weights and thresholds from Sub-Task 5. Verified: `py_compile` passes, and Streamlit `AppTest` runs with sample data, with category/line and supplier filters, and with the Snowflake-unavailable fallback all gave 0 exceptions, 4 tabs, 21 metrics and 5 tables. Not tested against a live Snowflake account, because the marts have not been run there yet; the `environment.yml` and Snowsight steps follow Snowflake's documented conventions but are untested. A local run with a default `~/.snowflake/connections.toml` using browser SSO waits for login, so set `MANUFACTURING360_USE_MOCK=1` to skip it. No `.gitignore` exists, so add `.streamlit/secrets.toml` to it if you use local secrets.)

---

### Sub-Task 8: End-to-End Automation, Refresh Simulation & Monitoring
- **Intent:** Simulate a real-world pipeline update with Batch 2 data, demonstrate dbt snapshot SCD Type 2 history capture, test Snowflake Tasks, Time Travel, zero-copy cloning, and query/cost monitoring.
- **Expected Outcomes:** Successful pipeline execution of Batch 2 via `SP_LOAD_RAW('batch2')`, verified SCD records in `SNAPSHOTS`, and documented outputs for Time Travel, zero-copy clone, and task monitoring.
- **Todo List:**
  1. Ingest Batch 2 CSVs into stage `@STG_MANUFACTURING360/batch2/` and trigger `SP_LOAD_RAW('batch2')`.
  2. Execute `dbt build` to process new orders and update snapshots; verify `dbt_valid_to` is populated for changed products/suppliers.
  3. Execute Time Travel and Zero-Copy Clone verification scripts from [snowflake/06_time_travel_clone.sql](snowflake/06_time_travel_clone.sql:1).
  4. Validate Task execution and warehouse credit consumption via [snowflake/07_task_and_monitoring.sql](snowflake/07_task_and_monitoring.sql:1).
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:96-105).
- **Status:** `[x] completed` (Created `scripts/run_pipeline_simulation.py` (phases `batch1`, `batch2`, `verify-scd`, `time-travel`, `monitoring`, `reset`, `all`; options `--dry-run`, `--skip-dbt`, `--confirm-reset`) and `docs/pipeline_simulation_and_monitoring.md` (automated and manual playbook, CLI commands, expected outputs, monitoring query templates, screenshot checklist, troubleshooting). The script does the stage `PUT`, `CALL SP_LOAD_RAW('batchN')` and `dbt build` for each batch, then runs PASS/FAIL checks with expected values computed from the CSVs: cumulative RAW counts (400 / 200 / 100 / 4,000 / 2,200 after batch 2), deduplicated MARTS counts, `SNAP_PRODUCTS` 200 to 238 rows (38 closed) and `SNAP_SUPPLIERS` 50 to 66 rows (16 closed), one current row per key, and no gaps or overlaps between `dbt_valid_to` and `dbt_valid_from`. It prints old-vs-new records, runs Time Travel (before/after Batch 2, accident and recovery on a throw-away clone of `RAW.PRODUCTS`) and a zero-copy clone demo, then runs `EXECUTE TASK TSK_LOAD_RAW_DAILY`, task history, audit trail, query history and warehouse credits (`INFORMATION_SCHEMA` and `ACCOUNT_USAGE`). Credentials come from `SNOWFLAKE_*` environment variables. Also fixed `snowflake/06_time_travel_clone.sql`: product ids `P1` / `P2` do not exist (the data uses `P0001` / `P0002`), and the recovery `UPDATE` now joins on `_source_file` too, because RAW holds one row per batch for each product. Verified: `py_compile` passes, a full `--dry-run` of every phase prints the expected SQL and counts, and the missing-credentials error path and the `reset` confirmation guard both work. Not run against a live Snowflake account, so the "expected output" tables in the playbook are derived from the CSVs or illustrative (timestamps, query ids, credits), and the task-history, credit and Time Travel SQL has not been executed. The `batch2` phase writes `scripts/.pipeline_simulation_state.json` (timestamps only, no secrets); git-ignore it. Time Travel retention is 1 day on Standard edition, so run the `time-travel` phase within a day of Batch 2.)

---

### Sub-Task 9: Comprehensive Project Documentation & Deliverables Packaging
- **Intent:** Assemble final deliverables including ERD, data dictionary, architecture diagrams, and comprehensive README.
- **Expected Outcomes:** Complete `README.md`, `docs/ERD.md`, `docs/data_dictionary.md`, and clean project organization ready for evaluation.
- **Todo List:**
  1. Document Entity-Relationship Diagram (ERD) with primary and foreign key mapping.
  2. Create Data Dictionary detailing all columns, datatypes, descriptions, and business metric definitions across all layers.
  3. Produce comprehensive project README with setup instructions, pipeline architecture, and run commands.
- **Relevant Context:** [CapstoneD.pdf](CapstoneD.pdf:105-112).
- **Status:** `[x] completed` (Created `docs/ERD.md` (Mermaid ERDs for the 5 source entities, the MARTS star schema and the SCD2 snapshots, with PK / FK / cardinality, conceptual, logical and physical models, grain of all 20 tables and join paths with reference queries, lineage flow and the dbt integrity rules), `docs/data_dictionary.md` (every column of RAW, STAGING, INTERMEDIATE, MARTS and SNAPSHOTS plus `AUDIT_LOG`, with data type, nullability, description and lineage, and exact formulas for efficiency %, yield %, defect rate %, run hours, utilization %, stock status, units to reorder, maintenance flags, stock health score, on-time %, delay days, supplier defect rate, performance score, rank and tier, with a worked example from `PO00001`) and a root `README.md` (overview, architecture diagram, objectives and KPIs, directory tree, quickstart with Python 3.12 / uv / Snowflake / dbt / Streamlit, the end-to-end workflow for scripts 01-09, `dbt build`, batch 2 refresh, snapshot validation, Time Travel / clone and task monitoring, security notes, and a deliverables checklist traced requirement by requirement to CapstoneD.pdf sections 1-8). Column types and formulas were checked against the SQL in `dbt_manufacturing360/models/` and the RAW DDL. Row counts came from the CSV files, and late-delivery rates were measured on them (13.2 % batch 1, 16.2 % batch 2). The README does not claim a live run: nothing has been executed against Snowflake, so counts and "expected" outputs are derived from the CSVs. Known limits recorded in the README: no `.gitignore` (the tool refused to write one), Power BI not built (optional in the brief), `CURRENT_DATE()`-based maintenance flags mean 99 of 100 batch-1 machines are overdue when run today, and `Read-Host -MaskInput` needs PowerShell 7. Mermaid diagrams were not rendered here, only written to avoid special characters in labels.)
