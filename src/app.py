"""Week 14 - The Dashboard: our whole semester as one Streamlit webpage.
Run from the repo root (the labs folder):  streamlit run src/app.py
"""
from pathlib import Path                         # builds file paths that work on any computer (week 8)

import pandas as pd                              # the DataFrame library - reads our CSVs
import streamlit as st                           # turns this Python script into a webpage (slide 4)
import streamlit.components.v1 as components     # lets us embed week 10's folium map HTML (slide 6)

SERIES_CSV = Path("reports/dallas_series.csv")                       # week 9: reported / cleared / clearance per year
MAP_HTML = Path("reports/dallas_map.html")                           # week 10: the folium case map
IMPORTANCES_CSV = Path("reports/feature_importances_casedb.csv")     # week 13 (Option B): what the models leaned on
MODEL_NOTES_MD = Path("reports/model_notes_casedb.md")               # week 13 (Option B): the careful writeup
FACTOR_CSV = Path("reports/factor_merged.csv")                       # week 12: clearance + unemployment, one row per year
FACTOR_MD = Path("reports/factor_writeup.md")                        # week 12: hypothesis, result, confounders, verdict
FACTOR_OLS = Path("reports/factor_ols_summary.txt")                  # week 12: the full statsmodels OLS tables

st.set_page_config(page_title="The Dallas Clearance Project", layout="wide")   # browser-tab title + use the full screen width
st.title("The Dallas Clearance Project")         # TODO squad: replace with our chosen app name (it goes on a real URL in week 15)
st.caption("Isabella's Team · ITSS/OPRE 3312 · FBI UCR via Murder Accountability Project; "
           "Washington Post; Dallas OpenData")   # small grey line under the title: who made this and where the data came from


@st.cache_data                                   # read the CSV once, then reuse it on every rerun (slide 6: keeps the app snappy)
def load_series() -> pd.DataFrame:
    """Return week 9's Dallas clearance series as a DataFrame."""
    return pd.read_csv(SERIES_CSV)               # columns: year, reported, cleared, clearance


s = load_series()                                # s = the series table, used by the Series and What-If tabs
s["clearance_pct"] = s.clearance * 100           # 0.62 -> 62, so every chart and number below reads as a percent
s["rolling_5yr"] = s.clearance_pct.rolling(5, center=True).mean()   # 5-year average centered on each year (week 10 stretch, same as src/charts.py)
s["unsolved"] = s.reported - s.cleared           # cases reported but never cleared, per year

tab_series, tab_map, tab_whatif, tab_model, tab_factor, tab_sources = st.tabs(
    ["Series", "Map", "What-If", "Model", "Factor", "Data Sources"])   # the four required tabs (slide 9) + week 12's regression + where the data came from

# ---------------------------------------------------------------------------
# Tab 1 - Series: slider-filtered chart + the suspicious-year annotation (slide 10, step 2)
# ---------------------------------------------------------------------------
with tab_series:                                 # everything indented below is drawn inside the Series tab
    lo = int(s.year.min())                       # first year in the data (1965)
    hi = int(s.year.max())                       # last year in the data (2025)
    years = st.slider("Years", lo, hi, (lo, hi)) # a two-handled slider; giving a (start, end) pair as the default makes it a range
    view = s[s.year.between(*years)].copy()      # keep only rows inside the chosen range; *years unpacks (start, end) into two arguments

    # --- metric row (slide 12 stretch): four headline numbers for the chosen years ---
    best = view[view.clearance == view.clearance.max()]    # the row(s) with the highest clearance in the range
    worst = view[view.clearance == view.clearance.min()]   # the row(s) with the lowest clearance in the range
    pooled = view.cleared.sum() / view.reported.sum() * 100   # all cleared / all reported: weights busy years more than a plain average does
    col1, col2, col3, col4 = st.columns(4)       # four side-by-side boxes so the metrics sit in one row
    col1.metric("Cumulative unsolved", f"{int(view.unsolved.sum()):,}")   # every reported-but-not-cleared case in the range
    col2.metric("Overall clearance", f"{pooled:.1f}%")                   # .1f = one decimal place
    col3.metric("Best year", f"{best.year.iloc[0]}", f"{best.clearance_pct.iloc[0]:.1f}%")    # .iloc[0] = first matching row; the small line under it is that year's rate
    col4.metric("Worst year", f"{worst.year.iloc[0]}", f"{worst.clearance_pct.iloc[0]:.1f}%", delta_color="off")   # delta_color="off" keeps it grey, not a green "up" arrow

    st.line_chart(view, x="year", y=["clearance_pct", "rolling_5yr"],
                  y_label="Clearance (%) - FBI definition")   # yearly line + smoothed 5-year line; reruns whenever the slider moves (slide 4)
    st.markdown("**Suspicious year:** 2017 - clearance jumps to 80% in one year (the biggest rise in the series), "
                "then falls to 40% in 2018 (the biggest drop). Consistent with a backlog being cleared at once "
                "or a reporting change, not a one-year change in policing. 2025 is a partial year and is still "
                "being reported.")       # the annotation, from week 9's suspicious-years check in src/series.py

    # --- summary statistics (df.describe(), week 10) ---
    st.subheader("Summary statistics for the chosen years")   # a smaller heading
    stats = view[["reported", "cleared", "unsolved", "clearance_pct"]].describe()   # count, mean, std, min, 25%, 50% (median), 75%, max
    st.dataframe(stats.round(1))                 # show it as a table, rounded to one decimal
    st.caption("std = standard deviation (how much a typical year differs from the mean). "
               "50% = the median year. Mean clearance here is a plain average of yearly rates; "
               "'Overall clearance' above pools every case, so the two can differ.")   # plain-English key to the table

    # --- clearance by decade (groupby, week 9) ---
    st.subheader("Average clearance by decade")  # a smaller heading
    view["decade"] = view.year // 10 * 10        # // is whole-number division: 1987 // 10 = 198, * 10 = 1980
    by_decade = view.groupby("decade")[["reported", "cleared"]].sum()   # add up each decade's cases
    by_decade["clearance_pct"] = by_decade.cleared / by_decade.reported * 100   # that decade's pooled clearance rate
    st.bar_chart(by_decade["clearance_pct"])     # one bar per decade - shows the long slide in one glance
    st.caption("The 2020s are incomplete (and 2025 is a partial year), so that bar can still move.")   # honesty note

    # --- biggest year-over-year swings (.diff().abs(), week 9 slide) ---
    st.subheader("Biggest one-year swings in clearance")   # a smaller heading
    view["change_pts"] = view.clearance_pct.diff()         # this year's rate minus last year's, in percentage points
    swings = view.loc[view.change_pts.abs().sort_values(ascending=False).index[:5],
                      ["year", "clearance_pct", "change_pts"]]   # .abs() ranks drops and rises together; keep the top 5 rows
    st.dataframe(swings.round(1), hide_index=True)         # hide_index: don't show pandas' row numbers
    st.caption("change_pts = change from the previous year in percentage points. Swings this large in a single "
               "year usually point to reporting or backlog effects, not sudden changes in casework.")   # how to read it

# ---------------------------------------------------------------------------
# Tab 2 - Map: embed week 10's folium map - not rewritten, just shown (slide 6)
# ---------------------------------------------------------------------------
with tab_map:                                    # everything indented below is drawn inside the Map tab
    html = MAP_HTML.read_text(encoding="utf-8")  # read the whole map file in as one string of HTML
    components.html(html, height=600, scrolling=False)   # drop that HTML into the page, 600 pixels tall
    st.caption("1,567 Dallas homicides, 2007-2017. Orange = open / no arrest. "
               "Source: Washington Post.")       # what the dots are and where they came from

# ---------------------------------------------------------------------------
# Tab 3 - What-If: the counterfactual slider + metric + honesty caption (slide 5)
# ---------------------------------------------------------------------------
with tab_whatif:                                 # everything indented below is drawn inside the What-If tab
    st.header("What if Dallas had held a different clearance rate?")   # big heading for the tab
    base = st.slider("Counterfactual clearance %", 30, 90, 62)         # pick a rate from 30 to 90; starts at 62
    cf = s.copy()                                # work on a copy so the cached series is never changed
    cf["cf_cleared"] = cf.reported * base / 100  # cases that WOULD have been cleared each year at the chosen rate
    extra = (cf.cf_cleared - cf.cleared).clip(lower=0)   # extra cases per year; clip(lower=0) turns years that already beat the rate into 0, not a negative
    st.metric("Additional cases that would have been cleared, 1965-2025",
              f"{int(extra.sum()):,}")           # one big number; :, adds thousands commas (e.g. 1,234)
    st.caption("A model, not a promise. It assumes the clearance rate is a dial and nothing else changes. "
               "It describes what outcomes would have been if rates had matched - not that anyone "
               "tried less hard.")       # the honesty caption - NOT optional (slide 5). TODO squad: reword this together

# ---------------------------------------------------------------------------
# Tab 4 - Model: week 13's importances + the three careful sentences (slide 10, step 4)
# ---------------------------------------------------------------------------
with tab_model:                                  # everything indented below is drawn inside the Model tab
    st.header("What predicts an unsolved case? (said carefully)")      # big heading for the tab
    imp = pd.read_csv(IMPORTANCES_CSV, index_col=0)    # index_col=0: the first column (feature names) becomes the row labels
    st.bar_chart(imp["tree_importance"].head(10))      # the decision tree's top 10 features as bars (week 13)
    st.markdown(MODEL_NOTES_MD.read_text(encoding="utf-8"))   # show week 13's writeup, which holds the three sentences

# ---------------------------------------------------------------------------
# Tab 5 - Factor: week 12's OLS regression (unemployment vs clearance), read from reports/
# ---------------------------------------------------------------------------
with tab_factor:                                 # everything indented below is drawn inside the Factor tab
    st.header("Is unemployment associated with clearance? (week 12)")   # big heading for the tab
    f = pd.read_csv(FACTOR_CSV)                  # 1990-2025: year, reported, cleared, clearance, unemployment
    f["clearance_pct"] = f.clearance * 100       # percent, to match the other tabs
    r = f.unemployment.corr(f.clearance)         # Pearson correlation: -1 to +1, how tightly the two move together
    col1, col2, col3 = st.columns(3)             # three side-by-side boxes
    col1.metric("Years compared", len(f))        # n - small samples make every number below shakier
    col2.metric("Correlation (r)", f"{r:.2f}")   # .2f = two decimal places
    col3.metric("R-squared (r x r)", f"{r * r:.3f}")   # with one predictor, OLS R-squared equals r squared
    st.scatter_chart(f, x="unemployment", y="clearance_pct",
                     x_label="DFW unemployment rate (%)", y_label="Clearance (%)")   # one dot per year
    st.caption("Correlation is not causation (slide 12). Each dot is one year; a weak cloud like this is what "
               "an R-squared near 0.08 looks like.")   # the week 12 lesson, said next to the chart
    st.markdown(FACTOR_MD.read_text(encoding="utf-8"))   # the squad's writeup: hypothesis, result, confounders, verdict
    st.subheader("Full OLS output")              # a smaller heading
    st.text(FACTOR_OLS.read_text(encoding="utf-8"))      # st.text keeps the fixed-width columns lined up

# ---------------------------------------------------------------------------
# Tab 6 - Data Sources: who published each dataset, what it covers, and how to cite it
# (details from the week 9, 11 and 12 supplements; slide 12 stretch: "sources")
# ---------------------------------------------------------------------------
with tab_sources:                                # everything indented below is drawn inside the Data Sources tab
    st.header("Where this data comes from")      # big heading for the tab
    st.markdown("Every number in this app comes from one of four public datasets. "
                "None of the data was typed in by hand; each file is downloaded by a script in `src/`.")   # one-line overview

    st.markdown("""
| Tab | Dataset | File the app reads | Made by |
|---|---|---|---|
| Series, What-If | FBI UCR via Murder Accountability Project | `reports/dallas_series.csv` | `src/series.py` (week 9) |
| Map | Washington Post homicide database | `reports/dallas_map.html` | `src/casemap.py` (week 10) |
| Model | Dallas OpenData Police Incidents | `reports/feature_importances_casedb.csv`, `reports/model_notes_casedb.md` | `src/predict_casedb.py` (week 13) |
| Factor | FBI UCR via MAP + FRED unemployment | `reports/factor_merged.csv`, `reports/factor_writeup.md` | `src/factor.py` (week 12) |
""")                                             # a markdown table: which tab uses which dataset, and which script built the file

    st.subheader("1. FBI Uniform Crime Reports, via the Murder Accountability Project")   # dataset 1 heading
    st.markdown("""
- **Publisher:** Murder Accountability Project (MAP), a nonprofit that repackages the FBI's homicide and clearance counts for every US police agency and adds records it obtained by FOIA.
- **What we use:** Dallas Police Department only (agency code `TXDPD00`), 1965-2025, 61 yearly rows: murders reported and murders cleared.
- **Clearance definition (FBI):** a case counts as cleared by an arrest *or* by "exceptional means" (for example, the suspect died).
- **Caveats:** 2025 is a partial year. Counts are what the department reported to the FBI, so reporting changes show up as real-looking jumps (see 2017-2018).
- **Link:** [murderdata.org](https://www.murderdata.org/p/data-docs.html)
- **Cite as:** Murder Accountability Project, UCR homicide and clearance data (UCR65_25), murderdata.org.
""")                                             # dataset 1 details, from the week 9 supplement

    st.subheader("2. The Washington Post homicide database")   # dataset 2 heading
    st.markdown("""
- **Publisher:** The Washington Post, for its 2018 investigation "Where Killings Go Unsolved."
- **What we use:** the 1,567 Dallas homicides, 2007-2017, one row per case with location and outcome. Victim names are dropped when the file is downloaded.
- **Clearance definition (Post):** only "closed by arrest" counts as solved, which is stricter than the FBI's, so its rates run lower.
- **License:** CC BY-NC-SA 4.0 (attribution, non-commercial).
- **Link:** [github.com/washingtonpost/data-homicides](https://github.com/washingtonpost/data-homicides)
- **Cite as:** The Washington Post, Unsolved Homicide Database, github.com/washingtonpost/data-homicides, 2018.
""")                                             # dataset 2 details, from the week 9 supplement

    st.subheader("3. Dallas OpenData - Police Incidents")   # dataset 3 heading
    st.markdown("""
- **Publisher:** City of Dallas, Dallas Police Department records system.
- **What we use:** murder-type incidents, 2014 to the present, pulled live from the API by `src/fetch_city.py` into `data/case.db`.
- **"Unsolved" here:** status is Open or Suspended. That is a different definition from both of the above.
- **Caveats:** the city says the feed is "published for research," that rows are filtered for privacy, and that the DPD Crime Analytics Dashboard is the authoritative source. Some rows carry impossible years and are filtered out.
- **Link:** [dallasopendata.com - Police Incidents](https://www.dallasopendata.com/Public-Safety/Police-Incidents/qv6i-rri7)
""")                                             # dataset 3 details, from the week 11 supplement

    st.subheader("4. FRED - Dallas-Fort Worth unemployment rate")   # dataset 4 heading
    st.markdown("""
- **Publisher:** Federal Reserve Bank of St. Louis (FRED), from Bureau of Labor Statistics data.
- **What we use:** annual unemployment rate for the Dallas-Fort Worth-Arlington metro area, series `LAUMT481910000000003A`, 1990-2025.
- **Caveat:** it covers the whole metro area, not just the city of Dallas.
- **Link:** [fred.stlouisfed.org](https://fred.stlouisfed.org/series/LAUMT481910000000003A)
""")                                             # dataset 4 details, from the week 12 writeup

    st.caption("Because the three sources define 'cleared' or 'unsolved' differently, their rates should not be "
               "compared head to head without saying which definition each one uses.")   # the most important caveat, said once more
