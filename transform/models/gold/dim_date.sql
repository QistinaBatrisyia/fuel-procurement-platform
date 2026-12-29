select
    day::date as date_day,
    to_char(day, 'YYYY-MM') as year_month,
    to_char(day, 'YYYY-"Q"Q') as quarter,
    extract(year from day)::integer as year
from generate_series('2026-01-01'::date, '2026-12-31'::date, '1 day') as day
