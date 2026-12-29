with typed as (

    select
        receipt_id,
        po_id,
        quantity_received::numeric(12, 2) as quantity_received,
        received_date::date as received_date
    from {{ source('bronze', 'db_goods_receipts') }}

)

select
    *,
    case
        when quantity_received is null or quantity_received <= 0
            then 'quantity is not above zero'
    end as reject_reason
from typed
