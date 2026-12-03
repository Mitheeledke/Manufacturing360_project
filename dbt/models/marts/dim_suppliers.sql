-- Supplier dimension: attributes plus overall performance and rank.
select
    supplier_id,
    supplier_name,
    country,
    material_category,
    contracted_lead_time_days,
    rating,
    total_deliveries,
    on_time_delivery_pct,
    avg_delay_days,
    defect_rate_pct,
    supplier_rank
from {{ ref('int_supplier_performance') }}
