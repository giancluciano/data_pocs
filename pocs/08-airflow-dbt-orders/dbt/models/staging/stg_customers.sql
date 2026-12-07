select
    id as customer_id,
    name as customer_name,
    country as customer_country
from {{ source('order_service', 'customers') }}