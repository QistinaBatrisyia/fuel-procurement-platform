select station_id, station_name, state, opened_date
from {{ ref('stations') }}
