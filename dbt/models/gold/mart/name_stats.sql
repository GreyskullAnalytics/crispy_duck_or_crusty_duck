-- "Same name, many ducks": Chinese businesses grouped by normalised name, 5 or more per name.
select
    name_key,
    -- mode() picks the most common spelling; the rest capitalises each word for display.
    mode(array_to_string(list_transform(string_split(lower("BusinessName"), ' '), lambda w: upper(w[1:1]) || w[2:]), ' '))                                        as display_name,
    count(*)                                                                   as n,
    round(avg(hygiene_rating), 3)                                                as avg_rating,
    round(100.0 * count(*) filter (where hygiene_rating <= 2) / count(*), 1)     as pct_poor
from {{ ref('chinese_food_businesses') }}
where name_key <> ''
group by name_key
-- HAVING filters after grouping: only names used by at least 5 businesses.
having count(*) >= 5
