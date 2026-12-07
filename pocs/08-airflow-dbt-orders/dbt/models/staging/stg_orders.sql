select
    id as order_id,
    customer_id,
    amount as order_amount,
    status as order_status,
    created_at as order_created_at,
    updated_at as order_updated_at
from {{ source('order_service', 'orders') }}