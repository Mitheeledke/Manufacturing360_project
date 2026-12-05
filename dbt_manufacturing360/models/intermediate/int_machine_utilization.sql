-- Intermediate: machine-level utilization and maintenance status.
-- One row per machine (machines with no orders get zeroed metrics).
--   total_available_hours = scheduled hours (sum of order durations)
--   total_run_hours       = scheduled hours minus downtime
--   utilization_pct       = run hours / available hours * 100
--   is_maintenance_overdue = last maintenance + interval is before today
with machines as (

    select * from {{ ref('stg_machines') }}

),

orders as (

    select * from {{ ref('int_production_efficiency') }}

),

order_hours as (

    select
        machine_id,
        count(*)                                                    as total_orders,
        sum(coalesce(duration_hours, 0))                            as total_available_hours,
        sum(least(coalesce(downtime_hours, 0), coalesce(duration_hours, 0)))
                                                                    as total_downtime_hours
    from orders
    group by machine_id

)

select
    m.machine_id,
    m.production_line,
    m.machine_type,
    m.status,
    m.capacity_units_per_hour,
    m.last_maintenance_date,
    m.maintenance_interval_days,
    dateadd('day', m.maintenance_interval_days, m.last_maintenance_date)
                                                                    as next_maintenance_due_date,
    coalesce(h.total_orders, 0)                                     as total_orders,
    round(coalesce(h.total_available_hours, 0), 2)                  as total_available_hours,
    round(coalesce(h.total_downtime_hours, 0), 2)                   as total_downtime_hours,
    round(coalesce(h.total_available_hours, 0) - coalesce(h.total_downtime_hours, 0), 2)
                                                                    as total_run_hours,
    round(
        {{ dbt_utils.safe_divide(
            '(coalesce(h.total_available_hours, 0) - coalesce(h.total_downtime_hours, 0)) * 100.0',
            'h.total_available_hours') }},
        2
    )                                                               as utilization_pct,
    coalesce(
        dateadd('day', m.maintenance_interval_days, m.last_maintenance_date) < current_date(),
        false
    )                                                               as is_maintenance_overdue
from machines as m
left join order_hours as h
    on m.machine_id = h.machine_id
