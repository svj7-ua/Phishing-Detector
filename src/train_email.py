# file: src/train_email.py
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import make_pipeline
from sklearn.tree import DecisionTreeClassifier


def text(frame):
    return frame["subject"].fillna("") + " " + frame["body"]


train = pd.read_csv("Data/Train_Data/emails_train.csv")
pipeline = make_pipeline(
    TfidfVectorizer(stop_words="english", min_df=5, max_features=5000, token_pattern=r"(?u)\b[a-zA-Z]{3,}\b"),
    DecisionTreeClassifier(min_samples_leaf=5, random_state=42),
)
search = GridSearchCV(pipeline, {"decisiontreeclassifier__max_depth": [5, 10, 20, 30]}, scoring="f1", cv=5, n_jobs=2)
search.fit(text(train), train["label"])
model = search.best_estimator_
print("Best settings:", search.best_params_, "| cross-validation F1:", round(search.best_score_, 3))

words = model[0].get_feature_names_out()
print(pd.Series(model[-1].feature_importances_, words).nlargest(20).round(3))

test = pd.read_csv("Data/Test_Data/emails_test.csv")
predicted = model.predict(text(test))
print(confusion_matrix(test["label"], predicted))
print(classification_report(test["label"], predicted, digits=3))

Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/email_tree.joblib")