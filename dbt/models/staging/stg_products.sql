-- Cleaned products: typed columns, trimmed text, one row per product_id (latest load wins).
with source as (

    select * from {{ source('raw', 'products') }}

),

cleaned as (

    select
        upper(trim(product_id))                         as product_id,
        trim(name)                                      as product_name,
        trim(category)                                  as category,
        try_to_decimal(trim(unit_cost), 12, 2)          as unit_cost,
        try_to_number(trim(stock_quantity))             as stock_quantity,
        try_to_number(trim(reorder_level))              as reorder_level,
        try_to_number(trim(maximum_stock_level))        as maximum_stock_level,
        _source_file,
        _loaded_at
    from source
    where product_id is not null

)

select *
from cleaned
qualify row_number() over (partition by product_id order by _loaded_at desc, _source_file desc) = 1
