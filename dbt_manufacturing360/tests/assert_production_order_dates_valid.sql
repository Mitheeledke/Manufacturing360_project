-- Singular Test: assert_production_order_dates_valid
-- Business Rule: Production order start time must be before or equal to end time.
-- Returns failing rows where start_time > end_time.

select
    production_order_id,
    start_time,
    end_time
from {{ ref('fct_production_orders') }}
where start_time > end_time
