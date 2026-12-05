-- Singular Test: assert_reorder_le_max_stock
-- Business Rule: Reorder level must be less than or equal to maximum stock level.
-- Returns failing rows where reorder_level > maximum_stock_level or reorder_level < 0.

select
    product_id,
    reorder_level,
    maximum_stock_level
from {{ ref('dim_products') }}
where reorder_level > maximum_stock_level
   or reorder_level < 0
