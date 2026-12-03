-- Cleaned supplier deliveries: typed columns, standardized status, duplicates removed.
with source as (

    select * from {{ source('raw', 'supplier_deliveries') }}

),

cleaned as (

    select
        upper(trim(delivery_id))                        as delivery_id,
        upper(trim(supplier_id))                        as supplier_id,
        upper(trim(product_id))                         as product_id,
        try_to_number(trim(ordered_quantity))           as ordered_quantity,
        coalesce(try_to_number(trim(received_quantity)), 0)   as received_quantity,
        coalesce(try_to_number(trim(defective_quantity)), 0)  as defective_quantity,
        try_to_date(trim(promised_date))                as promised_date,
        try_to_date(trim(actual_date))                  as actual_date,
        upper(replace(trim(status), ' ', '_'))          as status,
        _source_file,
        _loaded_at
    from source
    where delivery_id is not null

)

select *
from cleaned
qualify row_number() over (partition by delivery_id order by _loaded_at desc, _source_file desc) = 1
