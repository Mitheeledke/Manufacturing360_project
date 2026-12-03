-- Product dimension: attributes plus current stock status.
select
    p.product_id,
    p.product_name,
    p.category,
    p.unit_cost,
    p.stock_quantity,
    p.reorder_level,
    p.maximum_stock_level,
    s.stock_status,
    s.units_to_reorder,
    s.units_over_max,
    s.stock_value
from {{ ref('stg_products') }} p
left join {{ ref('int_stock_status') }} s on s.product_id = p.product_id
