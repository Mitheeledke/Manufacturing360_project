-- Per product: LOW_STOCK / OVERSTOCK / OK and units to reorder.
--   LOW_STOCK : stock_quantity < reorder_level      -> reorder up to maximum_stock_level
--   OVERSTOCK : stock_quantity > maximum_stock_level -> units_over_max shows the excess
select
    product_id,
    product_name,
    category,
    unit_cost,
    stock_quantity,
    reorder_level,
    maximum_stock_level,
    case
        when stock_quantity < reorder_level        then 'LOW_STOCK'
        when stock_quantity > maximum_stock_level  then 'OVERSTOCK'
        else 'OK'
    end                                                          as stock_status,
    iff(stock_quantity < reorder_level, maximum_stock_level - stock_quantity, 0)
                                                                 as units_to_reorder,
    iff(stock_quantity > maximum_stock_level, stock_quantity - maximum_stock_level, 0)
                                                                 as units_over_max,
    round(stock_quantity * unit_cost, 2)                         as stock_value
from {{ ref('stg_products') }}
