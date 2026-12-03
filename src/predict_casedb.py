"""Week 13, Option B - predicting unsolved Dallas murders from data/case.db (week 11's live feed).
This is a second, richer-but-murkier pass alongside src/predict.py's WaPo-based model (Option A) -
the week 13 supplement says "pick one source and stick with it," so this file keeps Option B
completely separate rather than mixing it into Option A's pipeline.
Run: python -m src.predict_casedb
"""
import sqlite3                               # Python's built-in SQLite driver
from pathlib import Path                     # builds file paths that work on any computer

import pandas as pd                          # the DataFrame library
from sklearn.linear_model import LogisticRegression      # model 1
from sklearn.model_selection import train_test_split      # splits data into train/test
from sklearn.neural_network import MLPClassifier          # model 3: a small neural network
from sklearn.pipeline import make_pipeline                # chains preprocessing + a model into one object
from sklearn.preprocessing import StandardScaler           # rescales features to mean 0, std 1
from sklearn.tree import DecisionTreeClassifier             # model 2: a tree of yes/no splits

DB = Path("data/case.db")                                   # week 11's live Dallas OpenData pull
FEATURE_IMPORTANCES_CSV = Path("reports/feature_importances_casedb.csv")   # kept separate from Option A's file
MODEL_NOTES_MD = Path("reports/model_notes_casedb.md")       # kept separate from Option A's file

# status values that mean the case is still unsolved, per the real distribution in case.db:
# Open (497), Clear by Arrest (449), Clear by Exceptional Arrest (149), Suspended (59), Closed/Cleared (15)
UNSOLVED_STATUSES = ("Open", "Suspended")                    # the rule we are locking in and writing down


def build_feature_table() -> tuple[pd.DataFrame, pd.Series]:
    """Load case.db and return (X, y): the feature table and the unsolved target."""
    con = sqlite3.connect(DB)
    df = pd.read_sql(
        "SELECT servyr, month1, premise, division, victimtype, status, lat, lon FROM incidents", con)
    con.close()

    # ---- inspect status/ucr_disp BEFORE deciding the rule (the supplement's explicit instruction) ---
    print("status value counts:")
    print(df["status"].value_counts())
    print(f"\n'unsolved' rule: status in {UNSOLVED_STATUSES}")
    df["unsolved"] = df["status"].isin(UNSOLVED_STATUSES).astype(int)

    # ---- victimtype: check variance before using it as a feature -------------------------------
    print(f"\nvictimtype value counts:\n{df['victimtype'].value_counts()}")
    # 1,166 of 1,169 rows are "Individual" - essentially a constant column, the same zero-variance
    # trap Option A hit with victim_age/sex/race in the WaPo file. We drop it rather than one-hot
    # encoding a column that would contribute almost nothing for the model to split on.

    # ---- drop rows missing a feature we're actually going to use --------------------------------
    before = len(df)
    df = df.dropna(subset=["premise", "lat", "lon"])             # ~15-17 rows, mostly missing geocode
    print(f"\ndropped {before - len(df)} rows missing premise/lat/lon ({len(df)} remain)")

    # ---- one-hot encode the categoricals the supplement calls for -------------------------------
    # premise has 38 distinct values for ~1,150 rows - many categories will have only a handful of
    # rows each. We follow the supplement's instruction to one-hot it anyway, but this cardinality
    # is worth naming as a real limitation in the writeup (small per-category sample sizes).
    X = pd.get_dummies(df[["servyr", "month1", "premise", "division", "lat", "lon"]],
                        columns=["month1", "premise", "division"], drop_first=True)
    y = df["unsolved"]
    print(f"\nX shape: {X.shape}, base rate of unsolved: {y.mean():.3f}")   # the sanity check
    return X, y


def train_models(X: pd.DataFrame, y: pd.Series):
    """Split the data, train 3 models, return (results_df, baseline, fitted models dict)."""
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, random_state=42)

    models = {
        "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "tree": DecisionTreeClassifier(max_depth=4, random_state=42),
        "mlp": make_pipeline(StandardScaler(),
                              MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=1000, random_state=42)),
    }

    results = []
    for name, m in models.items():
        m.fit(X_tr, y_tr)
        results.append({"model": name,
                         "train": m.score(X_tr, y_tr),
                         "test": m.score(X_te, y_te)})

    baseline = max(y_te.mean(), 1 - y_te.mean())
    return pd.DataFrame(results), baseline, models


def save_feature_importances(models: dict, feature_names: list[str]) -> pd.DataFrame:
    """Pull feature importances out of the logistic and tree models, save the top 10 as a CSV."""
    logit = models["logistic"].named_steps["logisticregression"]
    logit_coefs = pd.Series(logit.coef_[0], index=feature_names)

    tree = models["tree"]
    tree_importances = pd.Series(tree.feature_importances_, index=feature_names)

    combined = pd.DataFrame({
        "logistic_coef": logit_coefs,
        "tree_importance": tree_importances,
    }).sort_values("tree_importance", ascending=False)
    top10 = combined.head(10)                                   # the one-hot columns make this table long
    top10.to_csv(FEATURE_IMPORTANCES_CSV)
    print(f"\nsaved: {FEATURE_IMPORTANCES_CSV}")
    print(top10)
    return top10


def write_model_notes(results: pd.DataFrame, baseline: float, importances: pd.DataFrame,
                       n_rows: int, n_features: int) -> None:
    """Write the three-sentence, non-causal model summary required by the week 13 checklist."""
    top_feature = importances.index[0]
    top_importance = importances["tree_importance"].iloc[0]
    best_row = results.loc[results["test"].idxmax()]             # the best-performing model's own row
    any_beats_baseline = (results["test"] > baseline).any()

    logistic_test = results.loc[results.model == "logistic", "test"].iloc[0]
    tree_test = results.loc[results.model == "tree", "test"].iloc[0]
    mlp_test = results.loc[results.model == "mlp", "test"].iloc[0]

    sentence_1 = (
        f"{'The best model (' + best_row['model'] + ') edges only slightly past' if any_beats_baseline else 'None of the three models beat'} "
        f"the majority-class baseline of {baseline:.3f} on held-out data (logistic {logistic_test:.3f}, "
        f"tree {tree_test:.3f}, mlp {mlp_test:.3f}), using premise, division, month, year, and location "
        f"from {n_rows} real Dallas OpenData incidents (2014-2026) - a few percentage points above "
        f"baseline is not strong evidence that these features actually predict case outcome."
    )
    sentence_2 = (
        f"The tree's single most-used split was the one-hot column \"{top_feature}\" (importance "
        f"{top_importance:.2f}), drawn from a {n_features}-column feature table built mostly from "
        f"one-hot-encoded premise (38 raw categories) and division (8 categories); several premise "
        f"categories have only a handful of rows each in a ~1,150-row dataset, so any single "
        f"category's importance should be read as suggestive, not a stable estimate."
    )
    sentence_3 = (
        "\"Unsolved\" here was defined as status = Open or Suspended (556 of 1,169 cases, 47.6%), "
        "which differs from the WaPo-based Option A model's \"closed by arrest only\" definition - "
        "the two models are not predicting the exact same target, so their accuracy numbers should "
        "not be compared head to head without accounting for that difference."
    )

    mlp_train = results.loc[results.model == "mlp", "train"].iloc[0]
    overfitting_note = (
        f"\n## A second limitation: the MLP overfit badly\n"
        f"The neural net scored {mlp_train:.3f} on the training data but only {mlp_test:.3f} on the "
        f"held-out test set - it memorized the training rows rather than learning anything that "
        f"generalizes. With {n_features} mostly one-hot columns and under 900 training rows, this "
        f"is the expected failure mode for a model with this much capacity on this little data, not "
        f"a sign the MLP is simply \"better\" because its score looks closest to logistic/tree. We "
        f"report it as a limitation, not a result.\n"
        if mlp_train - mlp_test > 0.15 else ""
    )

    notes = f"""# Model notes (Option B) - predicting unsolved Dallas murders from case.db (week 11 data)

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
{overfitting_note}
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

## Option A vs. Option B
This squad built both: Option A (`src/predict.py`, WaPo file, "closed by arrest" target) and
Option B (this file, case.db, "Open or Suspended" target). They use different data sources, a
different number of years (2007-2017 vs. 2014-2026), and a different definition of "unsolved,"
so neither one is simply "the better model" - see each file's own writeup for its own result.
"""
    MODEL_NOTES_MD.write_text(notes, encoding="utf-8")
    print(f"\nsaved: {MODEL_NOTES_MD}")


def main() -> None:
    X, y = build_feature_table()
    results, baseline, models = train_models(X, y)
    print("\n--- model comparison (test scores vs. baseline) ---")
    print(results.round(3))
    print(f"baseline (always predict the majority class): {baseline:.3f}")
    importances = save_feature_importances(models, list(X.columns))
    write_model_notes(results, baseline, importances, n_rows=len(X), n_features=X.shape[1])


if __name__ == "__main__":
    main()
