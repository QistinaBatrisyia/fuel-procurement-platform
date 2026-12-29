-- A repeated bill is flagged, not removed. Paying twice is a real problem
-- that finance needs to see.

select
    invoice_id,
    invoice_number,
    po_id,
    quantity_invoiced,
    unit_price,
    round(quantity_invoiced * unit_price, 2) as invoice_amount,
    invoice_date,
    paid_date,
    paid_amount,
    row_number() over (
        partition by po_id, invoice_number order by invoice_id
    ) > 1 as is_duplicate_bill
from {{ ref('invoices_checked') }}
where reject_reason is null
