-- Singular Test: assert_defective_le_produced
-- Business Rule: Defective quantity must never exceed total produced quantity.
-- Returns failing rows where defective_quantity > produced_quantity or defective_quantity < 0.

select
    production_order_id,
    produced_quantity,
    defective_quantity
from {{ ref('fct_production_orders') }}
where defective_quantity > produced_quantity
   or defective_quantity < 0
