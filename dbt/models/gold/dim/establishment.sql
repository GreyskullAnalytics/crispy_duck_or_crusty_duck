-- A dimension: one row per food business, with the cuisine the notebook worked out.

-- One row per food business in silver, with cuisine and match confidence from the Overture match.
select
    e.fhrs_id,
    e.business_name,
    e.address_line_1,
    e.address_line_2,
    e.address_line_3,
    e.address_line_4,
    e.post_code,
    cast(e.latitude as decimal(9, 6))   as latitude,    -- decimal, not float: keeps the semantic model free of double columns
    cast(e.longitude as decimal(9, 6))  as longitude,
    c.cuisine,
    c.cuisine_confidence,
    c.match_method                      as cuisine_match_method,
    c.overture_category,
    c.overture_name,
    c.name_similarity                   as match_name_similarity,
    c.distance_m                        as match_distance_m
from {{ source('silver', 'establishments') }} e
-- e, c are short aliases. LEFT JOIN keeps businesses that have no cuisine row.
left join {{ source('silver', 'establishment_cuisine') }} c on c.fhrs_id = e.fhrs_id
