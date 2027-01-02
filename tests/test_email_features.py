import pytest

from email_features import email_feature_table, email_features


@pytest.mark.parametrize("text, name", [
    ("Your account is SUSPENDED", "urgent_phrases"),
    ("Reply within 24 hours", "urgent_phrases"),
    ("Please log in again", "credential_words"),
    ("Pay the invoice", "money_words"),
    ("Dear valued customer,", "generic_greetings"),
])
def test_each_pattern_finds_its_phrase(text, name):
    assert email_features(text)[name] == 1


def test_ordinary_text_has_no_indicators():
    counts = email_features("Hi Ana, lunch at two tomorrow?")
    assert sum(value for name, value in counts.items() if name != "capitals_share") == 0


def test_capitals_share_counts_letters_only():
    assert email_features("ABcd 123!")["capitals_share"] == 0.5
    assert email_features("123!")["capitals_share"] == 0  # no letters: no division by zero


def test_table_has_one_row_per_email():
    assert len(email_feature_table(["one", "two", "three"])) == 3
