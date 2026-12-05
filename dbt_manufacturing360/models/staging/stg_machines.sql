-- Staging: machines
-- Casts capacity, dates and maintenance interval; standardizes status text;
-- keeps the most recently loaded record per machine_id.
with source as (

    select * from {{ source('raw', 'machines') }}

),

cleaned as (

    select
        upper(trim(machine_id))                                  as machine_id,
        upper(trim(production_line))                             as production_line,
        regexp_replace(trim(type), '\\s+', ' ')                  as machine_type,
        try_cast(capacity_units_per_hour as integer)             as capacity_units_per_hour,
        try_cast(installation_date as date)                      as installation_date,
        try_cast(last_maintenance_date as date)                  as last_maintenance_date,
        try_cast(maintenance_interval_days as integer)           as maintenance_interval_days,
        initcap(regexp_replace(trim(status), '\\s+', ' '))       as status,
        _source_file,
        _loaded_at
    from source
    where machine_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by machine_id
            order by _loaded_at desc, _source_file desc
        ) as _row_num
    from cleaned

)

select
    machine_id,
    production_line,
    machine_type,
    capacity_units_per_hour,
    installation_date,
    last_maintenance_date,
    maintenance_interval_days,
    status,
    _source_file,
    _loaded_at
from deduplicated
where _row_num = 1
