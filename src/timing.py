"""Build the 'When it happens' table from data/case.db (week 11's Dallas OpenData pull).
Run: python -m src.timing      Writes reports/timing_casedb.csv - one row per group, ready for the app.

Question: are murders at some times of day, days of the week or police shifts solved less often?
One source only (Dallas OpenData), so nothing here is compared against the FBI or Washington Post figures.
"""
import sqlite3                                        # Python's built-in SQLite driver
from pathlib import Path                              # file paths that work on any computer

import numpy as np                                    # square roots for the interval math
import pandas as pd                                   # the DataFrame library
from scipy.stats import chi2_contingency              # "could these differences be chance?" test

DB = Path("data/case.db")
OUT = Path("reports/timing_casedb.csv")
UNSOLVED_STATUSES = ("Open", "Suspended")             # the same rule as src/predict_casedb.py, so the tabs agree

# Dallas PD shift numbers, checked against the incident times in case.db (shift 1 holds almost all 00:00-07:59 cases, etc.)
SHIFTS = {"1": "Night shift (12am-8am)", "2": "Day shift (8am-4pm)", "3": "Evening shift (4pm-12am)"}
BANDS = ["12am-6am", "6am-12pm", "12pm-6pm", "6pm-12am"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def wilson(solved: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a proportion - behaves better than +/- 2 standard errors on small groups."""
    p = solved / n
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return mid - half, mid + half


def summarize(df: pd.DataFrame, col: str, order: list[str], view: str) -> pd.DataFrame:
    """One row per group: cases, solved, rate, 95% interval, plus the chi-square p-value for the whole view."""
    g = df.groupby(col).solved.agg(cases="size", solved="sum").reindex(order)
    _, p, _, _ = chi2_contingency(np.column_stack([g.solved, g.cases - g.solved]))
    g["rate"] = g.solved / g.cases
    g[["ci_lo", "ci_hi"]] = [wilson(int(s), int(n)) for s, n in zip(g.solved, g.cases)]
    return g.rename_axis("group").reset_index().assign(view=view, order=range(len(g)), p_value=p)


def main() -> None:
    con = sqlite3.connect(DB)
    df = pd.read_sql("SELECT status, watch, time1, day1 FROM incidents", con)
    con.close()
    df["solved"] = (~df.status.isin(UNSOLVED_STATUSES)).astype(int)

    # 00:00 shows up far more often than any other minute: it is a "time unknown" placeholder, not midnight.
    unknown = df.time1.eq("00:00")
    print(f"{unknown.sum()} of {len(df)} cases have time 00:00 - left out of the time-of-day view only")
    timed = df[~unknown].copy()
    timed["band"] = pd.cut(timed.time1.str[:2].astype(int), [-1, 5, 11, 17, 23], labels=BANDS).astype(str)

    df["shift"] = df.watch.map(SHIFTS)
    out = pd.concat([
        summarize(timed, "band", BANDS, "Time of day"),
        summarize(df, "day1", DAYS, "Day of week"),
        summarize(df.dropna(subset=["shift"]), "shift", list(SHIFTS.values()), "Police shift"),
    ])
    out["overall_rate"] = df.solved.mean()            # the all-cases rate, for the reference line
    out["unknown_time"] = int(unknown.sum())          # so the app can say how many were left out
    cols = ["view", "order", "group", "cases", "solved", "rate", "ci_lo", "ci_hi", "p_value", "overall_rate", "unknown_time"]
    out[cols].to_csv(OUT, index=False)
    print(out[["view", "group", "cases", "rate", "p_value"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
