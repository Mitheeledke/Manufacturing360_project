-- Fact: production orders
-- Grain: one row per production order, with FKs to dim_products and dim_machines.
select
    production_order_id,
    product_id,
    machine_id,
    status,
    start_time,
    end_time,
    cast(start_time as date)                      as start_date,
    planned_quantity,
    produced_quantity,
    defective_quantity,
    good_quantity,
    efficiency_pct,
    yield_pct,
    defect_rate_pct,
    duration_hours,
    downtime_minutes,
    downtime_hours
from {{ ref('int_production_efficiency') }}
