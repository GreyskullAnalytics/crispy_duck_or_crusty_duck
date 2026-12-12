-- TUTORIAL: start here. The simplest model: one SELECT, which dbt turns into the
-- table dim.business_type. source('silver', ...) in curly braces means "the silver
-- table with this name"; dbt swaps in the full name when it runs.

-- Restaurant/Cafe/Canteen, Takeaway/sandwich shop and the other FSA business types.
select
    business_type_id,
    business_type_name
from {{ source('silver', 'business_types') }}
