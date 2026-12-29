with typed as (

    select
        invoice_id,
        invoice_number,
        po_id,
        quantity_invoiced::numeric(12, 2) as quantity_invoiced,
        unit_price::numeric(12, 2) as unit_price,
        invoice_date::date as invoice_date,
        paid_date::date as paid_date,
        paid_amount::numeric(12, 2) as paid_amount
    from {{ source('bronze', 'db_invoices') }}

)

select
    *,
    case
        when quantity_invoiced is null or quantity_invoiced <= 0
            then 'quantity is not above zero'
    end as reject_reason
from typed
