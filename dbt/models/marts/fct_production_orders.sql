-- Fact: one row per production order, with per-order efficiency, yield and defect metrics.
select
    production_order_id,
    product_id,
    machine_id,
    production_line,
    category,
    status,
    order_date,
    start_time,
    end_time,
    planned_quantity,
    produced_quantity,
    defective_quantity,
    good_quantity,
    downtime_minutes,
    efficiency_pct,
    yield_pct,
    defect_rate_pct
from {{ ref('int_production_efficiency') }}
