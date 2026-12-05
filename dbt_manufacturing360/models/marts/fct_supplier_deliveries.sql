-- Fact: supplier deliveries
-- Grain: one row per delivery, with FKs to dim_suppliers and dim_products.
--   delay_days is negative when the delivery arrived early.
with deliveries as (

    select * from {{ ref('stg_supplier_deliveries') }}

)

select
    delivery_id,
    supplier_id,
    product_id,
    status,
    promised_date,
    actual_date,
    ordered_quantity,
    received_quantity,
    defective_quantity,
    round({{ dbt_utils.safe_divide('received_quantity * 100.0', 'ordered_quantity') }}, 2)
                                                  as fulfillment_pct,
    round({{ dbt_utils.safe_divide('defective_quantity * 100.0', 'received_quantity') }}, 2)
                                                  as defect_rate_pct,
    datediff('day', promised_date, actual_date)   as delay_days,
    actual_date <= promised_date                  as is_on_time,
    actual_date > promised_date                   as is_late,
    actual_date < promised_date                   as is_early
from deliveries
