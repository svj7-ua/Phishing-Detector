"""Collect recent links (2024 onwards) into Data/Raw/modern/, one file per source.

Run from the project root:  .venv/Scripts/python scripts/collect_modern_urls.py

The links come from live feeds, so a new download gives a different snapshot. Keep the files you trained with.
Sources that already have a file are skipped; delete a file to collect that source again.
Nothing here opens the collected links; only the feeds that list them are contacted.
"""
import csv
import io
import json
import re
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from random import Random
from urllib.parse import urlencode

import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "Data" / "Raw" / "modern"
START = datetime(2024, 1, 1, tzinfo=timezone.utc)
SEED = 42

# Social, video, music and publishing platforms, looked up among the links that Wikipedia articles cite
PLATFORMS = (
    "www.youtube.com", "youtu.be", "www.instagram.com", "www.tiktok.com", "x.com", "twitter.com", "www.facebook.com",
    "www.linkedin.com", "www.reddit.com", "open.spotify.com", "www.pinterest.com", "www.twitch.tv", "vimeo.com",
    "soundcloud.com", "www.threads.net", "t.me", "bsky.app", "www.tumblr.com", "www.imdb.com", "podcasts.apple.com",
    "play.google.com", "www.amazon.com",
)
WIKIPEDIAS = ("en", "es")
MASTODON = ("mas.to", "mastodon.world")


def fetch(url):
    """Download one feed page, waiting and retrying when the server is busy."""
    request = urllib.request.Request(url, headers={"User-Agent": "phishing-dataset-builder/1.0"})
    for attempt in range(5):
        wait = 3 * 2**attempt
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                raise
            asked = error.headers.get("Retry-After", "")
            wait = max(wait, int(asked)) if asked.isdigit() else wait
        except (urllib.error.URLError, TimeoutError):
            if attempt == 4:
                raise
        time.sleep(wait)


def hacker_news(_):
    """Links people submitted, about 1,000 per month. At least 5 points, which removes most spam."""
    months = pd.date_range(START, datetime.now(timezone.utc), freq="MS")

    def month(start):
        window = f"points>4,created_at_i>{int(start.timestamp())},created_at_i<{int(start.timestamp()) + 30 * 86400}"
        query = urlencode({"tags": "story", "hitsPerPage": 1000, "numericFilters": window})
        hits = json.loads(fetch(f"https://hn.algolia.com/api/v1/search_by_date?{query}"))["hits"]
        return [hit["url"] for hit in hits if hit.get("url")]

    with ThreadPoolExecutor(4) as pool:
        return [url for urls in pool.map(month, months) for url in urls]


def gdelt(rng):
    """News articles from around the world: random quarter hours, half English and half translated feeds."""
    quarters = int((datetime.now(timezone.utc) - START).total_seconds() // 900) - 96
    names = []
    for i in range(80):
        moment = START + timedelta(minutes=15 * rng.randrange(quarters))
        names.append(f"{moment:%Y%m%d%H%M%S}{'.translation' if i % 2 else ''}.export.CSV.zip")

    def quarter_hour(name):
        try:
            archive = zipfile.ZipFile(io.BytesIO(fetch(f"https://storage.googleapis.com/data.gdeltproject.org/gdeltv2/{name}")))
        except urllib.error.HTTPError:
            return []  # GDELT has a few gaps
        text = archive.read(archive.namelist()[0]).decode("utf-8", "replace")
        return sorted({line.rsplit("\t", 1)[-1] for line in text.splitlines()})

    with ThreadPoolExecutor(8) as pool:
        return [url for urls in pool.map(quarter_hour, names) for url in urls]


def wikipedia(_):
    """Links to well-known platforms that Wikipedia articles cite."""
    def cited(place):
        code, platform = place
        query = {"action": "query", "list": "exturlusage", "euquery": platform, "euprotocol": "https",
                 "eulimit": 500, "eunamespace": 0, "format": "json"}
        page = json.loads(fetch(f"https://{code}.wikipedia.org/w/api.php?{urlencode(query)}"))
        time.sleep(1)  # Wikipedia limits how fast one computer may ask
        return [row["url"] for row in page.get("query", {}).get("exturlusage", [])]

    return [url for place in product(WIKIPEDIAS, PLATFORMS) for url in cited(place)]


def mastodon(_):
    """Links with a preview card in public posts. Only the link is kept, nothing about the author."""
    def server(host):
        urls, last = [], ""
        for _ in range(60):
            posts = json.loads(fetch(f"https://{host}/api/v1/timelines/public?limit=40{last}"))
            if not posts:
                break
            urls += [post["card"]["url"] for post in posts if post.get("card")]
            last = f"&max_id={posts[-1]['id']}"
        return urls

    with ThreadPoolExecutor(len(MASTODON)) as pool:
        return [url for urls in pool.map(server, MASTODON) for url in urls]


def phishtank(_):
    """Phishing pages confirmed by PhishTank volunteers."""
    rows = csv.DictReader(io.StringIO(fetch("https://data.phishtank.com/data/online-valid.csv").decode("utf-8", "replace")))
    return [row["url"] for row in rows if row["verified"] == "yes" and row["verification_time"] >= f"{START:%Y-%m-%d}"]


def openphish(_):
    """The public OpenPhish feed: a few hundred links from the last hours."""
    return fetch("https://raw.githubusercontent.com/openphish/public_feed/refs/heads/main/feed.txt").decode().split()


# source -> (function, label). Mastodon and OpenPhish are kept for testing, see prepare_data.py
SOURCES = {
    "hackernews": (hacker_news, 0), "gdelt": (gdelt, 0), "wikipedia": (wikipedia, 0), "mastodon": (mastodon, 0),
    "phishtank": (phishtank, 1), "openphish": (openphish, 1),
}


def collect(name):
    path = OUT / f"{name}.csv"
    if not path.exists():
        function, label = SOURCES[name]
        urls = [url.strip() for url in function(Random(SEED))]
        urls = [url for url in dict.fromkeys(urls) if re.match(r"https?://[^\s/]+\.\S+$", url)]
        pd.DataFrame({"url": urls, "label": label, "source": name}).to_csv(path, index=False, encoding="utf-8")
    return f"{name}: {len(pd.read_csv(path))} links"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    failed = False
    with ThreadPoolExecutor(len(SOURCES)) as pool:
        jobs = {name: pool.submit(collect, name) for name in SOURCES}
        for name, job in jobs.items():
            try:
                print(job.result(), flush=True)
            except Exception as error:  # keep the other sources; the next run retries this one
                failed = True
                print(f"{name}: failed ({error})", flush=True)
    if failed:
        raise SystemExit("Some sources failed. Run the script again to retry only those.")


if __name__ == "__main__":
    main()
