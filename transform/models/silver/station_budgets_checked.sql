with cleaned as (

    select
        trim(station_id) as station_id,
        upper(trim(spend_type)) as spend_type,
        trim(quarter) as quarter,
        nullif(regexp_replace(budget_amount, '[^0-9.-]', '', 'g'), '')
            ::numeric(12, 2) as budget_amount,
        _loaded_at
    from {{ source('bronze', 'excel_station_budgets') }}

),

numbered as (

    -- Bad amounts are ranked last, so a good row is always copy 1
    select
        *,
        row_number() over (
            partition by station_id, spend_type, quarter
            order by (budget_amount > 0) desc nulls last, _loaded_at
        ) as copy_number
    from cleaned

)

select
    *,
    case
        when station_id is null then 'station is missing'
        when spend_type not in ('CAPEX', 'OPEX') then 'spend type not allowed'
        when budget_amount is null then 'budget is missing'
        when budget_amount <= 0 then 'budget is not above zero'
        when copy_number > 1 then 'duplicate row'
    end as reject_reason
from numbered
