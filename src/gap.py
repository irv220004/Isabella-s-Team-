"""Week 16 - The Reporting-Gap Audit: the FBI count vs the city's public feed, year by year.
Run from the repo root (the labs folder):  python -m src.gap
Needs reports/dallas_series.csv (python -m src.series) and data/case.db (python -m src.fetch_city).
Writes reports/reporting_gap.csv; the writeup that explains it is reports/reporting_gap.md.
"""
import sqlite3                                   # built-in SQLite driver - opens data/case.db (week 11)
import sys                                       # lets us stop with a clear message if an input file is missing (week 12 factor.py)
from pathlib import Path                         # builds file paths that work on any computer (week 8)

import pandas as pd                              # the DataFrame library (week 9)

SERIES_CSV = Path("reports/dallas_series.csv")   # week 9: FBI counts via MAP - year, reported, cleared, clearance
CASE_DB = Path("data/case.db")                   # week 11: the city's public feed, one row per murder victim
GAP_CSV = Path("reports/reporting_gap.csv")      # what this script makes: one row per year, both sources side by side
FIRST_YEAR = 2014                                # the city feed starts June 1, 2014 (week 11 supplement)
LAST_YEAR = 2025                                 # the last year the FBI series has; the city's 2026 rows have nothing to compare to

# ---------------------------------------------------------------------------
# 1. Make sure both inputs exist (the "fail loudly" habit from week 6)
# ---------------------------------------------------------------------------
if not SERIES_CSV.exists():                      # the FBI series comes from week 9's script
    sys.exit(f"{SERIES_CSV} not found. Run `python -m src.series` first.")   # stop and say exactly what to run
if not CASE_DB.exists():                         # case.db is gitignored, so a fresh clone will not have it
    sys.exit(f"{CASE_DB} not found. Run `python -m src.fetch_city` first.")   # stop and say exactly what to run

# ---------------------------------------------------------------------------
# 2. The city side: count rows per year straight from case.db (SQL from week 11)
# ---------------------------------------------------------------------------
q_city = f"""SELECT servyr AS year,
                    COUNT(*) AS city_victims,
                    COUNT(DISTINCT incidentnum) AS city_incidents,
                    SUM(status IN ('Clear by Arrest', 'Clear by Exceptional Arrest', 'Closed/Cleared')) AS city_cleared
             FROM incidents
             WHERE servyr BETWEEN {FIRST_YEAR} AND {LAST_YEAR}
             GROUP BY servyr ORDER BY servyr"""
# COUNT(*) = rows; every row in the feed has involvement = 'Victim', so this is victims, like the FBI count.
# COUNT(DISTINCT incidentnum) = separate incidents; a double murder is 2 rows but 1 incident number.
# status IN (...) is 1 (true) or 0 (false) for each row, so SUM() counts the rows the city marks as cleared.

q_check = "SELECT involvement, COUNT(*) AS n FROM incidents GROUP BY involvement"   # proves the "one row per victim" claim above

con = sqlite3.connect(CASE_DB)                   # open the database file
city = pd.read_sql(q_city, con)                  # run the query; the answer comes back as a DataFrame (week 11)
check = pd.read_sql(q_check, con)                # run the check query the same way
con.close()                                      # done with the database

print("What kind of row is each city record?")   # a heading for the check
print(check, "\n")                               # expect one line: Victim and the total row count

# ---------------------------------------------------------------------------
# 3. The FBI side, then put the two side by side (merge on year, like week 12)
# ---------------------------------------------------------------------------
fbi = pd.read_csv(SERIES_CSV)                    # columns: year, reported, cleared, clearance
fbi = fbi.rename(columns={"reported": "fbi_reported", "cleared": "fbi_cleared",
                          "clearance": "fbi_clearance"})   # prefix the names so nobody mixes up the two sources

gap = fbi.merge(city, on="year", how="inner")    # inner = keep only the years BOTH sources cover (2014-2025)
gap["fbi_cleared"] = gap.fbi_cleared.astype(int) # the series stores cleared as 86.0; whole cases read better as 86
gap["missing_from_feed"] = gap.fbi_reported - gap.city_victims          # murders the FBI counted that the feed does not show
gap["feed_share"] = gap.city_victims / gap.fbi_reported                 # share of the FBI count the feed shows (1.0 = all of it)
gap["city_clearance"] = gap.city_cleared / gap.city_victims             # the city's OWN cleared share - a different definition (see writeup)

# ---------------------------------------------------------------------------
# 4. Save it and print the headline numbers the writeup quotes
# ---------------------------------------------------------------------------
gap = gap.round({"fbi_clearance": 3, "feed_share": 3, "city_clearance": 3})   # 3 decimals is plenty for a percent
gap.to_csv(GAP_CSV, index=False)                 # the committed file every quoted number comes from (week 16 rule)
print(f"saved: {GAP_CSV} ({len(gap)} rows)\n")   # confirm it worked and how many years it covers

print(gap[["year", "fbi_reported", "city_victims", "city_incidents",
           "missing_from_feed", "feed_share"]].to_string(index=False))   # the year-by-year table, no row numbers

full = gap[gap.year >= 2015]                     # 2014 is a half year in the feed (it starts in June), so leave it out of the totals
total_fbi = full.fbi_reported.sum()              # all FBI-counted murders, 2015-2025
total_city = full.city_victims.sum()             # all feed victims, same years
print(f"\n2015-{LAST_YEAR}: FBI {total_fbi:,} | feed {total_city:,} | "
      f"feed shows {total_city / total_fbi:.0%} of the FBI count")   # the one-line finding
print(f"Feed victims per incident, all years: {gap.city_victims.sum() / gap.city_incidents.sum():.2f}")   # above 1.00 = multi-victim incidents already have one row per victim
print(f"Lowest-share year: {int(gap.loc[gap.feed_share.idxmin(), 'year'])} "
      f"({gap.feed_share.min():.0%}); highest (full years): "
      f"{int(full.loc[full.feed_share.idxmax(), 'year'])} ({full.feed_share.max():.0%})")   # idxmin/idxmax = the row label of the smallest/largest value

# ---------------------------------------------------------------------------
# 5. A third voice: the Washington Post's Dallas file vs the FBI count (2007-2017)
# ---------------------------------------------------------------------------
WAPO_CSV = Path("data/wapo_dallas.csv")          # week 9: the Post's Dallas cases, one row per homicide, 2007 to early 2017
WAPO_GAP_CSV = Path("reports/reporting_gap_wapo.csv")   # what this part makes: FBI count and Post count side by side

if WAPO_CSV.exists():                            # data/ is gitignored, so skip with a message instead of crashing on a fresh clone
    wapo = pd.read_csv(WAPO_CSV, encoding="latin-1")                      # the Post's file is Latin-1, like get_data.py says
    wapo["year"] = wapo["reported_date"].astype(str).str[:4].astype(int)  # 20070103 -> 2007
    wapo_n = wapo.groupby("year").size().rename("wapo_cases")             # how many cases the Post lists per year
    both = fbi[["year", "fbi_reported"]].merge(wapo_n, on="year", how="inner")   # years both sources cover (2007-2017)
    both["wapo_vs_fbi"] = (both.wapo_cases / both.fbi_reported).round(3)   # 1.0 = the Post lists exactly the FBI count
    both.to_csv(WAPO_GAP_CSV, index=False)
    ok = both[both.year <= 2016]                  # 2017 is cut off in early 2017 in the Post's file, so leave it out of the total
    print(f"\nsaved: {WAPO_GAP_CSV}")
    print(f"2007-2016: Post {ok.wapo_cases.sum():,} | FBI {ok.fbi_reported.sum():,} | "
          f"Post shows {ok.wapo_cases.sum() / ok.fbi_reported.sum():.0%} of the FBI count")
else:
    print(f"\n{WAPO_CSV} not found; skipping the Washington Post comparison (run `python -m src.get_data`).")

# ---------------------------------------------------------------------------
# 6. Quarantine count: city rows whose year is impossible. It changes with every fetch, so we print it instead of typing it.
# ---------------------------------------------------------------------------
con = sqlite3.connect(CASE_DB)
bad = pd.read_sql("SELECT COUNT(*) AS n FROM incidents WHERE servyr IS NULL OR servyr NOT BETWEEN 2014 AND 2026", con).n[0]
total_rows = pd.read_sql("SELECT COUNT(*) AS n FROM incidents", con).n[0]
con.close()
print(f"City rows with an impossible year (left out of every year-by-year number): {bad} of {total_rows}")
