# Manufacturing360 – Data Model

## 1. Entities and relationships

```mermaid
erDiagram
    PRODUCTS ||--o{ PRODUCTION_ORDERS : "is produced in"
    MACHINES ||--o{ PRODUCTION_ORDERS : "runs"
    PRODUCTS ||--o{ SUPPLIER_DELIVERIES : "is supplied by"
    SUPPLIERS ||--o{ SUPPLIER_DELIVERIES : "makes"

    PRODUCTS {
        string  product_id PK
        string  name
        string  category
        decimal unit_cost
        int     stock_quantity
        int     reorder_level
        int     maximum_stock_level
    }
    MACHINES {
        string  machine_id PK
        string  production_line
        string  type
        int     capacity_units_per_hour
        date    installation_date
        date    last_maintenance_date
        int     maintenance_interval_days
        string  status
    }
    PRODUCTION_ORDERS {
        string    production_order_id PK
        string    product_id FK
        string    machine_id FK
        int       planned_quantity
        int       produced_quantity
        int       defective_quantity
        timestamp start_time
        timestamp end_time
        int       downtime_minutes
        string    status
    }
    SUPPLIERS {
        string  supplier_id PK
        string  name
        string  country
        string  material_category
        int     contracted_lead_time_days
        decimal rating
    }
    SUPPLIER_DELIVERIES {
        string delivery_id PK
        string supplier_id FK
        string product_id FK
        int    ordered_quantity
        int    received_quantity
        int    defective_quantity
        date   promised_date
        date   actual_date
        string status
    }
```

## 2. Keys and join paths

| Table | Primary key | Foreign keys | Used for |
|---|---|---|---|
| `products` | `product_id` | – | Stock status, unit cost, category filters |
| `machines` | `machine_id` | – | Utilization, downtime, maintenance alerts |
| `suppliers` | `supplier_id` | – | Supplier ranking, ratings, lead times |
| `production_orders` | `production_order_id` | `product_id` → `products.product_id`<br>`machine_id` → `machines.machine_id` | Efficiency, yield and defect rate by product and machine |
| `supplier_deliveries` | `delivery_id` | `supplier_id` → `suppliers.supplier_id`<br>`product_id` → `products.product_id` | On-time %, delay, lead-time variance, defect rate |

Cardinality:
- One product has many production orders and many deliveries (1 : N).
- One machine has many production orders (1 : N).
- One supplier has many deliveries (1 : N).
- Products and machines are linked only through `production_orders`.
- Products and suppliers are linked only through `supplier_deliveries`.
- Both links are M : N relationships.

## 3. Dependencies (load / build order)

```mermaid
flowchart LR
    P[products] --> PO[production_orders]
    M[machines] --> PO
    P --> SD[supplier_deliveries]
    S[suppliers] --> SD
```

Load the parent tables (`products`, `machines`, `suppliers`) first. Then load the child tables (`production_orders`, `supplier_deliveries`).

## 4. Metrics and the columns behind them

| Business objective | Metric | Source columns |
|---|---|---|
| Production efficiency | efficiency % = produced / planned<br>yield % = (produced − defective) / produced<br>defect rate = defective / produced | `production_orders.planned_quantity`, `produced_quantity`, `defective_quantity` |
| Machine utilization | run hours = (end − start) − downtime<br>utilization % = run hours / available hours<br>maintenance overdue = `last_maintenance_date` + `maintenance_interval_days` < today | `production_orders.start_time`, `end_time`, `downtime_minutes`, `machines.*` |
| Inventory | LOW_STOCK if stock < `reorder_level`<br>OVERSTOCK if stock > `maximum_stock_level`<br>units to reorder = `maximum_stock_level` − stock (low stock only) | `products.*` |
| Supplier performance | on-time % = deliveries with `actual_date` <= `promised_date` / all deliveries<br>average delay (days)<br>lead-time variance = actual lead time − `contracted_lead_time_days`<br>defect rate = defective / received | `supplier_deliveries.*`, `suppliers.*` |
| Quality control | defect rate by product and by machine | `production_orders.*` joined to `products` and `machines` |

## 5. Conventions
- Dates are ISO `YYYY-MM-DD`. Timestamps are `YYYY-MM-DD HH:MM:SS`.
- Cancelled production orders have `end_time` empty, `produced_quantity` 0 and `downtime_minutes` 0.
- Snowflake object names use the prefixes `ROLE_`, `WH_`, `FF_`, `STG_`, `SP_`, `TSK_` and `AUDIT_LOG`.
- dbt model names use the prefixes `stg_`, `int_`, `dim_`, `fct_` and `snap_`.
