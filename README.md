<p align="center">
  <img src="docs/brand/logo-purple.svg" alt="Greyskull Analytics" width="360">
</p>

<h1 align="center">Crispy Duck or Crusty Duck</h1>

<p align="center">
  How clean is your Chinese? Food hygiene ratings for Chinese restaurants and takeaways in England and Wales,<br>
  built end to end on MotherDuck with public data.
</p>

<p align="center">
  <img alt="MotherDuck" src="https://img.shields.io/badge/MotherDuck-DuckLake-5F00C5">
  <img alt="dlt" src="https://img.shields.io/badge/bronze-dlt-2272B4">
  <img alt="marimo" src="https://img.shields.io/badge/notebooks-marimo-117865">
  <img alt="dbt" src="https://img.shields.io/badge/gold-dbt-F2C811">
</p>

## What it does

The Food Standards Agency publishes hygiene ratings but does not say what food a business serves. I take the
cuisine from Overture Maps Places by matching the two on location and name. The medallion lives in one
MotherDuck-managed DuckLake database (`crispy_duck_lake`) and a Dive sits on top.

## Architecture

![Architecture: FSA and Overture feed a monthly set of Flight runs that builds a DuckLake database on MotherDuck, shared to a Dive that Blueprints deploys](docs/diagrams/01-architecture.png)

| Layer | Tool | Where |
|---|---|---|
| Bronze | dlt, append only. Two Flights, written as a [dlt tutorial](flights/crispy-duck-ingest/src/): FSA ratings API, then Overture Maps Places | [flights/crispy-duck-ingest/](flights/crispy-duck-ingest/) |
| Silver | A marimo notebook that is its own Flight. Cleans, types and matches | [silver.py](flights/crispy-duck-refresh/src/silver.py) |
| Gold | dbt star schema (`dim.*`, `fact.*`) plus serving tables in `serving` | [dbt/](dbt/) |
| Run | Four Flights: two ingest, silver, then refresh (gold and share) | [flights/crispy-duck-refresh/](flights/crispy-duck-refresh/) |
| Serving | A Dive deployed with MotherDuck Blueprints | [dives/crispy-duck/](dives/crispy-duck/) |

Every Flight is a [marimo](https://marimo.io) notebook saved as a plain `.py` file. Open one with `marimo edit <file>` to read
it cell by cell; nothing is written until you press its button. Each has its settings at the top, and the matching
thresholds and cuisine mapping are in [silver.py](flights/crispy-duck-refresh/src/silver.py).

## Read it as a tutorial

The code is commented for someone new to these tools. Follow the data in this order:

1. [ingest_fhrs.py](flights/crispy-duck-ingest/src/ingest_fhrs.py), then [ingest_overture.py](flights/crispy-duck-ingest/src/ingest_overture.py): loading raw data with dlt.
2. [silver.py](flights/crispy-duck-refresh/src/silver.py): cleaning and matching in SQL.
3. [dbt/](dbt/), starting at [business_type.sql](dbt/models/gold/dim/business_type.sql): building a star schema.
4. [flight.py](flights/crispy-duck-refresh/src/flight.py): running dbt, then sharing only the public tables.
5. [dive.tsx](dives/crispy-duck/src/dive.tsx): the dashboard.
6. [The manifests](flights/crispy-duck-refresh/blueprint.yml) and [workflows](.github/workflows/crispy_duck_monthly.yaml): deploying and scheduling.

## Repo layout

```
flights/crispy-duck-ingest/    bronze: two dlt Flights, start here to learn dlt
flights/crispy-duck-refresh/   the silver Flight, and the gold and share Flight
dbt/                           gold models
dives/crispy-duck/             the dashboard
guides/crispy-duck-guide/      how to query the data, for agents and people
scripts/                       start the Flights, maintenance
tests/                         end to end test on synthetic data
docs/                          diagrams and Blueprints docs
```

## Data flow

### 1. Sources to silver

Bronze never updates or deletes, so every monthly run stays there as a point in time. That history is what powers the trend.

![Sources to silver: FSA and Overture are appended to bronze, then cleaned into silver and combined into establishment_cuisine](docs/diagrams/02-sources-to-silver.png)

### 2. Giving each business a cuisine

Every business gets a cuisine and a confidence tier, so you can see how much to trust it.

![Cuisine matching: geo match, or postcode match without coordinates, then a name check for unmatched businesses](docs/diagrams/03-cuisine-matching.png)

### 3. Silver to the Dive

![Silver to the Dive: two facts sharing dimensions, four serving tables, then the share and the Dive](docs/diagrams/04-silver-to-dive.png)

## Schedule

The Lite plan cannot schedule Flights, so [crispy_duck_monthly.yaml](.github/workflows/crispy_duck_monthly.yaml)
starts the Flights in order (FHRS, Overture, silver, refresh) at 06:00 UTC on the 1st of each month and on demand. The work
happens on MotherDuck. The workflow only starts each run, waits and prints the log. A keep-alive job stops GitHub disabling the schedule on a quiet public repo.

A Flight is a single file, and each one here is a marimo notebook: the code you read is the code that runs. Only the
refresh Flight also clones this repo's `main` branch, because a dbt project is a folder of files.

## Run it locally on synthetic data

No network and no token needed:

```
pip install -r flights/crispy-duck-ingest/src/requirements.txt -r flights/crispy-duck-refresh/src/requirements.txt -r flights/crispy-duck-refresh/src/requirements-silver.txt
python tests/e2e_local.py --with-dbt
```

CI runs the same test on pull requests without any secrets.

## Run your own copy on MotherDuck

1. Fork the repo and change `REPO` in [flight.py](flights/crispy-duck-refresh/src/flight.py) to your fork, because that Flight clones it.
2. In [the Dive manifest](dives/crispy-duck/blueprint.yml) delete the `id` under `targets.prod`. It points at my Dive.
3. The first run has to create the share the Dive and Guide need. Deploy the two Flight packages first, then run
   `python scripts/trigger_flight.py` with your token.
4. Create the `motherduck-production` GitHub environment, add `MOTHERDUCK_TOKEN` and push to `main`.
   The Guide is shared with your organisation, so the token needs an admin.

## Public Dive

The share is `UNRESTRICTED` so the Dive can go in the [Dive Gallery](https://motherduck.com/dive-gallery/about/).
It does not share the lake: the Flight copies the four tables the Dive reads into a small native database,
`crispy_duck_public`, and shares only that. Submit the deployed Dive through
the gallery and choose public. MotherDuck reviews it before it appears.

## Secrets

This repo is public. The only secret is `MOTHERDUCK_TOKEN`, stored on the `motherduck-production` environment
and never in the repo. For anything beyond a demo use a dedicated service account, add required reviewers to the environment and set
"Require approval for outside contributors". `.env` files are git-ignored and the code never prints the token.

## Maintenance

Scripts in [scripts/maintenance/](scripts/maintenance/), all needing `MOTHERDUCK_TOKEN`:
`bronze_health_check.py`, `full_refresh_silver.py`, `archive_old_bronze.py`, `backup_database.py` and
`reset_schemas.py` (destructive, needs `--yes`).

## Blueprints

The repo started from MotherDuck's Blueprints template. Its [original README](docs/blueprints-template-readme.md)
explains previews, deployment and adopting existing resources. The [docs index](docs/README.md) has the rest.

The diagrams are editable: open the `.excalidraw` files in [docs/diagrams/](docs/diagrams/) at [excalidraw.com](https://excalidraw.com).

## Data and licences

- Food hygiene ratings: Food Standards Agency, [open data](https://ratings.food.gov.uk/open-data), Open Government Licence v3.0.
- Places: [Overture Maps Foundation](https://docs.overturemaps.org/guides/places/), see their licence notes.
- Blueprints tooling: MotherDuck, Apache-2.0.

---

Built by Johnny Winter at [Greyskull Analytics](https://greyskullanalytics.com). If you want your own data tidied up like this, get in touch.
