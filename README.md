# India Power Demand Pipeline

A daily data pipeline that turns Grid-India's power supply PDF reports into a
PostgreSQL star schema, scheduled with Apache Airflow.

Grid-India publishes a Power Supply Position (PSP) report every day, with the
demand met, energy supplied and shortage of every state. The data is public, but
the state table is inside a PDF, so it is hard to compare days or states. This
project downloads each report, extracts the table, checks it and loads it.

**Loaded so far:** 273 daily reports (1 April to 29 December 2026), 9,282 rows.

## What the data shows

**Madhya Pradesh needs the most power in winter, not in summer.** The highest
demand met was 21,004 MW on 26 December, about 36% above the May peak of
15,471 MW.

![Madhya Pradesh daily demand](docs/mp_daily_demand.png)

![Madhya Pradesh demand by season](docs/mp_season_demand.png)

**Punjab, Rajasthan and Bihar had the largest energy shortages** in the 30 days
up to 29 December 2026.

![Energy shortage by state](docs/shortage_30d.png)

## Architecture

```mermaid
flowchart LR
    A[Grid-India website] -->|PDF| B[Download]
    B --> C[Parse<br/>pdfplumber]
    C --> D[Quality checks]
    D --> E[(PostgreSQL<br/>star schema)]
    E --> F[SQL views]
    F --> G[Charts]
    H[Airflow, daily at 11:00 IST] -.-> B
```

| Layer | Tool |
|---|---|
| Extract | Python, requests, pdfplumber |
| Check and transform | pandas |
| Store | PostgreSQL 16 in Docker |
| Schedule | Apache Airflow 3.4.1 |
| Analyse | SQL views with window functions, matplotlib |

## Data model

One row in the fact table is **one state on one day**.

| Table | Contents |
|---|---|
| `fact_daily_power` | Maximum demand met, peak shortage, energy met, energy shortage, drawal schedule, over/under drawal |
| `dim_state` | 33 states and union territories, plus DVC, with their grid region |
| `dim_date` | Date, month, financial year, season, weekend flag |
| `etl_run_log` | One row per run: `SUCCESS`, `MISSING` or `FAILED`, with the reason |

Demand is in MW. Energy is in MU (million units; 1 MU = 1 GWh).

## How it handles bad data

- **Wrong file:** the date printed inside the PDF must match the requested date.
- **Changed layout:** columns are found by header text, not by position. If a
  column is missing, the run stops instead of loading wrong values.
- **Missing states:** all 34 entries must be present, or nothing is loaded.
- **Re-runs:** loads use UPSERT on `(date_key, state_key)`, so running a day
  again does not create duplicates.
- **Partial loads:** each day is loaded in one transaction, so it is loaded
  fully or not at all.

Problems found in the real reports, and how they were solved:

| Problem | Solution |
|---|---|
| File names end in a random number, so links cannot be guessed | Look up the file through the website's own API |
| Some month-end reports are listed under the next month | Search both months |
| A column was renamed from "Shortage during" to "Shortage at" | Accept both names |
| The 7 August report has no cover letter | Read the date from the table page |
| The 21 December report has cut-off state names, so 3 states were skipped | Add the short names and require all 34 entries |

## Airflow

The DAG `power_psp_daily` runs at 11:00 IST and loads the previous day's report.

`get_report_date → download → parse → validate_data → load`

- **Catchup** is on, so days missed while the computer was off are loaded later.
- **Late reports:** the download task retries every hour, up to 3 times, and
  then records the day as `MISSING`.
- **Failures** are written to `etl_run_log`.

![Airflow runs](docs/airflow_runs.png)

## Run it yourself

You need Linux or WSL, Docker and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/Gourav-Dubey/india-power-demand.git ~/india-power-demand
cd ~/india-power-demand

# Python environment
uv venv --python 3.11 .venv
source .venv/bin/activate
uv pip install -r requirements.txt

# database (port 5434)
docker compose -f docker-compose.warehouse.yml up -d

# load one day, or a range of days
python -m src.pipeline 2026-12-25
python -m src.pipeline 2026-12-01 2026-12-25

# views and charts
docker exec -i power-db psql -U power -d power < sql/02_views.sql
python -m src.make_charts
```

To run it on a schedule, install Airflow in its own environment, because it
needs a different pandas version. Use a new terminal:

```bash
uv venv --python 3.11 ~/airflow-venv
uv pip install --python ~/airflow-venv/bin/python "apache-airflow==3.4.1" \
  pandas psycopg2-binary requests "pdfplumber==0.11.*" \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.11.txt

cd ~/india-power-demand
source airflow_env.sh
airflow standalone
```

Then open http://localhost:8080 and turn on `power_psp_daily`.

## Project structure

```
dags/power_psp_daily.py   Airflow DAG
src/download.py           find and download the PDF
src/parse_psp.py          extract the state table
src/states.py             state names, spellings and regions
src/checks.py             data quality checks
src/load.py               load into PostgreSQL
src/pipeline.py           run without Airflow
src/make_charts.py        draw the charts
sql/01_schema.sql         tables
sql/02_views.sql          analytics views
```

## Limitations

- The data starts in April 2026, so winter is only December so far and there is
  no year-on-year comparison yet.
- The reports show how much demand was met, not why it changed.
- A few odd values are kept as published: Goa's energy is 0.0 on 26 and 29 June,
  and its shortage is blank on 17 May.
- Airflow runs on a laptop, so new days load only while it is on.
- The hourly retry for late reports has not yet been needed in a real run.
- The database password is a local default, not meant for a public server.
- Grid-India also publishes each report as an .xls file. Using it as the main
  source would be simpler; this project reads the PDF.

## Data source

[Grid-India](https://grid-india.in/) daily PSP reports. The PDFs are not stored
in this repository.