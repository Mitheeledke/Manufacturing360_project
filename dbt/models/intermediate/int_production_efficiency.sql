-- Per production order: efficiency %, yield %, defect rate.
-- Metrics are only calculated for COMPLETED orders (null otherwise).
with orders as (

    select * from {{ ref('stg_production_orders') }}

),

products as (

    select product_id, product_name, category from {{ ref('stg_products') }}

),

machines as (

    select machine_id, production_line, machine_type from {{ ref('stg_machines') }}

)

select
    o.production_order_id,
    o.product_id,
    p.product_name,
    p.category,
    o.machine_id,
    m.production_line,
    m.machine_type,
    o.status,
    o.start_time,
    o.end_time,
    date(o.start_time)                                   as order_date,
    o.planned_quantity,
    o.produced_quantity,
    o.defective_quantity,
    o.produced_quantity - o.defective_quantity           as good_quantity,
    o.downtime_minutes,
    iff(o.status = 'COMPLETED' and o.planned_quantity > 0,
        round(o.produced_quantity / o.planned_quantity * 100, 2), null)
                                                         as efficiency_pct,
    iff(o.status = 'COMPLETED' and o.produced_quantity > 0,
        round((o.produced_quantity - o.defective_quantity) / o.produced_quantity * 100, 2), null)
                                                         as yield_pct,
    iff(o.status = 'COMPLETED' and o.produced_quantity > 0,
        round(o.defective_quantity / o.produced_quantity * 100, 2), null)
                                                         as defect_rate_pct
from orders o
left join products p on p.product_id = o.product_id
left join machines m on m.machine_id = o.machine_id
