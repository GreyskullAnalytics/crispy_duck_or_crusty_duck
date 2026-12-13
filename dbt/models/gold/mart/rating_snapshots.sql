-- Trend chapter: Chinese businesses, one row per business per monthly snapshot.
-- Joined to the current establishment dimension for cuisine, so a business that has since
-- left the FSA data drops out of this serving table (it is still in the fact).
select
    s.snapshot_date,
    s.fhrs_id                        as "FHRSID",
    s.rating_value                   as hygiene_rating,
    s.rating_date,
    e.cuisine_confidence             as confidence_tier,
    la.region_name                   as "Region",
    la.local_authority_name          as "LocalAuthorityName"
from {{ ref('establishment_rating_snapshot') }} s
-- Attach the cuisine from the dimension, so we can keep Chinese businesses only.
join {{ ref('establishment') }} e on e.fhrs_id = s.fhrs_id
left join {{ ref('local_authority') }} la on la.local_authority_code = s.local_authority_code
where e.cuisine = 'Chinese'
