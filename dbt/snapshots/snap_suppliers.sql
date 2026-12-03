{% snapshot snap_suppliers %}

{{
    config(
        target_schema='SNAPSHOTS',
        unique_key='supplier_id',
        strategy='check',
        check_cols=['contracted_lead_time_days', 'rating']
    )
}}

-- Tracks slowly changing supplier attributes: lead time and rating changes.
select
    supplier_id,
    supplier_name,
    country,
    contracted_lead_time_days,
    rating
from {{ ref('stg_suppliers') }}

{% endsnapshot %}
