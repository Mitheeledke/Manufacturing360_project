# Manufacturing360 – Data Dictionary

Column-level reference for every layer of the `MANUFACTURING360` Snowflake database:
**RAW → STAGING → INTERMEDIATE → MARTS**, plus **SNAPSHOTS** (SCD Type 2) and the audit table.
Business metric formulas are given in [section 7](#7-metric-formulas-reference) and match the SQL in
`dbt_manufacturing360/models/`.

Contents

1. [Conventions](#1-conventions)
2. [RAW layer](#2-raw-layer)
3. [STAGING layer](#3-staging-layer)
4. [INTERMEDIATE layer](#4-intermediate-layer)
5. [MARTS layer](#5-marts-layer)
6. [SNAPSHOTS layer](#6-snapshots-layer)
7. [Metric formulas reference](#7-metric-formulas-reference)
8. [Domain values](#8-domain-values)
9. [Source lineage summary](#9-source-lineage-summary)

---

## 1. Conventions

| Convention | Meaning |
|------------|---------|
| **Nullable = Yes** | Snowflake does not reject NULLs (no `NOT NULL` constraint on the column). |
| **Nullable = Yes\*** | Technically nullable (`TRY_CAST` returns NULL for bad input), but a dbt `not_null` test fails the build if any NULL appears. Treat as **not null** in practice. |
| **Nullable = No** | Value is always populated by the model's logic (flags, counts, defaults). |
| **Nullable = Yes (…)** | NULL is a valid, expected value; the condition is given in brackets. |
| `PK` / `FK` | Logical primary / foreign key (enforced by dbt `unique`, `not_null`, `relationships` tests; Snowflake does not enforce them). |
| Percentages | Stored on a **0–100 scale** (e.g. `95.5` = 95.5 %), rounded to 2 decimals unless stated. |
| Safe division | `dbt_utils.safe_divide(a, b)` = `a / NULLIF(b, 0)`; a zero denominator returns NULL instead of an error. |
| Lineage notation | `RAW.PRODUCTS.unit_cost → stg_products.unit_cost` reads "derived from". |

Batch layout: batch 1 is the baseline (products, machines, suppliers plus orders and deliveries from
2025-07-01 to 2026-06-30). Batch 2 (2026-07-01 to 2026-09-30) re-delivers the three dimension files
(with 38 product and 16 supplier changes) and adds 1,000 production orders and 550 deliveries.

---

## 2. RAW layer

Schema `MANUFACTURING360.RAW`. Loaded by `SP_LOAD_RAW()` (`COPY INTO` from `@STG_MANUFACTURING360`).
**Every business column is `VARCHAR`** ("loaded as-is"); typing happens in staging. All five tables also
carry two load-metadata columns:

| Column | Data type | Nullable | Description | Lineage |
|--------|-----------|----------|-------------|---------|
| `_source_file` | VARCHAR | Yes | Stage path of the CSV the row came from (e.g. `batch1/products.csv`). | `METADATA$FILENAME` in `COPY INTO` |
| `_loaded_at` | TIMESTAMP_NTZ | Yes | Time the row was loaded. | `CURRENT_TIMESTAMP()` in `COPY INTO` |

RAW is append-only: batch 2 adds a second row per dimension key. Cumulative rows after both batches:
`PRODUCTS` 400, `MACHINES` 200, `SUPPLIERS` 100, `PRODUCTION_ORDERS` 4,000, `SUPPLIER_DELIVERIES` 2,200.

### 2.1 RAW.PRODUCTS  (batch 1: 200 rows, batch 2: 200 rows)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `product_id` | VARCHAR | Yes | Product identifier, e.g. `P0001`. **Logical PK.** | `products.csv` col 1 |
| `name` | VARCHAR | Yes | Product name, e.g. `Purpose Capacitor Pack PO-104`. | `products.csv` col 2 |
| `category` | VARCHAR | Yes | Product category (12 values, e.g. `Electronic Components`). | `products.csv` col 3 |
| `unit_cost` | VARCHAR | Yes | Unit cost as text, e.g. `79.36`. | `products.csv` col 4 |
| `stock_quantity` | VARCHAR | Yes | Units in stock, as text. | `products.csv` col 5 |
| `reorder_level` | VARCHAR | Yes | Reorder trigger level, as text. | `products.csv` col 6 |
| `maximum_stock_level` | VARCHAR | Yes | Maximum desired stock, as text. | `products.csv` col 7 |
| `_source_file`, `_loaded_at` | – | – | See above. | |

### 2.2 RAW.MACHINES  (batch 1: 100 rows, batch 2: 100 rows)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `machine_id` | VARCHAR | Yes | Machine identifier, e.g. `M001`. **Logical PK.** | `machines.csv` col 1 |
| `production_line` | VARCHAR | Yes | Production line, e.g. `L09`. | col 2 |
| `type` | VARCHAR | Yes | Machine type, e.g. `Stamping Press`. | col 3 |
| `capacity_units_per_hour` | VARCHAR | Yes | Rated capacity, as text. | col 4 |
| `installation_date` | VARCHAR | Yes | `YYYY-MM-DD` as text. | col 5 |
| `last_maintenance_date` | VARCHAR | Yes | `YYYY-MM-DD` as text. | col 6 |
| `maintenance_interval_days` | VARCHAR | Yes | Days between maintenance, as text. | col 7 |
| `status` | VARCHAR | Yes | Machine status text. | col 8 |
| `_source_file`, `_loaded_at` | – | – | See above. | |

### 2.3 RAW.SUPPLIERS  (batch 1: 50 rows, batch 2: 50 rows)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `supplier_id` | VARCHAR | Yes | Supplier identifier, e.g. `SUP001`. **Logical PK.** | `suppliers.csv` col 1 |
| `name` | VARCHAR | Yes | Supplier name, e.g. `Fox Group`. | col 2 |
| `country` | VARCHAR | Yes | Country of the supplier. | col 3 |
| `material_category` | VARCHAR | Yes | Material supplied, e.g. `Textiles and Fabrics`. | col 4 |
| `contracted_lead_time_days` | VARCHAR | Yes | Contracted lead time, as text. | col 5 |
| `rating` | VARCHAR | Yes | Supplier rating, e.g. `4.4`. | col 6 |
| `_source_file`, `_loaded_at` | – | – | See above. | |

### 2.4 RAW.PRODUCTION_ORDERS  (batch 1: 3,000 rows, batch 2: 1,000 rows)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `production_order_id` | VARCHAR | Yes | Order identifier, e.g. `PO00001`. **Logical PK.** | `production_orders.csv` col 1 |
| `product_id` | VARCHAR | Yes | Product produced. **Logical FK → PRODUCTS.** | col 2 |
| `machine_id` | VARCHAR | Yes | Machine used. **Logical FK → MACHINES.** | col 3 |
| `planned_quantity` | VARCHAR | Yes | Planned units, as text. | col 4 |
| `produced_quantity` | VARCHAR | Yes | Produced units (good + defective), as text. | col 5 |
| `defective_quantity` | VARCHAR | Yes | Defective units, as text. | col 6 |
| `start_time` | VARCHAR | Yes | `YYYY-MM-DD HH:MM:SS` as text. | col 7 |
| `end_time` | VARCHAR | Yes | `YYYY-MM-DD HH:MM:SS` as text. | col 8 |
| `downtime_minutes` | VARCHAR | Yes | Downtime in minutes, as text. | col 9 |
| `status` | VARCHAR | Yes | Order status text. | col 10 |
| `_source_file`, `_loaded_at` | – | – | See above. | |

### 2.5 RAW.SUPPLIER_DELIVERIES  (batch 1: 1,650 rows, batch 2: 550 rows)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `delivery_id` | VARCHAR | Yes | Delivery identifier, e.g. `SD00001`. **Logical PK.** | `supplier_deliveries.csv` col 1 |
| `supplier_id` | VARCHAR | Yes | Delivering supplier. **Logical FK → SUPPLIERS.** | col 2 |
| `product_id` | VARCHAR | Yes | Delivered product. **Logical FK → PRODUCTS.** | col 3 |
| `ordered_quantity` | VARCHAR | Yes | Units ordered, as text. | col 4 |
| `received_quantity` | VARCHAR | Yes | Units received, as text. | col 5 |
| `defective_quantity` | VARCHAR | Yes | Defective units received, as text. | col 6 |
| `promised_date` | VARCHAR | Yes | `YYYY-MM-DD` as text. | col 7 |
| `actual_date` | VARCHAR | Yes | `YYYY-MM-DD` as text. | col 8 |
| `status` | VARCHAR | Yes | Delivery status text. | col 9 |
| `_source_file`, `_loaded_at` | – | – | See above. | |

### 2.6 RAW.AUDIT_LOG  (one row per table / file per load run)

| Column | Data type | Nullable | Description | Source lineage |
|--------|-----------|----------|-------------|----------------|
| `audit_id` | NUMBER (AUTOINCREMENT) | Yes (auto-populated on insert) | Surrogate key of the audit row. **PK.** | Generated |
| `run_id` | VARCHAR | Yes | Identifier of one `SP_LOAD_RAW` execution. | `SP_LOAD_RAW` |
| `table_name` | VARCHAR | Yes | RAW table loaded. | `SP_LOAD_RAW` |
| `file_name` | VARCHAR | Yes | Stage file loaded. | `COPY_HISTORY` |
| `rows_loaded` | NUMBER | Yes | Rows successfully loaded. | `COPY_HISTORY.ROWS_LOADED` |
| `rows_rejected` | NUMBER | Yes | Rows rejected (parsed minus loaded). | `COPY_HISTORY` |
| `status` | VARCHAR | Yes | `SUCCESS`, `PARTIAL`, `FAILED` or `SKIPPED`. | `SP_LOAD_RAW` |
| `error_message` | VARCHAR | Yes (NULL when no error) | Error text for failed loads. | `SP_LOAD_RAW` exception handler |
| `load_time` | TIMESTAMP_NTZ | Yes | Time the audit row was written; defaults to `CURRENT_TIMESTAMP()`. | Generated |

---

## 3. STAGING layer

Schema `MANUFACTURING360.STAGING`, **views**. Common rules in every staging model:

* `TRY_CAST` to the target type (bad values become NULL, caught by `not_null` tests).
* IDs: `UPPER(TRIM(id))`. Free text: `TRIM` + whitespace collapse (`REGEXP_REPLACE(..., '\s+', ' ')`).
* **De-duplication:** `ROW_NUMBER() OVER (PARTITION BY <pk> ORDER BY _loaded_at DESC, _source_file DESC) = 1`
  keeps the most recently loaded record per key (so batch 2 supersedes batch 1).
* Rows with a NULL primary key are dropped.

### 3.1 stg_products  (grain: product; 200 rows)

| Column | Data type | Nullable | Description | Source lineage / transformation |
|--------|-----------|----------|-------------|---------------------------------|
| `product_id` | VARCHAR | No (PK) | Product identifier. | `UPPER(TRIM(RAW.PRODUCTS.product_id))` |
| `product_name` | VARCHAR | Yes* | Product name, whitespace collapsed. | `RAW.PRODUCTS.name` (renamed) |
| `category` | VARCHAR | Yes* | Standardised category, title case. | `INITCAP(...)` of `RAW.PRODUCTS.category` |
| `unit_cost` | NUMBER(12,2) | Yes* | Unit cost. | `TRY_CAST(unit_cost AS DECIMAL(12,2))` |
| `stock_quantity` | NUMBER(38,0) | Yes* | Units in stock. | `TRY_CAST(... AS INTEGER)` |
| `reorder_level` | NUMBER(38,0) | Yes* | Reorder trigger level. | `TRY_CAST(... AS INTEGER)` |
| `maximum_stock_level` | NUMBER(38,0) | Yes* | Maximum desired stock. | `TRY_CAST(... AS INTEGER)` |
| `_source_file` | VARCHAR | Yes | File the winning row came from. | RAW |
| `_loaded_at` | TIMESTAMP_NTZ | Yes | Load time of the winning row. | RAW |

### 3.2 stg_machines  (grain: machine; 100 rows)

| Column | Data type | Nullable | Description | Source lineage / transformation |
|--------|-----------|----------|-------------|---------------------------------|
| `machine_id` | VARCHAR | No (PK) | Machine identifier. | `UPPER(TRIM(machine_id))` |
| `production_line` | VARCHAR | Yes* | Production line, upper case. | `UPPER(TRIM(production_line))` |
| `machine_type` | VARCHAR | Yes* | Machine type (case preserved to keep "CNC"). | `RAW.MACHINES.type` (renamed, whitespace collapsed) |
| `capacity_units_per_hour` | NUMBER(38,0) | Yes* | Rated capacity. | `TRY_CAST(... AS INTEGER)` |
| `installation_date` | DATE | Yes* | Installation date. | `TRY_CAST(... AS DATE)` |
| `last_maintenance_date` | DATE | Yes* | Last maintenance date. | `TRY_CAST(... AS DATE)` |
| `maintenance_interval_days` | NUMBER(38,0) | Yes* | Days between maintenance. | `TRY_CAST(... AS INTEGER)` |
| `status` | VARCHAR | Yes* | Title-cased status; tested against the allowed list. | `INITCAP(...)` |
| `_source_file`, `_loaded_at` | – | – | As in 3.1. | RAW |

### 3.3 stg_suppliers  (grain: supplier; 50 rows)

| Column | Data type | Nullable | Description | Source lineage / transformation |
|--------|-----------|----------|-------------|---------------------------------|
| `supplier_id` | VARCHAR | No (PK) | Supplier identifier. | `UPPER(TRIM(supplier_id))` |
| `supplier_name` | VARCHAR | Yes* | Supplier name. | `RAW.SUPPLIERS.name` (renamed) |
| `country` | VARCHAR | Yes* | Country, title case. | `INITCAP(...)` |
| `material_category` | VARCHAR | Yes* | Material category (case preserved). | whitespace collapsed |
| `contracted_lead_time_days` | NUMBER(38,0) | Yes* | Contracted lead time in days. | `TRY_CAST(... AS INTEGER)` |
| `rating` | NUMBER(3,2) | Yes* | Supplier rating (0–5). | `TRY_CAST(... AS DECIMAL(3,2))` |
| `_source_file`, `_loaded_at` | – | – | As in 3.1. | RAW |

### 3.4 stg_production_orders  (grain: production order; 4,000 rows after batch 2)

| Column | Data type | Nullable | Description | Source lineage / transformation |
|--------|-----------|----------|-------------|---------------------------------|
| `production_order_id` | VARCHAR | No (PK) | Order identifier. | `UPPER(TRIM(...))` |
| `product_id` | VARCHAR | Yes* (FK) | Product produced → `stg_products`. | `UPPER(TRIM(...))` |
| `machine_id` | VARCHAR | Yes* (FK) | Machine used → `stg_machines`. | `UPPER(TRIM(...))` |
| `planned_quantity` | NUMBER(38,0) | Yes* | Planned units. | `TRY_CAST(... AS INTEGER)` |
| `produced_quantity` | NUMBER(38,0) | Yes* | Produced units. | `TRY_CAST(... AS INTEGER)` |
| `defective_quantity` | NUMBER(38,0) | Yes* | Defective units. | `TRY_CAST(... AS INTEGER)` |
| `start_time` | TIMESTAMP_NTZ | Yes* | Start of production. | `TRY_CAST(... AS TIMESTAMP_NTZ)` |
| `end_time` | TIMESTAMP_NTZ | Yes* | End of production. | `TRY_CAST(... AS TIMESTAMP_NTZ)` |
| `downtime_minutes` | NUMBER(38,0) | Yes* | Downtime in minutes. | `TRY_CAST(... AS INTEGER)` |
| `status` | VARCHAR | Yes* | `Completed`, `Partially Completed` or `Failed`. | `INITCAP(...)` |
| `_source_file`, `_loaded_at` | – | – | As in 3.1. | RAW |

### 3.5 stg_supplier_deliveries  (grain: delivery; 2,200 rows after batch 2)

| Column | Data type | Nullable | Description | Source lineage / transformation |
|--------|-----------|----------|-------------|---------------------------------|
| `delivery_id` | VARCHAR | No (PK) | Delivery identifier. | `UPPER(TRIM(...))` |
| `supplier_id` | VARCHAR | Yes* (FK) | Supplier → `stg_suppliers`. | `UPPER(TRIM(...))` |
| `product_id` | VARCHAR | Yes* (FK) | Product → `stg_products`. | `UPPER(TRIM(...))` |
| `ordered_quantity` | NUMBER(38,0) | Yes* | Units ordered. | `TRY_CAST(... AS INTEGER)` |
| `received_quantity` | NUMBER(38,0) | Yes* | Units received. | `TRY_CAST(... AS INTEGER)` |
| `defective_quantity` | NUMBER(38,0) | Yes* | Defective units received. | `TRY_CAST(... AS INTEGER)` |
| `promised_date` | DATE | Yes* | Promised delivery date. | `TRY_CAST(... AS DATE)` |
| `actual_date` | DATE | Yes* | Actual delivery date. | `TRY_CAST(... AS DATE)` |
| `status` | VARCHAR | Yes* | `On Time`, `Early` or `Delayed`. | `INITCAP(...)` |
| `_source_file`, `_loaded_at` | – | – | As in 3.1. | RAW |

---

## 4. INTERMEDIATE layer

Schema `MANUFACTURING360.INTERMEDIATE`, **views**. Business logic and derived metrics.
Derived-column formulas are in [section 7](#7-metric-formulas-reference).

### 4.1 int_production_efficiency  (grain: production order)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `production_order_id` | VARCHAR | No (PK) | Order identifier. | `stg_production_orders` |
| `product_id` | VARCHAR | No (FK) | Product → `stg_products`. | `stg_production_orders` |
| `machine_id` | VARCHAR | No (FK) | Machine → `stg_machines`. | `stg_production_orders` |
| `status` | VARCHAR | No | Order status. | `stg_production_orders` |
| `start_time` | TIMESTAMP_NTZ | No | Start. | `stg_production_orders` |
| `end_time` | TIMESTAMP_NTZ | No | End. | `stg_production_orders` |
| `planned_quantity` | NUMBER | No | Planned units. | `stg_production_orders` |
| `produced_quantity` | NUMBER | No | Produced units. | `stg_production_orders` |
| `defective_quantity` | NUMBER | No | Defective units. | `stg_production_orders` |
| `good_quantity` | NUMBER | No | Non-defective units. | `produced_quantity - defective_quantity` |
| `efficiency_pct` | NUMBER | Yes (planned = 0) | Produced vs planned, %. | see 7.1 |
| `yield_pct` | NUMBER | Yes (produced = 0) | Good units as % of produced. | see 7.2 |
| `defect_rate_pct` | NUMBER | Yes (produced = 0) | Defective units as % of produced. | see 7.3 |
| `duration_hours` | NUMBER | No | Elapsed hours of the order. | see 7.4 |
| `downtime_minutes` | NUMBER | No | Downtime in minutes. | `stg_production_orders` |
| `downtime_hours` | NUMBER | No | Downtime in hours. | `ROUND(downtime_minutes / 60.0, 2)` |

### 4.2 int_machine_utilization  (grain: machine)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `machine_id` | VARCHAR | No (PK) | Machine identifier. | `stg_machines` |
| `production_line` | VARCHAR | No | Production line. | `stg_machines` |
| `machine_type` | VARCHAR | No | Machine type. | `stg_machines` |
| `status` | VARCHAR | No | Machine status. | `stg_machines` |
| `capacity_units_per_hour` | NUMBER | No | Rated capacity. | `stg_machines` |
| `last_maintenance_date` | DATE | No | Last maintenance. | `stg_machines` |
| `maintenance_interval_days` | NUMBER | No | Required interval. | `stg_machines` |
| `next_maintenance_due_date` | DATE | No | Next maintenance due. | see 7.9 |
| `total_orders` | NUMBER | No | Orders run on the machine (0 if none). | `COUNT(*)` from `int_production_efficiency`, `COALESCE(...,0)` |
| `total_available_hours` | NUMBER(…,2) | No | Scheduled hours. | `SUM(duration_hours)` |
| `total_downtime_hours` | NUMBER(…,2) | No | Downtime hours, each order capped at its duration. | `SUM(LEAST(downtime_hours, duration_hours))` |
| `total_run_hours` | NUMBER(…,2) | No | Productive hours. | see 7.5 |
| `utilization_pct` | NUMBER(…,2) | Yes (no orders) | Run hours as % of scheduled hours. | see 7.6 |
| `is_maintenance_overdue` | BOOLEAN | No | True when maintenance is past due. | see 7.9 |

### 4.3 int_stock_status  (grain: product)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `product_id` | VARCHAR | No (PK) | Product identifier. | `stg_products` |
| `product_name` | VARCHAR | No | Name. | `stg_products` |
| `category` | VARCHAR | No | Category. | `stg_products` |
| `unit_cost` | NUMBER(12,2) | No | Unit cost. | `stg_products` |
| `stock_quantity` | NUMBER | No | Units in stock. | `stg_products` |
| `reorder_level` | NUMBER | No | Reorder trigger. | `stg_products` |
| `maximum_stock_level` | NUMBER | No | Maximum level. | `stg_products` |
| `stock_status` | VARCHAR | No | `LOW_STOCK`, `OVERSTOCK`, `OK`. | see 7.7 |
| `units_to_reorder` | NUMBER | No | Units needed to refill to maximum (LOW_STOCK only, else 0). | see 7.8 |
| `stock_health_score` | NUMBER(…,1) | Yes (reorder level = 0 for a LOW_STOCK row) | 0–100 stock health. | see 7.10 |
| `stock_value` | NUMBER | No | Value of stock on hand. | `stock_quantity * unit_cost` |

### 4.4 int_supplier_performance  (grain: supplier)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `supplier_id` | VARCHAR | No (PK) | Supplier identifier. | `stg_suppliers` |
| `supplier_name` | VARCHAR | No | Name. | `stg_suppliers` |
| `country` | VARCHAR | No | Country. | `stg_suppliers` |
| `material_category` | VARCHAR | No | Material category. | `stg_suppliers` |
| `contracted_lead_time_days` | NUMBER | No | Contracted lead time. | `stg_suppliers` |
| `rating` | NUMBER(3,2) | No | Rating (0–5). | `stg_suppliers` |
| `total_deliveries` | NUMBER | No | Number of deliveries (0 if none). | `COUNT(*)` of `stg_supplier_deliveries` |
| `on_time_deliveries` | NUMBER | No | Deliveries with `actual_date <= promised_date`. | `COUNT_IF(actual_date <= promised_date)` |
| `on_time_delivery_pct` | NUMBER(…,2) | Yes (no deliveries) | On-time share, %. | see 7.11 |
| `avg_delay_days` | NUMBER(…,2) | Yes (no deliveries) | Average days late per delivery. | see 7.12 |
| `total_received_quantity` | NUMBER | No | Units received. | `SUM(received_quantity)` |
| `total_defective_quantity` | NUMBER | No | Defective units received. | `SUM(defective_quantity)` |
| `supplier_defect_rate_pct` | NUMBER(…,2) | Yes (nothing received) | Defective units as % of received. | see 7.13 |
| `performance_score` | NUMBER(…,2) | Yes (no deliveries) | Weighted score 0–100. | see 7.14 |
| `supplier_performance_rank` | NUMBER | Yes (no score) | Dense rank, 1 = best. | see 7.15 |
| `supplier_performance_tier` | VARCHAR | No | `PREFERRED`, `STANDARD`, `AT_RISK`, `NO_DATA`. | see 7.15 |

---

## 5. MARTS layer

Schema `MANUFACTURING360.MARTS`, **tables** (read by Streamlit and BI tools).

### 5.1 dim_products  (grain: product; 200 rows)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `product_id` | VARCHAR | No (PK) | Product identifier. | `int_stock_status` |
| `product_name` | VARCHAR | No | Name. | `int_stock_status` |
| `category` | VARCHAR | No | Category. | `int_stock_status` |
| `unit_cost` | NUMBER(12,2) | No | Unit cost. | `int_stock_status` |
| `stock_quantity` | NUMBER | No | Units in stock. | `int_stock_status` |
| `reorder_level` | NUMBER | No | Reorder trigger. | `int_stock_status` |
| `maximum_stock_level` | NUMBER | No | Maximum level. | `int_stock_status` |
| `stock_status` | VARCHAR | No | `LOW_STOCK` / `OVERSTOCK` / `OK`. | 7.7 |
| `units_to_reorder` | NUMBER | No | Units to reorder. | 7.8 |
| `stock_health_score` | NUMBER | Yes (see 4.3) | 0–100 score. | 7.10 |
| `stock_value` | NUMBER | No | `stock_quantity * unit_cost`. | `int_stock_status` |
| `total_production_orders` | NUMBER | No | Orders for this product (0 if none). | `COUNT(*)` of `int_production_efficiency` by product |
| `total_planned_quantity` | NUMBER | No | Sum of planned units. | `SUM(planned_quantity)` |
| `total_produced_quantity` | NUMBER | No | Sum of produced units. | `SUM(produced_quantity)` |
| `total_defective_quantity` | NUMBER | No | Sum of defective units. | `SUM(defective_quantity)` |
| `avg_efficiency_pct` | NUMBER(…,2) | Yes (no planned units) | Volume-weighted efficiency. | 7.1 on totals |
| `defect_rate_pct` | NUMBER(…,2) | Yes (nothing produced) | Volume-weighted defect rate. | 7.3 on totals |

### 5.2 dim_machines  (grain: machine; 100 rows)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `machine_id` | VARCHAR | No (PK) | Machine identifier. | `int_machine_utilization` |
| `production_line` | VARCHAR | No | Production line. | same |
| `machine_type` | VARCHAR | No | Machine type. | same |
| `status` | VARCHAR | No | Machine status. | same |
| `capacity_units_per_hour` | NUMBER | No | Rated capacity. | same |
| `last_maintenance_date` | DATE | No | Last maintenance. | same |
| `maintenance_interval_days` | NUMBER | No | Required interval. | same |
| `next_maintenance_due_date` | DATE | No | Next due date. | 7.9 |
| `total_orders` | NUMBER | No | Orders run. | same |
| `total_available_hours` | NUMBER | No | Scheduled hours. | same |
| `total_run_hours` | NUMBER | No | Run hours. | 7.5 |
| `total_downtime_hours` | NUMBER | No | Downtime hours. | same |
| `utilization_pct` | NUMBER | Yes (no orders) | Utilization %. | 7.6 |
| `is_maintenance_overdue` | BOOLEAN | No | Past due flag. | 7.9 |
| `maintenance_status` | VARCHAR | No | `Overdue`, `Due Soon`, `Up To Date`. | see 7.9 |

### 5.3 dim_suppliers  (grain: supplier; 50 rows)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `supplier_id` | VARCHAR | No (PK) | Supplier identifier. | `int_supplier_performance` |
| `supplier_name` | VARCHAR | No | Name. | same |
| `country` | VARCHAR | No | Country. | same |
| `material_category` | VARCHAR | No | Material category. | same |
| `contracted_lead_time_days` | NUMBER | No | Contracted lead time. | same |
| `rating` | NUMBER(3,2) | No | Rating. | same |
| `total_deliveries` | NUMBER | No | Deliveries. | same |
| `on_time_delivery_pct` | NUMBER | Yes (no deliveries) | On-time %. | 7.11 |
| `avg_delay_days` | NUMBER | Yes (no deliveries) | Average delay. | 7.12 |
| `supplier_defect_rate_pct` | NUMBER | Yes (nothing received) | Defect rate %. | 7.13 |
| `performance_score` | NUMBER | Yes (no deliveries) | Weighted score. | 7.14 |
| `supplier_performance_rank` | NUMBER | Yes (no score) | Dense rank. | 7.15 |
| `supplier_performance_tier` | VARCHAR | No | Tier. | 7.15 |

### 5.4 fct_production_orders  (grain: production order; 4,000 rows after batch 2)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `production_order_id` | VARCHAR | No (PK) | Order identifier. | `int_production_efficiency` |
| `product_id` | VARCHAR | No (FK → `dim_products`) | Product. | same |
| `machine_id` | VARCHAR | No (FK → `dim_machines`) | Machine. | same |
| `status` | VARCHAR | No | `Completed` / `Partially Completed` / `Failed`. | same |
| `start_time` | TIMESTAMP_NTZ | No | Start. | same |
| `end_time` | TIMESTAMP_NTZ | No | End. | same |
| `start_date` | DATE | No | Date of `start_time` (used by the dashboard date filter). | `CAST(start_time AS DATE)` |
| `planned_quantity` | NUMBER | No | Planned units. | same |
| `produced_quantity` | NUMBER | No | Produced units. | same |
| `defective_quantity` | NUMBER | No | Defective units. | same |
| `good_quantity` | NUMBER | No | Good units. | `produced - defective` |
| `efficiency_pct` | NUMBER | Yes (planned = 0) | Efficiency %. | 7.1 |
| `yield_pct` | NUMBER | Yes (produced = 0) | Yield %. | 7.2 |
| `defect_rate_pct` | NUMBER | Yes (produced = 0) | Defect rate %. | 7.3 |
| `duration_hours` | NUMBER | No | Order duration. | 7.4 |
| `downtime_minutes` | NUMBER | No | Downtime minutes. | same |
| `downtime_hours` | NUMBER | No | Downtime hours. | same |

### 5.5 fct_supplier_deliveries  (grain: delivery; 2,200 rows after batch 2)

| Column | Data type | Nullable | Description | Lineage / formula |
|--------|-----------|----------|-------------|-------------------|
| `delivery_id` | VARCHAR | No (PK) | Delivery identifier. | `stg_supplier_deliveries` |
| `supplier_id` | VARCHAR | No (FK → `dim_suppliers`) | Supplier. | same |
| `product_id` | VARCHAR | No (FK → `dim_products`) | Product. | same |
| `status` | VARCHAR | No | `On Time` / `Early` / `Delayed`. | same |
| `promised_date` | DATE | No | Promised date. | same |
| `actual_date` | DATE | No | Actual date. | same |
| `ordered_quantity` | NUMBER | No | Units ordered. | same |
| `received_quantity` | NUMBER | No | Units received. | same |
| `defective_quantity` | NUMBER | No | Defective units. | same |
| `fulfillment_pct` | NUMBER(…,2) | Yes (ordered = 0) | Received as % of ordered. | see 7.16 |
| `defect_rate_pct` | NUMBER(…,2) | Yes (received = 0) | Defective as % of received. | 7.13 at delivery level |
| `delay_days` | NUMBER | No | Signed delay; negative = early. | see 7.12 |
| `is_on_time` | BOOLEAN | No | `actual_date <= promised_date`. | same |
| `is_late` | BOOLEAN | No | `actual_date > promised_date`. | same |
| `is_early` | BOOLEAN | No | `actual_date < promised_date`. | same |

---

## 6. SNAPSHOTS layer

Schema `MANUFACTURING360.SNAPSHOTS`. dbt **SCD Type 2** snapshots using the `check` strategy on the
staging views. Every snapshot has the source columns below **plus** four dbt metadata columns.

| dbt metadata column | Data type | Nullable | Description |
|---------------------|-----------|----------|-------------|
| `dbt_scd_id` | VARCHAR | No | Surrogate key of one version (hash of the business key and `dbt_updated_at`). **PK.** |
| `dbt_updated_at` | TIMESTAMP | No | Time dbt evaluated the row when the version was written. |
| `dbt_valid_from` | TIMESTAMP | No | Start of validity of this version. |
| `dbt_valid_to` | TIMESTAMP | **Yes (NULL = current version)** | End of validity; NULL for the active version. |

A new version is written when any checked column changes; the previous version gets its `dbt_valid_to` set.

### 6.1 snap_products  (unique_key `product_id`; check columns `unit_cost`, `category`)

| Column | Data type | Nullable | Description | Lineage |
|--------|-----------|----------|-------------|---------|
| `product_id` | VARCHAR | No | Business key. | `stg_products` |
| `product_name` | VARCHAR | Yes* | Name. | `stg_products` |
| `category` | VARCHAR | Yes* | **Tracked.** Category in this version. | `stg_products` |
| `unit_cost` | NUMBER(12,2) | Yes* | **Tracked.** Unit cost in this version. | `stg_products` |
| `stock_quantity` | NUMBER | Yes* | Stock when the version was captured (not tracked). | `stg_products` |
| `reorder_level` | NUMBER | Yes* | Reorder level (not tracked). | `stg_products` |
| `maximum_stock_level` | NUMBER | Yes* | Maximum level (not tracked). | `stg_products` |
| `_source_file`, `_loaded_at` | – | – | Load metadata. | `stg_products` |
| `dbt_scd_id`, `dbt_updated_at`, `dbt_valid_from`, `dbt_valid_to` | – | – | dbt metadata (above). | dbt |

Expected rows: 200 after batch 1; **238** after batch 2 (38 changed products closed and re-opened).

### 6.2 snap_suppliers  (unique_key `supplier_id`; check columns `contracted_lead_time_days`, `rating`)

| Column | Data type | Nullable | Description | Lineage |
|--------|-----------|----------|-------------|---------|
| `supplier_id` | VARCHAR | No | Business key. | `stg_suppliers` |
| `supplier_name` | VARCHAR | Yes* | Name. | `stg_suppliers` |
| `country` | VARCHAR | Yes* | Country. | `stg_suppliers` |
| `material_category` | VARCHAR | Yes* | Material category. | `stg_suppliers` |
| `contracted_lead_time_days` | NUMBER | Yes* | **Tracked.** Lead time in this version. | `stg_suppliers` |
| `rating` | NUMBER(3,2) | Yes* | **Tracked.** Rating in this version. | `stg_suppliers` |
| `_source_file`, `_loaded_at` | – | – | Load metadata. | `stg_suppliers` |
| `dbt_scd_id`, `dbt_updated_at`, `dbt_valid_from`, `dbt_valid_to` | – | – | dbt metadata (above). | dbt |

Expected rows: 50 after batch 1; **66** after batch 2 (16 changed suppliers).

---

## 7. Metric formulas reference

Notation: `ROUND(x, 2)` rounds to 2 decimals; `÷` is `dbt_utils.safe_divide` (returns NULL when the
denominator is 0). All percentages are on a 0–100 scale.

### 7.1 Production efficiency %  (`efficiency_pct`)

```
efficiency_pct = ROUND( produced_quantity × 100.0 ÷ planned_quantity , 2 )
```

Can exceed 100 only if more than planned is produced. Aggregated (dimension / dashboard):
`SUM(produced_quantity) × 100.0 ÷ SUM(planned_quantity)`.

### 7.2 Yield %  (`yield_pct`)

```
good_quantity = produced_quantity − defective_quantity
yield_pct     = ROUND( (produced_quantity − defective_quantity) × 100.0 ÷ produced_quantity , 2 )
```

Yield and defect rate are complements: `yield_pct + defect_rate_pct = 100` (when produced > 0).

### 7.3 Defect rate %  (`defect_rate_pct`, production)

```
defect_rate_pct = ROUND( defective_quantity × 100.0 ÷ produced_quantity , 2 )
```

Denominator is **produced** units, not planned units.

### 7.4 Order duration  (`duration_hours`)

```
duration_hours = ROUND( DATEDIFF('second', start_time, end_time) / 3600.0 , 2 )
downtime_hours = ROUND( downtime_minutes / 60.0 , 2 )
```

### 7.5 Machine run hours

```
total_available_hours = SUM( duration_hours )                           over the machine's orders
total_downtime_hours  = SUM( LEAST( downtime_hours, duration_hours ) )  (downtime capped at order duration)
total_run_hours       = ROUND( total_available_hours − total_downtime_hours , 2 )
```

Missing values are treated as 0; a machine with no orders has all three equal to 0.

### 7.6 Utilization %  (`utilization_pct`)

```
utilization_pct = ROUND( (total_available_hours − total_downtime_hours) × 100.0 ÷ total_available_hours , 2 )
                = ROUND( total_run_hours × 100.0 ÷ total_available_hours , 2 )
```

NULL for machines with no scheduled hours. Always within 0–100 (tested with `accepted_range`).

### 7.7 Stock status  (`stock_status`)

```
LOW_STOCK  when stock_quantity <= reorder_level
OVERSTOCK  when stock_quantity >  maximum_stock_level
OK         otherwise
```

The `LOW_STOCK` test is evaluated first.

### 7.8 Units to reorder  (`units_to_reorder`)

```
units_to_reorder = maximum_stock_level − stock_quantity     when stock_status = 'LOW_STOCK'
                 = 0                                         otherwise
```

Refills a low-stock product up to its maximum level (never negative, tested `>= 0`).
Reorder cost estimate used in the dashboard: `units_to_reorder × unit_cost`.

### 7.9 Maintenance fields

```
next_maintenance_due_date = DATEADD('day', maintenance_interval_days, last_maintenance_date)
is_maintenance_overdue    = COALESCE( next_maintenance_due_date < CURRENT_DATE(), FALSE )
maintenance_status        = 'Overdue'    when is_maintenance_overdue
                          = 'Due Soon'   when next_maintenance_due_date <= CURRENT_DATE() + 14 days
                          = 'Up To Date' otherwise
```

Evaluated at dbt run time (`CURRENT_DATE()`), so rerun `dbt build` to refresh the flags.

### 7.10 Stock health score  (`stock_health_score`, 0–100, own definition)

```
OK         : 100
LOW_STOCK  : ROUND( 50 × stock_quantity ÷ reorder_level , 1 )                         (range 0–50)
OVERSTOCK  : ROUND( GREATEST( 50, 100 − 50 × (stock_quantity − maximum_stock_level)
                                          ÷ maximum_stock_level ), 1 )                (range 50–100)
```

### 7.11 On-time delivery %  (`on_time_delivery_pct`)

```
on_time_deliveries    = COUNT( deliveries where actual_date <= promised_date )
on_time_delivery_pct  = ROUND( on_time_deliveries × 100.0 ÷ total_deliveries , 2 )
```

Early and same-day deliveries count as on time. The brief's expected late share is about 10–20 %.

### 7.12 Delay days

Two related definitions, both in whole days:

```
fct_supplier_deliveries.delay_days  = DATEDIFF('day', promised_date, actual_date)       -- signed; negative = early
per-delivery delay used in supplier KPIs = GREATEST( delay_days, 0 )                    -- early / on-time count as 0
avg_delay_days (supplier)           = ROUND( AVG( GREATEST( delay_days, 0 ) ) , 2 )     -- over ALL of the supplier's deliveries
```

Lead-time variance (dashboard): signed `delay_days` averaged per supplier, compared with
`contracted_lead_time_days`.

### 7.13 Defect rate %  (supplier / delivery)

```
supplier_defect_rate_pct = ROUND( SUM(defective_quantity) × 100.0 ÷ SUM(received_quantity) , 2 )
fct_supplier_deliveries.defect_rate_pct = ROUND( defective_quantity × 100.0 ÷ received_quantity , 2 )
```

Denominator is **received** units.

### 7.14 Supplier performance score  (`performance_score`, 0–100, own weights)

```
performance_score = ROUND(
      0.5 × on_time_delivery_pct
    + 0.3 × ( 100 − LEAST( supplier_defect_rate_pct × 10 , 100 ) )     -- quality component
    + 0.2 × ( 100 − LEAST( avg_delay_days × 10 , 100 ) )               -- punctuality component
, 2 )
```

| Component | Weight | Reaches 0 when |
|-----------|-------:|----------------|
| On-time delivery % | 50 % | no delivery is on time |
| Quality (1 − defect rate × 10) | 30 % | defect rate ≥ 10 % |
| Punctuality (1 − avg delay × 10) | 20 % | average delay ≥ 10 days |

### 7.15 Supplier rank and tier

```
supplier_performance_rank = DENSE_RANK() OVER ( ORDER BY performance_score DESC )     -- 1 = best; NULL when no score
supplier_performance_tier = 'NO_DATA'   when performance_score IS NULL
                          = 'PREFERRED' when performance_score >= 90
                          = 'STANDARD'  when performance_score >= 75
                          = 'AT_RISK'   otherwise
```

Weights and thresholds are project choices (the brief does not define them); change them in
`int_supplier_performance.sql` and the matching constants in `streamlit_app.py`.

### 7.16 Delivery fulfilment %  (`fulfillment_pct`)

```
fulfillment_pct = ROUND( received_quantity × 100.0 ÷ ordered_quantity , 2 )
```

### 7.17 Stock value

```
stock_value = stock_quantity × unit_cost
```

### 7.18 Worked example

| Input | Value |
|-------|-------|
| `planned_quantity` | 404 |
| `produced_quantity` | 404 |
| `defective_quantity` | 1 |
| `start_time` → `end_time` | 2025-07-10 18:42:01 → 2025-07-11 02:24:53 (7 h 42 m 52 s) |
| `downtime_minutes` | 35 |

| Metric | Calculation | Result |
|--------|-------------|--------|
| `efficiency_pct` | 404 × 100 ÷ 404 | **100.00** |
| `good_quantity` | 404 − 1 | **403** |
| `yield_pct` | 403 × 100 ÷ 404 | **99.75** |
| `defect_rate_pct` | 1 × 100 ÷ 404 | **0.25** |
| `duration_hours` | 27,772 s ÷ 3,600 | **7.71** |
| `downtime_hours` | 35 ÷ 60 | **0.58** |

(Order `PO00001`, first row of `Datasets/generatedus/batch1/production_orders.csv`.)

---

## 8. Domain values

| Column | Allowed values | Enforced by |
|--------|----------------|-------------|
| `machine.status` | `Operational`, `Under Maintenance`, `Breakdown`, `Idle` | `accepted_values` on `stg_machines` |
| `production_order.status` | `Completed`, `Partially Completed`, `Failed` | `accepted_values` on staging and `fct_production_orders` |
| `supplier_delivery.status` | `On Time`, `Early`, `Delayed` | `accepted_values` on staging and `fct_supplier_deliveries` |
| `stock_status` | `LOW_STOCK`, `OVERSTOCK`, `OK` | `accepted_values` on `int_stock_status`, `dim_products` |
| `maintenance_status` | `Overdue`, `Due Soon`, `Up To Date` | `accepted_values` on `dim_machines` |
| `supplier_performance_tier` | `PREFERRED`, `STANDARD`, `AT_RISK`, `NO_DATA` | `accepted_values` on `int_supplier_performance`, `dim_suppliers` |
| `product.category` | Electronic Components, Industrial Fasteners, Automotive Parts, Packaging Materials, Plastic Goods, Textile Products, Metal Components, Consumer Appliances, Medical Supplies, Chemical Products, Furniture Components, Food Processing Supplies | Generator domain (`scripts/generate_datasets.py`) |
| `machine.type` | Stamping Press, Drilling Machine, Welding Robot, Assembly Machine, CNC Milling Machine, Inspection Station, Packaging Machine, Injection Molding Machine | Generator domain |
| `supplier.material_category` | Textiles and Fabrics, Plastics and Polymers, Paper and Pulp, Electronic Components, Raw Metals, Rubber and Seals, Machinery Parts, Chemicals, Packaging Materials | Generator domain |
| `audit_log.status` | `SUCCESS`, `PARTIAL`, `FAILED`, `SKIPPED` | `SP_LOAD_RAW` |

---

## 9. Source lineage summary

| Layer object | Upstream | Generated / loaded by |
|--------------|----------|-----------------------|
| `batch1/*.csv`, `batch2/*.csv` | – | `scripts/generate_datasets.py` (seed 42) |
| `@STG_MANUFACTURING360/batchN/` | CSV files | `PUT` (`snowflake/03_put_files.sql` or `scripts/run_pipeline_simulation.py`) |
| `RAW.*` | stage files | `SP_LOAD_RAW()` / `snowflake/04_copy_into_raw.sql`; `TSK_LOAD_RAW_DAILY` |
| `STAGING.stg_*` | `RAW.*` via `source('raw', …)` | `dbt build` |
| `INTERMEDIATE.int_*` | `stg_*` | `dbt build` |
| `MARTS.dim_*`, `MARTS.fct_*` | `int_*`, `stg_supplier_deliveries` | `dbt build` |
| `SNAPSHOTS.snap_*` | `stg_products`, `stg_suppliers` | `dbt build` (or `dbt snapshot`) |
| Streamlit dashboard | `MARTS.*` | `streamlit/streamlit_app.py` |

See [`ERD.md`](ERD.md) for the relationship diagram, grain and join paths.
