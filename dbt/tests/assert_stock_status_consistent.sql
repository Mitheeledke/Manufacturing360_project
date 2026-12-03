-- Custom business rule: stock status flags must agree with the thresholds,
-- and units_to_reorder must be positive only for LOW_STOCK products.
select
    product_id,
    stock_quantity,
    reorder_level,
    maximum_stock_level,
    stock_status,
    units_to_reorder
from {{ ref('int_stock_status') }}
where (stock_status = 'LOW_STOCK'  and (stock_quantity >= reorder_level or units_to_reorder <= 0))
   or (stock_status = 'OVERSTOCK'  and stock_quantity <= maximum_stock_level)
   or (stock_status = 'OK'         and (stock_quantity < reorder_level or stock_quantity > maximum_stock_level))
   or (stock_status <> 'LOW_STOCK' and units_to_reorder <> 0)
