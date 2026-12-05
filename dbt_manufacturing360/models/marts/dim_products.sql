-- Dimension: products
-- Product attributes + stock status + aggregated production/defect metrics.
with stock as (

    select * from {{ ref('int_stock_status') }}

),

production as (

    select
        product_id,
        count(*)                                  as total_production_orders,
        sum(planned_quantity)                     as total_planned_quantity,
        sum(produced_quantity)                    as total_produced_quantity,
        sum(defective_quantity)                   as total_defective_quantity
    from {{ ref('int_production_efficiency') }}
    group by product_id

)

select
    s.product_id,
    s.product_name,
    s.category,
    s.unit_cost,
    s.stock_quantity,
    s.reorder_level,
    s.maximum_stock_level,
    s.stock_status,
    s.units_to_reorder,
    s.stock_health_score,
    s.stock_value,
    coalesce(p.total_production_orders, 0)        as total_production_orders,
    coalesce(p.total_planned_quantity, 0)         as total_planned_quantity,
    coalesce(p.total_produced_quantity, 0)        as total_produced_quantity,
    coalesce(p.total_defective_quantity, 0)       as total_defective_quantity,
    round({{ dbt_utils.safe_divide('p.total_produced_quantity * 100.0', 'p.total_planned_quantity') }}, 2)
                                                  as avg_efficiency_pct,
    round({{ dbt_utils.safe_divide('p.total_defective_quantity * 100.0', 'p.total_produced_quantity') }}, 2)
                                                  as defect_rate_pct
from stock as s
left join production as p
    on s.product_id = p.product_id
