# file: src/evaluate.py
"""Final score of the saved models on the test sets. Run it after you have stopped changing the models.

  python src/evaluate.py
"""
import joblib
import pandas as pd

from detector import CLEAR, PHISHING, ROOT, SUSPICIOUS, TEXT_LEVEL, check_email, clean_text, load_models
from email_features import email_feature_table
from trusted_sites import is_trusted
from url_features import feature_table, registered_domain

TEST = ROOT / "Data" / "Test_Data"


def score(name, label, alarm):
    """Print the share of phishing caught, the share of legitimate flagged, and precision."""
    caught, flagged = alarm[label == 1].mean(), alarm[label == 0].mean()
    print(f"  {name:<34} caught {caught:6.1%}   wrongly flagged {flagged:6.1%}   precision {label[alarm].mean():6.1%}")


def links(models):
    tree = joblib.load(ROOT / "models" / "url_tree.joblib")
    forest = models["links"]
    for file, title in (("urls_test", "Links: unseen domains"), ("urls_external_phiusiil", "Links: PhiUSIIL")):
        test = pd.read_csv(TEST / f"{file}.csv")
        X, y = feature_table(test["url"]), test["label"]
        trusted = test["url"].map(is_trusted)
        tree_alarm = pd.Series(tree.predict_proba(X)[:, 1] >= tree.alarm_level)
        forest_alarm = pd.Series(forest.predict_proba(X)[:, 1] >= forest.alarm_level)
        print(title)
        score("tree", y, tree_alarm)
        score("forest", y, forest_alarm)
        score("forest + trusted sites", y, forest_alarm & ~trusted)
        legitimate = y == 0
        per_site = forest_alarm[legitimate].groupby(test.loc[legitimate, "url"].map(registered_domain)).mean().mean()
        print(f"  forest, counting each legitimate site once: wrongly flagged {per_site:.1%}")
        print(f"  trusted links: {(trusted & (y == 0)).sum()} legitimate, {(trusted & (y == 1)).sum()} phishing")


def modern_links(models):
    """Recent links. Each source holds one class only, so it gives either phishing caught or legitimate flagged."""
    test = pd.read_csv(TEST / "urls_modern_test.csv")
    forest = models["links"]
    test["alarm"] = forest.predict_proba(feature_table(test["url"]))[:, 1] >= forest.alarm_level
    test.loc[test["url"].map(is_trusted), "alarm"] = False
    print("Links: recent (2024 onwards), forest + trusted sites")
    for (part, label, source), group in test.groupby(["part", "label", "source"]):
        result = "caught" if label else "wrongly flagged"
        print(f"  {part:<13} {source:<11} {len(group):>5} links   {result:<15} {group['alarm'].mean():6.1%}")


def text_models(models):
    for file, title in (("emails_test", "Emails: test set"), ("emails_external_enron_spam", "Emails: Enron (1 = spam)")):
        test = pd.read_csv(TEST / f"{file}.csv")
        text, y = test["subject"].fillna("") + " " + test["body"], test["label"]
        words = pd.Series(models["words"].predict_proba(text)[:, 1] >= TEXT_LEVEL)
        indicators = pd.Series(models["indicators"].predict_proba(email_feature_table(text))[:, 1] >= TEXT_LEVEL)
        print(title)
        score("wording", y, words)
        score("indicators", y, indicators)


def whole_emails(models):
    """The test file has no links, so find each original email again and check it the way the tool does."""
    raw = pd.concat(
        pd.read_csv(ROOT / "Data" / "Raw" / f"{name}.csv", usecols=["subject", "body"], low_memory=False)
        for name in ("Nazario_5", "Nigerian_5")
    ).dropna(subset="body")
    raw["clean"] = raw["body"].map(clean_text)
    raw = raw.drop_duplicates("clean").set_index("clean")
    test = pd.read_csv(TEST / "emails_test.csv")
    text = raw["subject"].reindex(test["body"]).fillna("") + "\n" + raw["body"].reindex(test["body"])
    verdict = pd.Series([check_email(t, models=models)["verdict"] for t in text])
    print("Whole emails, text and links: share of each verdict")
    table = pd.crosstab(test["label"].map({0: "legitimate", 1: "phishing"}), verdict, normalize="index")
    table.index.name = table.columns.name = None
    print(table.reindex(columns=[CLEAR, SUSPICIOUS, PHISHING]).map("{:.1%}".format).to_string())


if __name__ == "__main__":
    saved = load_models()
    links(saved)
    modern_links(saved)
    text_models(saved)
    whole_emails(saved)
