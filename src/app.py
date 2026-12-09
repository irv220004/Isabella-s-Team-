"""Week 14 - The Dashboard: our whole semester as one Streamlit webpage.
Run from the repo root (the labs folder):  streamlit run src/app.py

The app only READS files in reports/ (it computes nothing new except display
transforms: rolling averages, a live OLS fit for the Unemployment tab, chart layout).
"""
from pathlib import Path                         # builds file paths that work on any computer (week 8)

from string import Template                      # fills $names in the CSS block

import re                                        # pulls numbers back out of our own report files

import altair as alt                             # declarative charts: hover, annotations, layers
import numpy as np                               # sign tests for the logistic-coefficient chart
import pandas as pd                              # the DataFrame library - reads our CSVs
import streamlit as st                           # turns this Python script into a webpage
import folium                                    # QOL: the Map tab now draws its own map so it can follow the year slider
import streamlit.components.v1 as components     # lets us embed week 10's folium map HTML

SERIES_CSV = Path("reports/dallas_series.csv")                       # week 9: reported / cleared / clearance per year
MAP_CASES = Path("reports/dallas_map_cases.csv")                      # QOL: name-free case table the Map tab filters by year (written by src/casemap.py)
NATIONAL_CSV = Path("reports/national_series.csv")                   # context: the US rate, all agencies
PEERS_CSV = Path("reports/peer_cities.csv")                          # context: the 15 departments with the most murders
FACTOR_CSV = Path("reports/factor_merged.csv")                       # week 12: clearance + DFW unemployment, 1990-2025
FACTOR_RESULTS = Path("reports/factor_results.csv")                   # week 12: the regression numbers (written by src/factor.py)
FACTOR_MD = Path("reports/factor_writeup.md")                        # week 12: the full writeup
IMPORTANCES_CSV = Path("reports/feature_importances_casedb.csv")     # week 13 (Option B): what the models leaned on
MODEL_NOTES_MD = Path("reports/model_notes_casedb.md")               # week 13 (Option B): the careful writeup
GAP_WAPO_CSV = Path("reports/reporting_gap_wapo.csv")                # week 16: the Washington Post count beside the FBI count (src/gap.py)
SUSPICIOUS_CSV = Path("reports/suspicious_years.csv")                # the five most suspicious years, one-line reasons (src/series.py)
STABILITY_CSV = Path("reports/model_stability_casedb.csv")           # the Option B models re-trained on the newest pull (src/model_check.py)
GAP_CSV = Path("reports/reporting_gap.csv")                          # week 16: FBI count vs city feed, one row per year (src/gap.py)
TIMING_CSV = Path("reports/timing_casedb.csv")                       # solve rate by time of day / weekday / shift (src/timing.py)
DEMOG_CSV = Path("reports/demographics_casedb.csv")                  # week 16: solve rate by victim race, sex and police division (src/demographics.py)

PARTIAL_YEAR = 2025                              # still being reported (MAP update of 2026-08-18) - never treat it as a full year

# Two themes. Chart colors are slots 1-2 of a palette checked with the dataviz validator against each surface
# (light #f4efe5, dark #1c1a17): lightness band, chroma, color-blind separation and 3:1 contrast all pass.
PALETTES = {
    "light": dict(bg="#f4efe5", panel="#ebe4d5", rule="#d6cdb9", ink="#1a1612", muted="#5c554a",
                  blue="#2b63a8", orange="#c2461f", ramp=["#cfdcee", "#1b4478"], band=0.14, neutral="#a79f8e"),
    "dark":  dict(bg="#1c1a17", panel="#26231f", rule="#3a352e", ink="#f1ece2", muted="#b3ab9c",
                  blue="#5b93d9", orange="#dd7050", ramp=["#2d4260", "#9cc5f2"], band=0.24, neutral="#6d675b"),
}

st.set_page_config(page_title="The Dallas Clearance Project", layout="wide")   # browser-tab title + full width

CSS = Template("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Libre+Franklin:wght@400;500;600;800&display=swap');
  html, body, .stApp, .stApp *:not([data-testid="stIconMaterial"]):not(code):not(pre) {
    font-family: 'Libre Franklin', 'Helvetica Neue', Arial, sans-serif !important; }
  .stApp { background: $bg; }
  header[data-testid="stHeader"] { background: transparent; }
  #MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; }
  .block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1120px; }
  /* sidebar navigation: the page's own panel color in both modes, so light text never sits on a light sidebar */
  [data-testid="stSidebar"] { background: $panel; border-right: 1px solid $rule; }

  /* ---- sidebar hide/show button: one clean "panel" icon, always visible ----
     Streamlit already has a collapse arrow (inside the sidebar) and an expand arrow (top-left when collapsed).
     We keep that built-in behavior but restyle both buttons so they are easy to find and look like part of the page. */
  button[aria-label="Collapse sidebar"], button[aria-label="Expand sidebar"] {   /* the two built-in buttons, found by their labels */
    opacity: 1 !important; visibility: visible !important;   /* Streamlit hides the close arrow until you hover the sidebar; always show it */
    display: flex; align-items: center; justify-content: center;   /* center the icon inside the button */
    position: relative;                                       /* lets the icon below be placed relative to this button */
    width: 2.4rem; height: 2.4rem; padding: 0;               /* a comfortable square tap target */
    border: 0; border-radius: 6px;                            /* no outline (it made the icon look off-center); soft corners for the hover fill */
    background: transparent; box-shadow: none; }              /* no box until you hover, no drop shadow */
  button[aria-label="Collapse sidebar"]:hover, button[aria-label="Expand sidebar"]:hover { background: $rule; }   /* faint fill on hover so it still feels clickable */
  button[aria-label="Collapse sidebar"] [data-testid="stIconMaterial"],
  button[aria-label="Expand sidebar"] [data-testid="stIconMaterial"] { display: none !important; }   /* hide Streamlit's default double-arrow glyph */
  button[aria-label="Collapse sidebar"]::before, button[aria-label="Expand sidebar"]::before {   /* draw our own icon instead */
    content: ""; display: block; width: 1.3rem; height: 1.3rem;   /* an empty box the size of the icon */
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);   /* pin its center to the button's center, whatever else is inside */
    background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='$ink_url' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect width='18' height='18' x='3' y='3' rx='2'/%3E%3Cpath d='M9 3v18'/%3E%3C/svg%3E") center / contain no-repeat; }   /* a rounded square with a divider line = "side panel"; stroke color is the page ink color for this mode */

  /* ---- light/dark button: a thin line icon you click to switch themes ----
     It is a normal Streamlit button whose words are hidden (they stay in the page for screen readers);
     the icon below is drawn on top. Styled like the sidebar's panel button so the two feel related. */
  .st-key-theme_btn { align-self: flex-end; margin-left: auto; }   /* the wrapper only fits the button, so move the wrapper itself to the right edge of its column (in line with the page's right margin) */
  .st-key-theme_btn button {                                    /* the theme button, found by the key we gave it */
    position: relative; width: 2.4rem; min-height: 2.4rem; padding: 0;   /* a comfortable square tap target */
    border: 0; border-radius: 6px; background: transparent; box-shadow: none;   /* no outline or box until hover */
    font-size: 0; color: transparent; }                         /* hide the button's words (font-size 0) */
  .st-key-theme_btn button:hover { background: $rule; }         /* faint fill on hover so it still feels clickable */
  .st-key-theme_btn button p { display: none; }                 /* belt and braces: hide the label paragraph too */
  .st-key-theme_btn button::after {                             /* draw the icon */
    content: ""; display: block; width: 1.3rem; height: 1.3rem;   /* an empty box the size of the icon */
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);   /* pin its center to the button's center */
    background: url("$theme_icon") center / contain no-repeat; }    /* $theme_icon = the sun or moon drawing (filled in by apply_theme) */

  /* ---- sidebar menu: plain buttons instead of radio bullets ---- */
  .nav-label { font-size: 0.78rem; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase;
    color: $muted; margin: 0.2rem 0 0.4rem 0.2rem; }           /* the small "GO TO" heading above the menu */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"],
  [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {   /* every menu button (not the hide/show one) */
    min-height: 2.6rem; padding: 0 0.9rem; border: 0; border-radius: 6px; box-shadow: none;   /* roomy, borderless, soft corners */
    font-size: 1.02rem; font-weight: 600; }                    /* same type size as the old menu */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] { background: transparent; }   /* sections you are NOT on: no fill */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] * { color: $ink !important; }  /* ink-colored label */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"]:hover { background: $rule; }   /* subtle highlight on hover */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] { background: $ink; }            /* the section you ARE on: solid ink fill */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] * { color: $bg !important; }     /* label in the page background color so it reads on the fill */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] div,
  [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] div { width: 100%; justify-content: flex-start; }   /* stretch the label area... */
  [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] p,
  [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] p { text-align: left; }          /* ...and left-align the words */

  /* masthead: heavy rule on top, title in a newspaper gothic */
  .masthead { border-top: 6px solid $ink; border-bottom: 1px solid $ink; padding: 0.7rem 0 0.8rem 0; margin-bottom: 0.4rem; }
  .masthead h1 { font-weight: 800; font-size: 2.7rem; letter-spacing: -0.035em; line-height: 1.02; margin: 0; padding: 0; color: $ink; }
  .masthead p { margin: 0.4rem 0 0 0; color: $muted; font-size: 0.9rem; letter-spacing: 0.01em; }
  .finding { font-size: 1.3rem; line-height: 1.5; max-width: 48rem; color: $ink; margin: 1rem 0 1.4rem 0; font-weight: 500; }
  .finding b { color: $blue; font-weight: 800; }
  h2, h3, h4, h5 { font-weight: 800 !important; letter-spacing: -0.02em; color: $ink; margin-top: 0.4rem; }
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: $muted; }

  /* choice buttons (View, Group cases by, etc.): separate rounded "pills" with breathing room, no radio dots */
  [data-testid="stButtonGroup"] { margin: 0.3rem 0 0.9rem 0; }                      /* space above and below each row of choices */
  [data-testid="stButtonGroup"] > div { gap: 0.75rem !important; row-gap: 0.75rem !important; }   /* space BETWEEN the pills, also when they wrap */
  [data-testid="stButtonGroup"] button { min-height: 2.6rem; padding: 0 1.35rem; font-size: 0.95rem; font-weight: 600;   /* wider side padding so words are not squeezed */
    border: 1px solid $rule; border-radius: 999px !important; background: transparent; color: $ink; box-shadow: none; }   /* fully rounded, outline only until chosen */
  [data-testid="stButtonGroup"] button:hover { border-color: $ink; background: $panel; color: $ink; }   /* darker outline and faint fill on hover */
  .stApp [data-testid="stButtonGroup"] button[aria-checked="true"],
  .stApp [data-testid="stButtonGroup"] button[aria-pressed="true"],
  .stApp [data-testid="stButtonGroup"] button[data-testid$$="Active"] { background: $ink !important; border-color: $ink !important; }   /* the chosen button: solid ink fill */
  .stApp [data-testid="stButtonGroup"] button[aria-checked="true"] *,
  .stApp [data-testid="stButtonGroup"] button[aria-pressed="true"] *,
  .stApp [data-testid="stButtonGroup"] button[data-testid$$="Active"] * { color: $bg !important; }   /* its words in the page color so they read on the fill */

  /* key numbers */
  [data-testid="stMetric"] { border-left: 3px solid $ink; padding: 0.05rem 0 0.05rem 0.9rem; }
  [data-testid="stMetricLabel"] p { color: $muted; font-size: 0.8rem; letter-spacing: 0.03em; text-transform: uppercase; font-weight: 500; }
  [data-testid="stMetricValue"] { font-size: 2.2rem; font-weight: 800; line-height: 1.1; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
  [data-testid="stMetricDelta"] { font-size: 0.8rem; }

  .chart-title { font-size: 1.12rem; font-weight: 800; letter-spacing: 0; margin: 1.3rem 0 0.1rem 0; color: $ink; }
  .chart-sub { font-size: 0.86rem; color: $muted; margin: 0 0 0.3rem 0; }
  [data-testid="stAlert"] { border-radius: 3px; background: $panel; border: 0; border-left: 4px solid $orange; }
  /* the "Reading it" callout: Streamlit paints st.info light blue with blue text, which clashes with the paper/ink look.
     Use the page's own panel color and ink text, keeping only the orange left rule as the accent (both modes). */
  [data-testid="stAlert"], [data-testid="stAlertContainer"], [data-testid="stAlert"] > div { background: $panel !important; }
  [data-testid="stAlert"] *, [data-testid="stAlertContainer"] * { color: $ink !important; }   /* words and icon in ink */
  [data-testid="stAlert"] b, [data-testid="stAlert"] strong { font-weight: 800; }            /* bold words stay bold, same color */
  [data-testid="stExpander"] { border: 1px solid $rule; border-radius: 3px; background: transparent; }
  [data-testid="stDownloadButton"] button { border: 1px solid $ink; border-radius: 3px; background: transparent; color: $ink; font-weight: 600; }
  .scroll-table { overflow: auto; border: 1px solid $rule; border-radius: 3px; }
  .scroll-table table { width: 100%; border-collapse: collapse; font-size: 0.88rem; font-variant-numeric: tabular-nums; }
  .scroll-table th { position: sticky; top: 0; background: $panel; text-align: right; padding: 0.4rem 0.7rem; border-bottom: 1px solid $ink; }
  .scroll-table td { text-align: right; padding: 0.3rem 0.7rem; border-bottom: 1px solid $rule; }
  .stApp table { font-size: 0.92rem; border-color: $rule; }
  .stApp th, .stApp td { border-color: $rule !important; }
  .stApp a { color: $blue; }
  hr { border-color: $rule; }
  .site-foot { margin-top: 2.6rem; padding-top: 1rem; border-top: 1px solid $ink; font-size: 0.82rem; color: $muted; }
  $dark_extra
</style>
""")

DARK_EXTRA = """
  .stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp strong,
  .stApp td, .stApp th, .stApp summary, [data-testid="stMetricValue"], [data-testid="stMetricDelta"],
  [data-testid="stWidgetLabel"] p, [data-testid="stRadio"] label p, [data-testid="stSlider"] label p { color: $ink; }
  [data-testid="stTickBarMin"], [data-testid="stTickBarMax"] { color: $muted; }
  [data-testid="stSliderThumbValue"] { color: $blue; }
  [data-testid="stMetricDelta"] { background: $panel; }
  [data-testid="stExpander"] summary:hover { color: $blue; }
  [data-testid="stAlert"] p { color: $ink; }

  /* contrast fix: Streamlit's base theme is light (.streamlit/config.toml), so the expander headers kept their light
     backgrounds while our dark text rules made their words light too - light text on light boxes. Force dark panels.
     (The st.info callout is fixed for both modes in the main CSS block above.) */
  [data-testid="stExpander"] details, [data-testid="stExpander"] summary,
  [data-testid="stExpander"] summary:hover, [data-testid="stExpander"] summary:focus,
  [data-testid="stExpander"] summary:active, [data-testid="stExpander"] details[open] > summary { background: $panel !important; }   /* expander header bar, closed or open */
  [data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: $ink !important; }   /* its label text */
  [data-testid="stExpander"] summary svg { fill: $ink !important; color: $ink !important; }              /* its little arrow icon */
  [data-testid="stExpanderDetails"] { background: transparent !important; }          /* the content area under the header */
  .stApp iframe { filter: brightness(0.82) contrast(1.05); }

  /* contrast fix: the "Guess again" button (Compare tab). Same cause as the expanders above: Streamlit's base theme is
     light, so the button kept its light fill while our dark-mode text rules made its words light - unreadable.
     Give it the dark panel fill, light text and a thin outline. Dark mode only; light mode already looked right. */
  .st-key-guess_again button { background: $panel !important; border: 1px solid $rule !important; }   /* dark fill + soft outline */
  .st-key-guess_again button, .st-key-guess_again button p { color: $ink !important; }                 /* light text on the dark fill */
  .st-key-guess_again button:hover { border-color: $blue !important; }                                 /* blue outline on hover, like other clickable things here */
  .st-key-guess_again button:hover p { color: $blue !important; }                                      /* ...and blue words, so hover is visible */
"""


def apply_theme(dark: bool) -> dict:
    """Return the palette for this mode and inject the page CSS for it."""
    pal = PALETTES["dark" if dark else "light"]
    extra = Template(DARK_EXTRA).substitute(pal) if dark else ""
    ink_url = pal["ink"].replace("#", "%23")             # a "#" would break the icon's data: web address, so write it as %23
    svg_open = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "   # start of a 24x24 line drawing...
                f"stroke='{ink_url}' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E")      # ...drawn in this mode's text color
    moon = "%3Cpath d='M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z'/%3E"                                                  # a crescent
    sun = ("%3Ccircle cx='12' cy='12' r='4'/%3E%3Cpath d='M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41"   # a circle plus eight rays
           "M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41'/%3E")
    theme_icon = svg_open + (sun if dark else moon) + "%3C/svg%3E"       # the button shows the theme a click switches TO: sun while dark, moon while light
    st.markdown(CSS.substitute(pal, dark_extra=extra, ink_url=ink_url, theme_icon=theme_icon),   # fill every $name in the CSS (now incl. the icon)...
                unsafe_allow_html=True)                                                          # ...and inject it
    return pal


INFO_ICON_CSS = Template("""
<style>
  /* QOL: the little help icon next to a stat (p-value, R-squared...) becomes a thin "i" in a circle, in the site's quiet style.
     Streamlit draws its own "?" as an inline <svg> inside a button; we hide that drawing and paint our own icon instead. */
  [data-testid="stMetric"] [data-testid="stTooltipIcon"] button svg { display: none; }    /* hide Streamlit's "?" drawing */
  [data-testid="stMetric"] [data-testid="stTooltipIcon"] button {                          /* the clickable/hoverable area */
    position: relative; width: 1.15rem; height: 1.15rem; padding: 0;                       /* a small square the size of the icon */
    border: 0; background: transparent; box-shadow: none; cursor: help; }                  /* no box; the pointer hints that hovering explains something */
  [data-testid="stMetric"] [data-testid="stTooltipIcon"] button::after {                   /* draw the icon */
    content: ""; position: absolute; inset: 0;                                             /* fill the button */
    background: url("$quiet") center / contain no-repeat; }                                /* the "i" in the muted text color */
  [data-testid="stMetric"] [data-testid="stTooltipIcon"] button:hover::after {             /* when the pointer is over it... */
    background-image: url("$strong"); }                                                    /* ...darken it to the main text color */
</style>
""")


def style_info_icons(pal: dict) -> None:
    """Inject the CSS that restyles metric help icons; the icon color follows the current light/dark palette."""
    def info_icon(color: str) -> str:                  # a 24x24 line drawing of an "i" in a circle, as a data: web address
        c = color.replace("#", "%23")                  # a "#" would break the address, so write it as %23
        return ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
                f"stroke='{c}' stroke-width='1.8' stroke-linecap='round' stroke-linejoin='round'%3E"   # thin round-ended lines
                "%3Ccircle cx='12' cy='12' r='10'/%3E%3Cpath d='M12 16v-4M12 8h.01'/%3E%3C/svg%3E")    # the circle, the stem, the dot
    st.markdown(INFO_ICON_CSS.substitute(quiet=info_icon(pal["muted"]), strong=info_icon(pal["ink"])),   # quiet = muted, strong = ink
                unsafe_allow_html=True)                                                                  # inject the finished CSS


try:                                                   # start in whatever the viewer's browser/OS prefers
    prefers_dark = st.context.theme.type == "dark"
except Exception:
    prefers_dark = False

if "dark_mode" not in st.session_state:               # first visit of this browser session only:
    st.session_state["dark_mode"] = prefers_dark       # start from the browser/OS preference, then remember the choice


def flip_theme():
    """Runs when the theme button is clicked: swap light <-> dark in the remembered state."""
    st.session_state["dark_mode"] = not st.session_state["dark_mode"]     # True becomes False and vice versa


_pad, head_r = st.columns([6, 1.2])
with head_r:
    # QOL (variation 2): instead of a switch, a plain button. Clicking the icon flips the theme. The button's words are
    # hidden by CSS in apply_theme and replaced by a line icon showing the theme a click switches TO.
    # on_click runs flip_theme BEFORE the page reruns, so the new theme is already in place when the page redraws.
    st.button("Switch between light and dark mode", key="theme_btn", on_click=flip_theme)   # label stays for screen readers
dark = st.session_state["dark_mode"]                   # the rest of the app reads `dark` exactly as before
PAL = apply_theme(dark)
style_info_icons(PAL)                                  # QOL: restyle the metric help icons for the current theme
BLUE, ORANGE, INK, MUTED, GRID = PAL["blue"], PAL["orange"], PAL["ink"], PAL["muted"], PAL["rule"]
st.markdown('<div class="masthead"><h1>The Dallas Clearance Project</h1>'
            '<p>A 60-year audit of how often Dallas police clear murders &nbsp;·&nbsp; ITSS/OPRE 3312 &nbsp;·&nbsp; '
            "Isabella's Team</p></div>", unsafe_allow_html=True)



@st.cache_data                                   # read each CSV once, then reuse it on every rerun
def load_series() -> pd.DataFrame:
    """Week 9's Dallas clearance series: year, reported, cleared, clearance."""
    return pd.read_csv(SERIES_CSV)


@st.cache_data
def load_national() -> pd.DataFrame:
    """All US agencies added together, year by year (built by src/context.py)."""
    return pd.read_csv(NATIONAL_CSV)


@st.cache_data
def load_peers() -> pd.DataFrame:
    """The 15 departments with the most murders in 2015-2024 (built by src/context.py)."""
    return pd.read_csv(PEERS_CSV)


@st.cache_data
def load_factor() -> pd.DataFrame:
    """Week 12's merged table: year, reported, cleared, clearance, unemployment."""
    return pd.read_csv(FACTOR_CSV)


@st.cache_data                                   # read the CSV once, then reuse it on every rerun (wk14 slide 6)
def load_gap() -> pd.DataFrame:
    """Week 16's reporting-gap table: FBI count vs the city's public feed, 2014-2025 (built by src/gap.py)."""
    return pd.read_csv(GAP_CSV)                  # columns: year, fbi_reported, city_victims, feed_share, ...


@st.cache_data
def load_gap_wapo() -> pd.DataFrame:
    """The FBI count and the Washington Post count for 2007-2017 (built by src/gap.py)."""
    return pd.read_csv(GAP_WAPO_CSV)


@st.cache_data
def load_suspicious() -> pd.DataFrame:
    """The five most suspicious years, each with a one-line reason (written by src/series.py)."""
    return pd.read_csv(SUSPICIOUS_CSV)


@st.cache_data
def load_timing() -> pd.DataFrame:
    """Dallas OpenData solve rates by time of day, day of week and police shift (built by src/timing.py)."""
    return pd.read_csv(TIMING_CSV)


@st.cache_data                                   # read the CSV once, then reuse it on every rerun (wk14 slide 6)
def load_demog() -> pd.DataFrame:
    """Week 16's disparity table: solve rate by victim race, victim sex and police division (built by src/demographics.py)."""
    return pd.read_csv(DEMOG_CSV)                # same columns as the Timing file: view, group, cases, solved, rate, ci_lo, ci_hi, p_value


@st.cache_data
def load_factor_results() -> pd.DataFrame:
    """The two regressions src/factor.py ran: coef, p, R2, n and the 95% interval, one row each."""
    return pd.read_csv(FACTOR_RESULTS).set_index("variant")


def read_model_scores(md: str):
    """Pull the held-out scores and the baseline back out of model_notes_casedb.md, so the chart can't drift from the notes."""
    base = re.search(r"majority baseline ([0-9.]+)", md)
    rows = re.findall(r"^\s*(logistic|tree|mlp)\s+[0-9.]+\s+([0-9.]+)\s*$", md, flags=re.M)
    names = {"logistic": "Logistic regression", "tree": "Decision tree", "mlp": "Neural net (MLP)"}
    if not base or len(rows) != 3:
        return None, None
    return {names[k]: float(v) for k, v in rows}, float(base.group(1))


def hide_blanks(md: str) -> str:
    """Drop any section of a notes file that still has an unfilled '____' blank, so placeholders never show."""
    parts = re.split(r"(?m)^(?=## )", md)
    return "".join(x for x in parts if "____" not in x)


REPO_URL = "https://github.com/irv220004/Isabella-s-Team-/blob/main/"    # GitHub's page for a file on the main branch (add the file path to the end)


def link_repo_files(md: str) -> str:
    """QOL: turn code-styled file names like `src/gap.py` into links to that file on GitHub.
    Only names that are real files in this repo are linked, so `.env`, `case.db`, `data/` and column names stay plain.
    Names that are already inside a link are skipped, so it is safe to run over text that has some links already."""
    def swap(m: re.Match) -> str:                      # decides what to do with one `code span`
        path = m.group(1)                              # the text between the backticks, e.g. src/gap.py
        if Path(path).is_file():                       # a real file in the repo (the app runs from the repo root)?
            return f"[`{path}`]({REPO_URL}{path})"     # yes: same code look, but clickable
        return m.group(0)                              # no: leave the span exactly as it was
    return re.sub(r"(?<!\[)`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+)`(?!\])", swap, md)   # find `name.ext` spans that are not already link text


def ordinal(n: int) -> str:
    """1 -> '1st', 2 -> '2nd', 11 -> '11th', 22 -> '22nd'."""
    suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def style(chart: alt.Chart, height: int = 380) -> alt.Chart:
    """One look for every chart: quiet grid, no frame, readable axis text."""
    return (chart.properties(height=height)
            .configure(background="transparent", font="Libre Franklin")
            .configure_view(stroke=None)
            .configure_axis(gridColor=GRID, domainColor=GRID, tickColor=GRID,
                            labelColor=MUTED, titleColor=MUTED, labelFontSize=12, titleFontSize=12, labelLimit=220)
            .configure_legend(labelColor=INK, titleColor=MUTED, labelFontSize=12, orient="top"))


def chart_head(title: str, sub: str = "") -> None:
    """A descriptive heading above a chart: what is plotted, in what unit, from where."""
    st.markdown(f'<p class="chart-title">{title}</p>' + (f'<p class="chart-sub">{sub}</p>' if sub else ""),
                unsafe_allow_html=True)


def title_case(text: str) -> str:
    """Title Case for button labels: capitalise each word except small ones ('of', 'vs'...) that are not first.
    Used only to DISPLAY pill labels (format_func); the real values the code compares against are never changed."""
    small = {"of", "vs", "the", "and", "a", "in"}      # small words that stay lowercase mid-label
    out = []                                           # the finished words
    for i, word in enumerate(text.split(" ")):         # go word by word, remembering the position
        core = word.lstrip("(")                        # ignore an opening bracket, so "(lag" is treated as "lag"
        lead = word[:len(word) - len(core)]            # ...but remember the bracket so we can put it back
        if i > 0 and core.lower() in small:            # a small word that is not the first word:
            out.append(word)                           # keep it as it is
        else:                                          # any other word:
            parts = core.split("-")                    # QOL: also capitalise after a hyphen, so "5-year" becomes "5-Year" (the Series button needs this)
            out.append(lead + "-".join(p[:1].upper() + p[1:] for p in parts))   # capitalise each part's first letter (a digit stays a digit), leave the rest alone
    return " ".join(out)                               # glue the words back together


s = load_series()                                # s = the series table, used by several tabs
full = s[s.year != PARTIAL_YEAR]                 # complete years only, for headline numbers

# ---------------------------------------------------------------------------
# Sidebar menu (moved up from below the header, unchanged except for its position)
# QOL: the header's finding and stat boxes now appear only on the Series tab, so the app has to know which tab is
# selected BEFORE it draws the header. The sidebar draws in the sidebar wherever this code sits, so nothing moves on screen.
# ---------------------------------------------------------------------------
NAV = ["Series", "Gap", "Compare", "Map", "What-If", "Factor", "Model", "Timing", "Who & Where", "Sources", "Methods"]   # INTERNAL names: the code below compares against these (if nav == "Gap": ...), so they stay as they are
NAV_LABELS = {"Gap": "Reporting Gap", "Factor": "Unemployment",       # QOL: what the sidebar buttons SHOW. Only tabs listed here are renamed;
              "Who & Where": "Demographics", "Methods": "How to Read"}   # every other tab shows its internal name unchanged
if "nav" not in st.session_state:                                      # very first visit: no section chosen yet
    st.session_state.nav = NAV[0]                                      # start on "Series" (the first name in the list)
st.sidebar.markdown('<p class="nav-label">Go to</p>', unsafe_allow_html=True)   # small heading above the menu (styled by .nav-label)
for name in NAV:                                                       # one button per section, top to bottom
    is_current = st.session_state.nav == name                          # True for the section being shown right now
    clicked = st.sidebar.button(NAV_LABELS.get(name, name), key=f"nav_{name}",   # the button shows the new label (or the internal name if there is none); the key still uses the internal name so it stays distinct and stable
                                type="primary" if is_current else "secondary",   # "primary" = highlighted (current); "secondary" = plain
                                use_container_width=True)              # stretch to the full sidebar width so it is easy to click
    if clicked:                                                        # the person just pressed this button
        st.session_state.nav = name                                    # remember it as the chosen section
        st.rerun()                                                     # redraw now so the highlight and the page both update at once
nav = st.session_state.nav                                             # the rest of the app compares this value (if nav == "Series": ...)

# ---------------------------------------------------------------------------
# Header: title (every tab), then - on the Series tab only - the finding in one sentence and four key numbers
# ---------------------------------------------------------------------------

_g = load_gap(); _g = _g[_g.year.between(2015, 2024)]          # years both counts are complete
_feed_share = _g.city_victims.sum() / _g.fbi_reported.sum()      # the headline: how much of the FBI count the city feed shows
chg = s.set_index("year").clearance.diff()                      # year-over-year change in the rate
UP, DOWN = int(chg.idxmax()), int(chg.idxmin())                  # the biggest rise and the biggest drop (2017 and 2018 today)
first, last = full.iloc[0], full.iloc[-1]
peak, low = full.loc[full.clearance.idxmax()], full.loc[full.clearance.idxmin()]
if nav == "Series":                                                    # QOL: draw the finding and the stat boxes on the Series tab only
    up_rate = s.set_index("year").clearance[UP]                       # the clearance rate in the biggest-jump year (2017 today: 80%)
    st.markdown(                                                       # two short paragraphs: the main finding, then the separate data problem
        f'<p class="finding">Dallas police solved <b>{first.clearance:.0%}</b> of murders in {int(first.year)}. '
        f'By {int(last.year)}, they solved <b>{last.clearance:.0%}</b>. The drop was gradual, except for {UP}, '
        f'when the rate briefly jumped to {up_rate:.0%}. That spike is most likely a counting effect, such as older '
        f'cases being closed and credited to that year, not a real one-year improvement; the data cannot confirm which.</p>'
        f'<p class="finding">There\'s a second problem: the city\'s public crime database lists only about '
        f'<b>{_feed_share:.0%}</b> of the murders Dallas reports to the FBI.</p>',   # see the Methods tab and reports/reporting_gap.md
        unsafe_allow_html=True)                                        # needed so the <p> and <b> tags render instead of showing as text

    k1, k2, k3, k4 = st.columns(4)                                     # four side-by-side stat boxes
    k1.metric(f"Peak ({int(peak.year)})", f"{peak.clearance:.0%}")     # the best year
    k2.metric(f"Latest full year ({int(last.year)})", f"{last.clearance:.0%}",   # the most recent complete year...
              f"{(last.clearance - full.clearance.mean()) * 100:+.0f} pts vs 60-yr average", delta_color="off")   # ...and how it compares with the long-run average
    k3.metric(f"Lowest ({int(low.year)})", f"{low.clearance:.0%}")     # the worst year
    k4.metric(f"Murders reported ({int(last.year)})", f"{int(last.reported):,}")   # how many murders were reported that year

# (the sidebar menu code used to be here; it moved up above the header so `nav` is known before the header is drawn)

# ---------------------------------------------------------------------------
# Tab 1 - Series: annotated, hoverable trend with three views
# ---------------------------------------------------------------------------
if nav == "Series":
    lo, hi = int(s.year.min()), int(s.year.max())
    # QOL: the three view buttons use the shared title_case helper, like the pills on the other tabs (it replaces the hand-written
    # label table that used to live here). Only the DISPLAYED words change; the values the rest of the code compares against
    # (mode == "Clearance rate", the heads dict, etc.) stay exactly as they were.
    mode = st.pills("View", ["Clearance rate", "5-year average", "Murders reported vs cleared"],   # the options are still the original (sentence-case) values
                    format_func=title_case,                              # ...but each button is labelled with its Title Case version
                    default="Clearance rate", required=True)   # start on the first; required=True means one is always chosen
    show_nat = False
    if mode == "Clearance rate":
        picked = st.pills("U.S. comparison", ["Compare with the average U.S. police department"],   # a single on/off button (replaces the switch)
                          selection_mode="multi", label_visibility="collapsed")   # "multi" lets a second click turn it off; no label above it
        show_nat = bool(picked)                                          # picked is a list: empty = off, one item = on

    # QOL: the year-range slider moved here from the sidebar. It now sits with the other Series controls, just above the
    # chart it filters, and it is created for all three views (Clearance rate, 5-year average, Murders reported vs cleared)
    # because it runs before the chart code below, which reads `years` to crop the data.
    years = st.slider("Years", lo, hi, (lo, hi))                         # same two-handled range slider, now in the main page instead of st.sidebar

    d = s.copy()
    d["rate_pct"] = d.clearance * 100
    d["rate_5yr"] = d.rate_pct.rolling(5, min_periods=3, center=True).mean()   # smoothed on the FULL series, then cropped
    d["partial"] = d.year == PARTIAL_YEAR
    nat = load_national().assign(nat_pct=lambda x: x.clearance * 100)[["year", "nat_pct"]]
    d = d.merge(nat, on="year", how="left")                              # add the U.S. rate beside Dallas's
    view = d[d.year.between(*years)]
    xax = alt.X("year:Q", axis=alt.Axis(format="d", title=None, tickMinStep=5), scale=alt.Scale(nice=False, zero=False))
    nearest = alt.selection_point(fields=["year"], nearest=True, on="pointerover", empty=False, clear="pointerout")

    if mode == "Murders reported vs cleared":
        long = view.melt(id_vars="year", value_vars=["reported", "cleared"], var_name="series", value_name="murders")
        long["series"] = long.series.map({"reported": "Reported", "cleared": "Cleared"})
        color = alt.Color("series:N", sort=["Reported", "Cleared"], title=None,
                          scale=alt.Scale(domain=["Reported", "Cleared"], range=[BLUE, ORANGE]))
        lines = alt.Chart(long).mark_line(strokeWidth=2).encode(
            x=xax, y=alt.Y("murders:Q", title="Murders per year"), color=color)
        dots = lines.mark_point(filled=True, size=70).encode(
            opacity=alt.condition(nearest, alt.value(1), alt.value(0)))
        # QOL fix: Streamlit auto-builds a tooltip from any layer that has none (that is why only the year, then
        # "year + one number", appeared). So we give the invisible picker layer the real tooltip ourselves, and
        # switch the tooltip off on the line and dot layers so nothing else competes with it.
        tips = [alt.Tooltip("year:Q", format="d"), alt.Tooltip("reported:Q", title="Reported"),   # year, then the reported count
                alt.Tooltip("cleared:Q", title="Cleared"),                                           # ...and the cleared count, as its own number
                alt.Tooltip("rate_pct:Q", title="Clearance %", format=".0f")]                        # ...and the clearance rate
        lines = lines.encode(tooltip=alt.value(None))                    # no automatic tooltip on the lines
        dots = dots.encode(tooltip=alt.value(None))                      # no automatic tooltip on the highlight dots
        pick = alt.Chart(view).mark_point(opacity=0).encode(             # invisible layer that tracks the pointer
            x=xax, y=alt.Y("reported:Q", title="Murders per year"),      # y keeps the "nearest" pick working; same title so the axis label doesn't merge
            tooltip=tips).add_params(nearest)                            # the explicit tooltip lives here now
        rule = alt.Chart(view).mark_rule(color=MUTED, strokeWidth=1).encode(   # the vertical hover line
            x=xax, tooltip=tips).transform_filter(nearest)               # same tooltip, so it reads the same wherever the pointer lands
        chart = lines + dots + pick + rule
    else:
        ycol = "rate_pct" if mode == "Clearance rate" else "rate_5yr"
        ytitle = "Murders cleared (% of reported), FBI definition" if ycol == "rate_pct" else "5-year average clearance (%), FBI definition"
        yax = alt.Y(f"{ycol}:Q", title=ytitle, scale=alt.Scale(domain=[0, 100]))
        layers = []
        if mode == "5-year average":                                    # faint raw line for context
            layers.append(alt.Chart(view).mark_line(color=GRID, strokeWidth=1.5).encode(
                x=xax, y=alt.Y("rate_pct:Q", scale=alt.Scale(domain=[0, 100]))))
        if UP - 0.5 >= years[0] and DOWN + 0.5 <= years[1] + 1 and mode == "Clearance rate":
            band = pd.DataFrame({"a": [UP - 0.5], "b": [DOWN + 0.5]})   # the biggest rise and the drop after it
            layers.append(alt.Chart(band).mark_rect(color=ORANGE, opacity=PAL["band"]).encode(x="a:Q", x2="b:Q"))
            up_pct, down_pct = s.set_index("year").clearance[[UP, DOWN]] * 100
            note = pd.DataFrame({"x": [UP - 0.8], "y": [96], "t": [f"{UP}: {up_pct:.0f}%, then {DOWN}: {down_pct:.0f}%"]})
            layers.append(alt.Chart(note).mark_text(align="right", color=ORANGE, fontWeight="bold", fontSize=12)
                          .encode(x="x:Q", y="y:Q", text="t:N"))
        if show_nat:                                                    # the U.S. line sits behind Dallas's, in a quiet tone
            nview = view[view.year < PARTIAL_YEAR]
            layers.append(alt.Chart(nview).mark_line(color=MUTED, strokeWidth=2, strokeDash=[2, 3]).encode(
                x=xax, y=alt.Y("nat_pct:Q", scale=alt.Scale(domain=[0, 100]))))
            y0 = view.iloc[0]
            lab = pd.DataFrame({"x": [y0.year + 0.4] * 2, "y": [y0.rate_pct, y0.nat_pct], "t": ["Dallas", "U.S. average"],
                                "dy": [-10 if y0.rate_pct >= y0.nat_pct else 24, 26 if y0.rate_pct >= y0.nat_pct else -12]})
            layers.append(alt.Chart(lab.iloc[[0]]).mark_text(align="left", color=BLUE, fontWeight="bold", fontSize=12)
                          .encode(x="x:Q", y="y:Q", text="t:N", yOffset=alt.value(float(lab.dy[0]))))
            layers.append(alt.Chart(lab.iloc[[1]]).mark_text(align="left", color=MUTED, fontWeight="bold", fontSize=12)
                          .encode(x="x:Q", y="y:Q", text="t:N", yOffset=alt.value(float(lab.dy[1]))))
        solid = view[~view.partial] if mode == "Clearance rate" else view
        layers.append(alt.Chart(solid).mark_line(color=BLUE, strokeWidth=2.5).encode(x=xax, y=yax))
        if mode == "Clearance rate" and (view.year == PARTIAL_YEAR).any():
            tail = d[d.year >= PARTIAL_YEAR - 1]                        # dashed hand-off to the partial year
            layers.append(alt.Chart(tail).mark_line(color=BLUE, strokeWidth=2.5, strokeDash=[5, 4]).encode(x=xax, y=yax))
        dots = alt.Chart(view).mark_point(color=BLUE, filled=True, size=80).encode(
            x=xax, y=yax, opacity=alt.condition(nearest, alt.value(1), alt.value(0)))
        pick = alt.Chart(view).mark_point(opacity=0).encode(x=xax, y=yax).add_params(nearest)
        rule = alt.Chart(view).mark_rule(color=MUTED, strokeWidth=1).encode(
            x=xax, tooltip=[alt.Tooltip("year:Q", format="d"), alt.Tooltip("rate_pct:Q", title="Clearance %", format=".0f"),
                            alt.Tooltip("reported:Q", title="Reported"), alt.Tooltip("cleared:Q", title="Cleared")]
                    + ([alt.Tooltip("nat_pct:Q", title="U.S. average %", format=".0f")] if show_nat else [])
        ).transform_filter(nearest)
        chart = alt.layer(*layers, dots, pick, rule)

    heads = {"Clearance rate": ("Share of Dallas murders cleared, by year", "Murders cleared divided by murders reported that year. Hover for the counts."),
             "5-year average": ("Clearance rate, smoothed over five years", "Centered 5-year average (blue) over the yearly rate (grey)."),
             "Murders reported vs cleared": ("Murders reported and cleared per year", "Counts, Dallas Police Department.")}
    chart_head(*heads[mode])
    st.altair_chart(style(chart), width="stretch")
    if show_nat:
        done = d[(d.year >= 2015) & (d.year < PARTIAL_YEAR)]
        below = int((done.rate_pct < done.nat_pct).sum())
        st.markdown(f"**In plain terms:** in 1965 Dallas cleared far more murders than the typical U.S. department. "
                    f"Since 2015 it has been *below* the national rate in {below} of {len(done)} full years.")
    typical = int(full.reported.median())
    st.caption(f"Why the line jumps around: Dallas records roughly {typical} murders a year, so just 5 more cleared "
               f"cases would lift the rate by about {5 / typical * 100:.0f} points.")
    sr = s.set_index("year").clearance * 100
    st.markdown(f"**Suspicious year:** {UP} - clearance jumps to {sr[UP]:.0f}% in one year (the biggest rise in the series), "
                f"then falls to {sr[DOWN]:.0f}% in {DOWN} (the biggest drop). Consistent with a backlog being cleared at once "
                "or a reporting change, not a one-year change in policing. "
                f"{PARTIAL_YEAR} (dashed) is a partial year and is still being reported.")
    with st.expander("The five most suspicious years, and why"):
        for r in load_suspicious().itertuples():
            st.markdown(f"**{r.year}** ({r.clearance:.0%}; {r.cleared} cleared of {r.reported} reported): {r.reason}")
        st.caption("Reasons are our reading of the numbers, not confirmed causes. Rates over 100% are possible under the FBI "
                   "definition because old cases cleared this year count; none of Dallas's 61 years exceeds 100%. "
                   "The full register, including the reporting-gap years, is in "
                   f"[reports/reporting_gap.md]({REPO_URL}reports/reporting_gap.md).")   # QOL: plain-text file name turned into a GitHub link
    with st.expander("View the data table / download"):
        tbl = s.assign(clearance=s.clearance.round(3), cleared=s.cleared.astype(int))
        st.markdown('<div class="scroll-table" style="max-height:340px">' + tbl.to_html(index=False, border=0) + "</div>",
                    unsafe_allow_html=True)
        st.download_button("Download dallas_series.csv", s.to_csv(index=False), "dallas_series.csv", "text/csv")

# ---------------------------------------------------------------------------
# Tab - Gap: the reporting-gap audit (FBI count vs the city's feed vs the Washington Post)
# ---------------------------------------------------------------------------
if nav == "Gap":
    g = load_gap()                                                       # src/gap.py: year, fbi_reported, city_victims, feed_share, ...
    wpg = load_gap_wapo()                                                # src/gap.py: year, fbi_reported, wapo_cases
    f2 = g[g.year.between(2015, 2024)]                                   # years where both counts are complete
    fbi_n, city_n = int(f2.fbi_reported.sum()), int(f2.city_victims.sum())
    ok = wpg[wpg.year <= 2016]                                           # the Post's file is cut off in early 2017
    wp_share = ok.wapo_cases.sum() / ok.fbi_reported.sum()
    st.subheader("Three counts of the same murders")
    st.write("Dallas reports its murders to the FBI. The city also publishes its own incident feed, and the Washington "
             "Post compiled a third list. They should agree. They do not.")
    a1, a2, a3 = st.columns(3)
    a1.metric("FBI count, 2015-2024", f"{fbi_n:,}")
    a2.metric("City public feed, same years", f"{city_n:,}")
    a3.metric("Share the feed shows", f"{city_n / fbi_n:.0%}")
    st.write(f"The Washington Post's file, by contrast, lines up with the FBI ({wp_share:.0%} for 2007-2016). "
             "So the city feed is the outlier. We have not found out why.")

    wide = s[["year", "reported"]].rename(columns={"reported": "fbi"})
    wide = wide[(wide.year >= 2007) & (wide.year != PARTIAL_YEAR)]       # 2025 is partial in the FBI series: leave it off the line
    wide = wide.merge(wpg[wpg.year <= 2016][["year", "wapo_cases"]], on="year", how="left")
    wide = wide.merge(g[g.year >= 2015][["year", "city_victims", "feed_share"]], on="year", how="left")   # 2014 is a half year in the feed
    names = {"fbi": "FBI / MAP", "wapo_cases": "Washington Post", "city_victims": "City feed (OpenData)"}
    order = list(names.values())
    long = wide.melt(id_vars="year", value_vars=list(names), var_name="source", value_name="murders").dropna()
    long["source"] = long.source.map(names)
    xg = alt.X("year:Q", axis=alt.Axis(format="d", title=None, tickMinStep=1), scale=alt.Scale(nice=False, zero=False))
    near = alt.selection_point(fields=["year"], nearest=True, on="pointerover", empty=False, clear="pointerout")
    lines = alt.Chart(long).mark_line(strokeWidth=2.5, point=alt.OverlayMarkDef(size=45, filled=True)).encode(
        x=xg, y=alt.Y("murders:Q", title="Murders per year (victims)", scale=alt.Scale(domain=[0, 275])),
        color=alt.Color("source:N", sort=order, title=None, scale=alt.Scale(domain=order, range=[BLUE, MUTED, ORANGE])),
        strokeDash=alt.StrokeDash("source:N", sort=order, title=None,
                                  scale=alt.Scale(domain=order, range=[[1, 0], [5, 4], [1, 0]])))
    pick = alt.Chart(wide).mark_point(opacity=0).encode(x=xg).add_params(near)
    rule = alt.Chart(wide).mark_rule(color=MUTED, strokeWidth=1).encode(
        x=xg, tooltip=[alt.Tooltip("year:Q", format="d"), alt.Tooltip("fbi:Q", title="FBI / MAP"),
                       alt.Tooltip("wapo_cases:Q", title="Washington Post"), alt.Tooltip("city_victims:Q", title="City feed"),
                       alt.Tooltip("feed_share:Q", title="City / FBI", format=".0%")]).transform_filter(near)
    chart_head("Murders per year, by source",
               "Hover for the counts. Left off the lines: 2014 (the city feed starts in June), 2017 (the Post's file ends early) "
               "and 2025 (the FBI count is still being reported).")
    st.altair_chart(style(lines + pick + rule, 380), width="stretch")

    st.markdown("##### The 2017 clearance spike shows up in one source only")
    c2 = g[g.year.between(2015, 2024)]
    tl = c2.melt(id_vars="year", value_vars=["fbi_clearance", "city_clearance"], var_name="series", value_name="rate")
    tl["rate"] = tl.rate * 100
    tl["series"] = tl.series.map({"fbi_clearance": "FBI clearance rate", "city_clearance": "Share cleared in city feed"})
    td = ["FBI clearance rate", "Share cleared in city feed"]
    chart2 = alt.Chart(tl).mark_line(strokeWidth=2.5, point=alt.OverlayMarkDef(size=45, filled=True)).encode(
        x=alt.X("year:Q", axis=alt.Axis(format="d", title=None, tickMinStep=1), scale=alt.Scale(nice=False, zero=False)),
        y=alt.Y("rate:Q", title="Percent cleared (0-100); the two definitions differ", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("series:N", sort=td, title=None, scale=alt.Scale(domain=td, range=[BLUE, ORANGE])),
        tooltip=[alt.Tooltip("year:Q", format="d"), "series:N", alt.Tooltip("rate:Q", title="%", format=".0f")])
    st.altair_chart(style(chart2, 300), width="stretch")
    st.caption("The FBI line leaps to about 80% in 2017 and then drops. The city's own case statuses barely move. That fits a "
               "counting or reporting effect in the FBI series, but it is not proof: the FBI counts clearances in the year "
               "they happen, even for older cases, while the city column is each year's cases as they stand today.")

    st.info("**Same year, different clearance numbers.** The course's week 1 deck, citing a "
            "[CBS News investigation](https://www.cbsnews.com/texas/news/crime-without-punishment-dallas-forth-worth-homicide-clearance-rate/), "
            "says Dallas police reported a 78% murder clearance rate for 2020 while FBI records showed 39%. "
            f"Today's MAP series gives **{s.set_index('year').clearance[2020]:.0%}** for 2020. We have not found out why; MAP "
            "may have updated after Dallas corrected its records, but we have not verified that.")
    st.markdown("##### What we could and could not test")
    st.markdown("""
- **Tested, ruled out:** one row per incident instead of per victim. Every city row is a victim.
- **Consistent with, not tested:** cases first coded as another offense and reclassified later. Our counts for 2018-2024 are higher than the course handout's earlier fetch, so the feed is revised after publication.
- **Could not test:** privacy filtering, and the feed being a research copy rather than the system of record.
- **Not claimed:** that the FBI count is "right" and the feed "wrong", or the reverse. We do not scale the feed to close the gap.
""")
    st.caption("Full audit, the suspicious-year register and next steps: "
               "[reports/reporting_gap.md](https://github.com/irv220004/Isabella-s-Team-/blob/main/reports/reporting_gap.md). "
               "The feed is revised after publication; ours was fetched 2026-12-02.")
    with st.expander("Year-by-year table / download"):
        show = g[["year", "fbi_reported", "city_victims", "city_incidents", "missing_from_feed", "feed_share"]].rename(columns={
            "fbi_reported": "FBI reported", "city_victims": "City feed victims", "city_incidents": "City incidents",
            "missing_from_feed": "Missing from feed", "feed_share": "Feed share"}).copy()
        show["Feed share"] = show["Feed share"].map(lambda x: f"{x:.0%}")
        st.markdown('<div class="scroll-table" style="max-height:360px">' + show.to_html(index=False, border=0)
                    + "</div>", unsafe_allow_html=True)
        st.download_button("Download reporting_gap.csv", g.to_csv(index=False), "reporting_gap.csv", "text/csv")

# ---------------------------------------------------------------------------
# Tab - Compare: where Dallas stands among the biggest departments
# ---------------------------------------------------------------------------
if nav == "Compare":
    peers = load_peers().sort_values("clearance", ascending=False).reset_index(drop=True)
    rank = int(peers.index[peers.city == "Dallas"][0]) + 1
    dallas_rate = float(peers.loc[peers.city == "Dallas", "clearance"].iloc[0])
    best, worst = peers.iloc[0], peers.iloc[-1]
    st.subheader("How does Dallas compare?")
    if not st.session_state.get("compare_revealed"):                    # guess first, then see the answer
        st.write(f"Take the {len(peers)} U.S. police departments that recorded the most murders from 2015 to 2024. "
                 f"Before you look: where do you think Dallas ranks for clearing murders? "
                 f"(1 = clears the largest share, {len(peers)} = clears the smallest.)")
        guess = st.select_slider("Your guess", options=list(range(1, len(peers) + 1)), value=(len(peers) + 1) // 2,
                                 format_func=ordinal)
        if st.button("Reveal the ranking", type="primary"):
            st.session_state.compare_revealed = True
            st.session_state.compare_guess = guess                       # kept after the slider disappears
            st.rerun()
    else:
        guess = st.session_state.compare_guess
        off = guess - rank                                               # >0: guessed Dallas worse than it is
        verdict = ("Exactly right." if off == 0 else
                   f"You were {abs(off)} place{'s' if abs(off) > 1 else ''} too "
                   f"{'pessimistic' if off > 0 else 'optimistic'} about Dallas.")
        st.write(f"Take the {len(peers)} U.S. police departments that recorded the most murders from 2015 to 2024. "
                 f"Dallas cleared **{dallas_rate:.0%}** of its murders, which puts it **{ordinal(rank)} of {len(peers)}**. "
                 f"{best.city} cleared {best.clearance:.0%}. {worst.city} cleared {worst.clearance:.0%}.")
        st.markdown(f"**Your guess: {ordinal(guess)}.** {verdict}")
        if st.button("Guess again", key="guess_again"):                  # key lets the dark-mode CSS style just this button (st-key-guess_again)
            st.session_state.compare_revealed = False
            st.rerun()
if nav == "Compare" and st.session_state.get("compare_revealed"):        # the chart only appears after the reveal
    peers["is_dallas"] = peers.city == "Dallas"
    peers["pct"] = (peers.clearance * 100).round(0).astype(int).astype(str) + "%"
    base_bar = alt.Chart(peers).encode(
        y=alt.Y("city:N", sort=alt.EncodingSortField("clearance", order="descending"), title=None))
    bars = base_bar.mark_bar(cornerRadiusEnd=3, size=18).encode(
        x=alt.X("clearance:Q", title="Share of murders cleared (FBI definition), 2015-2024", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 0.85])),
        color=alt.condition("datum.is_dallas", alt.value(BLUE), alt.value(PAL["neutral"])),
        tooltip=[alt.Tooltip("city:N", title="Department"), alt.Tooltip("clearance:Q", title="Cleared", format=".0%"),
                 alt.Tooltip("murders:Q", title="Murders reported", format=","), alt.Tooltip("cleared:Q", title="Murders cleared", format=",")])
    labels = base_bar.mark_text(align="left", dx=5, color=INK, fontSize=12, fontWeight="bold").encode(
        x="clearance:Q", text="pct:N")
    chart_head("Share of murders cleared, 15 departments with the most murders",
               "Murders cleared divided by murders reported, added up over ten years. Dallas in blue.")
    st.altair_chart(style(bars + labels, 460), width="stretch")
    st.caption("These are FBI-style figures. A department can report a different rate by counting older cases it "
               "solved this year, so numbers you read in the news may not match. "
               "Source: FBI Uniform Crime Report via the Murder Accountability Project.")

# ---------------------------------------------------------------------------
# Tab 2 - Map: week 10's folium map, shown not rewritten
# ---------------------------------------------------------------------------
if nav == "Map":
    st.subheader("Where the murders happened")                          # QOL: a plain heading so the viewer knows what the map shows
    cases = pd.read_csv(MAP_CASES)                                       # QOL: one row per case (year, lat, lon, outcome); no names or ids
    y0, y1 = int(cases.year.min()), int(cases.year.max())                # first and last year in the file (2007 and 2017 today)
    span = st.slider("Show cases from these years", y0, y1, (y0, y1), key="map_years")   # two-handled range slider, same style as the Series and What-If tabs
    shown = cases[cases.year.between(*span)]                             # keep only the cases whose year is inside the chosen range (both ends included)
    counts = shown.disposition.value_counts()                            # how many cases of each outcome are in the range, for the legend
    n_open = int(counts.get("Open/No arrest", 0))                        # .get(..., 0) so an outcome with no cases shows 0 instead of failing
    n_arrest = int(counts.get("Closed by arrest", 0))
    n_without = int(counts.get("Closed without arrest", 0))
    span_text = f"{span[0]}-{span[1]}" if span[0] != span[1] else f"{span[0]}"   # "2014-2016", or just "2014" if one year is picked
    m = folium.Map(location=[32.78, -96.80], zoom_start=11)              # same starting view as week 10's map: centred on downtown Dallas, whole city visible
    colors = {"Open/No arrest": "orange", "Closed by arrest": "green", "Closed without arrest": "gray"}   # same colours as before
    for row in shown.itertuples():                                       # one small circle per case in the chosen years
        folium.CircleMarker(location=[row.lat, row.lon], radius=3, color=colors[row.disposition],
                            fill=True, fill_opacity=0.6, weight=1).add_to(m)   # same size and look as week 10's map
    m.get_root().html.add_child(folium.Element(                          # the legend box, now with counts for the chosen years only
        f"""<div style="position:fixed;bottom:30px;left:30px;background:white;padding:8px 12px;
border:1px solid #999;font-family:sans-serif;font-size:13px;z-index:9999">
<b>Dallas homicides {span_text}{" (2017 partial)" if span[1] == 2017 else ""}</b><br>
<span style="color:orange">&#9679;</span> Open / no arrest ({n_open})<br>
<span style="color:green">&#9679;</span> Closed by arrest ({n_arrest})<br>
<span style="color:gray">&#9679;</span> Closed without arrest ({n_without})<br>
Definition: Washington Post, arrest only<br>
Source: Washington Post Unsolved Homicide Database
</div>"""))
    components.html(m.get_root().render(), height=620, scrolling=False)   # draw the map page inside the app, as before
    st.caption(f"{len(shown):,} homicides, {span_text}. Orange = open / no arrest. Closed by arrest counts arrests only, unlike the FBI definition. Source: Washington Post. "
               "Aggregate view only - no victim names appear anywhere in this app.")   # same caption, with the count following the slider

# ---------------------------------------------------------------------------
# Tab 3 - What-If: actual vs a chosen clearance rate
# ---------------------------------------------------------------------------
if nav == "What-If":
    st.subheader("What if Dallas had held a different clearance rate?")
    lo, hi = int(s.year.min()), int(s.year.max())                        # first and last year in the data (1965 and 2025 today)
    base = st.slider("Counterfactual clearance rate (%)", 0, 100, 62)       # QOL: widened from 30-90 to 0-100 now that both directions are shown; 62 stays the default
    # QOL: a second slider picks WHICH years the counterfactual rate applies to (default = every year, as before).
    span = st.slider("Apply it to these years", lo, hi, (lo, hi),        # two-handled range slider, same style as the Series tab's
                     key="whatif_years")                                 # the key gives the slider a CSS hook (st-key-whatif_years) so the spacing rule below touches only this one
    st.markdown("<style>.st-key-whatif_years [data-testid='stWidgetLabel'] { padding-bottom: 0.7rem; }</style>",   # QOL: a little space between the label and the year numbers under it,
                unsafe_allow_html=True)                                  # which were sitting right against the label
    cf = s.copy()
    cf["rate_pct"] = cf.clearance * 100
    inside = cf.year.between(*span)                                      # True for the years in the chosen range (both ends included)
    extra = ((cf.reported * base / 100 - cf.cleared).clip(lower=0)       # extra cases per year; 0 when the year already beat the rate...
             .where(inside, 0))                                          # ...and 0 for every year outside the chosen range
    span_text = f"{span[0]}-{span[1]}" if span[0] != span[1] else f"{span[0]}"   # "1990-2000", or just "1990" if one year is picked
    m1, m2 = st.columns([2, 1])                                          # QOL: give the first box more room so its longer label is not cut off
    m1.metric(f"Additional murders that would have been cleared, {span_text}", f"{int(extra.sum()):,}",   # label now follows the chosen years
              help="Years where Dallas cleared fewer murders than the chosen rate would imply: "           # QOL: say in plain words what the number adds up
                   "the shortfalls, added up. Years where Dallas did better count as zero here.")
    below = int(((cf.rate_pct < base) & inside).sum())                   # chosen years whose actual rate was under the counterfactual
    m2.metric(f"Years below {base}%", f"{below} of {int(inside.sum())}")   # "of N" = how many years are in the chosen range (11 for 1990-2000)
    # QOL: the other direction. Until now years where Dallas BEAT the chosen rate were thrown away (counted as 0), which showed
    # only one side. Both numbers use Dallas's actual cleared counts; each is a sum over a different set of years.
    fewer = ((cf.cleared - cf.reported * base / 100).clip(lower=0)       # per year: how far the actual cleared count is ABOVE what the chosen rate gives; 0 if it is not above...
             .where(inside, 0))                                          # ...and 0 outside the chosen years
    n1, n2 = st.columns([2, 1])                                          # a second row with the same column widths, so the boxes line up
    n1.metric(f"Murders that would not have been cleared, {span_text}", f"{int(fewer.sum()):,}",   # the "ahead" total
              help="Years where Dallas cleared more murders than the chosen rate would imply: "      # plain-words explanation
                   "how far ahead it was, added up. Under the lower rate, these would have gone uncleared.")
    above = int(((cf.rate_pct > base) & inside).sum())                   # chosen years whose actual rate was over the counterfactual
    n2.metric(f"Years above {base}%", f"{above} of {int(inside.sum())}")   # same "of N" as the box above; years exactly at the rate are in neither count
    # QOL: one signed number that nets the two boxes above: extra clears minus the clears that would be lost.
    net = int(extra.sum()) - int(fewer.sum())                            # positive = the chosen rate would have cleared MORE murders overall, negative = FEWER
    t1, t2 = st.columns([2, 1])                                          # same column widths again so all three rows line up
    t1.metric(f"Net change in murders cleared, {span_text}", f"{net:+,}",   # "+274" or "-1,331": the + / - sign is the point of this box
              help="Additional murders cleared minus murders that would not have been cleared. "   # plain-words explanation
                   "Positive means the chosen rate would have cleared more overall; negative means fewer.")
    t2.metric("Murders reported", f"{int(cf.reported.where(inside, 0).sum()):,}")   # context for the net figure: total murders in the chosen years

    cfp = cf[inside]                                                     # only the chosen years carry the counterfactual line
    long = pd.concat([cf[["year", "rate_pct"]].assign(series="Actual"),  # the Actual line always covers every year, for context
                      cfp[["year"]].assign(rate_pct=base, series=f"Counterfactual ({base}%)")])   # the dashed line covers just the chosen years
    cdom = ["Actual", f"Counterfactual ({base}%)"]
    xax = alt.X("year:Q", axis=alt.Axis(format="d", title=None, tickMinStep=5), scale=alt.Scale(nice=False, zero=False))   # one x axis shared by every layer
    wi = alt.Chart(long).mark_line(strokeWidth=2.5).encode(
        x=xax,
        y=alt.Y("rate_pct:Q", title="Clearance rate (%), FBI definition", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("series:N", title=None, scale=alt.Scale(domain=cdom, range=[BLUE, ORANGE])),
        strokeDash=alt.StrokeDash("series:N", title=None, scale=alt.Scale(domain=cdom, range=[[1, 0], [6, 4]])),
        tooltip=[alt.Tooltip("year:Q", format="d"), "series:N", alt.Tooltip("rate_pct:Q", title="%", format=".0f")])
    band = alt.Chart(pd.DataFrame({"a": [span[0] - 0.5], "b": [span[1] + 0.5]})).mark_rect(   # a light strip behind the chosen years
        color=ORANGE, opacity=PAL["band"]).encode(x="a:Q", x2="b:Q")     # half a year either side so the first and last year sit inside it
    layers = [band, wi]                                                  # the strip goes first so the lines draw on top of it
    if span[0] == span[1]:                                               # a single year makes a one-point "line", which draws nothing...
        layers.append(alt.Chart(cfp.assign(rate_pct=base)).mark_point(   # ...so add a visible dot for it
            color=ORANGE, filled=True, size=80).encode(x=xax, y="rate_pct:Q"))
    chart_head("Actual clearance rate against the rate you chose",
               "Dashed orange line = the counterfactual, applied only to the shaded years.")   # says where the dashed line applies
    st.altair_chart(style(alt.layer(*layers), 320), width="stretch")
    st.caption("A model, not a promise. It assumes the clearance rate is a dial and nothing else changes. "
               "It describes what outcomes would have been if rates had matched - not that anyone "
               "tried less hard. Both directions are shown: years where Dallas fell short of the chosen rate add to "   # QOL: explain the two pairs of numbers
               "the first number, and years where it did better add to the second.")                                    # (same careful tone as the sentences above)

# ---------------------------------------------------------------------------
# Tab 4 - Factor: does unemployment move with clearance? (week 12)
# ---------------------------------------------------------------------------
if nav == "Factor":
    st.subheader("Does unemployment move with clearance?")
    res_all = load_factor_results()
    lag = st.pills("Unemployment measured", ["Same year", "Prior year (lag 1)"],   # buttons instead of radio dots
                   format_func=title_case,                   # QOL: buttons DISPLAY in Title Case; `lag` itself keeps the original text
                   default="Same year", required=True)       # starts on "Same year" and can't be left empty
    res = res_all.loc["same_year" if lag == "Same year" else "lag1"]       # numbers computed by src/factor.py, not here
    f = load_factor().copy()
    f["rate_pct"] = f.clearance * 100
    f["x"] = f.unemployment if lag == "Same year" else f.unemployment.shift(1)
    f = f.dropna(subset=["x"])
    st.write("We hypothesized that higher Dallas-area unemployment goes with **lower** clearance. "
             f"Here is what {int(res.n)} years of data say.")
    a, b, c, d4 = st.columns(4)
    a.metric("Slope (pts per 1 pt)", f"{res.coef * 100:+.1f}", help="Percentage points of clearance rate per 1 percentage point of unemployment.")
    b.metric("p-value", f"{res.p:.3f}",                                  # QOL: `help=` adds a small info icon that explains the number on mouse hover
             help="How likely a pattern this strong would be if unemployment and clearance were actually unrelated. "   # what the p-value measures, in plain words
                  "Below 0.05 is the usual bar for calling a result statistically significant; "                         # the usual cut-off
                  "higher means the pattern could easily be chance.")                                                    # what a high value means
    c.metric("R²", f"{res.r2:.2f}",                                      # same idea for R²
             help="The share of the year-to-year ups and downs in clearance that the unemployment line explains. "   # what R² measures
                  "0 means none of it, 1 means all of it, so 0.08 means about 8%.")                                    # how to read the number (0.08 = the value shown today)
    d4.metric("Years (n)", f"{int(res.n)}")

    sc = alt.Chart(f).mark_point(filled=True, size=90, stroke=PAL["bg"], strokeWidth=1.2).encode(
        x=alt.X("x:Q", title="Unemployment rate, DFW area (%)", scale=alt.Scale(zero=False)),
        y=alt.Y("rate_pct:Q", title="Clearance rate (%), FBI definition", scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("year:Q", title="Year", scale=alt.Scale(range=PAL["ramp"]), legend=alt.Legend(format="d")),
        tooltip=[alt.Tooltip("year:Q", format="d"), alt.Tooltip("x:Q", title="Unemployment %", format=".1f"),
                 alt.Tooltip("rate_pct:Q", title="Clearance %", format=".0f")])
    line = alt.Chart(f).transform_regression("x", "rate_pct").mark_line(color=ORANGE, strokeWidth=2.5).encode(
        x="x:Q", y="rate_pct:Q")
    chart_head(f"Clearance rate against unemployment, {int(f.year.min())}-{int(f.year.max())}", "One dot per year, darker = more recent. Orange line = least-squares fit.")
    st.altair_chart(style(sc + line, 380), width="stretch")
    direction = "positive, the opposite of our hypothesis" if res.coef > 0 else "negative, the direction we hypothesized"
    verdict = ("not distinguishable from zero at the 5% level" if res.p >= 0.05
               else "below the 5% line, but it is one of only two models we ran, so we do not lean on it")
    st.info(f"**Reading it:** the slope is **{direction}**, and it is {verdict} "
            f"(95% CI {res.ci_low * 100:+.1f} to {res.ci_high * 100:+.1f} pts). We do not claim causation: unemployment, "
            "case mix and police staffing all move together over time, the unemployment series covers the whole "
            f"metro area rather than the city, and {int(res.n)} points is a small sample.")
    with st.expander("Read the full writeup"):
        st.markdown(link_repo_files(hide_blanks(FACTOR_MD.read_text(encoding="utf-8"))))   # QOL: same helper (already-linked names are skipped), so new references link automatically

# ---------------------------------------------------------------------------
# Tab 5 - Model: what predicts an unsolved case (week 13)
# ---------------------------------------------------------------------------
if nav == "Model":
    st.subheader("What predicts an unsolved case?")                     # QOL: dropped the "(said carefully)" tag so the heading reads plainly
    st.write("Short answer: **not much.** Every model lands within a few points of a coin flip on cases it had not seen.")

    notes_md = MODEL_NOTES_MD.read_text(encoding="utf-8")
    MODEL_SCORES, BASELINE = read_model_scores(notes_md)                 # read back out of the notes file, never typed here
    if MODEL_SCORES is None:
        st.warning("Could not read the model scores from reports/model_notes_casedb.md.")
        MODEL_SCORES, BASELINE = {}, 0.5
    sc_df = pd.DataFrame({"model": list(MODEL_SCORES), "accuracy": list(MODEL_SCORES.values())})
    dots = alt.Chart(sc_df).mark_point(filled=True, size=220, color=BLUE).encode(
        y=alt.Y("model:N", sort="-x", title=None),
        x=alt.X("accuracy:Q", title="Accuracy on held-out cases", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(values=[0, 0.25, 0.5, 0.75, 1], format=".2f")),
        tooltip=["model:N", alt.Tooltip("accuracy:Q", format=".3f")])
    base_rule = alt.Chart(pd.DataFrame({"x": [BASELINE], "t": [f"Baseline: always guess the majority ({BASELINE:.3f})"]})
                          ).mark_rule(color=ORANGE, strokeDash=[5, 4], strokeWidth=2).encode(x="x:Q")
    base_text = alt.Chart(pd.DataFrame({"x": [BASELINE], "t": [f"baseline {BASELINE:.3f}"]})).mark_text(
        color=ORANGE, align="left", dx=6, dy=-62, fontWeight="bold").encode(x="x:Q", text="t:N")
    chart_head("Accuracy on cases the models had not seen", "The dashed line is the score from always guessing the majority outcome.")
    st.altair_chart(style((dots + base_rule + base_text).properties(padding={"top": 22}), 200), width="stretch")

    chart_head("What the models leaned on", "Top 10 features. Pick a model below.")
    which = st.pills("Show", ["Decision tree (importance)", "Logistic regression (direction)"],   # buttons instead of radio dots
                     format_func=title_case,                 # QOL: Title Case on screen only; `which.startswith("Decision")` below still works
                     default="Decision tree (importance)", required=True)   # starts on the decision tree and can't be left empty
    imp = pd.read_csv(IMPORTANCES_CSV, index_col=0).rename_axis("feature").reset_index()
    if which.startswith("Decision"):
        top = imp.nlargest(10, "tree_importance")
        bars = alt.Chart(top).mark_bar(color=BLUE, cornerRadiusEnd=4).encode(
            y=alt.Y("feature:N", sort="-x", title=None),
            x=alt.X("tree_importance:Q", title="Share of the tree's splits"),
            tooltip=["feature:N", alt.Tooltip("tree_importance:Q", format=".3f")])
    else:
        top = imp.reindex(imp.logistic_coef.abs().sort_values(ascending=False).index).head(10).copy()
        top["direction"] = np.where(top.logistic_coef >= 0, "More likely unsolved", "Less likely unsolved")
        bars = alt.Chart(top).mark_bar(cornerRadiusEnd=4).encode(
            y=alt.Y("feature:N", sort=alt.EncodingSortField("logistic_coef", order="descending"), title=None,
                     axis=alt.Axis(labelOverlap=False)),             # QOL: Vega hid every other feature name here; this keeps all ten labels (the tree chart already showed all ten)
            x=alt.X("logistic_coef:Q", title="Logistic coefficient"),
            color=alt.Color("direction:N", title=None, scale=alt.Scale(
                domain=["More likely unsolved", "Less likely unsolved"], range=[ORANGE, BLUE])),
            tooltip=["feature:N", alt.Tooltip("logistic_coef:Q", format=".3f"), "direction:N"])
    st.altair_chart(style(bars, 340), width="stretch")
    st.caption("`lon` and `lat` rank high. Treat that as a flag about the data: location can stand in for neighborhood, "
               "record-keeping year or how a division codes cases. These are hints about the data and say nothing about what causes murders to go unsolved.")
    with st.expander("Do these scores hold up on newer data?"):
        stab = pd.read_csv(STABILITY_CSV).set_index("model")
        names_m = {"logistic": "Logistic regression", "tree": "Decision tree", "mlp": "Neural net (MLP)"}
        cmp_df = pd.DataFrame({"Model": [names_m[k] for k in stab.index],
                               "Scores in the notes": [f"{MODEL_SCORES.get(names_m[k], float('nan')):.3f}" for k in stab.index],
                               "Re-run on the newest pull": [f"{v:.3f}" for v in stab.test]})
        st.markdown('<div class="scroll-table">' + cmp_df.to_html(index=False, border=0) + "</div>", unsafe_allow_html=True)
        st.caption(f"The notes use an earlier pull. Re-training the same models on the newest pull ({int(stab.rows.iloc[0]):,} incidents, "
                   f"baseline {stab.baseline.iloc[0]:.3f}) moves every score by several points, and the order of the models changes. "
                   "With a dataset this small, treat differences between the models as noise.")
    with st.expander("Read the full model notes (three careful sentences, limitations)"):
        st.markdown(link_repo_files(hide_blanks(notes_md)))     # QOL: file names in the notes (src/fetch_city.py...) become GitHub links

# ---------------------------------------------------------------------------
# Tab - Timing: are murders at some hours, days or shifts solved less often? (Dallas OpenData only)
# ---------------------------------------------------------------------------
if nav == "Timing":
    t = load_timing()
    overall = float(t.overall_rate.iloc[0])
    st.subheader("Does it matter when a murder happens?")
    st.write("The usual story: a killing at 2 a.m. on a weekend has fewer sober witnesses and a tired shift on duty, "
             "so it should be harder to solve. Here is what Dallas police records say.")
    view = st.pills("Group cases by", ["Time of day", "Day of week", "Police shift"],   # buttons instead of radio dots
                    format_func=title_case,                  # QOL: Title Case on screen only; `view` keeps the original text for the data filter and `view.lower()`
                    default="Time of day", required=True)    # starts on time of day and can't be left empty
    v = t[t.view == view].sort_values("order")
    p = float(v.p_value.iloc[0])
    hi_row, lo_row = v.loc[v.rate.idxmax()], v.loc[v.rate.idxmin()]

    a, b, c = st.columns(3)
    a.metric("Solved, all cases", f"{overall:.0%}")
    b.metric(f"Highest: {hi_row.group}", f"{hi_row.rate:.0%}", f"{int(hi_row.cases)} cases", delta_color="off")
    c.metric(f"Lowest: {lo_row.group}", f"{lo_row.rate:.0%}", f"{int(lo_row.cases)} cases", delta_color="off")

    v = v.assign(pct=v.rate * 100, lo=v.ci_lo * 100, hi=v.ci_hi * 100)
    yax = alt.Y("group:N", sort=list(v.group), title=None)
    xax = alt.X("pct:Q", title="Cases solved (%), city status rule", scale=alt.Scale(domain=[0, 100]))
    tips = [alt.Tooltip("group:N", title=view), alt.Tooltip("pct:Q", title="Solved %", format=".0f"),
            alt.Tooltip("cases:Q", title="Cases"), alt.Tooltip("solved:Q", title="Solved"),
            alt.Tooltip("lo:Q", title="95% range from", format=".0f"), alt.Tooltip("hi:Q", title="95% range to", format=".0f")]
    bars = alt.Chart(v).mark_rule(color=PAL["neutral"], strokeWidth=3).encode(y=yax, x="lo:Q", x2="hi:Q", tooltip=tips)
    dots = alt.Chart(v).mark_point(filled=True, size=160, color=BLUE, opacity=1).encode(y=yax, x=xax, tooltip=tips)
    ref = alt.Chart(pd.DataFrame({"x": [overall * 100]})).mark_rule(color=ORANGE, strokeDash=[5, 4], strokeWidth=2).encode(x="x:Q")
    chart_head(f"Share of Dallas murders solved, by {view.lower()}",
               "Blue dot = share solved. Grey bar = the range the true rate plausibly falls in (95%). "
               "Dashed orange line = all cases.")
    st.altair_chart(style(bars + ref + dots, 60 + 44 * len(v)), width="stretch")

    gap = (hi_row.rate - lo_row.rate) * 100
    if p >= 0.05:
        overlap = "the grey ranges overlap and " if hi_row.ci_lo < lo_row.ci_hi else ""
        st.info(f"**Reading it:** the gap between the best and worst group is {gap:.0f} points, but {overlap}"
                f"a test says differences this size could easily be chance (p = {p:.2f}). In Dallas, *when* a "
                "murder happens tells you little about whether it gets solved. The usual story does not show up here.")
    else:
        st.info(f"**Reading it:** the gap between the best and worst group is {gap:.0f} points, and a test says it is "
                f"unlikely to be chance alone (p = {p:.3f}). That is an association, not a cause: the kind of case that "
                "happens at that time may differ, not just the hour.")
    notes = ["Source: Dallas OpenData Police Incidents, murder-type cases 2014-2026 (2026 is a partial year). "
             "Solved = any status other than Open or Suspended, the same rule as the Model tab."]
    if view == "Time of day":
        notes.append(f"{int(t.unknown_time.iloc[0])} cases logged at exactly 00:00 are left out of this view: "
                     "that time appears far more often than any other and marks an unknown time, not midnight.")
    st.caption(" ".join(notes))

# ---------------------------------------------------------------------------
# Tab - Who & Where: Disparity and Geography (week 16 class deliverable; writeup in reports/demographics_casedb.md)
# Drawn exactly like the Timing tab above, from a file in the same layout.
# ---------------------------------------------------------------------------
if nav == "Who & Where":                         # everything indented below is drawn only in this section
    d = load_demog()                             # one row per group, three views
    overall = float(d.overall_rate.iloc[0])      # the all-cases solved share (same for every row)
    st.subheader("Are some victims' murders solved less often?")   # the question, as the heading
    st.write("Dallas police records give each victim's race and sex and the patrol division where the murder "
             "happened. Here is how the share solved differs across those groups.")   # one plain-English line of setup
    view = st.pills("Group cases by", ["Victim race", "Victim sex", "Police division"],   # buttons, like the Timing tab (wk14 slide 4: widget in)
                    format_func=title_case,                  # QOL: Title Case on screen only ("Victim race" shows as "Victim Race"); `view` keeps the original text
                    default="Victim race", required=True)    # starts on race and can't be left empty
    v = d[d.view == view].sort_values("order")   # keep only that view's rows, in the order the script set
    p = float(v.p_value.iloc[0])                 # the chance test's p-value for this view
    v["group"] = [g.title() if g.isupper() else g for g in v.group]   # SOUTHEAST -> Southeast; "Hispanic or Latino" stays as is
    big = v[v.cases >= 30]                       # a rate from a dozen cases swings wildly, so only groups of 30+ can be "highest"/"lowest"
    hi_row, lo_row = big.loc[big.rate.idxmax()], big.loc[big.rate.idxmin()]   # the best- and worst-solved of those groups

    a, b, c = st.columns(3)                      # three side-by-side boxes
    a.metric("Solved, all cases", f"{overall:.0%}")   # the baseline every group is compared against
    b.metric(f"Highest: {hi_row.group}", f"{hi_row.rate:.0%}", f"{int(hi_row.cases)} cases", delta_color="off")   # delta_color="off": grey, not a green arrow
    c.metric(f"Lowest: {lo_row.group}", f"{lo_row.rate:.0%}", f"{int(lo_row.cases)} cases", delta_color="off")    # same for the lowest

    v = v.assign(pct=v.rate * 100, lo=v.ci_lo * 100, hi=v.ci_hi * 100)   # 0.52 -> 52 so the axis reads in percent
    yax = alt.Y("group:N", sort=list(v.group), title=None)              # one row per group, in file order
    xax = alt.X("pct:Q", title="Cases solved (%), city status rule", scale=alt.Scale(domain=[0, 100]))   # 0-100 like every rate chart, so differences are not exaggerated
    tips = [alt.Tooltip("group:N", title=view), alt.Tooltip("pct:Q", title="Solved %", format=".0f"),
            alt.Tooltip("cases:Q", title="Cases"), alt.Tooltip("solved:Q", title="Solved"),
            alt.Tooltip("lo:Q", title="95% range from", format=".0f"),
            alt.Tooltip("hi:Q", title="95% range to", format=".0f")]   # what shows when you hover a dot
    bars = alt.Chart(v).mark_rule(color=PAL["neutral"], strokeWidth=3).encode(y=yax, x="lo:Q", x2="hi:Q", tooltip=tips)   # grey 95% range
    dots = alt.Chart(v).mark_point(filled=True, size=160, color=BLUE, opacity=1).encode(y=yax, x=xax, tooltip=tips)        # blue dot = share solved
    ref = alt.Chart(pd.DataFrame({"x": [overall * 100]})).mark_rule(color=ORANGE, strokeDash=[5, 4], strokeWidth=2).encode(x="x:Q")   # dashed all-cases line
    chart_head(f"Share of Dallas murders solved, by {view.lower()}",
               "Blue dot = share solved. Grey bar = the range the true rate plausibly falls in (95%). "
               "Dashed orange line = all cases.")   # chart title + how to read it
    st.altair_chart(style(bars + ref + dots, 60 + 44 * len(v)), width="stretch")   # taller when there are more groups

    gap = (hi_row.rate - lo_row.rate) * 100      # best minus worst, in percentage points
    if p >= 0.05:                                # the test says the differences could be chance
        st.info(f"**Reading it:** the gap between the best and worst group is {gap:.0f} points, but the grey ranges "
                f"overlap and a test says differences this size could be chance (p = {p:.2f}). We cannot say "
                f"these groups' murders are solved at different rates.")
    else:                                        # the test says the gap is unlikely to be chance alone
        st.info(f"**Reading it:** the gap between the best and worst group is {gap:.0f} points, and a test says it is "
                f"unlikely to be chance alone (p = {p:.3f}). That is an association, not a cause: the kinds of cases "
                "in each group may differ (for example, who the killer was to the victim), and this data cannot show that.")
    notes = ["Source: Dallas OpenData Police Incidents, murder-type cases 2014-2026 (2026 is a partial year); "
             "race and sex are as the police recorded them for the victim. "
             "Solved = any status other than Open or Suspended, the same rule as the Model and Timing tabs. "
             "Highest and lowest count only groups with 30 or more cases."]   # always shown
    if view == "Victim race":                    # explain the grouped category
        notes.append("Other or unknown = Asian (3), Middle Eastern (3), Native Hawaiian/Pacific Islander (1) and "
                     "unknown (5), grouped because each is too small to read alone.")
    if view == "Victim sex":                     # explain who was left out
        notes.append(f"{int(d.left_out.iloc[0])} cases with sex recorded as unknown are left out of this view.")
    if view == "Police division":                # point to the map for the where
        notes.append("CBD = downtown. For where individual cases happened, see the Map tab (Washington Post, 2007-2017).")
    st.caption(" ".join(notes))                  # the notes as one grey line
    st.caption("The Washington Post file has no usable demographics for Dallas (race, sex and age are 'Unknown' on all "
               "1,567 rows), so this view uses the city feed only. Full writeup: "
               f"[reports/demographics_casedb.md]({REPO_URL}reports/demographics_casedb.md).")   # why this source; QOL: the file name is now a GitHub link

# ---------------------------------------------------------------------------
# Tab 6 - Sources: where every number comes from
# ---------------------------------------------------------------------------
if nav == "Sources":
    st.subheader("Where the data comes from")
    st.write("Four public sources. Each row says who publishes it, what we took from it, and which tab it feeds.")
    SOURCES = pd.DataFrame([
        {"Source": "FBI Uniform Crime Report, via the Murder Accountability Project",
         "What we used": "Murders reported and cleared per year, Dallas PD (ORI TXDPD00)",
         "Coverage": "1965-2025 (MAP update of 2026-08-18)", "Feeds": "Series, Reporting Gap, Compare, What-If, Unemployment",   # tab names as the sidebar now shows them
         "Local file": "reports/dallas_series.csv",
         "Link": "https://www.murderdata.org/p/data-docs.html"},
        {"Source": "Washington Post homicide database",
         "What we used": "Dallas homicides with location and arrest status",
         "Coverage": "2007-2017 (1,567 cases)", "Feeds": "Map",
         "Local file": "reports/dallas_map.html",
         "Link": "https://github.com/washingtonpost/data-homicides"},
        {"Source": "FRED, Federal Reserve Bank of St. Louis",
         "What we used": "Annual unemployment rate, Dallas-Fort Worth-Arlington area (series LAUMT481910000000003A)",
         "Coverage": "1990-2025 (downloaded 2026-11-18)", "Feeds": "Unemployment",   # was "Factor"
         "Local file": "reports/factor_merged.csv",
         "Link": "https://fred.stlouisfed.org/series/LAUMT481910000000003A"},
        {"Source": "Dallas OpenData, Police Incidents",
         "What we used": "Murder-type incidents with status, premise, division and coordinates",
         "Coverage": "2014-2026 (1,169 incidents, pulled live via API)", "Feeds": "Model, Timing, Demographics, How to Read",   # tab names as the sidebar now shows them
         "Local file": "reports/feature_importances_casedb.csv",
         "Link": "https://www.dallasopendata.com/resource/qv6i-rri7.json"},
    ])
    rows = ["| Source | What we used | Coverage | Feeds | Link |", "|---|---|---|---|---|"]
    for r in SOURCES.itertuples(index=False):               # a markdown table wraps long text instead of clipping it
        rows.append(f"| **{r[0]}** | {r[1]} | {r[2]} | {r[3]} | [Open]({r[5]}) |")
    st.markdown("\n".join(rows))

    st.markdown("##### Every download and API we called")
    ENDPOINTS = pd.DataFrame([
        {"Name": "MAP / FBI UCR homicide archive (UCR65_25.csv)", "Type": "File download",
         "Called by": "src/get_data.py", "Docs": "https://www.murderdata.org/p/data-docs.html",
         "Endpoint": "https://www.murderdata.org/p/data-docs.html"},
        {"Name": "Washington Post homicide-data.csv", "Type": "File download",
         "Called by": "src/get_data.py", "Docs": "https://github.com/washingtonpost/data-homicides",
         "Endpoint": "https://raw.githubusercontent.com/washingtonpost/data-homicides/master/homicide-data.csv"},
        {"Name": "FRED series observations API", "Type": "REST API (key in .env)",
         "Called by": "src/factor.py", "Docs": "https://fred.stlouisfed.org/docs/api/fred/series_observations.html",
         "Endpoint": "https://api.stlouisfed.org/fred/series/observations?series_id=LAUMT481910000000003A"},
        {"Name": "Dallas OpenData, Police Incidents (Socrata)", "Type": "REST API (app token in .env)",
         "Called by": "src/fetch_city.py", "Docs": "https://dev.socrata.com/foundry/www.dallasopendata.com/qv6i-rri7",
         "Endpoint": "https://www.dallasopendata.com/resource/qv6i-rri7.json"},
        {"Name": "OpenStreetMap map tiles", "Type": "Basemap images (via folium)",
         "Called by": "src/casemap.py", "Docs": "https://www.openstreetmap.org/copyright",
         "Endpoint": "https://www.openstreetmap.org/"},
    ])
    erows = ["| Name | Type | Called by | Docs | Endpoint |", "|---|---|---|---|---|"]
    for r in ENDPOINTS.itertuples(index=False):
        erows.append(f"| **{r[0]}** | {r[1]} | `{r[2]}` | [Docs]({r[3]}) | [Open]({r[4]}) |")
    st.markdown(link_repo_files("\n".join(erows)))              # QOL: the "Called by" file names become GitHub links
    st.caption("API keys and tokens live in a local `.env` file and are never committed to the repository.")

    st.markdown("##### Code that builds each file")
    st.markdown(link_repo_files("""
- `src/get_data.py` downloads the MAP and Washington Post files into `data/` (not stored in the repo).
- `src/series.py` turns the MAP file into `reports/dallas_series.csv`.
- `src/context.py` builds `reports/national_series.csv` and `reports/peer_cities.csv` from the same MAP file.
- `src/casemap.py` builds the map from the Washington Post file.
- `src/factor.py` pulls FRED and merges it with the series.
- `src/fetch_city.py` pulls Dallas OpenData into `case.db`; `src/predict_casedb.py` trains the models.
- `src/gap.py` builds `reports/reporting_gap.csv` and `reports/reporting_gap_wapo.csv` (the reporting-gap audit); `src/series.py` also writes `reports/suspicious_years.csv`.
- `src/model_check.py` re-trains the Option B models on the newest pull and writes `reports/model_stability_casedb.csv`.
- `src/timing.py` builds `reports/timing_casedb.csv` (solve rate by time of day, weekday and shift) from `case.db`.
- `src/demographics.py` builds `reports/demographics_casedb.csv` (solve rate by victim race, sex and police division) from `case.db`.
- `src/gap.py` builds `reports/reporting_gap.csv` (the FBI count vs the city feed, year by year).
"""))                                          # QOL: the extra ")" closes link_repo_files(...), which turns each file name above into a GitHub link
    st.caption("The three crime sources cover different years and define a solved case differently, so we do not "
               "compare their solve rates head to head; the Reporting Gap tab compares only their murder counts. All data are aggregate; real victims are in the originals, so no names appear here.")

# ---------------------------------------------------------------------------
# Tab 7 - Methods: definitions, sources, rules
# ---------------------------------------------------------------------------
if nav == "Methods":
    st.subheader("How to read this dashboard")
    st.markdown("""
**Clearance rate** = murders cleared ÷ murders reported in the same year (FBI definition: an arrest, or an
"exceptional" clearance such as the suspect's death). A case solved this year may have been committed in an earlier
year, so one year's rate can exceed 100% or jump when old cases close.

**Sources:** see the Sources tab.

**Three definitions in use** (the axis label always says which):
- **FBI "cleared"**: an arrest or an "exceptional" clearance, such as the suspect's death. Used on Series, Reporting Gap, Compare, What-If and Unemployment.
- **Washington Post "closed by arrest"**: arrests only. Used on the Map.
- **City status rule**: solved means any status other than Open or Suspended. Used on Model and Timing.

They are not interchangeable.

**Known limits**
- 2025 is a partial year (dashed on the chart).
- 2017-2018 is a suspicious spike and drop, flagged rather than smoothed away.
- The three sources cover different years and define "unsolved" differently. The one place two of them are
  compared year by year is the reporting-gap audit below, which counts murders, not clearance rates.
- The Unemployment and Model tabs describe association in small samples, not cause.

**Ground rules:** aggregate analysis only. Real victims are in these files, so no names appear in any chart,
table or commit.
""")

    st.markdown(link_repo_files("**The reporting gap** (FBI count against the city's public feed) has its own tab: **Reporting Gap**. "
                                "The full writeup is `reports/reporting_gap.md`."))   # QOL: the file name becomes a GitHub link

st.markdown('<div class="site-foot">Data: FBI Uniform Crime Report via the Murder Accountability Project, Washington Post, '
            'FRED, Dallas OpenData. Aggregate analysis only; no victim names appear anywhere in this app. '
            'ITSS/OPRE 3312, Isabella\'s Team.</div>', unsafe_allow_html=True)
