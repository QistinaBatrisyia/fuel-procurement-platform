-- One row for each problem found, with who should act and what to do.
-- An order with two problems appears twice. Reviewed problems stay in the
-- list, but their status changes.

with issues as (

    select po_id, 'late' as issue, 0::numeric as amount_at_risk,
        days_late || ' days late' as detail
    from {{ ref('fct_purchase_orders') }}
    where is_late

    union all

    select po_id, 'price_above_agreed', overcharge_amount,
        'Ordered at RM ' || unit_price || ', agreed RM ' || agreed_unit_price
    from {{ ref('fct_purchase_orders') }}
    where is_price_above_agreed

    union all

    select po_id, 'invoiced_more_than_received', not_received_amount,
        'Invoiced ' || quantity_invoiced || ', received ' || quantity_received
    from {{ ref('fct_purchase_orders') }}
    where is_invoiced_more_than_received

    union all

    select po_id, 'duplicate_invoice', duplicate_amount,
        'The same bill was sent more than once'
    from {{ ref('fct_purchase_orders') }}
    where has_duplicate_invoice

    union all

    select po_id, 'wrong_spend_type', 0,
        'Recorded as ' || spend_type || ', rule says ' || expected_spend_type
    from {{ ref('fct_purchase_orders') }}
    where is_wrong_spend_type

    union all

    select po_id, 'possible_split', 0,
        'Small orders within 7 days add up to more than the limit'
    from {{ ref('fct_purchase_orders') }}
    where is_possible_split

)

select
    issues.po_id || '-' || issues.issue as issue_id,
    issues.po_id,
    issues.issue,
    issues.detail,
    issues.amount_at_risk,
    actions.who_acts,
    actions.suggested_action,

    -- A review only counts while the order amount is still the same
    case
        when reviews.po_id is null then 'Open'
        when reviews.reviewed_amount <> orders.order_amount
            then 'Review again'
        else 'Resolved'
    end as status,
    reviews.decision,
    reviews.note as review_note
from issues
join {{ ref('fct_purchase_orders') }} as orders
    on issues.po_id = orders.po_id
left join {{ ref('issue_actions') }} as actions
    on issues.issue = actions.issue
left join {{ ref('review_decisions') }} as reviews
    on issues.po_id = reviews.po_id
    and issues.issue = reviews.issue
