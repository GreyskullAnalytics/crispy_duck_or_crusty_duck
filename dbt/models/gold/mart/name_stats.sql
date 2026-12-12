-- "Same name, many ducks": Chinese businesses grouped by normalised name, 5 or more per name.
-- Tidy each name so "The Golden Dragon!" and "golden dragon" group together.
-- Read the functions inside out: lower case, strip accents, turn punctuation into
-- spaces, squash repeated spaces, then drop a leading "the".
with named as (
    select
        regexp_replace(
            trim(regexp_replace(regexp_replace(strip_accents(lower(e.business_name)), '[^a-z0-9 ]', ' ', 'g'), '\s+', ' ', 'g')),
            '^the ', '') as name_key,
        e.business_name,
        f.rating_value
    from {{ ref('establishment') }} e
    join {{ ref('establishment_rating') }} f on f.fhrs_id = e.fhrs_id
    where e.cuisine = 'Chinese'
)
select
    name_key,
    -- mode() picks the most common spelling; the rest capitalises each word for display.
    mode(array_to_string(list_transform(string_split(lower(business_name), ' '), lambda w: upper(w[1:1]) || w[2:]), ' '))                                        as display_name,
    count(*)                                                                   as n,
    round(avg(rating_value), 3)                                                as avg_rating,
    round(100.0 * count(*) filter (where rating_value <= 2) / count(*), 1)     as pct_poor
from named
where name_key <> ''
group by name_key
-- HAVING filters after grouping: only names used by at least 5 businesses.
having count(*) >= 5
