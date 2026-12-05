-- Intermediate: product-level stock analytics.
--   LOW_STOCK : stock_quantity <= reorder_level
--   OVERSTOCK : stock_quantity >  maximum_stock_level
--   OK        : everything in between
--   units_to_reorder  : units needed to refill up to maximum_stock_level (LOW_STOCK only)
--   stock_health_score: 0-100; OK = 100, LOW_STOCK scales 0-50 with stock/reorder_level,
--                       OVERSTOCK decays from 100 towards 50 with the excess over max level
with products as (

    select * from {{ ref('stg_products') }}

),

classified as (

    select
        *,
        case
            when stock_quantity <= reorder_level then 'LOW_STOCK'
            when stock_quantity > maximum_stock_level then 'OVERSTOCK'
            else 'OK'
        end as stock_status
    from products

)

select
    product_id,
    product_name,
    category,
    unit_cost,
    stock_quantity,
    reorder_level,
    maximum_stock_level,
    stock_status,
    case
        when stock_status = 'LOW_STOCK' then maximum_stock_level - stock_quantity
        else 0
    end                                                                     as units_to_reorder,
    case
        when stock_status = 'LOW_STOCK'
            then round(50 * stock_quantity / nullif(reorder_level, 0), 1)
        when stock_status = 'OVERSTOCK'
            then round(greatest(50, 100 - 50 * (stock_quantity - maximum_stock_level)
                                    / nullif(maximum_stock_level, 0)), 1)
        else 100
    end                                                                     as stock_health_score,
    stock_quantity * unit_cost                                              as stock_value
from classified
