-- India Power Demand: star schema (PostgreSQL)

CREATE TABLE IF NOT EXISTS dim_date (
    date_key     INT PRIMARY KEY,          -- 20261225
    full_date    DATE UNIQUE NOT NULL,
    day_of_week  TEXT,
    month_no     INT,
    month_name   TEXT,
    year         INT,
    fin_year     TEXT,                     -- '2026-2027'
    season       TEXT,                     -- Summer / Monsoon / Post-monsoon / Winter
    is_weekend   BOOLEAN
);

CREATE TABLE IF NOT EXISTS dim_state (
    state_key    SERIAL PRIMARY KEY,
    state_code   TEXT UNIQUE NOT NULL,     -- 'MP'
    state_name   TEXT NOT NULL,
    region       TEXT NOT NULL,            -- NR / WR / SR / ER / NER
    is_state_ut  BOOLEAN DEFAULT TRUE      -- FALSE for entities like DVC
);

-- grain: one state x one day
CREATE TABLE IF NOT EXISTS fact_daily_power (
    date_key            INT REFERENCES dim_date(date_key),
    state_key           INT REFERENCES dim_state(state_key),
    max_demand_met_mw   NUMERIC(10,2),
    peak_shortage_mw    NUMERIC(10,2),
    energy_met_mu       NUMERIC(10,2),
    energy_shortage_mu  NUMERIC(10,2),
    drawal_schedule_mu  NUMERIC(10,2),
    od_ud_mu            NUMERIC(10,2),
    source_file         TEXT,
    loaded_at           TIMESTAMPTZ DEFAULT now(),
    PRIMARY KEY (date_key, state_key)
);

-- one row per pipeline run
CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id       SERIAL PRIMARY KEY,
    report_date  DATE,
    status       TEXT,                     -- SUCCESS / MISSING / FAILED
    rows_loaded  INT,
    message      TEXT,
    run_at       TIMESTAMPTZ DEFAULT now()
);