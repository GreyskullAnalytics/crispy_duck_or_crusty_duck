-- A calendar table with one row per day. ref('x') reads another model and tells
-- dbt to build that one first.
-- The "with" blocks are CTEs: named steps, each building on the one above.

-- Contiguous calendar: 1 Jan of the earliest year to 31 Dec of the latest year across
-- rating dates and snapshot dates. Plain DuckDB SQL, no packages.
-- Step 1: every date the facts use.
with dates as (
    select rating_date as d from {{ ref('establishment_rating') }}
    union all
    select snapshot_date as d from {{ ref('establishment_rating_snapshot') }}
),
-- Step 2: the first and last day of the years those dates cover.
bounds as (
    select
        make_date(min(year(d)), 1, 1)   as start_date,
        make_date(max(year(d)), 12, 31) as end_date
    from dates
),
-- Step 3: generate every day in between, so there are no gaps.
days as (
    select cast(g.d as date) as date_day
    from bounds, generate_series(bounds.start_date, bounds.end_date, interval 1 day) as g(d)
)
select
    -- Step 4: split each day into the parts people group by.
    date_day                              as date,
    year(date_day)                        as year,
    quarter(date_day)                     as quarter,
    month(date_day)                       as month,
    cast(monthname(date_day) as varchar)  as month_name,
    day(date_day)                         as day_of_month,
    cast(dayname(date_day) as varchar)    as day_name,
    strftime(date_day, '%Y-%m')           as year_month
from days
