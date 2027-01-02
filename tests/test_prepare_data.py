"""Data cleaning. These steps remove clues that would make the models look better than they are."""
from random import Random
from urllib.parse import parse_qsl, urlsplit

import numpy as np
import pandas as pd
import pytest

from prepare_data import (
    add_tracking, clean_emails, clean_text, match_path_lengths, near_duplicate_groups, path_length, split,
)


@pytest.mark.parametrize("raw, expected", [
    ("Visit http://evil.example.com/x now", "Visit now"),
    ("Write to someone@example.com today", "Write to today"),
    ("Hello Jose Nazario", "Hello"),
    ("=?UTF-8?B?TmV0ZmxpeA==?= account", "Netflix account"),
    ("=?made-up?B?TmV0ZmxpeA==?= account", "account"),
    ("  many \n\n spaces\t", "many spaces"),
    (None, ""),
])
def test_clean_text(raw, expected):
    assert clean_text(raw) == expected


def test_clean_emails_drops_the_columns_that_reveal_the_answer():
    raw = pd.DataFrame({
        "subject": ["A", "B", "C"], "body": ["a long enough message body"] * 2 + ["short"], "label": [1, 1, 0],
        "source": "x", "date": "2020", "sender": "s", "receiver": "r", "urls": 1,
    })
    cleaned = clean_emails(raw)
    assert list(cleaned.columns) == ["subject", "body", "label", "source"]
    assert len(cleaned) == 1  # one repeated body and one too short


def test_split_never_puts_a_group_on_both_sides():
    groups = np.repeat(np.arange(50), 4)
    frame = pd.DataFrame({"group": groups, "label": groups % 2})
    train, test = split(frame, groups, frame["label"])
    assert not set(train["group"]) & set(test["group"])
    assert len(train) + len(test) == len(frame)


def test_near_duplicates_share_a_group():
    template = "dear customer your account number {} has been limited please confirm your details"
    texts = [template.format("one"), template.format("two"), "lunch tomorrow with ana at the usual place",
             "lunch tomorrow with ana at the usual place please"]
    groups = near_duplicate_groups(texts)
    assert groups[0] == groups[1]
    assert groups[0] != groups[2]


@pytest.mark.parametrize("url", ["https://example.com/a", "https://example.com/a?x=1", "https://example.com/a?x=1#part"])
def test_add_tracking_only_adds_parameters(url):
    before, after = urlsplit(url), urlsplit(add_tracking(url, Random(1)))
    assert (after.scheme, after.netloc, after.path, after.fragment) == (before.scheme, before.netloc, before.path, before.fragment)
    assert after.query.startswith(before.query)
    added = len(parse_qsl(after.query)) - len(parse_qsl(before.query))
    assert 1 <= added <= 3


def test_add_tracking_is_repeatable():
    assert add_tracking("https://example.com/", Random(7)) == add_tracking("https://example.com/", Random(7))


def test_path_length_ignores_a_bare_slash():
    assert path_length("https://example.com/") == path_length("https://example.com") == 0


def test_match_path_lengths_keeps_all_phishing_and_limits_the_rest():
    links = pd.DataFrame({"path_length": [5] * 1510, "label": [1] * 10 + [0] * 1500})
    kept = match_path_lengths(links)["label"].value_counts()
    assert kept[1] == 10 and kept[0] == 1000
