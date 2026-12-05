-- Intermediate: supplier-level delivery performance.
--   on_time_delivery_pct     = deliveries with actual_date <= promised_date / total * 100
--   avg_delay_days           = average days late per delivery (early/on-time count as 0)
--   supplier_defect_rate_pct = defective units / received units * 100
--   performance_score        = 50% on-time + 30% quality + 20% punctuality (0-100)
--   supplier_performance_tier: PREFERRED (>= 90), STANDARD (>= 75), AT_RISK (< 75), NO_DATA
with suppliers as (

    select * from {{ ref('stg_suppliers') }}

),

deliveries as (

    select
        supplier_id,
        received_quantity,
        defective_quantity,
        actual_date <= promised_date                              as is_on_time,
        greatest(datediff('day', promised_date, actual_date), 0)  as delay_days
    from {{ ref('stg_supplier_deliveries') }}

),

aggregated as (

    select
        supplier_id,
        count(*)                                                  as total_deliveries,
        count_if(is_on_time)                                      as on_time_deliveries,
        avg(delay_days)                                           as avg_delay_days,
        sum(received_quantity)                                    as total_received_quantity,
        sum(defective_quantity)                                   as total_defective_quantity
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
        coalesce(a.total_deliveries, 0)                           as total_deliveries,
        coalesce(a.on_time_deliveries, 0)                         as on_time_deliveries,
        round({{ dbt_utils.safe_divide('a.on_time_deliveries * 100.0', 'a.total_deliveries') }}, 2)
                                                                  as on_time_delivery_pct,
        round(a.avg_delay_days, 2)                                as avg_delay_days,
        coalesce(a.total_received_quantity, 0)                    as total_received_quantity,
        coalesce(a.total_defective_quantity, 0)                   as total_defective_quantity,
        round({{ dbt_utils.safe_divide('a.total_defective_quantity * 100.0', 'a.total_received_quantity') }}, 2)
                                                                  as supplier_defect_rate_pct
    from suppliers as s
    left join aggregated as a
        on s.supplier_id = a.supplier_id

),

scored as (

    select
        *,
        round(
            0.5 * on_time_delivery_pct
            + 0.3 * (100 - least(supplier_defect_rate_pct * 10, 100))
            + 0.2 * (100 - least(avg_delay_days * 10, 100)),
            2
        ) as performance_score
    from metrics

)

select
    *,
    case
        when performance_score is null then null
        else dense_rank() over (order by performance_score desc)
    end                                                           as supplier_performance_rank,
    case
        when performance_score is null then 'NO_DATA'
        when performance_score >= 90 then 'PREFERRED'
        when performance_score >= 75 then 'STANDARD'
        else 'AT_RISK'
    end                                                           as supplier_performance_tier
from scored
