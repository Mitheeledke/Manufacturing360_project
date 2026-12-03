{% snapshot snap_products %}

{{
    config(
        target_schema='SNAPSHOTS',
        unique_key='product_id',
        strategy='check',
        check_cols=['unit_cost', 'category']
    )
}}

-- Tracks slowly changing product attributes: unit cost and category changes.
select
    product_id,
    product_name,
    category,
    unit_cost
from {{ ref('stg_products') }}

{% endsnapshot %}
