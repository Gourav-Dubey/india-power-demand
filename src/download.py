"""
Download one day's Grid-India PSP report PDF.

File names on the website end in a random number, so the URL cannot be
guessed. We ask the website's own API for the month's file list, find our
date in it, and download that file.
"""
import logging
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import requests

log = logging.getLogger(__name__)
PROJECT_DIR = Path(os.getenv("PROJECT_DIR", "."))
RAW_DIR = PROJECT_DIR / "data" / "raw_pdfs"

API_URL = "https://webapi.grid-india.in/api/v1/file"
CDN_URL = "https://webcdn.grid-india.in/"
HEADERS = {"User-Agent": "Mozilla/5.0 (data-project)"}


def financial_year(d: date) -> str:
    """Indian FY: April 2026 - March 2027 -> '2026-27'."""
    start = d.year if d.month >= 4 else d.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def list_reports(d: date) -> list[dict]:
    """All PSP files (PDF + Excel) the website lists for d's month."""
    body = {"_source": "GRDW", "_type": "DAILY_PSP_REPORT",
            "_fileDate": financial_year(d), "_month": f"{d.month:02d}"}
    resp = requests.post(API_URL, json=body, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    return resp.json()["retData"]


def find_report_url(d: date):
    """PDF link for date d, or None if it is not listed."""
    prefix = d.strftime("%d.%m.%y")            # 25.12.26
    next_day = d + timedelta(days=1)
    months = [d]
    if next_day.month != d.month:              # month-end reports are sometimes
        months.append(next_day)                # filed under the next month
    for month in months:
        matches = [f for f in list_reports(month)
                   if f["MimeType"] == "application/pdf"
                   and f["Title_"].startswith(prefix)]
        if matches:
            latest = max(matches, key=lambda f: f["Id"])   # newest upload
            return CDN_URL + latest["FilePath"]
    return None


def download_report(d: date, force: bool = False):
    """Returns the local PDF path, or None if the report is not published."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    out = RAW_DIR / f"{d.isoformat()}.pdf"
    if out.exists() and not force:
        log.info("already downloaded: %s", out)
        return out

    url = find_report_url(d)
    if url is None:
        log.warning("report not listed for %s", d)
        return None

    resp = requests.get(url, headers=HEADERS, timeout=60)
    resp.raise_for_status()
    if not resp.content.startswith(b"%PDF"):
        raise ValueError(f"Response for {d} is not a PDF (website changed?)")
    out.write_bytes(resp.content)
    log.info("saved %s (%d KB)", out, len(resp.content) // 1024)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for arg in sys.argv[1:]:
        print(arg, "->", download_report(date.fromisoformat(arg)))