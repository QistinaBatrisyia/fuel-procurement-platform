select
    po_id,
    request_id,
    station_id,
    supplier_id,
    item_id,
    spend_type,
    quantity,
    unit_price,
    round(quantity * unit_price, 2) as order_amount,
    order_date,
    due_date,
    status
from {{ ref('purchase_orders_checked') }}
where reject_reason is null
