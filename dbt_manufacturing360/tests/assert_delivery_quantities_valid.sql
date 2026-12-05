-- Singular Test: assert_delivery_quantities_valid
-- Business Rule: Received quantity must be non-negative, and defective quantity must not exceed received quantity.
-- Returns failing rows where received_quantity < 0, defective_quantity < 0, or defective_quantity > received_quantity.

select
    delivery_id,
    received_quantity,
    defective_quantity
from {{ ref('fct_supplier_deliveries') }}
where received_quantity < 0
   or defective_quantity < 0
   or defective_quantity > received_quantity
