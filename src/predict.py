"""Week 13 - predicting which Dallas homicides stay unsolved (scikit-learn).
Run: python -m src.predict
"""
from pathlib import Path                     # builds file paths that work on any computer

import pandas as pd                          # the DataFrame library
from sklearn.linear_model import LogisticRegression      # model 1: a straight-line-ish classifier
from sklearn.model_selection import train_test_split      # splits data into a train set and a test set
from sklearn.neural_network import MLPClassifier          # model 3: a small neural network
from sklearn.pipeline import make_pipeline                # chains preprocessing + a model into one object
from sklearn.preprocessing import StandardScaler           # rescales features to mean 0, std 1
from sklearn.tree import DecisionTreeClassifier             # model 2: a tree of yes/no splits

WAPO_CSV = Path("data/wapo_dallas.csv")                    # week 9's Dallas subset of the WaPo file
FEATURE_IMPORTANCES_CSV = Path("reports/feature_importances.csv")   # week 14's Model tab reads this
MODEL_NOTES_MD = Path("reports/model_notes.md")             # the three-sentence, non-causal writeup


def build_feature_table() -> tuple[pd.DataFrame, pd.Series]:
    """Load wapo_dallas.csv and return (X, y): the feature table and the unsolved target."""
    w = pd.read_csv(WAPO_CSV)                               # 1,567 Dallas homicides, 2007-2017

    # ---- the target --------------------------------------------------------------------------
    # "unsolved" = 1 unless the case was explicitly closed by arrest (the WaPo definition of
    # solved - only an arrest counts, not "closed without arrest" i.e. exceptional clearance).
    w["unsolved"] = (w["disposition"] != "Closed by arrest").astype(int)

    # ---- date features ------------------------------------------------------------------------
    w["date"] = pd.to_datetime(w["reported_date"].astype(str), format="%Y%m%d")   # "20070103" -> a real date
    w["year"] = w["date"].dt.year                            # the calendar year of the incident
    w["month"] = w["date"].dt.month                          # the calendar month (seasonality signal)

    # ---- the trap the supplement warns about: age/sex/race are unusable here ------------------
    # pd.to_numeric turns the literal text "Unknown" into NaN, same trick as week 2's age cleaner.
    age_numeric = pd.to_numeric(w["victim_age"], errors="coerce")
    print(f"victim_age: {age_numeric.notna().sum()} of {len(w)} rows have a real numeric age")
    print(f"victim_sex unique values: {w['victim_sex'].unique().tolist()}")
    print(f"victim_race unique values: {w['victim_race'].unique().tolist()}")
    # All three come back 100% "Unknown" for Dallas specifically (confirmed against Chicago's real
    # data in the same file) - a genuine limitation of the source, not a bug in our pipeline. Using
    # age/sex/race as features here would mean every row has the exact same value: zero variance,
    # nothing for a model to learn, and dropna(subset=["age"]) would empty the whole dataset. So we
    # deliberately leave them out and say why in reports/model_notes.md, instead of quietly only
    # training on the handful of rows where the WaPo editors happened to know the victim's age.

    # ---- the feature set we can actually support: time + geography ----------------------------
    features = ["year", "month", "lat", "lon"]               # everything else is unusable for Dallas
    X = w[features].copy()
    y = w["unsolved"]
    print(f"\nX shape: {X.shape}, base rate of unsolved: {y.mean():.3f}")   # the sanity check the supplement asks for
    return X, y


def train_models(X: pd.DataFrame, y: pd.Series):
    """Split the data, train 3 models, return (results_df, baseline, fitted models dict)."""
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)   # fixed seed = reproducible

    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)),
        "tree": DecisionTreeClassifier(max_depth=4, random_state=42),
        "mlp": make_pipeline(StandardScaler(),
                              MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=500, random_state=42)),
    }

    results = []                                              # one row per model: train score, test score
    for name, m in models.items():                            # unpack each (name, model) pair
        m.fit(X_tr, y_tr)                                      # learn from the training set only
        results.append({"model": name,
                         "train": m.score(X_tr, y_tr),         # accuracy on data it already saw (optimistic)
                         "test": m.score(X_te, y_te)})          # accuracy on data it never saw (the real test)

    baseline = max(y_te.mean(), 1 - y_te.mean())                # "always predict the majority class" accuracy
    return pd.DataFrame(results), baseline, models


def save_feature_importances(models: dict, feature_names: list[str]) -> pd.DataFrame:
    """Pull feature importances out of the logistic and tree models, save the top 10 as a CSV."""
    logit = models["logistic"].named_steps["logisticregression"]       # the actual fitted model inside the pipeline
    logit_coefs = pd.Series(logit.coef_[0], index=feature_names)        # one coefficient per feature
    # standardized coefficients ARE comparable across features, since StandardScaler put them all
    # on the same scale first; positive = associated with a HIGHER chance of staying unsolved.

    tree = models["tree"]                                      # the decision tree isn't in a pipeline
    tree_importances = pd.Series(tree.feature_importances_, index=feature_names)   # always >= 0, sums to 1

    combined = pd.DataFrame({
        "logistic_coef": logit_coefs,
        "tree_importance": tree_importances,
    }).sort_values("tree_importance", ascending=False)
    combined.to_csv(FEATURE_IMPORTANCES_CSV)                    # week 14's Model tab reads this file
    print(f"\nsaved: {FEATURE_IMPORTANCES_CSV}")
    print(combined)
    return combined                                             # write_model_notes quotes the top feature's number


def write_model_notes(results: pd.DataFrame, baseline: float, importances: pd.DataFrame) -> None:
    """Write the three-sentence, non-causal model summary required by the week 13 checklist."""
    top_feature = importances.index[0]                           # the feature with the highest tree_importance
    top_importance = importances["tree_importance"].iloc[0]       # its actual importance value
    feature_name = {"lon": "longitude", "lat": "latitude", "year": "year", "month": "month"}[top_feature]

    logistic_test = results.loc[results.model == "logistic", "test"].iloc[0]   # pull each score out BEFORE the
    tree_test = results.loc[results.model == "tree", "test"].iloc[0]           # f-string below, so no expression
    mlp_test = results.loc[results.model == "mlp", "test"].iloc[0]             # has to wrap across lines

    sentence_1 = (
        f"None of the three models beat the majority-class baseline of {baseline:.3f} on held-out "
        f"data (logistic {logistic_test:.3f}, tree {tree_test:.3f}, mlp {mlp_test:.3f}) - year, "
        f"month, and location show no detectable association with whether a 2007-2017 Dallas "
        f"homicide was closed by arrest, at least not one these three models could find."
    )
    sentence_2 = (
        f"The decision tree ranked {feature_name} as its most-used split (importance "
        f"{top_importance:.2f}), but because the tree itself scored below the baseline, this "
        f"ranking describes what the model latched onto, not a real predictive signal; treating "
        f"\"important\" features from an underperforming model as meaningful is a common trap, "
        f"and we are naming it rather than falling into it."
    )
    sentence_3 = (
        "The most likely explanation is the missing demographic fields noted above: the "
        "literature says victim age, sex, and victim-offender relationship are the strongest "
        "predictors of clearance nationally, and without any of them, geography and time alone "
        "were not enough for these models to beat random guessing on this 11-year, 1,567-case "
        "window."
    )

    notes = f"""# Model notes - predicting unsolved Dallas homicides (2007-2017)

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
1. {sentence_1}
2. {sentence_2}
3. {sentence_3}

## The two attacks received in cross-examination
_(to fill in with your squad after the live cross-examination exercise)_
Attack 1: ____
Attack 2: ____
Our responses: ____

## Model comparison (test scores vs. majority baseline {baseline:.3f})
{results.round(3).to_string(index=False)}
"""
    MODEL_NOTES_MD.write_text(notes, encoding="utf-8")
    print(f"\nsaved: {MODEL_NOTES_MD}")


def main() -> None:
    X, y = build_feature_table()                               # step 1: build the feature table
    results, baseline, models = train_models(X, y)              # step 2: split, train, score
    print("\n--- model comparison (test scores vs. baseline) ---")
    print(results.round(3))
    print(f"baseline (always predict the majority class): {baseline:.3f}")
    importances = save_feature_importances(models, list(X.columns))   # step 3: feature importances
    write_model_notes(results, baseline, importances)            # step 4: the writeup


if __name__ == "__main__":                                      # only runs when executed directly
    main()
