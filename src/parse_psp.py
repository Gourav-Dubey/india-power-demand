"""
Extract the state-wise "Power Supply Position in States" table from a PSP PDF.

Columns are found by header keywords, not by fixed position. If a needed
column or the table itself is missing, we stop instead of loading wrong data.
"""
import logging
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pdfplumber

from src.states import STATES, normalise_name

log = logging.getLogger(__name__)

# metric -> header words that identify it (lower case)
COLUMN_KEYWORDS = {
    "max_demand_met_mw": ["demand met"],
    "peak_shortage_mw": ["shortage during", "shortage at"],  # renamed in 2026
    "energy_met_mu": ["energy met"],
    "energy_shortage_mu": ["energy shortage"],
    "drawal_schedule_mu": ["drawal schedule"],
    "od_ud_mu": ["od(+)/ud(-)"],
}


class LayoutChangedError(Exception):
    """The expected table, column or date is not in the PDF."""


def clean(text) -> str:
    return " ".join(str(text or "").split()).lower()


def to_number(cell):
    """'1,234.5' -> 1234.5 ; '-' or '' -> None"""
    s = str(cell or "").strip().replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def name_column(table):
    """(index, count) of the column with the most known state names."""
    n_cols = len(table[0])
    counts = [sum(1 for row in table if normalise_name(row[c]))
              for c in range(n_cols)]
    best = counts.index(max(counts))
    return best, counts[best]


def map_columns(table, name_col):
    """{metric: column index}, using the rows above the first state."""
    header_rows = []
    for row in table:
        if normalise_name(row[name_col]):
            break
        header_rows.append(row)

    mapping = {}
    for c in range(len(table[0])):
        header = clean(" ".join(row[c] or "" for row in header_rows))
        if "max od" in header:            # looks like OD/UD, but is in MW
            continue
        for metric, words in COLUMN_KEYWORDS.items():
            if metric not in mapping and any(w in header for w in words):
                mapping[metric] = c
                break
    return mapping


def check_report_date(pdf, expected: date):
    """The cover letter says 'for the date 25.12.2026'."""
    text = pdf.pages[0].extract_text() or ""
    m = re.search(r"for the date\s+(\d{2})\.(\d{2})\.(\d{4})", text)
    if not m:
        raise LayoutChangedError("report date not found on page 1")
    dd, mm, yyyy = map(int, m.groups())
    if date(yyyy, mm, dd) != expected:
        raise ValueError(f"PDF is for {date(yyyy, mm, dd)}, expected {expected}")


def parse_psp(pdf_path, report_date: date) -> pd.DataFrame:
    pdf_path = Path(pdf_path)
    records, unknown = {}, set()

    with pdfplumber.open(pdf_path) as pdf:
        check_report_date(pdf, report_date)
        for page in pdf.pages:
            for table in page.extract_tables():
                name_col, n_states = name_column(table)
                if n_states < 5:
                    continue                       # not the state table

                columns = map_columns(table, name_col)
                missing = set(COLUMN_KEYWORDS) - set(columns)
                if missing:
                    raise LayoutChangedError(
                        f"{pdf_path.name}: columns not found: {sorted(missing)}. "
                        "Run src.explore_pdf and update COLUMN_KEYWORDS.")

                for row in table:
                    code = normalise_name(row[name_col])
                    if code is None:
                        unknown.add(clean(row[name_col]))
                        continue
                    record = {"state_code": code, "report_date": report_date,
                              "source_file": pdf_path.name}
                    for metric, c in columns.items():
                        record[metric] = to_number(row[c])
                    records[code] = record

    if not records:
        raise LayoutChangedError(f"{pdf_path.name}: state table not found")

    log.info("rows ignored (not a state): %s", sorted(unknown))
    df = pd.DataFrame(records.values())
    df["state_name"] = df["state_code"].map(lambda c: STATES[c][0])
    df["region"] = df["state_code"].map(lambda c: STATES[c][1])
    log.info("parsed %d state rows from %s", len(df), pdf_path.name)
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    day = date.fromisoformat(sys.argv[1])
    out = parse_psp(f"data/raw_pdfs/{day}.pdf", day)
    print(out[["state_code", "region", *COLUMN_KEYWORDS]].to_string())