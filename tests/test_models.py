"""The published models with the current code. Scores on the datasets are in evaluate.py, which needs the data."""
import joblib
import pytest

from detector import ROOT, CLEAR, PHISHING, check_email
from email_features import email_feature_table
from explain_email import explain_features, explain_words
from explain_url import explain, judge
from url_features import feature_table


@pytest.fixture(scope="module")
def url_tree():
    return joblib.load(ROOT / "models" / "url_tree.joblib")


def test_models_were_trained_with_the_current_features(models, url_tree):
    url_columns = list(feature_table(["http://example.com"]).columns)
    assert list(url_tree.feature_names_in_) == url_columns
    assert list(models["links"].feature_names_in_) == url_columns
    assert list(models["indicators"].feature_names_in_) == list(email_feature_table(["text"]).columns)


def test_column_1_is_phishing_in_every_model(models, url_tree):
    for model in [*models.values(), url_tree]:
        assert list(model.classes_) == [0, 1]


def test_clear_phishing_and_ordinary_email(models):
    phishing = (
        "Dear customer, your account will be suspended within 24 hours unless you confirm your password: "
        "http://paypal.account-verify.example.com/wp-content/login.php?id=a8f9e7d6c5b4a392"
    )
    assert check_email(phishing, models=models)["verdict"] == PHISHING
    assert check_email("Hi Ana, lunch at two tomorrow? See you!", models=models)["verdict"] == CLEAR


def test_explanations_end_at_the_score_they_explain(models, url_tree):
    """Each list of steps must lead to the score that the same model gives."""
    row = feature_table(["http://paypal.example.com/login.php"])
    assert explain(url_tree, row)[-1][4] == pytest.approx(judge(url_tree, row)[0])

    text = "Dear customer, confirm your password"
    score, steps = explain_words(models["words"], text)
    assert steps[-1][3] == pytest.approx(score) == pytest.approx(models["words"].predict_proba([text])[0, 1])
    score, steps = explain_features(models["indicators"], text)
    expected = models["indicators"].predict_proba(email_feature_table([text]))[0, 1]
    assert steps[-1][4] == pytest.approx(score) == pytest.approx(expected)
