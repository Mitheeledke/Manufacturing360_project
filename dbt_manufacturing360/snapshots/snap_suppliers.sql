{% snapshot snap_suppliers %}

{{
    config(
        target_schema='SNAPSHOTS',
        unique_key='supplier_id',
        strategy='check',
        check_cols=['contracted_lead_time_days', 'rating']
    )
}}

select
    supplier_id,
    supplier_name,
    country,
    material_category,
    contracted_lead_time_days,
    rating,
    _source_file,
    _loaded_at
from {{ ref('stg_suppliers') }}

{% endsnapshot %}
