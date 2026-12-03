-- Custom business rule: a production order can never produce more than planned,
-- and defective units can never exceed produced units. Returns violating rows.
select
    production_order_id,
    planned_quantity,
    produced_quantity,
    defective_quantity
from {{ ref('stg_production_orders') }}
where produced_quantity > planned_quantity
   or defective_quantity > produced_quantity
