select
    station_id || '-' || spend_type || '-' || quarter as budget_id,
    station_id,
    spend_type,
    quarter,
    budget_amount
from {{ ref('station_budgets_checked') }}
where reject_reason is null
