-- Staging: products
-- Casts RAW VARCHAR columns to proper types, cleans text, and keeps only the
-- most recently loaded record per product_id (batch 2 re-delivers changed products).
with source as (

    select * from {{ source('raw', 'products') }}

),

cleaned as (

    select
        upper(trim(product_id))                                  as product_id,
        regexp_replace(trim(name), '\\s+', ' ')                  as product_name,
        initcap(regexp_replace(trim(category), '\\s+', ' '))     as category,
        try_cast(unit_cost as decimal(12, 2))                    as unit_cost,
        try_cast(stock_quantity as integer)                      as stock_quantity,
        try_cast(reorder_level as integer)                       as reorder_level,
        try_cast(maximum_stock_level as integer)                 as maximum_stock_level,
        _source_file,
        _loaded_at
    from source
    where product_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by product_id
            order by _loaded_at desc, _source_file desc
        ) as _row_num
    from cleaned

)

select
    product_id,
    product_name,
    category,
    unit_cost,
    stock_quantity,
    reorder_level,
    maximum_stock_level,
    _source_file,
    _loaded_at
from deduplicated
where _row_num = 1
