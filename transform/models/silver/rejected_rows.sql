-- Every rejected row from every source, in one list.

select 'purchase_orders' as table_name, po_id as row_key, reject_reason
from {{ ref('purchase_orders_checked') }}
where reject_reason is not null

union all

select 'goods_receipts', receipt_id, reject_reason
from {{ ref('goods_receipts_checked') }}
where reject_reason is not null

union all

select 'invoices', invoice_id, reject_reason
from {{ ref('invoices_checked') }}
where reject_reason is not null

union all

select
    'station_budgets',
    concat_ws('-', station_id, spend_type, quarter),
    reject_reason
from {{ ref('station_budgets_checked') }}
where reject_reason is not null

union all

select
    'supplier_prices',
    concat_ws('-', supplier_id, item_id, effective_from),
    reject_reason
from {{ ref('supplier_prices_checked') }}
where reject_reason is not null
