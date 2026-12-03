-- Cleaned suppliers: typed columns, one row per supplier_id (latest load wins).
with source as (

    select * from {{ source('raw', 'suppliers') }}

),

cleaned as (

    select
        upper(trim(supplier_id))                        as supplier_id,
        trim(name)                                      as supplier_name,
        trim(country)                                   as country,
        trim(material_category)                         as material_category,
        try_to_number(trim(contracted_lead_time_days))  as contracted_lead_time_days,
        try_to_decimal(trim(rating), 3, 1)              as rating,
        _source_file,
        _loaded_at
    from source
    where supplier_id is not null

)

select *
from cleaned
qualify row_number() over (partition by supplier_id order by _loaded_at desc, _source_file desc) = 1
