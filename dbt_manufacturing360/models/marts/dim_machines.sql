-- Dimension: machines
-- Machine attributes + utilization and maintenance status flags.
select
    machine_id,
    production_line,
    machine_type,
    status,
    capacity_units_per_hour,
    last_maintenance_date,
    maintenance_interval_days,
    next_maintenance_due_date,
    total_orders,
    total_available_hours,
    total_run_hours,
    total_downtime_hours,
    utilization_pct,
    is_maintenance_overdue,
    case
        when is_maintenance_overdue then 'Overdue'
        when next_maintenance_due_date <= dateadd('day', 14, current_date()) then 'Due Soon'
        else 'Up To Date'
    end                                           as maintenance_status
from {{ ref('int_machine_utilization') }}
