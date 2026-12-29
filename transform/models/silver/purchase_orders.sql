select
    po_id,
    request_id,
    station_id,
    supplier_id,
    item_id,
    spend_type,
    quantity,
    unit_price,
    quantity * unit_price as order_amount,
    order_date,
    due_date,
    status
from {{ ref('purchase_orders_checked') }}
where reject_reason is null
