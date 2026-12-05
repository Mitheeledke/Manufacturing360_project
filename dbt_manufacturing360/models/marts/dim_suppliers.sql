-- Dimension: suppliers
-- Supplier attributes + delivery performance metrics, rank and tier.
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
    supplier_defect_rate_pct,
    performance_score,
    supplier_performance_rank,
    supplier_performance_tier
from {{ ref('int_supplier_performance') }}
