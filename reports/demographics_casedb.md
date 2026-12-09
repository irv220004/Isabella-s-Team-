# Disparity and Geography — Isabella's Team

**Question:** Are some Dallas murder victims' cases solved less often than others, by the victim's race, the
victim's sex, or the police division where the murder happened?

**Short answer:** By **sex** and **division**, yes, and the gaps are unlikely to be chance. Murders of women were
solved more often than murders of men (64% vs 51%). Division rates ranged from 69% (North Central) to 47%
(Southeast). By **race**, the rates differ (Black 52%, Hispanic or Latino 50%, White 60%), but not by more than
chance could produce. All of these are associations, not causes.

Every number on this page comes from `reports/demographics_casedb.csv`, which `python -m src.demographics` builds
from `data/case.db` (week 11). The app shows it in the **Demographics** tab.

## Data and definitions

- **Source:** Dallas OpenData, Police Incidents (`qv6i-rri7`), murder-type incidents 2014–2026, 1,169 rows,
  fetched 2026-12-02 (a pull on 2026-12-08 had one more row and moved the p-values slightly; the conclusions held). Every row has `involvement = Victim`, so each row is one victim. Race (`comprace`) and sex
  (`compsex`) are the victim's, as police recorded them.
- **Solved** = any status other than Open or Suspended (Clear by Arrest, Clear by Exceptional Arrest,
  Closed/Cleared). This is the same rule as the Model and Timing tabs. It is not the FBI definition (Series tab) or
  the Washington Post's arrest-only definition (Map tab).
- **Why not the Washington Post file?** Its Dallas rows have victim race, sex and age recorded as "Unknown" on all
  1,567 rows, so it cannot answer this question. That is the same zero-variance problem week 13 ran into.
- **Grouped or left out:** Asian (3), Middle Eastern (3), Native Hawaiian/Pacific Islander (1) and unknown race (5)
  are grouped as "Other or unknown," because each is too small to read alone. Five rows with unknown sex are left
  out of the sex view only. No victim age is published in the feed.
- **95% range:** the Wilson interval, the range the true rate plausibly falls in. **p-value:** a chi-square test
  of whether differences this large across the groups could come from chance alone. Both use the code in
  `src/timing.py`, imported rather than copied.

## Results

Overall: 613 of 1,169 cases solved (52%).

### Victim race (p = 0.19, could be chance)

| Group | Cases | Solved | Share solved | 95% range |
|---|---|---|---|---|
| Black | 722 | 375 | 52% | 48–56% |
| Hispanic or Latino | 314 | 157 | 50% | 45–55% |
| White | 121 | 73 | 60% | 51–69% |
| Other or unknown | 12 | 8 | 67% | 39–86% |

### Victim sex (p = 0.006, unlikely to be chance)

| Group | Cases | Solved | Share solved | 95% range |
|---|---|---|---|---|
| Male | 1,031 | 524 | 51% | 48–54% |
| Female | 133 | 85 | 64% | 55–72% |

### Police division (p = 0.013, unlikely to be chance)

| Division | Cases | Solved | Share solved | 95% range |
|---|---|---|---|---|
| CBD (downtown) | 19 | 12 | 63% | 41–81% |
| Central | 75 | 40 | 53% | 42–64% |
| North Central | 70 | 48 | 69% | 57–78% |
| Northeast | 161 | 98 | 61% | 53–68% |
| Northwest | 125 | 61 | 49% | 40–57% |
| South Central | 250 | 123 | 49% | 43–55% |
| Southeast | 295 | 139 | 47% | 41–53% |
| Southwest | 174 | 92 | 53% | 45–60% |

The three southern divisions hold 62% of the cases (719 of 1,169). Two of them, South Central and Southeast, sit below the city-wide 52%; Southwest is about average (53%).

## Checks we ran

1. **Recent cases have had less time to be solved.** We reran the sex and division views on 2014–2024 cases
   only. The results held: women 65% vs men 49% (p = 0.002), and divisions still differ (p = 0.010). Race was
   still not distinguishable from chance (p = 0.11).
2. **Is the sex gap just about location?** Women's murders happen at a home or apartment a little more often (47%
   vs 39%). But women's cases were solved more often both at home (66% vs 51%) and away from home (62% vs 51%),
   so location does not explain the gap.

## What we cannot claim

- **Not a cause.** These are associations in one city's records. Nothing here shows that police treat any group
  differently.
- **Case mix is the main confounder we could not test.** In national studies, murders of women are more often committed by a
  partner or family member, and those cases usually have a known suspect (an outside finding, not something in this feed). The feed does not record the victim–offender
  relationship, so we cannot check this. The same goes for divisions: gang-related or stranger killings may be more
  common in some areas, and the feed does not say.
- **The race result is "not shown," not "no difference."** With 121 White victims, the 95% range for that group is
  17 points wide. A real gap of a few points could exist and still not show up in a test this size.
- **The feed is half the FBI count** (see `reports/reporting_gap.md`). If the missing murders differ from the
  published ones by race, sex or division, every rate here could shift.
- **A different definition of solved** from the Series and Map tabs, so do not compare these rates with those.

## For the next investigator

Request victim–offender relationship data (the FBI's Supplementary Homicide Reports carry it) to test the case-mix
explanation. Rerun `python -m src.demographics` after a fresh fetch to see whether the gaps hold as the feed fills
in.

## Reproduce

```bash
python -m src.fetch_city      # data/case.db (needs DALLAS_APP_TOKEN in .env)
python -m src.demographics    # reports/demographics_casedb.csv + the numbers above
```
