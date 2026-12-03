-- Cleaned production orders: typed columns, standardized status, duplicates removed.
-- end_time is null for CANCELLED orders (by design).
with source as (

    select * from {{ source('raw', 'production_orders') }}

),

cleaned as (

    select
        upper(trim(production_order_id))                as production_order_id,
        upper(trim(product_id))                         as product_id,
        upper(trim(machine_id))                         as machine_id,
        try_to_number(trim(planned_quantity))           as planned_quantity,
        coalesce(try_to_number(trim(produced_quantity)), 0)   as produced_quantity,
        coalesce(try_to_number(trim(defective_quantity)), 0)  as defective_quantity,
        try_to_timestamp_ntz(trim(start_time))          as start_time,
        try_to_timestamp_ntz(trim(end_time))            as end_time,
        coalesce(try_to_number(trim(downtime_minutes)), 0)    as downtime_minutes,
        upper(replace(trim(status), ' ', '_'))          as status,
        _source_file,
        _loaded_at
    from source
    where production_order_id is not null

)

select *
from cleaned
qualify row_number() over (partition by production_order_id order by _loaded_at desc, _source_file desc) = 1
