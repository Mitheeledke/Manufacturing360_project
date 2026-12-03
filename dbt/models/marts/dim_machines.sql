-- Machine dimension: attributes plus utilization and maintenance alert.
select
    machine_id,
    production_line,
    machine_type,
    capacity_units_per_hour,
    status,
    last_maintenance_date,
    maintenance_interval_days,
    next_maintenance_due_date,
    days_past_due,
    is_maintenance_overdue,
    completed_orders,
    run_hours,
    downtime_hours,
    utilization_pct,
    downtime_pct,
    capacity_utilization_pct
from {{ ref('int_machine_utilization') }}
