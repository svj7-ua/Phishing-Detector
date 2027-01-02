# file: src/detector.py
"""Check a whole email: its wording, known phishing indicators and every link. Used by check_email.py and app.py.

Links are only read as text. Nothing here opens them.
"""
import re
import sys
from email import message_from_bytes, policy
from html.parser import HTMLParser
from pathlib import Path

import joblib

from email_features import PATTERNS, email_feature_table
from trusted_sites import is_trusted
from url_features import feature_table, is_web_link

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "scripts"))
from prepare_data import clean_text  # noqa: E402  (needs the line above)

MODELS = {
    "words": ("email_tree.joblib", "train_email.py"),
    "indicators": ("email_features_tree.joblib", "train_email_features.py"),
    "links": ("url_forest.joblib", "train_url_forest.py"),
}
TEXT_LEVEL = 0.5
# Stricter than for a single link (0.36, chosen in training): an email can hold many links, and each one is a chance
# of a false alarm
LINK_LEVEL = 0.6
MAX_TEXT, MAX_LINKS = 100_000, 50
LINK_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.I)

PHISHING, SUSPICIOUS, CLEAR = "Looks like phishing", "Suspicious", "No warning signs"


def load_models():
    models = {}
    for name, (file, script) in MODELS.items():
        path = ROOT / "models" / file
        if not path.exists():
            raise FileNotFoundError(f"models/{file} not found. Run src/{script} first.")
        models[name] = joblib.load(path)  # only load model files you created yourself
    return models


# ---------------------------------------------------------------- reading an email
class _HTML(HTMLParser):
    """Collect the visible text and the link destinations of an HTML email."""

    BLOCKS = {"p", "div", "br", "td", "th", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "blockquote", "title"}

    def __init__(self):
        super().__init__()
        self.text, self.links, self.hidden = [], [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.hidden += 1
        if tag in self.BLOCKS:
            self.text.append(" ")  # other tags add no space, so "pass<b></b>word" is still read as "password"
        for name, value in attrs:
            if name in ("href", "action") and value:
                self.add_link(re.sub(r"[\t\r\n]", "", value).strip())

    def add_link(self, link):
        if link.startswith("//"):
            link = "http:" + link
        if re.match(r"https?:|www\.", link, re.I):
            self.links.append(link)

    def handle_endtag(self, tag):
        if tag in ("style", "script") and self.hidden:
            self.hidden -= 1
        if tag in self.BLOCKS:
            self.text.append(" ")

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


def _content(part):
    try:
        return part.get_content()
    except (LookupError, UnicodeError, ValueError):  # unknown or damaged encoding
        return (part.get_payload(decode=True) or b"").decode("utf-8", errors="replace")


def read_eml(data):
    """Return the versions of the text (plain and HTML, each with the subject) and the links of an .eml file."""
    try:
        message = message_from_bytes(data, policy=policy.default)
        subject, plain, html = str(message.get("subject", "")), [], _HTML()
        for part in message.walk():
            if part.get_content_type() == "text/plain" and not part.is_attachment():
                plain.append(_content(part))
            elif part.get_content_type() == "text/html" and not part.is_attachment():
                html.feed(_content(part))
        html.close()
    except Exception as error:  # the standard library fails in many ways on malformed emails
        raise ValueError("This .eml file could not be read.") from error
    plain, visible = "\n".join(plain), "".join(html.text)
    versions = [f"{subject}\n{body}" for body in (plain, visible) if body.strip()] or [subject]
    return versions, unique(html.links + find_links(plain) + find_links(visible))


def find_links(text):
    return unique(match.rstrip(".,;:!?") for match in LINK_RE.findall(text))


def unique(items):
    return list(dict.fromkeys(items))


# ---------------------------------------------------------------- checking
LINK_SIGNS = {  # feature: (smallest value that counts, what to tell the person)
    "misplaced_brands": (1, "a brand name where it does not belong"),
    "is_ip": (1, "a number instead of a site name"),
    "has_at": (1, "an @ sign, which can hide the real site"),
    "has_punycode": (1, "special characters that can imitate other letters"),
    "free_host": (1, "a service where anyone can publish a page or forward a link"),
    "hacked_site_path": (1, "a folder typical of hacked websites"),
    "suspicious_words": (1, "words such as login, verify or account"),
    "mixed_code_length": (10, "a long random-looking code"),
    "subdomains": (3, "many subdomains before the real site name"),
}


def check_link(url, models, level=LINK_LEVEL):
    """Return a dictionary with the score, whether it raises an alarm, and the signs a person can check."""
    for status, applies in (("trusted", is_trusted(url)), ("invalid", not is_web_link(url))):
        if applies:
            return {"url": url, "status": status, "score": 0.0, "alarm": False, "signs": []}
    row = feature_table([url])
    score = float(models["links"].predict_proba(row)[0, 1])
    signs = [text for name, (least, text) in LINK_SIGNS.items() if row.iloc[0][name] >= least]
    return {"url": url, "status": "checked", "score": score, "alarm": score >= level, "signs": signs}


def found_phrases(text):
    """The actual words behind each indicator, such as {"urgent phrases": ["suspended"]}."""
    found = {}
    for name, pattern in PATTERNS.items():
        whole = [text[m.start():m.end()] + re.match(r"\w*", text[m.end():]).group() for m in pattern.finditer(text)]
        if whole:
            found[name.replace("_", " ")] = unique(w.lower() for w in whole)
    return found


def prepare(text):
    """Clean the text as in training, after removing invisible characters and long encoded blocks."""
    text = re.sub("[\u00ad\u200b-\u200f\u2060\ufeff]", "", text)[:MAX_TEXT]
    return clean_text(re.sub(r"\S{100,}", " ", text))  # long blocks are slow to clean and mean nothing


def check_email(text, links=None, models=None):
    """Check an email. Two or more alarms mean phishing; one means suspicious.

    text can be a list of versions (plain and HTML). The highest score counts, so a harmless version hides nothing.
    """
    models = models or load_models()
    versions = [text] if isinstance(text, str) else text
    links = find_links("\n".join(versions)) if links is None else links
    versions = [clean for clean in map(prepare, versions) if clean]
    if not versions and not links:
        raise ValueError("There is nothing to check.")

    words = indicators = 0.0
    if versions:
        words = float(models["words"].predict_proba(versions)[:, 1].max())
        indicators = float(models["indicators"].predict_proba(email_feature_table(versions))[:, 1].max())
    trusted = [url for url in links if is_trusted(url)]
    others = [url for url in links if not is_trusted(url)]
    checked = [check_link(url, models) for url in others[:MAX_LINKS] + trusted[:MAX_LINKS]]
    skipped = max(len(others) - MAX_LINKS, 0)
    alarms = {
        "wording": words >= TEXT_LEVEL,
        "indicators": indicators >= TEXT_LEVEL,
        "links": any(link["alarm"] for link in checked),
    }
    count = sum(alarms.values())
    return {
        "verdict": PHISHING if count >= 2 else SUSPICIOUS if count == 1 or skipped else CLEAR,
        "alarms": alarms,
        "words": words,
        "indicators": indicators,
        "phrases": found_phrases("\n".join(versions)),
        "links": sorted(checked, key=lambda link: link["score"], reverse=True),
        "links_skipped": skipped,
    }
