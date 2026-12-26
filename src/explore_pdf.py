"""
Helper: see what pdfplumber finds inside a PSP report.
Usage: python -m src.explore_pdf data/raw_pdfs/2026-12-25.pdf
"""
import sys

import pdfplumber

with pdfplumber.open(sys.argv[1]) as pdf:
    print(f"pages: {len(pdf.pages)}")
    for p_no, page in enumerate(pdf.pages, start=1):
        tables = page.extract_tables()
        print(f"\n===== page {p_no}: {len(tables)} table(s) =====")
        for t_no, table in enumerate(tables, start=1):
            print(f"--- table {t_no}: {len(table)} rows x {len(table[0])} cols")
            for row in table[:8]:
                print(row)