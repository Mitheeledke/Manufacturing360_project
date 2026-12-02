# Manufacturing360 – Data Dictionary

Source: `Datasets/igenerated/batch1` and `batch2`, produced by `scripts/generate_data.py`.
In Snowflake `RAW`, every column is `VARCHAR` and each table has two extra load-metadata columns.
The **Type** column below is the intended type after dbt staging.

Load-metadata columns on every RAW table:

| Column | Type | Description |
|---|---|---|
| `_source_file` | VARCHAR | Stage file the row came from |
| `_loaded_at` | TIMESTAMP_NTZ | When the row was loaded |

## products (`RAW.PRODUCTS`)
Primary key: `product_id`

| Column | Type | Description | Rules / example |
|---|---|---|---|
| product_id | VARCHAR | Unique product identifier | `P1` |
| name | VARCHAR | Product name | `Premium Yoga Mat` |
| category | VARCHAR | Product category | `Fitness`, `Electronics`, ... (8 categories) |
| unit_cost | NUMBER(12,2) | Cost per unit | > 0; tracked by snapshot |
| stock_quantity | INTEGER | Units currently in stock | >= 0 |
| reorder_level | INTEGER | Stock below this is LOW_STOCK | < maximum_stock_level |
| maximum_stock_level | INTEGER | Stock above this is OVERSTOCK | > reorder_level |

## machines (`RAW.MACHINES`)
Primary key: `machine_id`

| Column | Type | Description | Rules / example |
|---|---|---|---|
| machine_id | VARCHAR | Unique machine identifier | `M1` |
| production_line | VARCHAR | Production line the machine belongs to | `L01`–`L10` |
| type | VARCHAR | Machine type | `CNC Mill`, `Assembly Machine`, ... |
| capacity_units_per_hour | INTEGER | Maximum output per hour | 60–240 |
| installation_date | DATE | Date installed | ISO `YYYY-MM-DD` |
| last_maintenance_date | DATE | Date of last maintenance | >= installation_date |
| maintenance_interval_days | INTEGER | Days allowed between maintenance | 30–180 |
| status | VARCHAR | Current machine state | `Operational`, `Under Maintenance`, `Idle`, `Breakdown` |

## suppliers (`RAW.SUPPLIERS`)
Primary key: `supplier_id`

| Column | Type | Description | Rules / example |
|---|---|---|---|
| supplier_id | VARCHAR | Unique supplier identifier | `SUP1` |
| name | VARCHAR | Supplier name | `Voltra Materials` |
| country | VARCHAR | Country of the supplier | `India` |
| material_category | VARCHAR | Material the supplier provides | `Packaging Materials` |
| contracted_lead_time_days | INTEGER | Agreed delivery lead time | 2–30; tracked by snapshot |
| rating | NUMBER(2,1) | Supplier rating | 1.0–5.0; tracked by snapshot |

## production_orders (`RAW.PRODUCTION_ORDERS`)
Primary key: `production_order_id`.
Foreign keys: `product_id` → products, `machine_id` → machines.

| Column | Type | Description | Rules / example |
|---|---|---|---|
| production_order_id | VARCHAR | Unique order identifier | `PO1` |
| product_id | VARCHAR | Product being produced | FK to products |
| machine_id | VARCHAR | Machine running the order | FK to machines |
| planned_quantity | INTEGER | Units planned | > 0 |
| produced_quantity | INTEGER | Units actually produced | 0 ≤ value ≤ planned |
| defective_quantity | INTEGER | Defective units | 0 ≤ value ≤ produced |
| start_time | TIMESTAMP_NTZ | Order start | `YYYY-MM-DD HH:MM:SS` |
| end_time | TIMESTAMP_NTZ | Order end | Empty for Cancelled; otherwise > start_time |
| downtime_minutes | INTEGER | Minutes of downtime during the order | >= 0; 0 for Cancelled |
| status | VARCHAR | Order state | `Completed`, `Cancelled` |

## supplier_deliveries (`RAW.SUPPLIER_DELIVERIES`)
Primary key: `delivery_id`.
Foreign keys: `supplier_id` → suppliers, `product_id` → products.

| Column | Type | Description | Rules / example |
|---|---|---|---|
| delivery_id | VARCHAR | Unique delivery identifier | `SD1` |
| supplier_id | VARCHAR | Supplier making the delivery | FK to suppliers |
| product_id | VARCHAR | Product delivered | FK to products |
| ordered_quantity | INTEGER | Units ordered | 50–5000 |
| received_quantity | INTEGER | Units received | <= ordered |
| defective_quantity | INTEGER | Defective units received | <= received |
| promised_date | DATE | Date promised by the supplier | ISO |
| actual_date | DATE | Date actually received | ISO |
| status | VARCHAR | Delivery state | `On Time` (actual <= promised), `Delayed` (actual > promised) |

## Audit table: `RAW.AUDIT_LOG`

| Column | Type | Description |
|---|---|---|
| audit_id | NUMBER (auto) | Row identifier |
| run_id | VARCHAR | One value per `SP_LOAD_RAW` call |
| table_name | VARCHAR | RAW table loaded |
| file_name | VARCHAR | Stage file loaded |
| rows_loaded | NUMBER | Rows inserted |
| rows_rejected | NUMBER | Rows skipped due to errors |
| status | VARCHAR | `SUCCESS`, `PARTIAL`, `FAILED`, `SKIPPED` |
| error_message | VARCHAR | First error, if any |
| load_time | TIMESTAMP_NTZ | When the row was written |

## Metric definitions (built in dbt)

| Metric | Formula |
|---|---|
| Efficiency % | produced_quantity / planned_quantity |
| Yield % | (produced_quantity − defective_quantity) / produced_quantity |
| Defect rate (orders) | defective_quantity / produced_quantity |
| Run hours | (end_time − start_time) in hours − downtime_minutes / 60 |
| Maintenance overdue | last_maintenance_date + maintenance_interval_days < today |
| Stock status | LOW_STOCK if stock < reorder_level; OVERSTOCK if stock > maximum_stock_level; else OK |
| Units to reorder | maximum_stock_level − stock_quantity, for LOW_STOCK only |
| On-time delivery % | deliveries with actual_date <= promised_date / all deliveries |
| Average delay (days) | average of (actual_date − promised_date) over delayed deliveries |
| Supplier defect rate | defective_quantity / received_quantity |
