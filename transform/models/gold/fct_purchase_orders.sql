-- One row for each order, with everything needed to check it.

with receipts as (

    select
        po_id,
        sum(quantity_received) as quantity_received,
        max(received_date) as last_received_date
    from {{ ref('goods_receipts') }}
    group by po_id

),

bills as (

    -- Repeated bills are counted apart, so they do not inflate the quantity
    select
        po_id,
        sum(quantity_invoiced) filter (where not is_duplicate_bill)
            as quantity_invoiced,
        count(*) filter (where is_duplicate_bill) as duplicate_bills,
        coalesce(sum(invoice_amount) filter (where is_duplicate_bill), 0)
            as duplicate_amount
    from {{ ref('invoices') }}
    group by po_id

),

small_opex_orders as (

    -- Total of small OPEX orders from one supplier over any 7 days
    select
        orders.po_id,
        orders.station_id,
        orders.supplier_id,
        orders.order_date,
        settings.value as split_limit,
        sum(orders.order_amount) over (
            partition by orders.station_id, orders.supplier_id
            order by orders.order_date
            range between '6 days' preceding and current row
        ) as seven_day_total
    from {{ ref('purchase_orders') }} as orders
    cross join {{ ref('check_settings') }} as settings
    where settings.setting = 'split_order_limit_rm'
        and orders.spend_type = 'OPEX'
        and orders.order_amount <= settings.value

),

splits as (

    -- Look ahead too, so the first order in a group is flagged as well
    select
        po_id,
        max(seven_day_total) over (
            partition by station_id, supplier_id
            order by order_date
            range between current row and '6 days' following
        ) > split_limit as is_possible_split
    from small_opex_orders

)

select
    orders.po_id,
    orders.station_id,
    orders.supplier_id,
    orders.item_id,
    orders.order_date,
    orders.due_date,
    receipts.last_received_date,
    orders.quantity,
    receipts.quantity_received,
    bills.quantity_invoiced,
    orders.unit_price,
    prices.agreed_unit_price,
    orders.order_amount,
    orders.spend_type,
    items.expected_spend_type,

    -- Late: arrived after the due date, or never arrived and now overdue
    coalesce(receipts.last_received_date, '{{ var("as_of_date") }}'::date)
        > orders.due_date as is_late,
    greatest(
        coalesce(receipts.last_received_date, '{{ var("as_of_date") }}'::date)
            - orders.due_date, 0
    ) as days_late,

    coalesce(orders.unit_price > prices.agreed_unit_price, false)
        as is_price_above_agreed,
    round(greatest(
        (orders.unit_price - prices.agreed_unit_price) * orders.quantity, 0
    ), 2) as overcharge_amount,

    coalesce(bills.quantity_invoiced > receipts.quantity_received, false)
        as is_invoiced_more_than_received,
    round(greatest(
        (bills.quantity_invoiced - receipts.quantity_received)
            * orders.unit_price, 0
    ), 2) as not_received_amount,

    coalesce(bills.duplicate_bills, 0) > 0 as has_duplicate_invoice,
    coalesce(bills.duplicate_amount, 0) as duplicate_amount,

    orders.spend_type <> items.expected_spend_type as is_wrong_spend_type,
    coalesce(splits.is_possible_split, false) as is_possible_split
from {{ ref('purchase_orders') }} as orders
left join {{ ref('dim_item') }} as items
    on orders.item_id = items.item_id
left join {{ ref('supplier_prices') }} as prices
    on orders.supplier_id = prices.supplier_id
    and orders.item_id = prices.item_id
    and orders.order_date >= prices.valid_from
    and orders.order_date <= coalesce(prices.valid_to, '9999-12-31')
left join receipts on orders.po_id = receipts.po_id
left join bills on orders.po_id = bills.po_id
left join splits on orders.po_id = splits.po_id
