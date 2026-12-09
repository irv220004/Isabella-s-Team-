# The Reporting-Gap Audit — Isabella's Team

**Finding:** For 2015–2025, the City of Dallas's public incident feed lists **1,070** murder victims. For the same
years, Dallas reported **2,048** murders to the FBI. The public feed shows **52%** of the FBI count, and in no
full year does it show more than 71%. Our fetch is not broken: the course handout found the same gap. We document
it here and do not scale it away.

Every number on this page comes from `reports/reporting_gap.csv`, which `python -m src.gap` builds from
`reports/dallas_series.csv` (week 9) and `data/case.db` (week 11).

## The two sources

| | FBI count | City public feed |
|---|---|---|
| Source | FBI Uniform Crime Reports via the Murder Accountability Project, Dallas PD (`TXDPD00`) | Dallas OpenData, Police Incidents (`qv6i-rri7`) |
| What is counted | murders reported, per year | rows where `offincident` contains MURDER or equals HOMICIDE |
| Unit | victims | victims (every row has `involvement = Victim`) |
| "Cleared" means | arrest or exceptional clearance, counted in the year it happens, even for older cases | the row's current `status` is Clear by Arrest, Clear by Exceptional Arrest or Closed/Cleared |
| Years | 1965–2025 (2025 partial) | June 2014 onward; our copy was fetched 2026-12-02 (latest incident 2026-11-26) |

## Year by year

| Year | FBI reported | Feed victims | Feed incidents | Missing from feed | Feed share | FBI clearance | City cleared share |
|---|---|---|---|---|---|---|---|
| 2014 † | 116 | 44 | 42 | 72 | 38% | 57.8% | 61.4% |
| 2015 | 136 | 70 | 68 | 66 | 52% | 59.6% | 45.7% |
| 2016 | 171 | 122 | 118 | 49 | 71% | 49.7% | 50.0% |
| 2017 | 167 | 119 | 114 | 48 | 71% | 79.6% | 55.5% |
| 2018 | 153 | 74 | 73 | 79 | 48% | 39.9% | 50.0% |
| 2019 | 201 | 86 | 84 | 115 | 43% | 59.2% | 57.0% |
| 2020 | 247 | 102 | 101 | 145 | 41% | 52.6% | 51.0% |
| 2021 | 206 | 92 | 91 | 114 | 45% | 60.7% | 39.1% |
| 2022 | 206 | 111 | 107 | 95 | 54% | 46.6% | 51.4% |
| 2023 | 242 | 115 | 112 | 127 | 48% | 47.9% | 55.7% |
| 2024 | 180 | 93 | 90 | 87 | 52% | 46.1% | 48.4% |
| 2025 ‡ | 139 | 86 | 81 | 53 | 62% | 51.8% | 62.8% |

† The feed starts in June 2014, so 2014 is a half year on the city side. ‡ The FBI's 2025 count is still being
reported, so 2025's feed share is overstated. The 2015–2025 totals above include 2025. Without it (2015–2024),
the feed shows 984 of 1,909 (52%), the same share.

Two rows in the 2026-12-02 fetch carried impossible years and were left out by the `2014–2025` filter (also flagged in
`src/queries.py`). The newest fetch (2026-12-08) has none, and `python -m src.gap` prints the current count, so this
number can change with every fetch. The city's 55 rows for 2026 have no FBI year to compare with yet.

The two clearance columns use **different definitions** and should not be read as one rate measured twice. The FBI
column counts clearances in the year they happen, including older cases. The city column is the share of that year's
own victims whose case is cleared today.

## Why might the feed show half? What we could test

The week 11 supplement lists four candidate explanations. Here is what our data can and cannot say about each.

| Explanation | Can we test it? | What we found |
|---|---|---|
| **One row per incident, not per victim** (a double murder counted once) | **Yes** | **Ruled out.** Every feed row is a victim (`involvement = Victim` on all 1,169 rows), and there are 1.03 victims per incident number. Multi-victim incidents already get one row per victim, so this cannot explain a 48% shortfall. |
| **Cases first coded as another offense** (aggravated assault, death investigation) and reclassified later | **Partly** | **Consistent with, not tested.** The course handout's fetch (published before 2026-11-09) matches ours exactly for 2014–2017, but ours is higher for every year from 2018 to 2024: 2018 +3, 2019 +5, 2020 +7, 2021 +12, 2022 +16, 2023 +13, 2024 +13. The feed is being revised after publication. That fits late reclassification, but it fits late data entry just as well, and we cannot tell them apart: we only fetched murder-type offenses, so we cannot see how many cases are still coded as something else. |
| **Privacy filtering** before publication | No | The city says rows are filtered for privacy but does not say how many. Nothing in the feed lets us count what was removed. |
| **The feed is a research copy, not the system of record** | No | The city names the DPD Crime Analytics Dashboard as authoritative. We did not pull from it. |

## A third voice: the Washington Post

The Post's Dallas file (2007 to early 2017) agrees with the FBI count. For 2007–2016 it lists **1,522** cases against
**1,537** in the FBI series, or **99%**, and no single year is more than 4.3% off (2014 is the largest). So the city
feed is the outlier, not the Post. The Post's file has only 45 cases for 2017 because it ends early that year.
Source: `reports/reporting_gap_wapo.csv`, built by `python -m src.gap` from `data/wapo_dallas.csv`.

## Same year, different clearance numbers

The course's week 1 deck, citing a CBS News investigation
(https://www.cbsnews.com/texas/news/crime-without-punishment-dallas-forth-worth-homicide-clearance-rate/), says Dallas
police reported a **78%** murder clearance rate for 2020 while FBI records showed **39%**. Today's MAP series gives
**52.6%** for 2020 (`fbi_clearance` in `reports/reporting_gap.csv`). We have not found out why. MAP may have updated
after Dallas corrected its records, but we have not verified that, and we did not get the department's own yearly
clearance rates, which would be the other half of this comparison.

**What we cannot claim:** that the FBI number is "right" and the feed "wrong," or the reverse. We also cannot claim
that the gap is shrinking; the 2025 share is inflated by a partial FBI year. What we can say: the public feed is
missing about half of Dallas's murders, the missing share varies a lot by year (from 29% to 59% in full years), and
the feed changes after it is published.

**For the next investigator:** fetch the same years again in a few months and compare counts, to measure how fast
the feed fills in. Fetch aggravated assault and death-investigation rows for the same years to look for
reclassified cases. Ask DPD for the Crime Analytics Dashboard totals.

## Suspicious-year register

Years where at least one source behaves in a way that a real change in murders or casework is unlikely to explain.
The first five come from week 9's checks in `src/series.py`; the rest come from this audit.

| Year | Source | What looks wrong | Most likely reading |
|---|---|---|---|
| 1974 | FBI | Clearance dips to 68.9% between 90.4% (1973) and 89.0% (1975) | An isolated one-year swing; worth a second look, not averaging away |
| 2007 | FBI | Clearance drops from 80.7% (2006) to 58.0%, starting a 2007–2011 slide | A lasting shift, not one-year noise |
| 2014 | Feed | Feed shows 38% of the FBI count | The feed starts in June 2014: a coverage artifact, not a gap |
| 2016–2017 | Feed | Feed share peaks at 71% both years, then falls to 48% in 2018 | Something about how 2016–2017 rows were published differs from later years; we cannot see what |
| 2017 | FBI | Clearance jumps to 79.6% (+29.9 points, the biggest rise in 61 years) | Most likely a counting effect, such as older cases closed and credited to 2017; the FBI totals do not show which year each cleared case came from, so we cannot confirm it. The city's own status for 2017 victims is 55.5%, in line with nearby years, so the spike appears only in the FBI count, which credits clearances to the year they happen |
| 2018 | Both | FBI clearance falls to 39.9% (−39.8 points, the biggest drop); the feed share falls from 71% to 48% | The mirror image of 2017 on the FBI side; the feed drop is separate and unexplained |
| 2019–2021 | Feed | Lowest full-year feed shares (43%, 41%, 45%), even though 2020 had the most FBI-counted murders (247) | The lowest full-year shares fall in 2019–2021, which includes the year with the most FBI-counted murders. 2023 (242 murders) is higher at 48%, so this is a pattern to watch, not a rule |
| 2018–2024 | Feed | Counts are higher in our 2026-12-02 fetch than in the course handout's earlier fetch | The feed is revised after publication; any count from it is dated by its fetch |
| 2025 | FBI | Partial year | Both counts and rate are provisional |

## Reproduce

```bash
python -m src.series        # reports/dallas_series.csv
python -m src.fetch_city    # data/case.db (needs DALLAS_APP_TOKEN in .env)
python -m src.gap           # reports/reporting_gap.csv + reporting_gap_wapo.csv + the numbers above
```

The 2018–2024 counts will be different if you fetch later: the feed keeps changing (see the register above).
Compare against `reports/reporting_gap.csv` as committed, which reflects the 2026-12-02 fetch.
