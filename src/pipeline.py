"""
Run the whole pipeline without Airflow, for one date or a date range.

  python -m src.pipeline 2026-12-25
  python -m src.pipeline 2026-12-01 2026-12-25
"""
import logging
import sys
import time
from datetime import date, timedelta

from src.checks import validate
from src.download import download_report
from src.load import load_day, log_status, previous_day
from src.parse_psp import parse_psp


def run_for_date(d: date) -> str:
    try:
        pdf = download_report(d)
        if pdf is None:
            log_status(d, "MISSING", "report not published")
            return "MISSING"
        df = parse_psp(pdf, d)
        validate(df, previous_day(d))
        load_day(df, d)
        return "SUCCESS"
    except Exception as exc:              # record the failure, then re-raise
        log_status(d, "FAILED", f"{type(exc).__name__}: {exc}")
        raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    start = date.fromisoformat(sys.argv[1])
    end = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else start
    d = start
    while d <= end:
        try:
            print(d, run_for_date(d), flush=True)
        except Exception as exc:          # keep going with the next date
            print(d, "FAILED", exc, flush=True)
        d += timedelta(days=1)
        time.sleep(1)                     # be polite to the website