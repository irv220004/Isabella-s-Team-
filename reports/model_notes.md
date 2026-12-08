# Model notes - predicting unsolved Dallas homicides (2007-2017)

## What we tried to predict
"Unsolved" = the case was not closed by arrest, per the Washington Post's disposition field
(813 closed by arrest, 676 open/no arrest, 78 closed without arrest, out of 1,567 cases).

## A limitation we hit immediately
The WaPo Dallas subset has `victim_age`, `victim_sex`, and `victim_race` recorded as exactly
"Unknown" for all 1,567 rows - confirmed against other cities in the same national file (e.g.
Chicago has real values for all three). This is a property of the source data for Dallas
specifically, not a bug in our pipeline. The literature on homicide clearance says victim
demographics and victim-offender relationship are strong predictors nationally; our model
cannot find what the data does not give it, so we trained only on year, month, and
latitude/longitude instead.

## The three sentences
1. None of the three models beat the majority-class baseline of 0.538 on held-out data (logistic 0.518, tree 0.467, mlp 0.500) - year, month, and location show no detectable association with whether a 2007-2017 Dallas homicide was closed by arrest, at least not one these three models could find.
2. The decision tree ranked longitude as its most-used split (importance 0.57), but because the tree itself scored below the baseline, this ranking describes what the model latched onto, not a real predictive signal; treating "important" features from an underperforming model as meaningful is a common trap, and we are naming it rather than falling into it.
3. The most likely explanation is the missing demographic fields noted above: the literature says victim age, sex, and victim-offender relationship are the strongest predictors of clearance nationally, and without any of them, geography and time alone were not enough for these models to beat random guessing on this 11-year, 1,567-case window.

## The two attacks received in cross-examination
_(to fill in with your squad after the live cross-examination exercise)_
Attack 1: ____
Attack 2: ____
Our responses: ____

## Model comparison (test scores vs. majority baseline 0.538)
   model  train  test
logistic  0.514 0.518
    tree  0.576 0.467
     mlp  0.671 0.500
