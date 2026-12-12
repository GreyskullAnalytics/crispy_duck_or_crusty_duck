-- A dimension: the 0 to 5 rating scale and its labels.

-- FHRS 0-5 only; the facts exclude unscored ratings. Lower scores are better in the facts,
-- higher rating_value is better.
select
    cast(rating_name as int) as rating_value,
    cast(rating_name as int) as rating_sort,
    rating_key_name as rating_label
from {{ source('silver', 'ratings') }}
-- try_cast gives NULL, not an error, for words such as "Exempt", so this keeps numbers only.
where scheme_type_id = 1
  and try_cast(rating_name as int) is not null
