-- Per supplier: on-time %, average delay, defect rate and ranking.
--   avg_delay_days      : average days late across DELAYED deliveries only
--   avg_days_vs_promise : average (actual - promised) across ALL deliveries (negative = early)
--   supplier_rank       : 1 = best (highest on-time %, then lowest defect rate)
with deliveries as (

    select
        *,
        datediff('day', promised_date, actual_date) as days_vs_promise
    from {{ ref('stg_supplier_deliveries') }}

),

per_supplier as (

    select
        supplier_id,
        count(*)                                                 as total_deliveries,
        count_if(days_vs_promise <= 0)                           as on_time_deliveries,
        count_if(days_vs_promise > 0)                            as late_deliveries,
        avg(iff(days_vs_promise > 0, days_vs_promise, null))     as avg_delay_days,
        avg(days_vs_promise)                                     as avg_days_vs_promise,
        sum(ordered_quantity)                                    as ordered_units,
        sum(received_quantity)                                   as received_units,
        sum(defective_quantity)                                  as defective_units
    from deliveries
    group by supplier_id

),

metrics as (

    select
        s.supplier_id,
        s.supplier_name,
        s.country,
        s.material_category,
        s.contracted_lead_time_days,
        s.rating,
        coalesce(p.total_deliveries, 0)                          as total_deliveries,
        coalesce(p.on_time_deliveries, 0)                        as on_time_deliveries,
        coalesce(p.late_deliveries, 0)                           as late_deliveries,
        round(p.on_time_deliveries / nullif(p.total_deliveries, 0) * 100, 2)
                                                                 as on_time_delivery_pct,
        round(coalesce(p.avg_delay_days, 0), 2)                  as avg_delay_days,
        round(p.avg_days_vs_promise, 2)                          as avg_days_vs_promise,
        coalesce(p.ordered_units, 0)                             as ordered_units,
        coalesce(p.received_units, 0)                            as received_units,
        coalesce(p.defective_units, 0)                           as defective_units,
        round(p.defective_units / nullif(p.received_units, 0) * 100, 2)
                                                                 as defect_rate_pct
    from {{ ref('stg_suppliers') }} s
    left join per_supplier p on p.supplier_id = s.supplier_id

)

select
    *,
    rank() over (order by on_time_delivery_pct desc nulls last, defect_rate_pct asc nulls last)
                                                                 as supplier_rank
from metrics
