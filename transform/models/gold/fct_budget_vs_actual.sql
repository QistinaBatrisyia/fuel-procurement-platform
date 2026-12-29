-- Budget against the value of orders placed, by station and quarter.
-- INVENTORY is left out, because fuel for resale has no budget here.

with recorded as (

    -- As the station recorded it, mistakes included
    select
        orders.station_id,
        dates.quarter,
        orders.spend_type,
        sum(orders.order_amount) as amount
    from {{ ref('fct_purchase_orders') }} as orders
    join {{ ref('dim_date') }} as dates on orders.order_date = dates.date_day
    group by 1, 2, 3

),

corrected as (

    -- After applying the spend type rules
    select
        orders.station_id,
        dates.quarter,
        orders.expected_spend_type as spend_type,
        sum(orders.order_amount) as amount
    from {{ ref('fct_purchase_orders') }} as orders
    join {{ ref('dim_date') }} as dates on orders.order_date = dates.date_day
    group by 1, 2, 3

)

select
    budgets.budget_id,
    budgets.station_id,
    budgets.quarter,
    budgets.spend_type,
    budgets.budget_amount,
    coalesce(recorded.amount, 0) as recorded_amount,
    coalesce(corrected.amount, 0) as corrected_amount,
    budgets.budget_amount - coalesce(corrected.amount, 0) as remaining_amount,
    coalesce(corrected.amount, 0) > budgets.budget_amount as is_over_budget
from {{ ref('station_budgets') }} as budgets
left join recorded using (station_id, quarter, spend_type)
left join corrected using (station_id, quarter, spend_type)
