-- Staging: suppliers
-- Casts lead time and rating, standardizes country/category text;
-- keeps the most recently loaded record per supplier_id (batch 2 updates ratings).
with source as (

    select * from {{ source('raw', 'suppliers') }}

),

cleaned as (

    select
        upper(trim(supplier_id))                                     as supplier_id,
        regexp_replace(trim(name), '\\s+', ' ')                      as supplier_name,
        initcap(regexp_replace(trim(country), '\\s+', ' '))          as country,
        regexp_replace(trim(material_category), '\\s+', ' ')         as material_category,
        try_cast(contracted_lead_time_days as integer)               as contracted_lead_time_days,
        try_cast(rating as decimal(3, 2))                            as rating,
        _source_file,
        _loaded_at
    from source
    where supplier_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by supplier_id
            order by _loaded_at desc, _source_file desc
        ) as _row_num
    from cleaned

)

select
    supplier_id,
    supplier_name,
    country,
    material_category,
    contracted_lead_time_days,
    rating,
    _source_file,
    _loaded_at
from deduplicated
where _row_num = 1
