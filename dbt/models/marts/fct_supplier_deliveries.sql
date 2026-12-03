-- Fact: one row per supplier delivery, with delay and defect measures.
select
    d.delivery_id,
    d.supplier_id,
    d.product_id,
    p.category,
    d.promised_date,
    d.actual_date,
    d.status,
    d.ordered_quantity,
    d.received_quantity,
    d.defective_quantity,
    datediff('day', d.promised_date, d.actual_date)              as days_vs_promise,
    greatest(datediff('day', d.promised_date, d.actual_date), 0) as delay_days,
    d.actual_date <= d.promised_date                             as is_on_time,
    round(d.defective_quantity / nullif(d.received_quantity, 0) * 100, 2)
                                                                 as defect_rate_pct,
    round(d.received_quantity / nullif(d.ordered_quantity, 0) * 100, 2)
                                                                 as fill_rate_pct
from {{ ref('stg_supplier_deliveries') }} d
left join {{ ref('stg_products') }} p on p.product_id = d.product_id
