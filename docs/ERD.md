# Manufacturing360 – Entity-Relationship Diagram & Data Model

This document describes the data model of the Manufacturing360 pipeline at three levels
(conceptual, logical, physical), the grain of every dimension and fact table, and the join paths
analysts and the Streamlit dashboard use.

Contents

1. [Entities at a glance](#1-entities-at-a-glance)
2. [Entity-Relationship Diagram](#2-entity-relationship-diagram)
3. [Conceptual model](#3-conceptual-model)
4. [Logical model](#4-logical-model)
5. [Physical model](#5-physical-model-snowflake--dbt)
6. [Grain definitions](#6-grain-definitions)
7. [Join paths](#7-join-paths)
8. [Data flow across layers](#8-data-flow-across-layers)
9. [Integrity rules enforced by dbt](#9-integrity-rules-enforced-by-dbt)

---

## 1. Entities at a glance

| # | Entity | Role | Primary key | Foreign keys | Source CSV | Batch 1 rows | Batch 2 rows |
|---|--------|------|-------------|--------------|------------|-------------:|-------------:|
| 1 | **Products** | Dimension | `product_id` | – | `products.csv` | 200 | 200 (re-delivered; 38 with changed cost/category) |
| 2 | **Machines** | Dimension | `machine_id` | – | `machines.csv` | 100 | 100 (re-delivered) |
| 3 | **Suppliers** | Dimension | `supplier_id` | – | `suppliers.csv` | 50 | 50 (re-delivered; 16 with changed rating / lead time) |
| 4 | **Production Orders** | Fact | `production_order_id` | `product_id` → Products, `machine_id` → Machines | `production_orders.csv` | 3,000 | 1,000 new |
| 5 | **Supplier Deliveries** | Fact | `delivery_id` | `supplier_id` → Suppliers, `product_id` → Products | `supplier_deliveries.csv` | 1,650 | 550 new |

Row counts are the cumulative RAW counts documented in `snowflake/README.md` (batch 1) and
`docs/pipeline_simulation_and_monitoring.md` (400 / 200 / 100 / 4,000 / 2,200 in RAW after batch 2,
because RAW is append-only and keeps one row per source file).

---

## 2. Entity-Relationship Diagram

### 2.1 Business ERD (attributes, PK, FK, cardinality)

```mermaid
erDiagram
    PRODUCTS ||--o{ PRODUCTION_ORDERS : "is produced in"
    MACHINES ||--o{ PRODUCTION_ORDERS : "runs"
    SUPPLIERS ||--o{ SUPPLIER_DELIVERIES : "makes"
    PRODUCTS ||--o{ SUPPLIER_DELIVERIES : "is delivered in"

    PRODUCTS {
        VARCHAR product_id PK "e.g. P0001"
        VARCHAR name
        VARCHAR category
        DECIMAL unit_cost "12,2"
        INTEGER stock_quantity
        INTEGER reorder_level
        INTEGER maximum_stock_level
    }

    MACHINES {
        VARCHAR machine_id PK "e.g. M001"
        VARCHAR production_line "e.g. L09"
        VARCHAR type
        INTEGER capacity_units_per_hour
        DATE installation_date
        DATE last_maintenance_date
        INTEGER maintenance_interval_days
        VARCHAR status
    }

    SUPPLIERS {
        VARCHAR supplier_id PK "e.g. SUP001"
        VARCHAR name
        VARCHAR country
        VARCHAR material_category
        INTEGER contracted_lead_time_days
        DECIMAL rating "3,2"
    }

    PRODUCTION_ORDERS {
        VARCHAR production_order_id PK "e.g. PO00001"
        VARCHAR product_id FK "FK to PRODUCTS"
        VARCHAR machine_id FK "FK to MACHINES"
        INTEGER planned_quantity
        INTEGER produced_quantity
        INTEGER defective_quantity
        TIMESTAMP_NTZ start_time
        TIMESTAMP_NTZ end_time
        INTEGER downtime_minutes
        VARCHAR status
    }

    SUPPLIER_DELIVERIES {
        VARCHAR delivery_id PK "e.g. SD00001"
        VARCHAR supplier_id FK "FK to SUPPLIERS"
        VARCHAR product_id FK "FK to PRODUCTS"
        INTEGER ordered_quantity
        INTEGER received_quantity
        INTEGER defective_quantity
        DATE promised_date
        DATE actual_date
        VARCHAR status
    }
```

**Cardinality reading guide**

| Relationship | Cardinality | Meaning |
|--------------|-------------|---------|
| Products → Production Orders | 1 : 0..N | A product may have zero or many production orders; each order produces exactly one product. |
| Machines → Production Orders | 1 : 0..N | A machine may run zero or many orders; each order runs on exactly one machine. |
| Suppliers → Supplier Deliveries | 1 : 0..N | A supplier may have zero or many deliveries; each delivery comes from exactly one supplier. |
| Products → Supplier Deliveries | 1 : 0..N | A product may be delivered zero or many times; each delivery is for exactly one product. |
| Suppliers ↔ Products | M : N (resolved by Supplier Deliveries) | Suppliers and products are linked only through delivery events. |
| Machines ↔ Products | M : N (resolved by Production Orders) | Machines and products are linked only through production orders. |

### 2.2 Star-schema view of the MARTS layer

The MARTS layer exposes the entities as a constellation (two fact tables sharing the
`dim_products` dimension). The dimensions are enriched with the intermediate-layer metrics.

```mermaid
erDiagram
    dim_products ||--o{ fct_production_orders : "product_id"
    dim_machines ||--o{ fct_production_orders : "machine_id"
    dim_suppliers ||--o{ fct_supplier_deliveries : "supplier_id"
    dim_products ||--o{ fct_supplier_deliveries : "product_id"

    dim_products {
        VARCHAR product_id PK
        VARCHAR product_name
        VARCHAR category
        DECIMAL unit_cost
        INTEGER stock_quantity
        INTEGER reorder_level
        INTEGER maximum_stock_level
        VARCHAR stock_status "LOW_STOCK / OVERSTOCK / OK"
        INTEGER units_to_reorder
        NUMBER stock_health_score
        NUMBER stock_value
        INTEGER total_production_orders
        INTEGER total_planned_quantity
        INTEGER total_produced_quantity
        INTEGER total_defective_quantity
        NUMBER avg_efficiency_pct
        NUMBER defect_rate_pct
    }

    dim_machines {
        VARCHAR machine_id PK
        VARCHAR production_line
        VARCHAR machine_type
        VARCHAR status
        INTEGER capacity_units_per_hour
        DATE last_maintenance_date
        INTEGER maintenance_interval_days
        DATE next_maintenance_due_date
        INTEGER total_orders
        NUMBER total_available_hours
        NUMBER total_run_hours
        NUMBER total_downtime_hours
        NUMBER utilization_pct
        BOOLEAN is_maintenance_overdue
        VARCHAR maintenance_status "Overdue / Due Soon / Up To Date"
    }

    dim_suppliers {
        VARCHAR supplier_id PK
        VARCHAR supplier_name
        VARCHAR country
        VARCHAR material_category
        INTEGER contracted_lead_time_days
        DECIMAL rating
        INTEGER total_deliveries
        NUMBER on_time_delivery_pct
        NUMBER avg_delay_days
        NUMBER supplier_defect_rate_pct
        NUMBER performance_score
        INTEGER supplier_performance_rank
        VARCHAR supplier_performance_tier
    }

    fct_production_orders {
        VARCHAR production_order_id PK
        VARCHAR product_id FK
        VARCHAR machine_id FK
        VARCHAR status
        TIMESTAMP_NTZ start_time
        TIMESTAMP_NTZ end_time
        DATE start_date
        INTEGER planned_quantity
        INTEGER produced_quantity
        INTEGER defective_quantity
        INTEGER good_quantity
        NUMBER efficiency_pct
        NUMBER yield_pct
        NUMBER defect_rate_pct
        NUMBER duration_hours
        INTEGER downtime_minutes
        NUMBER downtime_hours
    }

    fct_supplier_deliveries {
        VARCHAR delivery_id PK
        VARCHAR supplier_id FK
        VARCHAR product_id FK
        VARCHAR status
        DATE promised_date
        DATE actual_date
        INTEGER ordered_quantity
        INTEGER received_quantity
        INTEGER defective_quantity
        NUMBER fulfillment_pct
        NUMBER defect_rate_pct
        INTEGER delay_days
        BOOLEAN is_on_time
        BOOLEAN is_late
        BOOLEAN is_early
    }
```

### 2.3 Slowly-changing dimension history (SNAPSHOTS)

```mermaid
erDiagram
    stg_products ||--o{ snap_products : "snapshot (check: unit_cost, category)"
    stg_suppliers ||--o{ snap_suppliers : "snapshot (check: contracted_lead_time_days, rating)"

    snap_products {
        VARCHAR product_id "business key"
        VARCHAR dbt_scd_id PK "surrogate key per version"
        DECIMAL unit_cost "tracked"
        VARCHAR category "tracked"
        TIMESTAMP dbt_valid_from
        TIMESTAMP dbt_valid_to "NULL = current"
    }

    snap_suppliers {
        VARCHAR supplier_id "business key"
        VARCHAR dbt_scd_id PK "surrogate key per version"
        INTEGER contracted_lead_time_days "tracked"
        DECIMAL rating "tracked"
        TIMESTAMP dbt_valid_from
        TIMESTAMP dbt_valid_to "NULL = current"
    }
```

---

## 3. Conceptual model

The conceptual model states **what the business cares about**, independent of any technology.

| Concept | Business meaning | Key relationships |
|---------|------------------|-------------------|
| **Product** | An item the plant makes and stocks; has a cost and inventory thresholds. | Is produced by Production Orders; is received through Supplier Deliveries. |
| **Machine** | A piece of equipment on a production line with a rated capacity and a maintenance schedule. | Runs Production Orders. |
| **Supplier** | An external company that delivers materials under a contracted lead time and has a quality rating. | Makes Supplier Deliveries. |
| **Production Order** | A request to make a quantity of one product on one machine within a time window. | Belongs to one Product and one Machine. |
| **Supplier Delivery** | A shipment from one supplier for one product, promised for one date and delivered on another. | Belongs to one Supplier and one Product. |

Business questions the model must answer (from the brief):

| Business objective | Concepts involved |
|--------------------|-------------------|
| Production efficiency (planned vs produced, yield, defect rate) | Production Order, Product, Machine |
| Machine utilization, downtime and maintenance-due alerts | Machine, Production Order |
| Inventory management (low stock, overstock, units to reorder) | Product |
| Supplier performance (on-time %, lead-time variance, defect rate) | Supplier, Supplier Delivery |
| Quality control (defect analysis by product and machine) | Production Order, Product, Machine |

```mermaid
flowchart LR
    S[Supplier] -- makes --> D[Supplier Delivery]
    D -- delivers --> P[Product]
    P -- is produced in --> O[Production Order]
    M[Machine] -- runs --> O
```

---

## 4. Logical model

The logical model fixes **entities, attributes, keys and normalisation** without Snowflake specifics.
All five entities are in third normal form: every non-key attribute depends on the key of its own
entity only.

| Entity | Attribute | Logical type | Null? | Key |
|--------|-----------|--------------|-------|-----|
| Product | product_id | Identifier | No | **PK** |
| | name | Text | No | |
| | category | Text (domain of 12 categories) | No | |
| | unit_cost | Decimal(12,2) | No | |
| | stock_quantity | Whole number | No | |
| | reorder_level | Whole number | No | |
| | maximum_stock_level | Whole number | No | |
| Machine | machine_id | Identifier | No | **PK** |
| | production_line | Text | No | |
| | type | Text (domain of 8 machine types) | No | |
| | capacity_units_per_hour | Whole number | No | |
| | installation_date | Date | No | |
| | last_maintenance_date | Date | No | |
| | maintenance_interval_days | Whole number | No | |
| | status | Text (Operational, Under Maintenance, Breakdown, Idle) | No | |
| Supplier | supplier_id | Identifier | No | **PK** |
| | name | Text | No | |
| | country | Text | No | |
| | material_category | Text (domain of 9 categories) | No | |
| | contracted_lead_time_days | Whole number | No | |
| | rating | Decimal(3,2), 0–5 | No | |
| Production Order | production_order_id | Identifier | No | **PK** |
| | product_id | Identifier | No | **FK** → Product |
| | machine_id | Identifier | No | **FK** → Machine |
| | planned_quantity | Whole number | No | |
| | produced_quantity | Whole number | No | |
| | defective_quantity | Whole number | No | |
| | start_time | Timestamp | No | |
| | end_time | Timestamp | No | |
| | downtime_minutes | Whole number | No | |
| | status | Text (Completed, Partially Completed, Failed) | No | |
| Supplier Delivery | delivery_id | Identifier | No | **PK** |
| | supplier_id | Identifier | No | **FK** → Supplier |
| | product_id | Identifier | No | **FK** → Product |
| | ordered_quantity | Whole number | No | |
| | received_quantity | Whole number | No | |
| | defective_quantity | Whole number | No | |
| | promised_date | Date | No | |
| | actual_date | Date | No | |
| | status | Text (On Time, Early, Delayed) | No | |

Logical constraints (enforced as dbt tests, see [section 9](#9-integrity-rules-enforced-by-dbt)):

* Every primary key is unique and not null.
* Every foreign key resolves to an existing primary key (`relationships` tests).
* `defective_quantity <= produced_quantity` (orders), `defective_quantity <= received_quantity` (deliveries).
* `start_time <= end_time`; `reorder_level <= maximum_stock_level`.

---

## 5. Physical model (Snowflake + dbt)

Everything lives in database `MANUFACTURING360`, warehouse `WH_MANUFACTURING360` (X-Small,
auto-suspend), owned by `ROLE_ENGINEER`; `ROLE_ANALYST` has read access on `MARTS` (and `SNAPSHOTS`).

| Schema | Created by | Materialization | Objects | Purpose |
|--------|-----------|-----------------|---------|---------|
| `RAW` | `snowflake/02`, `04`, `05` | Tables | `PRODUCTS`, `MACHINES`, `SUPPLIERS`, `PRODUCTION_ORDERS`, `SUPPLIER_DELIVERIES`, `AUDIT_LOG`, `FF_CSV`, `STG_MANUFACTURING360`, `SP_LOAD_RAW`, `TSK_LOAD_RAW_DAILY` | CSV data loaded as-is (all `VARCHAR`) plus `_source_file` / `_loaded_at`. |
| `STAGING` | dbt | **View** | `stg_products`, `stg_machines`, `stg_suppliers`, `stg_production_orders`, `stg_supplier_deliveries` | Typed, trimmed, standardised, de-duplicated. |
| `INTERMEDIATE` | dbt | **View** | `int_production_efficiency`, `int_machine_utilization`, `int_stock_status`, `int_supplier_performance` | Business metrics and flags. |
| `MARTS` | dbt | **Table** | `dim_products`, `dim_machines`, `dim_suppliers`, `fct_production_orders`, `fct_supplier_deliveries` | Final analytics tables (read by Streamlit and BI). |
| `SNAPSHOTS` | dbt | Table (SCD Type 2) | `snap_products`, `snap_suppliers` | Change history for product cost/category and supplier lead time/rating. |
| `APP` | `snowflake/09` | – | `MANUFACTURING360_DASHBOARD` (Streamlit) | Dashboard hosting. |

### Physical keys

Snowflake does not enforce `PRIMARY KEY` / `FOREIGN KEY` constraints on standard tables, so keys
are **declared logically and enforced by dbt tests**.

| Table (MARTS) | Primary key | Foreign keys | Enforced by |
|---------------|-------------|--------------|-------------|
| `dim_products` | `product_id` | – | `unique`, `not_null` |
| `dim_machines` | `machine_id` | – | `unique`, `not_null` |
| `dim_suppliers` | `supplier_id` | – | `unique`, `not_null` |
| `fct_production_orders` | `production_order_id` | `product_id` → `dim_products.product_id`; `machine_id` → `dim_machines.machine_id` | `unique`, `not_null`, `relationships` |
| `fct_supplier_deliveries` | `delivery_id` | `supplier_id` → `dim_suppliers.supplier_id`; `product_id` → `dim_products.product_id` | `unique`, `not_null`, `relationships` |
| `snap_products` | `dbt_scd_id` (business key `product_id`) | – | dbt snapshot |
| `snap_suppliers` | `dbt_scd_id` (business key `supplier_id`) | – | dbt snapshot |

Natural business keys are used as keys (no surrogate keys in the dimensions) because the IDs are
stable, unique and already present in the source data.

---

## 6. Grain definitions

| Table | Layer | Grain (one row per …) | Unique key | Notes |
|-------|-------|-----------------------|------------|-------|
| `RAW.PRODUCTS` | RAW | product **per loaded file** | none | Batch 2 appends a second row per product. |
| `RAW.MACHINES` | RAW | machine per loaded file | none | |
| `RAW.SUPPLIERS` | RAW | supplier per loaded file | none | |
| `RAW.PRODUCTION_ORDERS` | RAW | production order per loaded file | none | |
| `RAW.SUPPLIER_DELIVERIES` | RAW | delivery per loaded file | none | |
| `stg_products` | STAGING | product | `product_id` | Latest `_loaded_at` wins. |
| `stg_machines` | STAGING | machine | `machine_id` | Latest `_loaded_at` wins. |
| `stg_suppliers` | STAGING | supplier | `supplier_id` | Latest `_loaded_at` wins. |
| `stg_production_orders` | STAGING | production order | `production_order_id` | Latest `_loaded_at` wins. |
| `stg_supplier_deliveries` | STAGING | supplier delivery | `delivery_id` | Latest `_loaded_at` wins. |
| `int_production_efficiency` | INTERMEDIATE | production order | `production_order_id` | Order, product and machine KPIs. |
| `int_machine_utilization` | INTERMEDIATE | machine | `machine_id` | Aggregates all orders of the machine; machines with no orders are kept (zeroed). |
| `int_stock_status` | INTERMEDIATE | product | `product_id` | Current stock position only. |
| `int_supplier_performance` | INTERMEDIATE | supplier | `supplier_id` | Aggregates all deliveries of the supplier. |
| `dim_products` | MARTS | product | `product_id` | Stock status + lifetime production totals. |
| `dim_machines` | MARTS | machine | `machine_id` | Utilization + maintenance status. |
| `dim_suppliers` | MARTS | supplier | `supplier_id` | Delivery performance, rank and tier. |
| `fct_production_orders` | MARTS | production order | `production_order_id` | Additive measures: planned, produced, defective, good quantity, duration, downtime. |
| `fct_supplier_deliveries` | MARTS | supplier delivery | `delivery_id` | Additive measures: ordered, received, defective quantity; `delay_days`. |
| `snap_products` | SNAPSHOTS | **product version** (product × validity interval) | `dbt_scd_id` | A new row when `unit_cost` or `category` changes. |
| `snap_suppliers` | SNAPSHOTS | **supplier version** (supplier × validity interval) | `dbt_scd_id` | A new row when `contracted_lead_time_days` or `rating` changes. |

**Aggregating facts safely.** Facts are at the lowest grain, so sums are safe at any level.
Percentages must be **recomputed from summed numerators and denominators**
(e.g. `SUM(produced_quantity) * 100.0 / SUM(planned_quantity)`) and never averaged across rows.
The Streamlit app follows this rule.

---

## 7. Join paths

All joins are equi-joins on the natural keys and are many-to-one from fact to dimension, so they do
not multiply fact rows.

| Question | Join path | Join condition(s) |
|----------|-----------|-------------------|
| Efficiency / yield / defects by **product** | `fct_production_orders` → `dim_products` | `f.product_id = p.product_id` |
| Efficiency / defects by **machine / line** | `fct_production_orders` → `dim_machines` | `f.machine_id = m.machine_id` |
| Defects by **product and machine** | `fct_production_orders` → `dim_products` + `dim_machines` | both of the above |
| Supplier delivery performance | `fct_supplier_deliveries` → `dim_suppliers` | `d.supplier_id = s.supplier_id` |
| What each supplier delivers (by product category) | `fct_supplier_deliveries` → `dim_suppliers` + `dim_products` | `d.supplier_id = s.supplier_id` and `d.product_id = p.product_id` |
| Supply vs production per product | `fct_supplier_deliveries` ↔ `dim_products` ↔ `fct_production_orders` | join **through** `dim_products` on `product_id`; aggregate each fact **before** joining to avoid a fan-out |
| Cost / rating history | `snap_products` / `snap_suppliers` | filter `dbt_valid_to IS NULL` for current rows; join to facts on `product_id` / `supplier_id` for "as-of" analysis |

### Reference queries

```sql
-- Defect rate by production line and product category
SELECT m.production_line,
       p.category,
       SUM(f.defective_quantity) * 100.0 / NULLIF(SUM(f.produced_quantity), 0) AS defect_rate_pct
FROM   MANUFACTURING360.MARTS.FCT_PRODUCTION_ORDERS f
JOIN   MANUFACTURING360.MARTS.DIM_MACHINES  m ON f.machine_id = m.machine_id
JOIN   MANUFACTURING360.MARTS.DIM_PRODUCTS  p ON f.product_id = p.product_id
GROUP  BY m.production_line, p.category
ORDER  BY defect_rate_pct DESC;

-- On-time delivery by supplier country
SELECT s.country,
       COUNT_IF(d.is_on_time) * 100.0 / COUNT(*) AS on_time_delivery_pct,
       AVG(GREATEST(d.delay_days, 0))            AS avg_delay_days
FROM   MANUFACTURING360.MARTS.FCT_SUPPLIER_DELIVERIES d
JOIN   MANUFACTURING360.MARTS.DIM_SUPPLIERS s ON d.supplier_id = s.supplier_id
GROUP  BY s.country
ORDER  BY on_time_delivery_pct;

-- Product cost history from the SCD Type 2 snapshot
SELECT product_id, unit_cost, category, dbt_valid_from, dbt_valid_to
FROM   MANUFACTURING360.SNAPSHOTS.SNAP_PRODUCTS
WHERE  product_id = 'P0001'
ORDER  BY dbt_valid_from;
```

---

## 8. Data flow across layers

```mermaid
flowchart LR
    subgraph SRC[Source]
        CSV[CSV files<br/>batch1 / batch2]
    end
    subgraph RAW[RAW schema]
        R1[PRODUCTS]
        R2[MACHINES]
        R3[SUPPLIERS]
        R4[PRODUCTION_ORDERS]
        R5[SUPPLIER_DELIVERIES]
        AUD[AUDIT_LOG]
    end
    subgraph STG[STAGING views]
        S1[stg_products]
        S2[stg_machines]
        S3[stg_suppliers]
        S4[stg_production_orders]
        S5[stg_supplier_deliveries]
    end
    subgraph INT[INTERMEDIATE views]
        I1[int_production_efficiency]
        I2[int_machine_utilization]
        I3[int_stock_status]
        I4[int_supplier_performance]
    end
    subgraph MART[MARTS tables]
        D1[dim_products]
        D2[dim_machines]
        D3[dim_suppliers]
        F1[fct_production_orders]
        F2[fct_supplier_deliveries]
    end
    subgraph SNAP[SNAPSHOTS]
        N1[snap_products]
        N2[snap_suppliers]
    end
    APP[Streamlit in Snowflake]

    CSV -- "PUT + SP_LOAD_RAW (COPY INTO)" --> R1 & R2 & R3 & R4 & R5
    R1 & R2 & R3 & R4 & R5 -. "run log" .-> AUD
    R1 --> S1
    R2 --> S2
    R3 --> S3
    R4 --> S4
    R5 --> S5
    S4 --> I1
    I1 --> I2
    S2 --> I2
    S1 --> I3
    S3 --> I4
    S5 --> I4
    I3 --> D1
    I1 --> D1
    I2 --> D2
    I4 --> D3
    I1 --> F1
    S5 --> F2
    S1 --> N1
    S3 --> N2
    D1 & D2 & D3 & F1 & F2 --> APP
```

Lineage per model:

| Model | Built from |
|-------|-----------|
| `stg_*` | `source('raw', <table>)` |
| `int_production_efficiency` | `stg_production_orders` |
| `int_machine_utilization` | `stg_machines`, `int_production_efficiency` |
| `int_stock_status` | `stg_products` |
| `int_supplier_performance` | `stg_suppliers`, `stg_supplier_deliveries` |
| `dim_products` | `int_stock_status`, `int_production_efficiency` |
| `dim_machines` | `int_machine_utilization` |
| `dim_suppliers` | `int_supplier_performance` |
| `fct_production_orders` | `int_production_efficiency` |
| `fct_supplier_deliveries` | `stg_supplier_deliveries` |
| `snap_products` | `stg_products` |
| `snap_suppliers` | `stg_suppliers` |

---

## 9. Integrity rules enforced by dbt

| Rule | Where | Test type |
|------|-------|-----------|
| PK unique and not null | every `stg_`, `int_` and mart model | `unique`, `not_null` |
| `fct_production_orders.product_id` exists in `dim_products` | MARTS | `relationships` |
| `fct_production_orders.machine_id` exists in `dim_machines` | MARTS | `relationships` |
| `fct_supplier_deliveries.supplier_id` exists in `dim_suppliers` | MARTS | `relationships` |
| `fct_supplier_deliveries.product_id` exists in `dim_products` | MARTS | `relationships` |
| `int_production_efficiency` product / machine FKs exist in staging | INTERMEDIATE | `relationships` |
| Status domains (machine, order, delivery, stock status, maintenance status, supplier tier) | STAGING, MARTS | `accepted_values` |
| Utilization 0–100, on-time % 0–100, `units_to_reorder` ≥ 0, `stock_health_score` 0–100, delay ≥ 0 | INTERMEDIATE | `dbt_utils.accepted_range` |
| `defective_quantity <= produced_quantity` | `tests/assert_defective_le_produced.sql` | singular (business rule) |
| `reorder_level <= maximum_stock_level` | `tests/assert_reorder_le_max_stock.sql` | singular (business rule) |
| `received_quantity >= 0` and `defective_quantity <= received_quantity` | `tests/assert_delivery_quantities_valid.sql` | singular (business rule) |
| `start_time <= end_time` | `tests/assert_production_order_dates_valid.sql` | singular (business rule) |

Total: 101 tests compile (97 generic + 4 singular), as verified in Sub-Task 6.
