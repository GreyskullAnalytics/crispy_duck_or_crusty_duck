-- The history: one row per business per load, which is what makes a trend possible.

-- Grain: one row per establishment per monthly snapshot (periodic snapshot fact).
-- Every bronze load is a full snapshot, so this is the history behind the trend chapter.
-- If two loads land on the same day the later one wins.
select
    snapshot_date,
    fhrs_id,
    local_authority_code,
    business_type_id,
    cast(rating_value as int)                    as rating_value,
    cast(rating_date as date)                    as rating_date,
    cast(hygiene_score as int)                   as hygiene_score,
    cast(structural_score as int)                as structural_score,
    cast(confidence_in_management_score as int)  as confidence_in_management_score,
    new_rating_pending,
    1 as rating_count
from {{ source('silver', 'establishment_snapshot') }}
where rating_date > '1901-01-01'
  and try_cast(rating_value as int) is not null
-- QUALIFY filters on a window function. row_number() numbers the rows for each
-- date and business, newest load first, and we keep number 1.
qualify row_number() over (partition by snapshot_date, fhrs_id order by load_num desc) = 1
