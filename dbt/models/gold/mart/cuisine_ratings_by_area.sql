-- The face-off again, split by area, so the dashboard can filter it. It keeps totals rather than
-- averages: totals can be added up for a region or the whole country, averages cannot.
select
    e.cuisine,
    la.region_name                                   as "Region",
    la.local_authority_name                          as "LocalAuthorityName",
    count(*)                                         as n,
    sum(f.rating_value)                              as rating_sum
from {{ ref('establishment') }} e
join {{ ref('establishment_rating') }} f on f.fhrs_id = e.fhrs_id
join {{ ref('local_authority') }} la on la.local_authority_code = f.local_authority_code
where e.cuisine not in ('Other', 'Unknown')
  and e.cuisine_confidence in ('high', 'medium')
group by all
