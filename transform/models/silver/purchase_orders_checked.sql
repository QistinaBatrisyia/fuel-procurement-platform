with typed as (

    select
        po_id,
        request_id,
        station_id,
        supplier_id,
        item_id,
        upper(trim(spend_type)) as spend_type,
        quantity::numeric(12, 2) as quantity,
        unit_price::numeric(12, 2) as unit_price,
        order_date::date as order_date,
        due_date::date as due_date,
        status
    from {{ source('bronze', 'db_purchase_orders') }}

)

select
    *,
    case
        when station_id is null then 'station is missing'
        when quantity is null or quantity <= 0
            then 'quantity is not above zero'
        when unit_price is null or unit_price <= 0
            then 'price is not above zero'
    end as reject_reason
from typed
