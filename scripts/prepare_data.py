"""Download the public datasets and build leakage-aware train/test files.

Run from the project root:  .venv/Scripts/python scripts/prepare_data.py

Run scripts/collect_modern_urls.py first: it collects the recent links in Data/Raw/modern/.

Every output file uses the same label:  1 = phishing (or spam, for the Enron file), 0 = legitimate.
Nothing here opens the URLs in the data; they are only ever treated as text.
"""
import gzip
import hashlib
from random import Random
import re
import unicodedata
import urllib.request
import zipfile
from email.errors import HeaderParseError
from email.header import decode_header, make_header
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd
import tldextract
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import NearestNeighbors
import string  # with the other imports

from collect_modern_urls import PLATFORMS

# Alphabets that real tracking codes use
CODE_ALPHABETS = (
    string.ascii_letters + string.digits,
    string.digits + "abcdef",
    string.ascii_letters + string.digits + "-_",
    string.digits,
)
SEED = 42
DATA = Path(__file__).resolve().parents[1] / "Data"
RAW, TRAIN, TEST = DATA / "Raw", DATA / "Train_Data", DATA / "Test_Data"
POPULAR = DATA.parent / "models" / "popular_sites.txt.gz"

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
    # Tranco list WNVV9 (December 2026). Each list keeps its ID forever, so this download does not change
    "tranco.csv": ("https://tranco-list.eu/download/WNVV9/1000000", "sha256",
                   "3e9476129b5bc7e69f7a5439209de27669b56e3d498225b8de3cb243f1249a7a"),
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


def random_code(rng):
    """A random code: 8 to 90 characters."""
    alphabet = rng.choice(CODE_ALPHABETS)
    return "".join(rng.choices(alphabet, k=rng.randint(8, 90)))

def add_tracking(url, rng):
    """Add 1 to 3 parameters with random names and codes."""
    base, hash_mark, fragment = url.partition("#")
    params = []
    for _ in range(rng.randint(1, 3)):
        name = "".join(rng.choices(string.ascii_lowercase, k=rng.randint(2, 10)))
        params.append(f"{name}={random_code(rng)}")
    separator = "&" if "?" in base else "?"
    return base + separator + "&".join(params) + hash_mark + fragment

def path_length(url):
    """Characters after the site name. A bare "/" counts as nothing, because feeds disagree on whether to write it."""
    parts = urlsplit(url)
    return len(parts.path.rstrip("/")) + len(parts.query)


def load_modern():
    """Recent links from collect_modern_urls.py, without broken links, giant links or links listed as both classes."""
    files = sorted((RAW / "modern").glob("*.csv"))
    if len(files) < 6:
        raise SystemExit("Data/Raw/modern/ is incomplete. Run scripts/collect_modern_urls.py first.")
    links = pd.concat([pd.read_csv(file) for file in files], ignore_index=True)
    links = links[links["url"].str.len() < 2000]
    links = links[links.groupby("url")["label"].transform("nunique") == 1]
    links["domain"] = links["url"].map(registered_domain)
    links["path_length"] = links["url"].map(path_length)
    return links.sample(frac=1, random_state=SEED)


def match_path_lengths(links):
    """News links are long and recent phishing links are short, so length alone would give the label away.

    In each band of path lengths, keep about as many legitimate links as phishing ones. Long bands have little
    phishing, so they keep up to 1,000 legitimate links: long article addresses are normal and must be learned.
    """
    band = pd.cut(links["path_length"], [-1, 0, 10, 20, 35, 60, 90, 2000], labels=False)
    kept = []
    for _, group in links.groupby(band):
        phishing, legitimate = group[group["label"] == 1], group[group["label"] == 0]
        kept += [phishing, legitimate.head(max(len(phishing), 1000))]
    return pd.concat(kept)


def youtube_share_links(videos, rng):
    """Rewrite YouTube links the way its Share button does. Wikipedia bans youtu.be links, so the feeds have almost none."""
    ids = videos["url"].str.extract(r"[?&]v=([\w-]{11})(?:&|$)")[0].dropna().drop_duplicates().head(80)
    codes = ["".join(rng.choices(string.ascii_letters + string.digits + "-_", k=16)) for _ in ids]
    urls = [f"https://youtu.be/{video}" + (f"?si={code}" if i % 2 else "") for i, (video, code) in enumerate(zip(ids, codes))]
    return pd.DataFrame({"url": urls, "label": 0, "source": "youtube_share"})


def build_modern(old_train_domains, old_test_domains):
    """Return the modern training links and the modern test links.

    The test has three parts, named in its "part" column:
      unseen_sites  sites that never appear in training
      platforms     other links of the platforms in training, such as YouTube: can it handle links it has not seen?
      live          Mastodon and OpenPhish links; neither feed is used for training
    """
    links = load_modern()
    platforms = {registered_domain("https://" + host) for host in PLATFORMS}
    feeds = links[links["source"].isin(["hackernews", "gdelt", "phishtank"])]
    feeds = feeds[feeds.groupby(["domain", "label"]).cumcount() < 5]  # a few sites have thousands of links

    rng = Random(SEED)
    fixed = old_train_domains | old_test_domains | platforms
    held = {domain for domain in sorted(set(feeds["domain"]) - fixed) if rng.random() < 0.2}
    held |= old_test_domains - platforms
    unseen = feeds["domain"].isin(held)

    social = links[links["source"] == "wikipedia"]
    host = social["url"].map(lambda url: urlsplit(url).hostname)
    order = social.groupby(host).cumcount()
    videos = social[(host == "www.youtube.com") & (order >= 110)]  # the first 110 are used as they are
    train = pd.concat([match_path_lengths(feeds[~unseen]), social[order < 80], youtube_share_links(videos, rng)])

    test = pd.concat([
        feeds[unseen].groupby("label").head(1500).assign(part="unseen_sites"),
        social[(order >= 80) & (order < 110)].assign(part="platforms"),
        links[links["source"].isin(["mastodon", "openphish"])].assign(part="live"),
    ])
    test = test[~test["url"].isin(train["url"])].drop_duplicates("url")
    return train[["url", "label", "source"]], test[["url", "label", "source", "part"]], platforms


def build_urls():
    rng = Random(SEED)
    urls = pd.concat([pd.read_parquet(RAW / f"{n}.parquet") for n in ("train", "test")], ignore_index=True)
    urls["label"] = (urls.pop("status") == "phishing").astype(int)
    urls = urls.drop_duplicates("url").reset_index(drop=True)
    domains = urls["url"].map(registered_domain)
    train, test = split(urls, domains.to_numpy(), urls["label"])

    modern_train, modern_test, platforms = build_modern(set(domains[train.index]), set(domains[test.index]))
    train = pd.concat([train.assign(source="hannousse"), modern_train], ignore_index=True)
    test = test[~domains[test.index].isin(platforms)]  # platforms are in training now, so they are no longer unseen
    save(modern_test, TEST / "urls_modern_test.csv")

    ## Joins the new training data
    tracked = train.assign(url=[add_tracking(url, rng) for url in train["url"]])
    train = pd.concat([train, tracked], ignore_index=True)

    save(train, TRAIN / "urls_train.csv")
    save(test, TEST / "urls_test.csv")

    with zipfile.ZipFile(RAW / "phiusiil.zip") as archive:
        with archive.open("PhiUSIIL_Phishing_URL_Dataset.csv") as file:
            external = pd.read_csv(file, usecols=["URL", "label"]).rename(columns={"URL": "url"})
    external["label"] = 1 - external["label"]  # PhiUSIIL uses 1 = legitimate
    external = external.drop_duplicates("url")
    external = external[~external["url"].map(registered_domain).isin(set(domains))]
    save(external.groupby("label").sample(10_000, random_state=SEED), TEST / "urls_external_phiusiil.csv")


def build_popular_sites():
    """The 100,000 most visited sites, in order. url_features.py reads this file, so it is kept in git."""
    lines = (RAW / "tranco.csv").read_text(encoding="utf-8").splitlines()[:100_000]
    sites = "\n".join(line.split(",")[1] for line in lines)
    POPULAR.write_bytes(gzip.compress(sites.encode(), mtime=0))


def save(frame, path):
    frame.sample(frac=1, random_state=SEED).to_csv(path, index=False, encoding="utf-8")
    print(f"{path.relative_to(DATA)}: {len(frame)} rows, labels {frame['label'].value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    for folder in (RAW, TRAIN, TEST):
        folder.mkdir(parents=True, exist_ok=True)
    download()
    build_popular_sites()
    build_urls()
    build_emails()
