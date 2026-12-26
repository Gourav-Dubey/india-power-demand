"""
Data quality checks. Errors stop the pipeline; warnings are only logged.
"""
import logging

import pandas as pd

log = logging.getLogger(__name__)

# metric -> (lowest, highest) value that makes sense for one state in one day
LIMITS = {
    "max_demand_met_mw": (0, 60000),
    "energy_met_mu": (0, 1500),
    "peak_shortage_mw": (0, 20000),
    "energy_shortage_mu": (0, 500),
}


class DataQualityError(Exception):
    """The data is not safe to load."""


def validate(df: pd.DataFrame, previous: pd.DataFrame | None = None) -> list[str]:
    errors, warnings = [], []

    # 1. completeness
    n_states = df["state_code"].nunique()
    if n_states < 30:
        errors.append(f"only {n_states} states parsed (expected 34)")
    if "MP" not in set(df["state_code"]):
        errors.append("Madhya Pradesh row missing")
    if df["state_code"].duplicated().any():
        errors.append("duplicate state rows")

    # 2. empty values and ranges
    for col in ("max_demand_met_mw", "energy_met_mu"):
        if df[col].isna().mean() > 0.2:
            errors.append(f"more than 20% of {col} is empty")
    for col, (low, high) in LIMITS.items():
        bad = df.loc[(df[col] < low) | (df[col] > high), "state_code"].tolist()
        if bad:
            errors.append(f"{col} outside {low}-{high}: {bad}")

    # 3. day-over-day jump (warning only: festivals and heatwaves are real)
    if previous is not None and not previous.empty:
        both = df.merge(previous, on="state_code", suffixes=("", "_prev"))
        change = (both["energy_met_mu"] / both["energy_met_mu_prev"] - 1).abs()
        jumps = both.loc[change > 0.4, "state_code"].tolist()
        if jumps:
            warnings.append(f"energy met changed >40% vs previous day: {jumps}")

    for w in warnings:
        log.warning("[DQ warning] %s", w)
    if errors:
        raise DataQualityError("; ".join(errors))
    log.info("[DQ] all checks passed (%d states)", n_states)
    return warnings