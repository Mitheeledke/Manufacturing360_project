-- Staging: production orders
-- Casts quantities, timestamps and downtime; standardizes status text;
-- keeps the most recently loaded record per production_order_id.
with source as (

    select * from {{ source('raw', 'production_orders') }}

),

cleaned as (

    select
        upper(trim(production_order_id))                         as production_order_id,
        upper(trim(product_id))                                  as product_id,
        upper(trim(machine_id))                                  as machine_id,
        try_cast(planned_quantity as integer)                    as planned_quantity,
        try_cast(produced_quantity as integer)                   as produced_quantity,
        try_cast(defective_quantity as integer)                  as defective_quantity,
        try_cast(start_time as timestamp_ntz)                    as start_time,
        try_cast(end_time as timestamp_ntz)                      as end_time,
        try_cast(downtime_minutes as integer)                    as downtime_minutes,
        initcap(regexp_replace(trim(status), '\\s+', ' '))       as status,
        _source_file,
        _loaded_at
    from source
    where production_order_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by production_order_id
            order by _loaded_at desc, _source_file desc
        ) as _row_num
    from cleaned

)

select
    production_order_id,
    product_id,
    machine_id,
    planned_quantity,
    produced_quantity,
    defective_quantity,
    start_time,
    end_time,
    downtime_minutes,
    status,
    _source_file,
    _loaded_at
from deduplicated
where _row_num = 1
