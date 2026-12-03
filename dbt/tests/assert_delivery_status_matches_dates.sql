-- Custom business rule: delivery status must agree with the dates
-- (ON_TIME means actual_date <= promised_date, DELAYED means actual_date > promised_date),
-- and a supplier cannot receive more than it was ordered or have more defects than received.
select
    delivery_id,
    status,
    promised_date,
    actual_date,
    ordered_quantity,
    received_quantity,
    defective_quantity
from {{ ref('stg_supplier_deliveries') }}
where (status = 'ON_TIME' and actual_date > promised_date)
   or (status = 'DELAYED' and actual_date <= promised_date)
   or received_quantity > ordered_quantity
   or defective_quantity > received_quantity
