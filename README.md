# The Dallas Clearance Project

A 60-year audit of how often Dallas police clear murders. Built by Isabella's Team for ITSS/OPRE 3312,
Fall 2026.

**Live app: [http://45.33.11.101](https://dallaspdclearance.com/)**
(also at http://45.33.11.101:8501). It runs on a Linode Nanode in the Dallas datacenter, as a systemd service
(`clearance`), with nginx forwarding port 80 to Streamlit on 8501.

<img src="docs/phone_screenshot.png" alt="The Dallas Clearance Project dashboard open on a phone, dark mode: in 1965 Dallas police cleared 94% of reported murders, by 2024 it was 46%" width="320">

*The live app loaded on a phone (dark mode).*

## What's in the app

| Tab | What it shows | Reads |
|---|---|---|
| Series | Dallas clearance 1965–2025, a year slider, the suspicious-year note, a CSV download | `reports/dallas_series.csv` |
| Reporting Gap | The FBI count against the city's public feed and the Washington Post, year by year | `reports/reporting_gap.csv`, `reports/reporting_gap_wapo.csv` |
| Compare | Dallas against the US rate and the 15 departments with the most murders | `reports/national_series.csv`, `reports/peer_cities.csv` |
| Map | 1,567 Dallas homicides, 2007–2017, colored by arrest outcome | `reports/dallas_map_cases.csv` (filtered by the year slider), `reports/dallas_map.html` |
| Rate Adjustment | How many more cases would have been cleared at a chosen rate, with the honesty caption | `reports/dallas_series.csv` |
| Unemployment | Is DFW unemployment associated with clearance? (OLS) | `reports/factor_merged.csv`, `reports/factor_results.csv`, `reports/factor_writeup.md` |
| Model | What predicts an unsolved case, said carefully | `reports/feature_importances_casedb.csv`, `reports/model_notes_casedb.md` |
| Timing | Are murders at some times of day, days of the week or police shifts solved less often? (city feed only) | `reports/timing_casedb.csv` |
| Demographics | Share solved by victim race, victim sex and police division (city feed only) | `reports/demographics_casedb.csv` |
| Sources | Every dataset and API, with links | — |
| How to Read | Definitions and known limits | — |

The app computes nothing new. Every number in it comes from a committed file in `reports/`, which a script in
`src/` builds from the original sources.

## The class deliverables

| Deliverable | Files |
|---|---|
| The Corrected Series | `reports/dallas_series.csv` + the Methodology section below |
| The Reporting-Gap Audit | `reports/reporting_gap.md`, `reports/reporting_gap.csv` |
| Disparity and Geography | `reports/demographics_casedb.md`, `reports/demographics_casedb.csv`, `reports/dallas_map.html`, `reports/clearance_trend.png` |
| The Factor Analysis | `reports/factor_writeup.md`, `reports/factor_merged.csv`, `reports/factor_ols_summary.txt` |
| The Model | `reports/model_notes_casedb.md`, `reports/feature_importances_casedb.csv` |
| The App | `src/app.py`, live at the URL above |

## Methodology

### Sources
- FBI Uniform Crime Report homicide and clearance counts, 1965–2025, via the Murder Accountability Project
  (UCR65_25.csv, murderdata.org, accessed 2026-11-09). Agency filter: ORI `TXDPD00` (Dallas Police Department).
  Also used, all agencies, for the Compare tab.
- Washington Post Unsolved Homicide Database, Dallas subset, 2007–2017 (1,567 cases),
  github.com/washingtonpost/data-homicides, CC BY-NC-SA 4.0, accessed 2026-11-09. Victim name columns are dropped
  as the file is downloaded (`src/get_data.py`).
- City of Dallas Open Data, Police Incidents (`qv6i-rri7`), murder-type incidents June 2014–present (1,169 rows),
  fetched 2026-12-02 with filter `offincident like '%MURDER%' OR offincident = 'HOMICIDE'`.
- FRED, unemployment rate, Dallas–Fort Worth–Arlington MSA, annual, series `LAUMT481910000000003A`, 1990–2025,
  accessed 2026-11-18.

### Definitions
- **FBI "cleared":** arrest OR exceptional clearance (for example, the suspect died), counted in the year the
  clearance happens, even for a case from an earlier year. Used in the Series, Compare, Rate Adjustment and Unemployment tabs and
  in `dallas_series.csv`.
- **WaPo "closed by arrest":** arrest only. Used in the Map tab.
- **City feed "unsolved":** `status` is Open or Suspended. Used in the Model, Timing and Demographics tabs.
- These are not interchangeable. Where more than one appears, the label says which.

### Known gaps
- 2025 is a partial year in the FBI series; it is still being reported.
- The city's public incident feed shows **52%** of the murders Dallas reported to the FBI for 2015–2025
  (1,070 of 2,048). Candidate explanations: one row per incident rather than per victim; cases first coded as
  another offense and reclassified later; privacy filtering; the feed being a research copy, not the system of
  record. We tested two. Rows are per victim, so the first is ruled out. Our counts for 2018–2024 are higher than
  the course handout's earlier fetch, so rows are added after publication, which is consistent with the second (late data entry would look the same). We could not
  test the last two. Full audit and the suspicious-year register: `reports/reporting_gap.md`.
- WaPo coverage ends early 2017; 2017 has 45 cases. Its Dallas rows record victim race, sex and age as "Unknown"
  on all 1,567 rows, so demographic breakdowns use the city feed instead (`reports/demographics_casedb.md`).
- Rows quarantined: city-feed rows with impossible years (2 in the 2026-12-02 fetch, 0 in the 2026-12-08 fetch;
  `python -m src.gap` prints the current count; excluded by the 2014–2026 filter in `src/queries.py` and `src/gap.py`);
  17 city-feed rows missing premise or coordinates (dropped by `src/predict_casedb.py`);
  0 WaPo Dallas rows missing coordinates.
- The FRED unemployment rate covers the whole metro area, not the city of Dallas.
- The Factor and Model tabs describe association in small samples, not cause.

### Reproduce
From a fresh clone, in the repo root:

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env        # then add your own DALLAS_APP_TOKEN and FRED_API_KEY
    python -m src.get_data      # data/map_ucr.csv, data/wapo_dallas.csv
    python -m src.series        # reports/dallas_series.csv
    python -m src.charts        # reports/clearance_trend.png
    python -m src.casemap       # reports/dallas_map.html + reports/dallas_map_cases.csv
    python -m src.context       # reports/national_series.csv, reports/peer_cities.csv
    python -m src.fetch_city    # data/case.db
    python -m src.factor        # reports/factor_merged.csv, factor_results.csv, factor_ols_summary.txt
    python -m src.predict_casedb   # reports/feature_importances_casedb.csv, model_notes_casedb.md
    python -m src.timing        # reports/timing_casedb.csv
    python -m src.demographics  # reports/demographics_casedb.csv
    python -m src.gap           # reports/reporting_gap.csv, reporting_gap_wapo.csv
    python -m src.model_check   # reports/model_stability_casedb.csv
    streamlit run src/app.py    # http://localhost:8501

The city feed is revised after publication, so a later `fetch_city` gives slightly different counts than the
committed files (see `reports/reporting_gap.md`).

## Team

| Name | GitHub |
|---|---|
| Isabella Veliyathumally | irv220004 |
| Juan Arreola | juanarr3 |
| Mustafa Hasnain | mustafahasnain006 |
| Adrian Obaitan | aobaitan2 |

ITSS/OPRE 3312, Fall 2026, Professor Chris Franson.

## Ground rules

Aggregate analysis only. Real victims are in these files, so no names appear in any chart, table or commit.
Tokens live in `.env`, which is never committed.
