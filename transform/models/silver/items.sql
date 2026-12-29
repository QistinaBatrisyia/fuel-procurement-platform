select
    item_id,
    trim(item_name) as item_name,
    trim(item_category) as item_category,
    trim(unit) as unit
from {{ source('bronze', 'db_items') }}
