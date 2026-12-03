-- Per machine: run hours, downtime hours, utilization %, maintenance-overdue flag.
-- Utilization = run hours / hours in the observed production window
-- (first order start to last order end across all machines), so machines are comparable.
-- "Today" for the maintenance check comes from the as_of_date variable.
with orders as (

    select * from {{ ref('stg_production_orders') }}
    where status = 'COMPLETED' and end_time is not null

),

window_bounds as (

    select
        min(start_time)                                          as window_start,
        max(end_time)                                            as window_end,
        greatest(datediff('minute', min(start_time), max(end_time)) / 60.0, 1) as window_hours
    from orders

),

per_machine as (

    select
        machine_id,
        count(*)                                                 as completed_orders,
        sum(greatest(datediff('minute', start_time, end_time) - downtime_minutes, 0)) / 60.0
                                                                 as run_hours,
        sum(downtime_minutes) / 60.0                             as downtime_hours,
        sum(planned_quantity)                                    as planned_units,
        sum(produced_quantity)                                   as produced_units
    from orders
    group by machine_id

)

select
    m.machine_id,
    m.production_line,
    m.machine_type,
    m.capacity_units_per_hour,
    m.status,
    coalesce(p.completed_orders, 0)                              as completed_orders,
    round(coalesce(p.run_hours, 0), 2)                           as run_hours,
    round(coalesce(p.downtime_hours, 0), 2)                      as downtime_hours,
    round(w.window_hours, 2)                                     as window_hours,
    round(coalesce(p.run_hours, 0) / w.window_hours * 100, 2)    as utilization_pct,
    round(coalesce(p.downtime_hours, 0)
          / nullif(coalesce(p.run_hours, 0) + coalesce(p.downtime_hours, 0), 0) * 100, 2)
                                                                 as downtime_pct,
    round(coalesce(p.produced_units, 0)
          / nullif(coalesce(p.run_hours, 0) * m.capacity_units_per_hour, 0) * 100, 2)
                                                                 as capacity_utilization_pct,
    m.last_maintenance_date,
    m.maintenance_interval_days,
    dateadd('day', m.maintenance_interval_days, m.last_maintenance_date)
                                                                 as next_maintenance_due_date,
    datediff('day', dateadd('day', m.maintenance_interval_days, m.last_maintenance_date),
             to_date('{{ var("as_of_date") }}'))                 as days_past_due,
    datediff('day', dateadd('day', m.maintenance_interval_days, m.last_maintenance_date),
             to_date('{{ var("as_of_date") }}')) > 0             as is_maintenance_overdue
from {{ ref('stg_machines') }} m
cross join window_bounds w
left join per_machine p on p.machine_id = m.machine_id
