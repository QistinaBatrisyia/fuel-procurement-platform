-- One row for each week. 'change_weekly' rows are left out, because they
-- hold the change since last week and not a price.

select
    date::date as price_date,
    round(ron95::numeric, 2) as ron95,
    round(ron97::numeric, 2) as ron97,
    round(diesel::numeric, 2) as diesel,
    round(ron95_budi95::numeric, 2) as ron95_budi95
from {{ source('bronze', 'api_fuel_prices') }}
where series_type = 'level'
