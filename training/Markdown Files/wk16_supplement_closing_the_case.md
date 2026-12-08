# Finals Supplement — Closing the Case

Companion to deck 16. Ten minutes per squad, presented from your live URL.

**Data this week:** none new. Everything you present must be reproducible from your repo by running, in order: `get_data`, `series`, `charts`, `casemap`, `fetch_city`, `factor`, `predict`, then `streamlit run src/app.py`.

---

## 1. The week before: freeze and verify

- [ ] `release/finals` branch cut and deployed on the server (`wk15_supplement`, section 7)
- [ ] Fresh clone on a laptop none of you normally use (or a new folder): `pip install -r requirements.txt`, run every script in order, launch the app. It works, or you fix it now.
- [ ] Every number you will say out loud is in a committed file in `reports/`
- [ ] README has: live URL, phone screenshot, setup-from-zero instructions, data sources with access dates, the two clearance definitions, and the known gaps
- [ ] `.env` is not in git. Check with `git log --all --full-history -- .env`. If it ever was, rotate the tokens.

## 2. The briefing format

| Minutes | Segment | What it is |
|---|---|---|
| 0–1 | The hook | Your single strongest finding, stated first. Not a table of contents. |
| 1–5 | The evidence | Demo from the live URL: Series, Map, What-If, Model. Let the app carry it. |
| 5–8 | The honesty | What you cannot claim. The confounders. What cross-examination changed. |
| 8–10 | The handoff | What the next investigator should do with your work. |
| +3 | Questions | From the instructor, guests, and rival squads. |

Every claim in "associated with" language. Every number traceable to a file.

## 3. The class deliverables (what ships to the public repo)

| Deliverable | Files | Built in |
|---|---|---|
| The Corrected Series | `reports/dallas_series.csv` + methodology section in README | wk 9 |
| The Reporting-Gap Audit | year-by-year FBI vs city feed comparison + suspicious-year register (`reports/reporting_gap.md`) | wk 9, 11 |
| Disparity and Geography | `reports/dallas_map.html`, `reports/clearance_trend.png`, demographic breakdowns | wk 10, 13 |
| The Factor Analysis | `reports/factor_writeup.md` (one per squad) | wk 12 |
| The Model | `reports/model_notes.md`, `reports/feature_importances.csv` | wk 13 |
| The App | `src/app.py`, live URL in README | wk 14, 15 |

The public repo goes live after grades post. Before that, scrub: no victim names anywhere (grep the repo for `victim_first`), no tokens, no `data/*.csv` committed by accident (`git ls-files data/`).

## 4. Methodology section template for the README

```markdown
## Methodology

### Sources
- FBI Uniform Crime Report homicide and clearance counts, 1965–2025, via the Murder Accountability
  Project (UCR65_25.csv, murderdata.org, accessed YYYY-MM-DD). Agency filter: ORI TXDPD00.
- Washington Post Unsolved Homicide Database, Dallas subset, 2007–2017 (1,567 cases),
  github.com/washingtonpost/data-homicides, CC BY-NC-SA 4.0.
- City of Dallas Open Data, Police Incidents (qv6i-rri7), murders June 2014–present,
  fetched YYYY-MM-DD with filter `offincident like '%MURDER%' OR offincident = 'HOMICIDE'`.
- [Factor source, series id or variable codes, access date.]

### Definitions
- FBI "cleared": arrest OR exceptional clearance. Used in the Series tab and dallas_series.csv.
- WaPo "closed by arrest": arrest only. Used in the Map and Model tabs.
- The two are not interchangeable. Where both appear, the axis label says which.

### Known gaps
- 2025 is a partial year in the FBI series.
- The city's public incident feed shows roughly half the murders reported to the FBI for the
  same years. Candidate explanations: [list]. We tested: [which]. We could not test: [which].
- WaPo coverage ends early 2017; 2017 has 45 cases.
- [Rows quarantined, with counts.]

### Reproduce
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env   # add your own tokens
    python -m src.get_data && python -m src.series && python -m src.charts
    python -m src.casemap && python -m src.fetch_city && python -m src.factor && python -m src.predict
    streamlit run src/app.py
```

Commit a `.env.example` with the variable names and no values.

## 5. If the demo breaks

Breathe. On the server: `journalctl -u clearance -n 50`. Nine times out of ten it is a missing file in `reports/` or a package not frozen. Say what you see. Fix it if it is a one-liner. If not, `streamlit run src/app.py` on your laptop and finish from localhost. Recovering calmly in front of an audience is a skill, and it is graded as one.

## 6. Rubric reminder

Semester body of work: already earned, every merged PR since week 2. Final product, graded now: the live app, the findings, the briefing. Working beats flashy. Honest beats impressive. Reproducible beats everything.
