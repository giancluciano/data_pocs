# Airflow + dbt on a live orders database

- **Roadmap phase:** 08 — Orchestration & Transformation (Apache Airflow, dbt)
- **Doc note:** [`docs/08-airflow-dbt.md`](../../docs/08-airflow-dbt.md)
- **Status:** in progress

## Goal

Orchestrate dbt transformations with Airflow over a database that a (mock) backend keeps writing to.
Turn two operational tables into one analytics table.

| Piece | What it is | Written by |
|---|---|---|
| `postgres` | One shared Postgres: database `airflow` (Airflow metadata) and `app` (service tables + dbt models). Exposed on port 5432 to the LAN. | setup |
| `mock-service` | Fake backend writing to `app.public.customers` / `app.public.orders` every 2 s ([`service/app.py`](service/app.py)) | Claude (not the study goal) |
| Airflow | LocalExecutor, UI on <http://localhost:8081> (user/pass `airflow`), image has `dbt` on PATH | setup |
| `dbt/` | dbt project `orders`, profile writes to schema `analytics` in `app` | setup — **models are mine** |
| `dags/` | DAG that runs dbt | **mine** |

## Source tables (written by the mock service)

**`customers`** — one new row every ~10 s, never updated.

| column | type |
|---|---|
| id | bigint PK |
| name | text |
| email | text, unique |
| country | char(2) (`BR`, `AR`, `PT`, `US`, `DE`, `ES`, `IT`) |
| created_at | timestamptz |

**`orders`** — one new row every 2 s; rows are **updated** as they move `pending` → `paid` (after 30 s) → `shipped` (2 min later).

| column | type |
|---|---|
| id | bigint PK |
| customer_id | bigint FK → customers.id |
| amount | numeric(10,2), 5.00–500.00 |
| status | `pending` \| `paid` \| `shipped` |
| created_at | timestamptz |
| updated_at | timestamptz, bumped on every status change |

**Target (to build):** one table, e.g. `analytics.orders_enriched` — each order with its customer's name/country.

## Plan (my checklist)

- [ ] Look at the source tables (`psql`, DBeaver, …) and watch them change
- [ ] dbt: declare the sources (`models/sources.yml`)
- [ ] dbt: staging models (`stg_customers`, `stg_orders`)
- [ ] dbt: `orders_enriched` model joining both
- [ ] dbt: a few tests (`unique`, `not_null`, `relationships`, `accepted_values` on status)
- [ ] Run dbt by hand (`dbt run` / `dbt test`) before involving Airflow
- [ ] DAG: run `dbt run` then `dbt test` on a schedule
- [ ] Try `materialized: incremental` on `orders_enriched` using `updated_at`
- [ ] Write the doc note

## Questions to answer while building

- View vs table vs incremental: which fits `orders_enriched`, and what does each cost per run?
- Rows keep changing (`status`, `updated_at`): how does an incremental model pick up *updated* rows, not only new ones?
- What should Airflow own (scheduling, retries) vs what dbt owns (dependencies between models)?
- Running dbt from Airflow: `BashOperator` calling `dbt` vs a library like Astronomer Cosmos — trade-offs?

## How to run

```bash
cd pocs/08-airflow-dbt-orders
cp .env.example .env            # then set POSTGRES_PASSWORD (letters/digits only)
docker compose up -d --build    # first build takes a few minutes (dbt install)
```

> The `.env` step is for the **first** `up` only. Postgres keeps the password it was created with:
> to change it later, run `ALTER USER <user> PASSWORD '...'` in psql and then update `.env`,
> or wipe the data with `docker compose down -v`.

- Airflow UI: <http://localhost:8081> (`airflow` / `airflow`)
- Postgres from any machine on the LAN: `psql -h <this-host-ip> -U <POSTGRES_USER> -d app`
- Service logs: `docker compose logs -f mock-service`

Query the database with [pgcli](https://www.pgcli.com/) (psql with autocomplete; install once with `sudo apt install pgcli`):

```bash
# from this folder: loads POSTGRES_USER / POSTGRES_PASSWORD from .env
set -a; source .env; set +a
pgcli postgresql://$POSTGRES_USER:$POSTGRES_PASSWORD@localhost:5432/app
```

From another machine, use this host's IP instead of `localhost`.

dbt **inside Airflow** (what a DAG task runs): `dbt` is on PATH, project and profiles dir are preset via
`DBT_PROJECT_DIR` / `DBT_PROFILES_DIR`, so a task can simply run `dbt run`. Try it by hand:

```bash
docker compose exec airflow-scheduler dbt debug
```

dbt **from my machine** (faster loop while writing models):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
set -a; source .env; set +a      # POSTGRES_USER / POSTGRES_PASSWORD for profiles.yml
cd dbt && dbt debug --profiles-dir .
```

Stop everything: `docker compose stop` (data is kept in the `postgres-db-volume` volume; `docker compose down -v` deletes it).

## Results / takeaways
