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

st.set_page_config(page_title="The Dallas Clearance Project", layout="wide")   # browser-tab title + use the full screen width
st.title("The Dallas Clearance Project")         # TODO squad: replace with our chosen app name (it goes on a real URL in week 15)
st.caption("Isabella's Team · ITSS/OPRE 3312 · FBI UCR via Murder Accountability Project; "
           "Washington Post; Dallas OpenData")   # small grey line under the title: who made this and where the data came from


@st.cache_data                                   # read the CSV once, then reuse it on every rerun (slide 6: keeps the app snappy)
def load_series() -> pd.DataFrame:
    """Return week 9's Dallas clearance series as a DataFrame."""
    return pd.read_csv(SERIES_CSV)               # columns: year, reported, cleared, clearance


s = load_series()                                # s = the series table, used by the Series and What-If tabs

tab_series, tab_map, tab_whatif, tab_model = st.tabs(["Series", "Map", "What-If", "Model"])   # four tabs across the top (slide 9)

# ---------------------------------------------------------------------------
# Tab 1 - Series: slider-filtered chart + the suspicious-year annotation (slide 10, step 2)
# ---------------------------------------------------------------------------
with tab_series:                                 # everything indented below is drawn inside the Series tab
    lo = int(s.year.min())                       # first year in the data (1965)
    hi = int(s.year.max())                       # last year in the data (2025)
    years = st.slider("Years", lo, hi, (lo, hi)) # a two-handled slider; giving a (start, end) pair as the default makes it a range
    view = s[s.year.between(*years)].copy()      # keep only rows inside the chosen range; *years unpacks (start, end) into two arguments
    view["clearance_pct"] = view.clearance * 100 # 0.62 -> 62, so the y-axis reads as a percent
    st.line_chart(view, x="year", y="clearance_pct",
                  y_label="Clearance (%) - FBI definition")   # the trend line; the script reruns top-to-bottom whenever the slider moves (slide 4)
    st.markdown("**Suspicious year:** 2017 - clearance jumps to 80% in one year (the biggest rise in the series), "
                "then falls to 40% in 2018 (the biggest drop). Consistent with a backlog being cleared at once "
                "or a reporting change, not a one-year change in policing. 2025 is a partial year and is still "
                "being reported.")       # the annotation, from week 9's suspicious-years check in src/series.py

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
