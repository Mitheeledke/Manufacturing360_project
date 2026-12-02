# Data profile – `Datasets/igenerated/batch2`

## 1. Column profile (row counts, nulls, distinct values, ranges)

### products (240 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| product_id | 0 | 240 | P1 | P99 |
| name | 0 | 240 | Classic Balsamic Vinaigrette | Value Yoga Mat |
| category | 0 | 8 | Apparel | Personal Care |
| unit_cost | 0 | 240 | 280.58 | 8620.36 |
| stock_quantity | 0 | 149 | 0.0 | 448.0 |
| reorder_level | 0 | 51 | 10.0 | 60.0 |
| maximum_stock_level | 0 | 102 | 33.0 | 348.0 |

### suppliers (50 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| supplier_id | 0 | 50 | SUP1 | SUP9 |
| name | 0 | 50 | Aibox Group | Zentro Works |
| country | 0 | 9 | Brazil | Vietnam |
| material_category | 0 | 8 | Chemicals | Textiles and Fabrics |
| contracted_lead_time_days | 0 | 22 | 3.0 | 30.0 |
| rating | 0 | 20 | 2.5 | 5.0 |

### production_orders (1,159 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| production_order_id | 0 | 1159 | PO10012 | PO11170 |
| product_id | 0 | 240 | P1 | P99 |
| machine_id | 0 | 30 | M1 | M9 |
| planned_quantity | 0 | 872 | 183.0 | 2874.0 |
| produced_quantity | 0 | 819 | 0.0 | 2568.0 |
| defective_quantity | 0 | 78 | 0.0 | 158.0 |
| start_time | 0 | 1158 | 2026-11-01 00:00:00 | 2026-11-30 16:10:15 |
| end_time | 55 | 1104 | 2026-11-01 07:33:47 | 2026-11-30 23:34:09 |
| downtime_minutes | 0 | 135 | 0.0 | 300.0 |
| status | 0 | 2 | Cancelled | Completed |

### supplier_deliveries (375 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| delivery_id | 0 | 375 | SD3001 | SD3375 |
| supplier_id | 0 | 50 | SUP1 | SUP9 |
| product_id | 0 | 181 | P100 | P99 |
| ordered_quantity | 0 | 335 | 123.0 | 5000.0 |
| received_quantity | 0 | 335 | 123.0 | 5000.0 |
| defective_quantity | 0 | 69 | 1.0 | 175.0 |
| promised_date | 0 | 15 | 2026-11-01 | 2026-11-15 |
| actual_date | 0 | 32 | 2026-10-29 | 2026-12-04 |
| status | 0 | 2 | Delayed | On Time |

## 2. Integrity and business-rule checks

| Result | Check | Detail |
|---|---|---|
| PASS | products: primary key `product_id` unique and not null | 0 duplicates |
| PASS | products: no fully duplicated rows | 0 duplicates |
| PASS | suppliers: primary key `supplier_id` unique and not null | 0 duplicates |
| PASS | suppliers: no fully duplicated rows | 0 duplicates |
| PASS | production_orders: primary key `production_order_id` unique and not null | 0 duplicates |
| PASS | production_orders: no fully duplicated rows | 0 duplicates |
| PASS | supplier_deliveries: primary key `delivery_id` unique and not null | 0 duplicates |
| PASS | supplier_deliveries: no fully duplicated rows | 0 duplicates |
| PASS | supplier_deliveries.supplier_id -> suppliers | 0 orphans |
| PASS | supplier_deliveries.product_id -> products | 0 orphans |
| PASS | orders: produced <= planned |  |
| PASS | orders: defective <= produced |  |
| PASS | orders: quantities and downtime >= 0 |  |
| PASS | orders: Completed have end_time > start_time | 0 bad |
| PASS | orders: status in allowed set | ['Cancelled', 'Completed'] |
| PASS | deliveries: received <= ordered |  |
| PASS | deliveries: defective <= received |  |
| PASS | deliveries: status consistent with dates | 0 mismatches |
| PASS | products: reorder_level < maximum_stock_level |  |
| PASS | products: unit_cost > 0 |  |
| PASS | suppliers: rating between 1 and 5 |  |

## 3. Realism checks (targets from the project brief)

| Result | Check | Detail |
|---|---|---|
| PASS | some products below reorder level | 31 of 240 |
| PASS | some products above maximum stock level | 45 of 240 |
| PASS | late deliveries between 10% and 20% | 15.2% |
| PASS | defect rate differs by supplier | min 0.6%, max 9.3% |

**Hard-check failures: 0**
