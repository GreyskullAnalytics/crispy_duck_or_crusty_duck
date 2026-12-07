-- Restaurant/Cafe/Canteen, Takeaway/sandwich shop and the other FSA business types.
select
    business_type_id,
    business_type_name
from {{ source('silver', 'business_types') }}
