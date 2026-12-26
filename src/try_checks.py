"""Break good data on purpose and see if the checks catch it."""
from datetime import date

from src.checks import DataQualityError, validate
from src.parse_psp import parse_psp

today = parse_psp("data/raw_pdfs/2026-12-25.pdf", date(2026, 12, 25))
yesterday = parse_psp("data/raw_pdfs/2026-12-24.pdf", date(2026, 12, 24))

print("1. good data  ->", "PASS, warnings:", validate(today, yesterday))


def expect_error(label, df):
    try:
        validate(df)
        print(label, "-> PASS (ye galat hai!)")
    except DataQualityError as e:
        print(label, "-> BLOCKED:", e)


expect_error("2. MP missing ", today[today["state_code"] != "MP"])
expect_error("3. half table ", today.head(15))
wrong_unit = today.assign(energy_met_mu=today["max_demand_met_mw"])
expect_error("4. MW as MU   ", wrong_unit)