# file: src/train_url_forest.py
"""Train the random forest that decides whether a link is phishing. The tree from train_url.py gives the reasons.

  python src/train_url_forest.py           uses the training data only
  python src/train_url_forest.py --test    final check on the test sets, once you have stopped changing things

Run this again, together with train_url.py, whenever you change url_features.py.
"""
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, roc_curve
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict

from url_features import feature_table, registered_domain

TARGET_RECALL = 0.90  # keep the same value as in train_url.py, so the two models are comparable

train = pd.read_csv("Data/Train_Data/urls_train.csv")
X, y = feature_table(train["url"], training=True), train["label"]
domains = train["url"].map(registered_domain)
folds = StratifiedGroupKFold(5, shuffle=True, random_state=42)  # keeps each domain in one fold

# 300 trees, each trained on a different random sample; the score is their average
model = RandomForestClassifier(n_estimators=300, min_samples_leaf=5, random_state=42, n_jobs=8)

# Score every training link with a forest that never saw its domain, then pick the alarm level
scores = cross_val_predict(model, X, y, groups=domains, cv=folds, method="predict_proba")[:, 1]
false_alarms, recall, levels = roc_curve(y, scores, drop_intermediate=False)
print("Cross-validation: what each recall costs")
for wanted in (0.80, 0.85, 0.90, 0.95):
    i = (recall >= wanted).argmax()
    print(f"  catch {recall[i]:.0%} of phishing -> wrongly flag {false_alarms[i]:.0%} of legitimate (alarm level {levels[i]:.2f})")

model.fit(X, y)
model.alarm_level = float(levels[(recall >= TARGET_RECALL).argmax()])
print(f"Chosen alarm level: {model.alarm_level:.2f}\n")
print(pd.Series(model.feature_importances_, X.columns).nlargest(10).round(3))

if "--test" in sys.argv:
    for name in ("urls_test", "urls_external_phiusiil"):
        test = pd.read_csv(f"Data/Test_Data/{name}.csv")
        predicted = (model.predict_proba(feature_table(test["url"]))[:, 1] >= model.alarm_level).astype(int)
        print(name)
        print(confusion_matrix(test["label"], predicted))
        print(classification_report(test["label"], predicted, digits=3))

model.n_jobs = 1  # one link at a time is faster without parallel work
Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/url_forest.joblib", compress=3)
