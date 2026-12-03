# Model notes (Option B) - predicting unsolved Dallas murders from case.db (week 11 data)

## What we tried to predict
"Unsolved" = `status` is "Open" or "Suspended" in the Dallas OpenData Police Incidents feed
(497 Open, 449 Clear by Arrest, 149 Clear by Exceptional Arrest, 59 Suspended, 15 Closed/Cleared,
out of 1,169 real murder-type incidents pulled live via `src/fetch_city.py`). This rule was
checked against the actual `status` and `ucr_disp` value counts first, per the supplement's
instruction, not assumed in advance.

## A limitation we found (same shape as Option A's)
`victimtype` is "Individual" for 1,166 of 1,169 rows - effectively a constant column, the same
zero-variance trap Option A hit with victim age/sex/race in the WaPo file. We dropped it rather
than one-hot encoding a feature with nothing for a model to learn from.

## A second limitation: the MLP overfit badly
The neural net scored 0.976 on the training data but only 0.510 on the held-out test set - it memorized the training rows rather than learning anything that generalizes. With 58 mostly one-hot columns and under 900 training rows, this is the expected failure mode for a model with this much capacity on this little data, not a sign the MLP is simply "better" because its score looks closest to logistic/tree. We report it as a limitation, not a result.

## The three sentences
1. The best model (tree) edges only slightly past the majority-class baseline of 0.500 on held-out data (logistic 0.493, tree 0.531, mlp 0.510), using premise, division, month, year, and location from 1152 real Dallas OpenData incidents (2014-2026) - a few percentage points above baseline is not strong evidence that these features actually predict case outcome.
2. The tree's single most-used split was the one-hot column "lon" (importance 0.28), drawn from a 58-column feature table built mostly from one-hot-encoded premise (38 raw categories) and division (8 categories); several premise categories have only a handful of rows each in a ~1,150-row dataset, so any single category's importance should be read as suggestive, not a stable estimate.
3. "Unsolved" here was defined as status = Open or Suspended (556 of 1,169 cases, 47.6%), which differs from the WaPo-based Option A model's "closed by arrest only" definition - the two models are not predicting the exact same target, so their accuracy numbers should not be compared head to head without accounting for that difference.

## The two attacks received in cross-examination
_(to fill in with your squad after the live cross-examination exercise)_
Attack 1: ____
Attack 2: ____
Our responses: ____

## Model comparison (test scores vs. majority baseline 0.500)
   model  train  test
logistic  0.617 0.493
    tree  0.588 0.531
     mlp  0.976 0.510

## Option A vs. Option B
This squad built both: Option A (`src/predict.py`, WaPo file, "closed by arrest" target) and
Option B (this file, case.db, "Open or Suspended" target). They use different data sources, a
different number of years (2007-2017 vs. 2014-2026), and a different definition of "unsolved,"
so neither one is simply "the better model" - see each file's own writeup for its own result.
