"""Week 16 - Disparity and Geography: are some victims' murders solved less often? (Dallas OpenData only)
Run from the repo root (the labs folder):  python -m src.demographics
Needs data/case.db (python -m src.fetch_city). Writes reports/demographics_casedb.csv, one row per group,
in the same layout as src/timing.py's file so the app can draw both the same way.

Why not the Washington Post file? Its Dallas rows have victim race, sex and age = "Unknown" on all 1,567 rows
(the same zero-variance trap week 13 hit), so the city feed is the only source with victim demographics.
"""
import sqlite3                                   # built-in SQLite driver - opens data/case.db (week 11)
import sys                                       # lets us stop with a clear message if case.db is missing (week 12 factor.py)
from pathlib import Path                         # builds file paths that work on any computer (week 8)

import pandas as pd                              # the DataFrame library (week 9)

from src.timing import UNSOLVED_STATUSES, summarize   # Juan's Timing helpers: imported, not rewritten (wk14 slide 6)

DB = Path("data/case.db")                        # week 11: the city's public feed, one row per murder victim
OUT = Path("reports/demographics_casedb.csv")    # what this script makes

RACES = ["Black", "Hispanic or Latino", "White", "Other or unknown"]   # the order the groups appear in the app
SEXES = ["Male", "Female"]                       # 5 rows with sex "Unknown" are too few to show as their own group
DIVISIONS = ["CBD", "CENTRAL", "NORTH CENTRAL", "NORTHEAST", "NORTHWEST",
             "SOUTH CENTRAL", "SOUTHEAST", "SOUTHWEST"]   # DPD's patrol divisions (CBD = downtown), alphabetical

# ---------------------------------------------------------------------------
# 1. Load the columns we need (fail loudly if the database is missing, week 6)
# ---------------------------------------------------------------------------
if not DB.exists():                              # case.db is gitignored, so a fresh clone will not have it
    sys.exit(f"{DB} not found. Run `python -m src.fetch_city` first.")   # stop and say exactly what to run

con = sqlite3.connect(DB)                        # open the database file
df = pd.read_sql("SELECT involvement, comprace, compsex, division, status FROM incidents", con)   # one row per victim
con.close()                                      # done with the database
# "comp" = complainant. Every row has involvement = 'Victim', so these columns describe the victim.
print("Row types:", df.involvement.value_counts().to_dict())   # expect {'Victim': 1169}

# ---------------------------------------------------------------------------
# 2. Solved or not - the SAME rule as the Model and Timing tabs, so every tab agrees
# ---------------------------------------------------------------------------
df["solved"] = (~df.status.isin(UNSOLVED_STATUSES)).astype(int)   # 1 = any status other than Open/Suspended, 0 = unsolved

# Race: Asian (3), Middle Eastern (3), Native Hawaiian/Pacific Islander (1) and Unknown (5) are each too small
# to read on their own, so they are grouped. We say so in the caption rather than drop them silently.
df["race"] = df.comprace.where(df.comprace.isin(RACES[:3]), "Other or unknown")   # .where keeps the value if True, else uses the label
known_sex = df[df.compsex.isin(SEXES)]           # leave out the 5 rows with unknown sex, for the sex view only
known_div = df[df.division.isin(DIVISIONS)]      # every row has a division today; this guards against a blank one later

# ---------------------------------------------------------------------------
# 3. One summary per view: cases, solved, rate, 95% range, and the chance test (all from src/timing.py)
# ---------------------------------------------------------------------------
out = pd.concat([                                # stack the three tables into one file
    summarize(df, "race", RACES, "Victim race"),             # who: race / ethnicity as the city records it
    summarize(known_sex, "compsex", SEXES, "Victim sex"),    # who: sex
    summarize(known_div, "division", DIVISIONS, "Police division"),   # where: the geography half of the deliverable
])
out["overall_rate"] = df.solved.mean()           # the all-cases rate, for the dashed reference line
out["left_out"] = len(df) - len(known_sex)       # how many rows the sex view left out, so the app can say so
cols = ["view", "order", "group", "cases", "solved", "rate", "ci_lo", "ci_hi", "p_value", "overall_rate", "left_out"]
out[cols].to_csv(OUT, index=False)               # the committed file every quoted number comes from (week 16 rule)

print(f"saved: {OUT} ({len(out)} rows)\n")       # confirm it worked
print(out[["view", "group", "cases", "solved", "rate", "ci_lo", "ci_hi", "p_value"]].round(3).to_string(index=False))   # the table
