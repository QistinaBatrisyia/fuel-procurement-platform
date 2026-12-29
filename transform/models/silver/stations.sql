select
    station_id,
    trim(station_name) as station_name,
    trim(state) as state,
    opened_date::date as opened_date
from {{ source('bronze', 'db_stations') }}
