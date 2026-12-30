"""Download the public datasets and build leakage-aware train/test files.

Run from the project root:  .venv/Scripts/python scripts/prepare_data.py

Every output file uses the same label:  1 = phishing (or spam, for the Enron file), 0 = legitimate.
Nothing here opens the URLs in the data; they are only ever treated as text.
"""
import hashlib
import re
import unicodedata
import urllib.request
import zipfile
from email.errors import HeaderParseError
from email.header import decode_header, make_header
from pathlib import Path

import pandas as pd
import tldextract
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import NearestNeighbors

SEED = 42
DATA = Path(__file__).resolve().parents[1] / "Data"
RAW, TRAIN, TEST = DATA / "Raw", DATA / "Train_Data", DATA / "Test_Data"

ZENODO = "https://zenodo.org/api/records/8339691/files/{}/content"
HF = "https://huggingface.co/datasets/pirocheto/phishing-url/resolve/main/data/{}"
# file name -> (url, hash algorithm, expected hash)
SOURCES = {
    "Nazario_5.csv": (ZENODO.format("Nazario_5.csv"), "md5", "45db8330ea4aabbf72f5199949ae03e5"),
    "Nigerian_5.csv": (ZENODO.format("Nigerian_5.csv"), "md5", "edfbbb89c40e7447f47867bcc82e72f9"),
    "Enron.csv": (ZENODO.format("Enron.csv"), "md5", "10489e0fdcc8af6fe62135c689367d40"),
    "train.parquet": (HF.format("train.parquet"), "sha256", "79a776a41e7f5c8a51d24ec6802284887fbdee296c5e09e8d881fc6c4852cc43"),
    "test.parquet": (HF.format("test.parquet"), "sha256", "8131f6e48b58136dac0222b419104d19d7d47938483d0a458403113750222a07"),
    "phiusiil.zip": ("https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip", "sha256",
                     "0a639fd03aea6308c5b1c10c92aa23c2ce1505447a9137271865cd0badc9a59a"),
}


def download():
    """Fetch any missing raw file, then check every file against its known hash."""
    for name, (url, algorithm, expected) in SOURCES.items():
        path = RAW / name
        if not path.exists():
            print("downloading", name)
            partial = path.with_suffix(".part")
            urllib.request.urlretrieve(url, partial)
            partial.replace(path)
        actual = hashlib.new(algorithm, path.read_bytes()).hexdigest()
        if actual != expected:
            raise SystemExit(f"{name}: hash mismatch. Delete it and retry; if it persists, the source file has changed.")


# ---------------------------------------------------------------- emails
URL_RE = re.compile(r"(?:https?://|www\.)\S+", re.I)
EMAIL_RE = re.compile(r"\S+@\S+\.\w+")
# The phishing corpus was collected from one person's mailbox. Their name must not become a "phishing" clue.
COLLECTOR_RE = re.compile(r"\b(?:jose|nazario|monkey(?:\.org)?)\b", re.I)


# Encoded header text such as "=?UTF-8?B?TmV0ZmxpeA==?=". Only phishing emails still had it, so it leaks the label.
ENCODED_RE = re.compile(r"=\?[\w-]+\?[bq]\?[^?]*\?=(?:\s+=\?[\w-]+\?[bq]\?[^?]*\?=)*", re.I)


def decode_words(match):
    try:
        return str(make_header(decode_header(match.group())))
    except (HeaderParseError, LookupError, UnicodeError):
        return " "  # damaged or unknown encoding: drop it


def clean_text(text):
    """Remove clues that come from how the data was collected rather than from phishing itself."""
    text = ENCODED_RE.sub(decode_words, "" if pd.isna(text) else str(text))
    text = unicodedata.normalize("NFKC", text)
    text = URL_RE.sub(" ", text)  # links were lost from many phishing emails but kept in legitimate ones
    text = EMAIL_RE.sub(" ", text)
    text = COLLECTOR_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_emails(frame):
    """Keep subject, body, label and source only: date, sender, receiver and urls all leak the label."""
    out = frame[["subject", "body", "label", "source"]].copy()
    out["subject"] = out["subject"].map(clean_text)
    out["body"] = out["body"].map(clean_text)
    out = out[out["body"].str.len().between(20, 100_000)]
    return out.drop_duplicates("body").reset_index(drop=True)


def near_duplicate_groups(texts, similarity=0.8):
    """Give emails built from the same template the same group id, so a template never spans train and test."""
    vectors = TfidfVectorizer(sublinear_tf=True, min_df=2, max_features=50_000).fit_transform(texts)
    neighbours = NearestNeighbors(metric="cosine", algorithm="brute", radius=1 - similarity).fit(vectors)
    return connected_components(neighbours.radius_neighbors_graph(vectors), directed=False)[1]


def split(frame, groups, strata):
    """80/20 split that keeps groups whole and class proportions similar."""
    folds = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    train, test = next(folds.split(frame, strata, groups))
    assert not set(groups[train]) & set(groups[test])
    return frame.iloc[train], frame.iloc[test]


def build_emails():
    parts = []
    for name, phishing_source in (("Nazario_5", "nazario"), ("Nigerian_5", "nigerian_fraud")):
        part = pd.read_csv(RAW / f"{name}.csv", low_memory=False)
        part["source"] = part["label"].map({1: phishing_source, 0: "legitimate_mix"})
        parts.append(part)
    emails = clean_emails(pd.concat(parts, ignore_index=True))
    groups = near_duplicate_groups(emails["subject"] + " " + emails["body"])
    train, test = split(emails, groups, emails["source"])
    save(train, TRAIN / "emails_train.csv")
    save(test, TEST / "emails_test.csv")

    enron = pd.read_csv(RAW / "Enron.csv").assign(source="enron")
    enron = clean_emails(enron)
    enron = enron[~enron["body"].isin(emails["body"])]
    save(enron.groupby("label").sample(2000, random_state=SEED), TEST / "emails_external_enron_spam.csv")


# ---------------------------------------------------------------- URLs
EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)  # bundled suffix list, no network


def registered_domain(url):
    parts = EXTRACT(url)
    return (parts.top_domain_under_public_suffix or parts.domain or url).lower()


def build_urls():
    urls = pd.concat([pd.read_parquet(RAW / f"{n}.parquet") for n in ("train", "test")], ignore_index=True)
    urls["label"] = (urls.pop("status") == "phishing").astype(int)
    urls = urls.drop_duplicates("url").reset_index(drop=True)
    domains = urls["url"].map(registered_domain)
    train, test = split(urls, domains.to_numpy(), urls["label"])
    save(train, TRAIN / "urls_train.csv")
    save(test, TEST / "urls_test.csv")

    with zipfile.ZipFile(RAW / "phiusiil.zip") as archive:
        with archive.open("PhiUSIIL_Phishing_URL_Dataset.csv") as file:
            external = pd.read_csv(file, usecols=["URL", "label"]).rename(columns={"URL": "url"})
    external["label"] = 1 - external["label"]  # PhiUSIIL uses 1 = legitimate
    external = external.drop_duplicates("url")
    external = external[~external["url"].map(registered_domain).isin(set(domains))]
    save(external.groupby("label").sample(10_000, random_state=SEED), TEST / "urls_external_phiusiil.csv")


def save(frame, path):
    frame.sample(frac=1, random_state=SEED).to_csv(path, index=False, encoding="utf-8")
    print(f"{path.relative_to(DATA)}: {len(frame)} rows, labels {frame['label'].value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    for folder in (RAW, TRAIN, TEST):
        folder.mkdir(parents=True, exist_ok=True)
    download()
    build_urls()
    build_emails()
