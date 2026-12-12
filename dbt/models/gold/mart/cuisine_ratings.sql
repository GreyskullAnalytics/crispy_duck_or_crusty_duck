-- Face-off chapter: average rating by cuisine, using places matched to an Overture listing
-- with a close name (confidence high or medium). Excludes Other and Unknown.
select
    e.cuisine,
    -- count(*) FILTER (...) counts only the rows meeting the condition, giving a percentage.
    count(*)                                                       as n,
    round(avg(f.rating_value), 3)                                  as avg_rating,
    round(100.0 * count(*) filter (where f.rating_value = 5) / count(*), 1)   as pct5,
    round(100.0 * count(*) filter (where f.rating_value <= 2) / count(*), 1)  as pct_poor
from {{ ref('establishment') }} e
join {{ ref('establishment_rating') }} f on f.fhrs_id = e.fhrs_id
-- Only cuisines we are reasonably sure about.
where e.cuisine not in ('Other', 'Unknown')
  and e.cuisine_confidence in ('high', 'medium')
-- One output row per cuisine.
group by e.cuisine
