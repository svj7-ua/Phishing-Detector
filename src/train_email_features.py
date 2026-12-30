# file: src/train_email_features.py
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV
from sklearn.tree import DecisionTreeClassifier, export_text

from email_features import email_feature_table


def text(frame):
    return frame["subject"].fillna("") + " " + frame["body"]


train = pd.read_csv("Data/Train_Data/emails_train.csv")
X, y = email_feature_table(text(train)), train["label"]
print("Average of each feature (0 = legitimate, 1 = phishing):")
print(X.groupby(y).mean().T.round(3))

search = GridSearchCV(
    DecisionTreeClassifier(random_state=42),
    {"max_depth": [3, 4, 6, 8, 12], "min_samples_leaf": [5, 20, 50]},
    scoring="f1",
    cv=5,
)
search.fit(X, y)
model = search.best_estimator_
print("\nBest settings:", search.best_params_, "| cross-validation F1:", round(search.best_score_, 3))
print(export_text(model, feature_names=list(X.columns), max_depth=2))

# Final check only: while you try out features, look at the cross-validation F1 above
test = pd.read_csv("Data/Test_Data/emails_test.csv")
predicted = model.predict(email_feature_table(text(test)))
print(confusion_matrix(test["label"], predicted))
print(classification_report(test["label"], predicted, digits=3))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/email_features_tree.joblib")
