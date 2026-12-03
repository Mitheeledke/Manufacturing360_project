-- Cleaned machines: typed columns, standardized status, one row per machine_id.
with source as (

    select * from {{ source('raw', 'machines') }}

),

cleaned as (

    select
        upper(trim(machine_id))                                  as machine_id,
        upper(trim(production_line))                             as production_line,
        trim(type)                                               as machine_type,
        try_to_number(trim(capacity_units_per_hour))             as capacity_units_per_hour,
        try_to_date(trim(installation_date))                     as installation_date,
        try_to_date(trim(last_maintenance_date))                 as last_maintenance_date,
        try_to_number(trim(maintenance_interval_days))           as maintenance_interval_days,
        upper(replace(trim(status), ' ', '_'))                   as status,
        _source_file,
        _loaded_at
    from source
    where machine_id is not null

)

select *
from cleaned
qualify row_number() over (partition by machine_id order by _loaded_at desc, _source_file desc) = 1
