"""
Daily Grid-India PSP report -> PostgreSQL star schema.

Runs at 11:00 IST and processes YESTERDAY's report, because the report for
day D is published on the morning of D+1. All real work is in src/.
"""
from datetime import date, timedelta
from pathlib import Path

import pendulum
from airflow.sdk import Param, dag, get_current_context, task
from airflow.sdk.exceptions import AirflowSkipException

IST = pendulum.timezone("Asia/Kolkata")


def record_failure(context):
    """After the last retry: write FAILED into etl_run_log."""
    from src.load import log_status
    ti = context["ti"]
    report_date = ti.xcom_pull(task_ids="get_report_date")
    if report_date:
        log_status(date.fromisoformat(report_date), "FAILED",
                   f"{ti.task_id}: {context.get('exception')}")


@dag(
    dag_id="power_psp_daily",
    schedule="0 11 * * *",
    start_date=pendulum.datetime(2026, 12, 28, tz=IST),
    catchup=True,                 # laptop was off? run the missed days too
    max_active_runs=1,            # one day at a time, in order
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5),
                  "on_failure_callback": record_failure},
    params={"report_date": Param(None, type=["null", "string"], format="date",
                                 description="Optional: re-run this date")},
    tags=["power", "grid-india"],
)
def power_psp_daily():

    @task
    def get_report_date() -> str:
        ctx = get_current_context()
        if ctx["params"].get("report_date"):
            return ctx["params"]["report_date"]
        run_time = ctx.get("logical_date") or ctx["dag_run"].run_after
        run_day = run_time.astimezone(IST).date()
        return (run_day - timedelta(days=1)).isoformat()

    @task(retries=3, retry_delay=timedelta(hours=1))
    def download(report_date: str) -> str:
        from src.download import download_report
        from src.load import log_status
        d = date.fromisoformat(report_date)
        path = download_report(d)
        if path is None:
            ti = get_current_context()["ti"]
            if ti.try_number <= ti.max_tries:
                raise RuntimeError(f"report for {d} not published yet, will retry")
            log_status(d, "MISSING", "report not published after retries")
            raise AirflowSkipException(f"no report for {d}")
        return str(path)

    @task
    def parse(pdf_path: str, report_date: str) -> str:
        from src.parse_psp import parse_psp
        df = parse_psp(pdf_path, date.fromisoformat(report_date))
        out = Path(pdf_path).parents[1] / "staging" / f"{report_date}.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(out, index=False)
        return str(out)           # pass the file path, not the data

    @task
    def validate_data(csv_path: str, report_date: str) -> str:
        import pandas as pd
        from src.checks import validate
        from src.load import previous_day
        validate(pd.read_csv(csv_path), previous_day(date.fromisoformat(report_date)))
        return csv_path

    @task
    def load(csv_path: str, report_date: str) -> int:
        import pandas as pd
        from src.load import load_day
        return load_day(pd.read_csv(csv_path), date.fromisoformat(report_date))

    day = get_report_date()
    pdf = download(day)
    csv = parse(pdf, day)
    checked = validate_data(csv, day)
    load(checked, day)


power_psp_daily()