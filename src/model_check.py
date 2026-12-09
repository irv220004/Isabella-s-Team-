"""Stability check for the Option B model: re-train on today's data/case.db and keep the scores.
Run: python -m src.model_check   (needs data/case.db: run fetch_city first)
Writes reports/model_stability_casedb.csv. The dashboard sets these beside the scores in model_notes_casedb.md."""
import warnings                                       # sklearn is chatty about convergence; we only want the scores

import pandas as pd                                   # the DataFrame library

from src.predict_casedb import build_feature_table, train_models   # the SAME pipeline the reviewed notes came from

warnings.filterwarnings("ignore")

X, y = build_feature_table()                          # features and the 'unsolved' target from the current case.db
results, baseline, _ = train_models(X, y)             # same split (random_state=42), same three models
results["baseline"] = round(baseline, 3)              # the score for always guessing the majority class
results["rows"] = len(X)                              # how many incidents this run used
results.round(3).to_csv("reports/model_stability_casedb.csv", index=False)
print(results.round(3).to_string(index=False))
