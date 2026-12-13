-- A "mart" or serving table: shaped for one consumer, the dashboard, so its
-- queries stay short. It joins the fact back to its dimensions.

-- Serving table for the Dive: every rated Chinese restaurant or takeaway, one row each.
-- Built from the star schema. Column names are kept as the Dive expects them.
select
    -- Names in "quotes" keep their capitals, which the Dive expects.
    e.fhrs_id                              as "FHRSID",
    e.business_name                        as "BusinessName",
    bt.business_type_name                  as "BusinessType",
    e.post_code                            as "PostCode",
    la.local_authority_name                as "LocalAuthorityName",
    f.rating_value                         as hygiene_rating,
    cast(f.rating_value as varchar)        as "RatingValue",
    f.rating_date                          as "RatingDate",
    cast(e.latitude as double)             as lat,
    cast(e.longitude as double)            as lon,
    e.overture_name,
    e.overture_category                    as cat_primary,
    e.match_name_similarity                as name_sim,
    e.match_distance_m                     as dist_m,
    e.cuisine_match_method                 as match_method,
    e.cuisine_confidence                   as confidence_tier,
    la.region_name                         as "Region",
    -- A tidied name, so "The Golden Dragon!" and "golden dragon" group together. Inside out:
    -- lower case, strip accents, punctuation to spaces, squash spaces, drop a leading "the".
    regexp_replace(
        trim(regexp_replace(regexp_replace(strip_accents(lower(e.business_name)), '[^a-z0-9 ]', ' ', 'g'), '\s+', ' ', 'g')),
        '^the ', '')                       as name_key
from {{ ref('establishment') }} e
-- JOIN keeps only businesses with a rating; LEFT JOIN keeps rows even without a match.
join {{ ref('establishment_rating') }} f on f.fhrs_id = e.fhrs_id
left join {{ ref('local_authority') }} la on la.local_authority_code = f.local_authority_code
left join {{ ref('business_type') }} bt on bt.business_type_id = f.business_type_id
-- Only the Chinese ones.
where e.cuisine = 'Chinese'
