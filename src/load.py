"""
Load parsed rows into the star schema. Safe to re-run (UPSERT).
"""
import logging
import os
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from src.states import STATES

log = logging.getLogger(__name__)
PROJECT_DIR = Path(os.getenv("PROJECT_DIR", "."))
DSN = os.getenv("WAREHOUSE_DSN", "postgresql://power:power@localhost:5434/power")

METRICS = ["max_demand_met_mw", "peak_shortage_mw", "energy_met_mu",
           "energy_shortage_mu", "drawal_schedule_mu", "od_ud_mu"]


@contextmanager
def warehouse():
    """Cursor in one transaction: commit if all is well, else roll back."""
    conn = psycopg2.connect(DSN)
    try:
        with conn, conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


def season(month: int) -> str:
    if month in (3, 4, 5, 6):
        return "Summer"
    if month in (7, 8, 9):
        return "Monsoon"
    if month in (10, 11):
        return "Post-monsoon"
    return "Winter"


def ensure_schema(cur):
    """Create the tables if needed and fill dim_state."""
    cur.execute((PROJECT_DIR / "sql" / "01_schema.sql").read_text())
    rows = [(code, name, region, is_state)
            for code, (name, region, is_state) in STATES.items()]
    execute_values(cur, """
        INSERT INTO dim_state (state_code, state_name, region, is_state_ut)
        VALUES %s ON CONFLICT (state_code) DO NOTHING""", rows)


def upsert_date(cur, d: date) -> int:
    key = int(d.strftime("%Y%m%d"))
    fy = d.year if d.month >= 4 else d.year - 1
    cur.execute("""
        INSERT INTO dim_date VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (date_key) DO NOTHING""",
        (key, d, d.strftime("%A"), d.month, d.strftime("%B"), d.year,
         f"{fy}-{fy + 1}", season(d.month), d.weekday() >= 5))
    return key


def log_run(cur, report_date: date, status: str, rows: int, message: str):
    cur.execute("""
        INSERT INTO etl_run_log (report_date, status, rows_loaded, message)
        VALUES (%s,%s,%s,%s)""", (report_date, status, rows, message[:500]))


def log_status(report_date: date, status: str, message: str):
    """Record a MISSING or FAILED run."""
    with warehouse() as cur:
        ensure_schema(cur)
        log_run(cur, report_date, status, 0, message)


def load_day(df: pd.DataFrame, report_date: date) -> int:
    df = df.astype(object).where(df.notna(), None)      # NaN -> NULL
    with warehouse() as cur:
        ensure_schema(cur)
        date_key = upsert_date(cur, report_date)
        cur.execute("SELECT state_code, state_key FROM dim_state")
        keys = dict(cur.fetchall())

        rows = [(date_key, keys[r["state_code"]], *[r[m] for m in METRICS],
                 r["source_file"]) for _, r in df.iterrows()]
        execute_values(cur, f"""
            INSERT INTO fact_daily_power
                (date_key, state_key, {', '.join(METRICS)}, source_file)
            VALUES %s
            ON CONFLICT (date_key, state_key) DO UPDATE SET
                {', '.join(f'{m} = EXCLUDED.{m}' for m in METRICS)},
                source_file = EXCLUDED.source_file,
                loaded_at = now()""", rows)
        log_run(cur, report_date, "SUCCESS", len(rows), "")
    log.info("loaded %d rows for %s", len(rows), report_date)
    return len(rows)


def previous_day(report_date: date) -> pd.DataFrame:
    """The day before's energy, for the day-over-day check."""
    with warehouse() as cur:
        ensure_schema(cur)
        cur.execute("""
            SELECT s.state_code, f.energy_met_mu::float
            FROM fact_daily_power f
            JOIN dim_state s USING (state_key)
            JOIN dim_date d USING (date_key)
            WHERE d.full_date = %s""", (report_date - timedelta(days=1),))
        return pd.DataFrame(cur.fetchall(),
                            columns=["state_code", "energy_met_mu"])