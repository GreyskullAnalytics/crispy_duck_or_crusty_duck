-- A dimension: one row per council, with its region added from a second table.

select
    a.local_authority_code,
    a.local_authority_id,
    a.local_authority_name,
    a.region_name,
    r.region_code
from {{ source('silver', 'authorities') }} a
-- LEFT JOIN keeps every authority, even one whose region name finds no match.
left join {{ source('silver', 'regions') }} r on r.region_name = a.region_name
