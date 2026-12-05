{% snapshot snap_products %}

{{
    config(
        target_schema='SNAPSHOTS',
        unique_key='product_id',
        strategy='check',
        check_cols=['unit_cost', 'category']
    )
}}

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
from {{ ref('stg_products') }}

{% endsnapshot %}
