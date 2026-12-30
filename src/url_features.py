# file: src/url_features.py
import re
from urllib.parse import unquote, urlsplit

import pandas as pd
import tldextract

EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
SUSPICIOUS = re.compile(r"login|signin|verify|account|secure|update|bank|confirm|password|webscr", re.I)

BRANDS = re.compile(
    r"paypal|apple|icloud|amazon|microsoft|office|outlook|google|gmail|facebook|instagram|whatsapp|netflix"
    r"|dropbox|docusign|adobe|linkedin|ebay|chase|wellsfargo|dhl|yahoo",
    re.I,
)
# Services where anyone can publish a page, and link shorteners. "blogspot." covers blogspot.com, blogspot.co.uk...
FREE_HOSTS = (
    "blogspot.", "weebly.com", "wixsite.com", "wordpress.com", "000webhostapp.com", "appspot.com", "firebaseapp.com",
    "web.app", "sites.google.com", "docs.google.com", "drive.google.com", "storage.googleapis.com", "forms.gle",
    "1drv.ms", "sharepoint.com", "github.io", "netlify.app", "herokuapp.com", "glitch.me", "duckdns.org",
    "serveirc.com", "bit.ly", "tinyurl.com", "t.co", "cutt.ly", "is.gd", "ow.ly",
)
HACKED_SITE_PATH = re.compile(r"/wp-|/wp/|/includes/|/plugins/|/components/|/modules/", re.I)

CONTENT_WORDS = re.compile(
    r"wiki|article|blog|news|categor|/tags?/|topic|dictionar|definition|movie|film|game|music|book|recipe"
    r"|forum|archive|product|event|review",
    re.I,
)


def slug_words(path):
    """Most real words in one part of the path: /excel-insert-hyperlink/ has 3."""
    best = 0
    for part in path.split("/"):
        part = re.sub(r"\.\w+$", "", part)  # drop an ending such as .html
        words = [w for w in re.split(r"[-_+ ]", part) if w.isalpha() and len(w) > 1]
        best = max(best, len(words))
    return best


def mixed_code_length(text):
    """Longest run that mixes letters and digits, such as c587898f59edf6c."""
    runs = re.findall(r"[A-Za-z0-9]+", text)
    return max((len(r) for r in runs if re.search(r"\d", r) and re.search(r"[A-Za-z]", r)), default=0)


def is_free_host(host):
    padded = "." + host
    return any(("." + name) in padded if name.endswith(".") else padded.endswith("." + name) for name in FREE_HOSTS)


def misplaced_brands(names, parts):
    """Count brand names anywhere except as the site's own name: paypal.com is fine, servicepaypal.com is not."""
    outside = len(BRANDS.findall(f"{names.subdomain} {parts.path} {parts.query}"))
    lookalike = bool(BRANDS.search(names.domain)) and not BRANDS.fullmatch(names.domain)
    return outside + int(lookalike)


def registered_domain(url):
    parts = EXTRACT(url)
    return (parts.top_domain_under_public_suffix or parts.domain or url).lower()


def url_features(url):
    parts = urlsplit(url if "://" in url else "http://" + url)
    host = (parts.hostname or "").removeprefix("www.")
    names = EXTRACT(host)
    path = parts.path.strip("/")
    rest = parts.path + ("?" + parts.query if parts.query else "")
    return {
        "host_length": len(host),
        "host_dots": host.count("."),
        "host_hyphens": host.count("-"),
        "host_digits": sum(c.isdigit() for c in host),
        "subdomains": len([p for p in names.subdomain.split(".") if p]),
        "domain_length": len(names.domain),
        "is_ip": int(bool(re.fullmatch(r"[\d.]+", host))),
        "has_punycode": int("xn--" in host),
        "path_length": len(rest),
        "path_depth": path.count("/") + 1 if path else 0,
        "path_digits": sum(c.isdigit() for c in rest),
        "query_params": parts.query.count("="),
        "has_at": int("@" in url),
        "suspicious_words": len(SUSPICIOUS.findall(url)),
        "misplaced_brands": misplaced_brands(names, parts),
        "free_host": int(is_free_host(host)),
        "hacked_site_path": int(bool(HACKED_SITE_PATH.search(parts.path))),
        "script_page": int(bool(re.search(r"\.(?:php|html?|aspx?)$", parts.path, re.I))),
        "slug_words": slug_words(unquote(parts.path)),
        "content_words": len(CONTENT_WORDS.findall(host + unquote(parts.path))),
        "mixed_code_length": mixed_code_length(unquote(parts.path) + " " + parts.query),
        "has_fragment": int(bool(parts.fragment)),
        "common_ending": int(names.suffix.split(".")[-1] in {"com", "org", "net", "edu", "gov"}),
    }


def is_web_link(url):
    """True if a browser could open this as a web page: http or https, with a real site name or number."""
    try:
        parts = urlsplit(url if "://" in url else "http://" + url)
        host = re.sub("[\u3002\uff0e\uff61]", ".", parts.hostname or "")  # browsers accept these as dots
    except ValueError:
        return False
    real_host = "." in host.strip(".") or ":" in host or bool(re.fullmatch(r"\d+|0x[0-9a-f]+", host))
    return parts.scheme in ("http", "https") and real_host and not re.match(r"(?:javascript|data|mailto):", url, re.I)


def feature_table(urls):
    return pd.DataFrame([url_features(u) for u in urls])