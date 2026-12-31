# file: src/train_url.py
"""Train the URL tree.

  python src/train_url.py           while you try things out: uses the training data only
  python src/train_url.py --test    final check on the test sets, once you have stopped changing things
"""
import sys
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, roc_curve
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold, cross_val_predict
from sklearn.tree import DecisionTreeClassifier, export_text

from url_features import feature_table, registered_domain

TARGET_RECALL = 0.90  # how much phishing to catch; higher also means more false alarms

train = pd.read_csv("Data/Train_Data/urls_train.csv")
X, y = feature_table(train["url"], training=True), train["label"]
domains = train["url"].map(registered_domain)
folds = StratifiedGroupKFold(5, shuffle=True, random_state=42)  # keeps each domain in one fold

search = GridSearchCV(
    DecisionTreeClassifier(random_state=42),
    {"max_depth": [6, 8, 12, None], "min_samples_leaf": [5, 10, 20, 50], "ccp_alpha": [0, 0.0003, 0.0005, 0.001]},
    scoring="average_precision",  # rewards ranking phishing above legitimate, whatever the alarm level
    cv=folds,
    n_jobs=8,
)
search.fit(X, y, groups=domains)
model = search.best_estimator_
print("Best settings:", search.best_params_)

# Score every training link with a tree that never saw its domain, then pick the alarm level
scores = cross_val_predict(model, X, y, groups=domains, cv=folds, method="predict_proba")[:, 1]
false_alarms, recall, levels = roc_curve(y, scores, drop_intermediate=False)
print("\nCross-validation: what each recall costs")
for wanted in (0.80, 0.85, 0.90, 0.95):
    i = (recall >= wanted).argmax()
    print(f"  catch {recall[i]:.0%} of phishing -> wrongly flag {false_alarms[i]:.0%} of legitimate (alarm level {levels[i]:.2f})")
model.alarm_level = float(levels[(recall >= TARGET_RECALL).argmax()])
print(f"Chosen alarm level: {model.alarm_level:.2f}\n")
print(pd.Series(model.feature_importances_, X.columns).nlargest(10).round(3))
print(export_text(model, feature_names=list(X.columns), max_depth=2))

if "--test" in sys.argv:
    for name in ("urls_test", "urls_external_phiusiil"):
        test = pd.read_csv(f"Data/Test_Data/{name}.csv")
        predicted = (model.predict_proba(feature_table(test["url"]))[:, 1] >= model.alarm_level).astype(int)
        print(name)
        print(confusion_matrix(test["label"], predicted))
        print(classification_report(test["label"], predicted, digits=3))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/url_tree.joblib")
