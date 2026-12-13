# Crispy Duck hygiene data

Food hygiene ratings for Chinese restaurants, cafes and takeaways in England and Wales.
Ratings come from the Food Standards Agency (FSA). The FSA does not publish cuisine, so it is
inferred by matching each business to Overture Maps Places.

## Where it lives

| Database | Contents | Use it for |
|---|---|---|
| `crispy_duck_public.serving` | Five serving tables, publicly shared as `crispy_duck_gold` | The Dive and most questions |
| `crispy_duck_lake.dim` and `.fact` | Star schema for all cuisines (private) | Anything the serving tables cannot answer |
| `crispy_duck_lake.silver` and `.bronze` | Cleaned tables and raw loads (private) | Debugging the pipeline |

## Serving tables

| Table | Grain | Key columns |
|---|---|---|
| `chinese_food_businesses` | One rated Chinese business | `FHRSID`, `BusinessName`, `LocalAuthorityName`, `PostCode`, `hygiene_rating`, `RatingDate`, `lat`, `lon`, `confidence_tier`, `Region`, `name_key` |
| `cuisine_ratings` | One cuisine | `cuisine`, `n`, `avg_rating`, `pct5`, `pct_poor` |
| `cuisine_ratings_by_area` | One cuisine per local authority | `cuisine`, `Region`, `LocalAuthorityName`, `n`, `rating_sum` (average = `sum(rating_sum)/sum(n)`) |
| `name_stats` | One normalised name used by 5 or more Chinese businesses | `name_key`, `display_name`, `n`, `avg_rating`, `pct_poor` |
| `rating_snapshots` | One Chinese business per snapshot date | `snapshot_date`, `FHRSID`, `hygiene_rating`, `rating_date`, `confidence_tier`, `Region`, `LocalAuthorityName` |

## Rules for reading it

- `hygiene_rating` runs from 0 to 5. Higher is better. `pct_poor` is the share rated 2 or lower.
- Only rated businesses appear. Exempt and awaiting inspection are left out.
- In the star schema the three inspector scores run the other way: lower is better.
- `confidence_tier` says how sure the cuisine is: `high`, `medium`, `low` or `name_only` (no map match,
  the name just sounds Chinese). Use `high` and `medium` when comparing cuisines, as `cuisine_ratings` does.
- Northern Ireland is excluded. Scotland uses a different scheme and is not in the data.
- `rating_snapshots` drops businesses that have since left the FSA data. `fact.establishment_rating_snapshot` keeps them.
- A snapshot is when the data was loaded, not when the inspection happened. Use `rating_date` for that.
- Trends need at least two snapshot dates.

## Refresh

The `crispy-duck-ingest-fhrs`, `crispy-duck-ingest-overture`, `crispy-duck-silver` and `crispy-duck-refresh` Flights run monthly, started by GitHub Actions because the Lite plan cannot
schedule Flights. Code: https://github.com/GreyskullAnalytics/crispy_duck_or_crusty_duck

## Credit

Contains public sector information licensed under the Open Government Licence v3.0. Places data from
the Overture Maps Foundation.
