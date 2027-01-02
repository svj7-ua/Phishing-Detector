"""Reading emails and combining the three checks. Simple stand-in models make each result predictable."""
from email.message import EmailMessage

import numpy as np
import pytest

import detector
from detector import CLEAR, PHISHING, SUSPICIOUS, check_email, check_link, find_links, prepare, read_eml


class FixedModel:
    """Gives every row the same score, and remembers what it was asked."""

    def __init__(self, score):
        self.score, self.seen = score, []

    def predict_proba(self, rows):
        self.seen.append(rows)
        return np.array([[1 - self.score, self.score]] * len(rows))


def fixed_models(words=0.0, indicators=0.0, links=0.0):
    return {"words": FixedModel(words), "indicators": FixedModel(indicators), "links": FixedModel(links)}


def eml(plain=None, html=None, subject="Hello"):
    message = EmailMessage()
    message["Subject"] = subject
    if plain is not None:
        message.set_content(plain)
    if html is not None and plain is not None:
        message.add_alternative(html, subtype="html")
    elif html is not None:
        message.set_content(html, subtype="html")
    return message


# ---------------------------------------------------------------- reading
def test_eml_returns_both_versions_with_the_subject():
    versions, links = read_eml(eml("Plain text", "<p>HTML text</p>").as_bytes())
    assert len(versions) == 2
    assert all(version.startswith("Hello\n") for version in versions)
    assert "Plain text" in versions[0] and "HTML text" in versions[1]
    assert links == []


def test_eml_finds_the_real_destination_of_an_html_link():
    html = '<a href="http://evil.example.com/x">https://paypal.com</a><form action="//form.example.com/y"></form>'
    _, links = read_eml(eml(html=html).as_bytes())
    assert links == ["http://evil.example.com/x", "http://form.example.com/y", "https://paypal.com"]


def test_eml_joins_words_split_by_tags_and_skips_code():
    versions, _ = read_eml(eml(html="<style>p{}</style><p>pass<b></b>word</p><script>bad()</script>").as_bytes())
    assert "password" in versions[0]
    assert "bad()" not in versions[0] and "p{}" not in versions[0]


def test_eml_ignores_text_attachments():
    message = eml("Body")
    message.add_attachment("http://attached.example.com/", filename="notes.txt")
    versions, links = read_eml(message.as_bytes())
    assert links == [] and "attached" not in versions[0]


def test_eml_decodes_encoded_subjects():
    data = b"Subject: =?UTF-8?B?TmV0ZmxpeA==?=\nContent-Type: text/plain\n\nBody"
    assert read_eml(data)[0] == ["Netflix\nBody"]


def test_eml_survives_an_unknown_encoding():
    data = b'Subject: Hi\nContent-Type: text/plain; charset="made-up"\n\nReadable text'
    assert "Readable text" in read_eml(data)[0][0]


def test_find_links_drops_punctuation_and_repeats():
    assert find_links("See https://a.com/x. Or (www.b.com), https://a.com/x!") == ["https://a.com/x", "www.b.com"]


def test_prepare_removes_invisible_characters_and_long_blocks():
    assert prepare("pass\u200bword " + "A" * 150 + " end") == "password end"


# ---------------------------------------------------------------- one link
def test_trusted_and_invalid_links_skip_the_model():
    models = fixed_models(links=1.0)
    assert check_link("https://paypal.com/", models)["status"] == "trusted"
    assert check_link("javascript:alert(1)", models)["status"] == "invalid"
    assert models["links"].seen == []


def test_link_alarm_starts_at_the_level():
    assert check_link("http://example.com/", fixed_models(links=0.6), level=0.6)["alarm"]
    assert not check_link("http://example.com/", fixed_models(links=0.59), level=0.6)["alarm"]


def test_link_signs_explain_what_was_found():
    signs = check_link("http://paypal.a.b.example.com/wp-content/login", fixed_models())["signs"]
    assert "a brand name where it does not belong" in signs
    assert "a folder typical of hacked websites" in signs
    assert "many subdomains before the real site name" in signs


# ---------------------------------------------------------------- whole emails
@pytest.mark.parametrize("scores, expected", [
    ((0, 0, 0), CLEAR),
    ((1, 0, 0), SUSPICIOUS),
    ((0, 1, 0), SUSPICIOUS),
    ((0, 0, 1), SUSPICIOUS),
    ((1, 1, 0), PHISHING),
    ((0, 1, 1), PHISHING),
    ((1, 1, 1), PHISHING),
])
def test_verdict_counts_alarms(scores, expected):
    result = check_email("Some text http://example.com/a", models=fixed_models(*scores))
    assert result["verdict"] == expected
    assert sum(result["alarms"].values()) == sum(scores)


def test_harmless_version_cannot_hide_the_other_one():
    class Reader(FixedModel):
        def predict_proba(self, rows):
            return np.array([[0.1, 0.9] if "password" in text else [0.9, 0.1] for text in rows])

    models = fixed_models() | {"words": Reader(0)}
    assert check_email(["Nice weather", "Send your password"], [], models)["alarms"]["wording"]


def test_trusted_links_cannot_push_out_the_others(monkeypatch):
    monkeypatch.setattr(detector, "MAX_LINKS", 2)
    links = ["https://paypal.com/", "https://netflix.com/", "https://dhl.com/", "http://example.com/bad"]
    result = check_email("Text", links, fixed_models(links=1.0))
    assert result["alarms"]["links"]
    assert result["links"][0]["url"] == "http://example.com/bad"


def test_too_many_links_is_never_clear(monkeypatch):
    monkeypatch.setattr(detector, "MAX_LINKS", 2)
    result = check_email("Text", [f"http://example.com/{i}" for i in range(5)], fixed_models())
    assert result["links_skipped"] == 3
    assert result["verdict"] == SUSPICIOUS


def test_found_phrases_shows_whole_words_once():
    phrases = check_email("Suspended! suspended. Dear customer", models=fixed_models())["phrases"]
    assert phrases == {"urgent phrases": ["suspended"], "generic greetings": ["dear customer"]}


@pytest.mark.parametrize("text", ["", "   ", "\u200b"])
def test_empty_email_is_an_error_and_not_a_clean_result(text):
    with pytest.raises(ValueError, match="nothing to check"):
        check_email(text, models=fixed_models())


def test_email_with_only_a_link_is_checked():
    assert check_email("http://example.com/a", models=fixed_models(links=1.0))["alarms"]["links"]
