# Data profile – `Datasets/igenerated/batch1`

## 1. Column profile (row counts, nulls, distinct values, ranges)

### products (240 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| product_id | 0 | 240 | P1 | P99 |
| name | 0 | 240 | Classic Balsamic Vinaigrette | Value Yoga Mat |
| category | 0 | 8 | Apparel | Personal Care |
| unit_cost | 0 | 240 | 280.58 | 8620.36 |
| stock_quantity | 0 | 135 | 0.0 | 458.0 |
| reorder_level | 0 | 51 | 10.0 | 60.0 |
| maximum_stock_level | 0 | 102 | 33.0 | 348.0 |

### machines (30 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| machine_id | 0 | 30 | M1 | M9 |
| production_line | 0 | 10 | L01 | L10 |
| type | 0 | 7 | Assembly Machine | Welding Station |
| capacity_units_per_hour | 0 | 6 | 60.0 | 240.0 |
| installation_date | 0 | 30 | 2015-04-26 | 2023-07-06 |
| last_maintenance_date | 0 | 26 | 2026-03-29 | 2026-12-02 |
| maintenance_interval_days | 0 | 5 | 30.0 | 180.0 |
| status | 0 | 4 | Breakdown | Under Maintenance |

### suppliers (50 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| supplier_id | 0 | 50 | SUP1 | SUP9 |
| name | 0 | 50 | Aibox Group | Zentro Works |
| country | 0 | 9 | Brazil | Vietnam |
| material_category | 0 | 8 | Chemicals | Textiles and Fabrics |
| contracted_lead_time_days | 0 | 22 | 3.0 | 30.0 |
| rating | 0 | 19 | 2.5 | 5.0 |

### production_orders (10,011 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| production_order_id | 0 | 10011 | PO1 | PO9999 |
| product_id | 0 | 240 | P1 | P99 |
| machine_id | 0 | 30 | M1 | M9 |
| planned_quantity | 0 | 2186 | 180.0 | 2878.0 |
| produced_quantity | 0 | 1934 | 0.0 | 2749.0 |
| defective_quantity | 0 | 146 | 0.0 | 206.0 |
| start_time | 0 | 10009 | 2026-03-01 00:53:00 | 2026-10-31 18:42:27 |
| end_time | 389 | 9620 | 2026-03-01 04:18:59 | 2026-10-31 23:42:10 |
| downtime_minutes | 0 | 246 | 0.0 | 300.0 |
| status | 0 | 2 | Cancelled | Completed |

### supplier_deliveries (3,000 rows)

| Column | Nulls | Distinct | Min | Max |
|---|---|---|---|---|
| delivery_id | 0 | 3000 | SD1 | SD999 |
| supplier_id | 0 | 50 | SUP1 | SUP9 |
| product_id | 0 | 240 | P1 | P99 |
| ordered_quantity | 0 | 1308 | 80.0 | 5000.0 |
| received_quantity | 0 | 1305 | 80.0 | 5000.0 |
| defective_quantity | 0 | 126 | 1.0 | 267.0 |
| promised_date | 0 | 230 | 2026-03-01 | 2026-10-16 |
| actual_date | 0 | 242 | 2026-02-26 | 2026-11-06 |
| status | 0 | 2 | Delayed | On Time |

## 2. Integrity and business-rule checks

| Result | Check | Detail |
|---|---|---|
| PASS | products: primary key `product_id` unique and not null | 0 duplicates |
| PASS | products: no fully duplicated rows | 0 duplicates |
| PASS | machines: primary key `machine_id` unique and not null | 0 duplicates |
| PASS | machines: no fully duplicated rows | 0 duplicates |
| PASS | suppliers: primary key `supplier_id` unique and not null | 0 duplicates |
| PASS | suppliers: no fully duplicated rows | 0 duplicates |
| PASS | production_orders: primary key `production_order_id` unique and not null | 0 duplicates |
| PASS | production_orders: no fully duplicated rows | 0 duplicates |
| PASS | supplier_deliveries: primary key `delivery_id` unique and not null | 0 duplicates |
| PASS | supplier_deliveries: no fully duplicated rows | 0 duplicates |
| PASS | production_orders.product_id -> products | 0 orphans |
| PASS | production_orders.machine_id -> machines | 0 orphans |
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
| PASS | machines: capacity and interval > 0 |  |
| PASS | machines: last_maintenance_date >= installation_date |  |
| PASS | suppliers: rating between 1 and 5 |  |

## 3. Realism checks (targets from the project brief)

| Result | Check | Detail |
|---|---|---|
| PASS | utilization varies by machine | min 10%, max 72% |
| PASS | utilization varies by production line | min 24%, max 54% |
| PASS | downtime differs by machine | avg downtime/order min 6 min, max 94 min |
| PASS | defect rate differs by machine | min 0.8%, max 9.8% |
| PASS | some machines overdue for maintenance (not all) | 6 of 30 overdue as of 2026-12-02 |
| PASS | some products below reorder level | 40 of 240 |
| PASS | some products above maximum stock level | 26 of 240 |
| PASS | late deliveries between 10% and 20% | 13.0% |
| PASS | a few clearly weaker suppliers (>= 30% late) | 5 of 50 suppliers: SUP13, SUP32, SUP45, SUP8, SUP9 |
| PASS | defect rate differs by supplier | min 0.6%, max 8.8% |

**Hard-check failures: 0**
