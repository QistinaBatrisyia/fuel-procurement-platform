select receipt_id, po_id, quantity_received, received_date
from {{ ref('goods_receipts_checked') }}
where reject_reason is null
