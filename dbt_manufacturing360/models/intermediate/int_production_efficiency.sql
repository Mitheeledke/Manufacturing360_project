-- Intermediate: order-level production efficiency.
-- One row per production order with planned vs produced, yield and defect KPIs.
--   efficiency_pct  = produced / planned * 100
--   yield_pct       = (produced - defective) / produced * 100
--   defect_rate_pct = defective / produced * 100
with orders as (

    select * from {{ ref('stg_production_orders') }}

)

select
    production_order_id,
    product_id,
    machine_id,
    status,
    start_time,
    end_time,
    planned_quantity,
    produced_quantity,
    defective_quantity,
    produced_quantity - defective_quantity                                   as good_quantity,
    round({{ dbt_utils.safe_divide('produced_quantity * 100.0', 'planned_quantity') }}, 2)
                                                                             as efficiency_pct,
    round({{ dbt_utils.safe_divide('(produced_quantity - defective_quantity) * 100.0', 'produced_quantity') }}, 2)
                                                                             as yield_pct,
    round({{ dbt_utils.safe_divide('defective_quantity * 100.0', 'produced_quantity') }}, 2)
                                                                             as defect_rate_pct,
    round(datediff('second', start_time, end_time) / 3600.0, 2)              as duration_hours,
    downtime_minutes,
    round(downtime_minutes / 60.0, 2)                                        as downtime_hours
from orders
