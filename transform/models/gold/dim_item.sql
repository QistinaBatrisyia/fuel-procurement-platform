select
    items.item_id,
    items.item_name,
    items.item_category,
    items.unit,
    rules.expected_spend_type,
    rules.reason as spend_type_reason
from {{ ref('items') }} as items
left join {{ ref('spend_type_rules') }} as rules
    on items.item_category = rules.item_category
