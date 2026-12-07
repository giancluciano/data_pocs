{{
    config(
        materialized='table'
    )
}}

select
    c.customer_id,
    c.customer_name,
    c.customer_country,
    o.order_id,
    o.order_amount,
    o.order_status,
    o.order_created_at,
    o.order_updated_at
from {{ ref('stg_customers') }} as c
join {{ ref('stg_orders') }} as o on c.customer_id = o.customer_id 