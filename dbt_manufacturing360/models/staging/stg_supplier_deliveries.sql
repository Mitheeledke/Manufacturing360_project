-- Staging: supplier deliveries
-- Casts quantities and dates, standardizes status text;
-- keeps the most recently loaded record per delivery_id.
with source as (

    select * from {{ source('raw', 'supplier_deliveries') }}

),

cleaned as (

    select
        upper(trim(delivery_id))                                 as delivery_id,
        upper(trim(supplier_id))                                 as supplier_id,
        upper(trim(product_id))                                  as product_id,
        try_cast(ordered_quantity as integer)                    as ordered_quantity,
        try_cast(received_quantity as integer)                   as received_quantity,
        try_cast(defective_quantity as integer)                  as defective_quantity,
        try_cast(promised_date as date)                          as promised_date,
        try_cast(actual_date as date)                            as actual_date,
        initcap(regexp_replace(trim(status), '\\s+', ' '))       as status,
        _source_file,
        _loaded_at
    from source
    where delivery_id is not null

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by delivery_id
            order by _loaded_at desc, _source_file desc
        ) as _row_num
    from cleaned

)

select
    delivery_id,
    supplier_id,
    product_id,
    ordered_quantity,
    received_quantity,
    defective_quantity,
    promised_date,
    actual_date,
    status,
    _source_file,
    _loaded_at
from deduplicated
where _row_num = 1
