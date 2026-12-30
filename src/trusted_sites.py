# file: src/trusted_sites.py
"""A short list of well-known sites that skip the link models.

Only the homepage of a listed site is trusted. Longer addresses go to the models, because many well-known sites have
pages that anyone can create (paypal.com/paypalme/...) or that forward to another site (google.com/url?q=...).
Wikipedia articles are the exception: anyone can edit them, but they cannot ask for a password.
"""
import re
from urllib.parse import urlsplit

from url_features import registered_domain

TRUSTED_DOMAINS = {
    "wikipedia.org", "paypal.com", "netflix.com", "walmart.com", "bankofamerica.com", "chase.com", "wellsfargo.com",
    "dhl.com", "fedex.com", "ups.com", "usps.com", "bbc.co.uk", "bbc.com", "nytimes.com", "irs.gov", "nasa.gov", "nih.gov",
}
# These companies also host other people's content on subdomains, so only these exact names are trusted
TRUSTED_HOSTS = {
    "google.com", "accounts.google.com", "myaccount.google.com", "support.google.com", "mail.google.com",
    "amazon.com", "microsoft.com", "support.microsoft.com", "account.microsoft.com",
    "apple.com", "support.apple.com", "appleid.apple.com",
}


def is_trusted(url):
    """True only for a plain link to a listed site. Anything unusual goes to the models instead."""
    url = url.strip()
    if re.search(r"[\\\s?#@%]", url):  # extra parts, or characters that browsers and Python can read differently
        return False
    try:
        parts = urlsplit(url if "://" in url else "http://" + url)
        port = parts.port
    except ValueError:
        return False
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or port not in (None, 80, 443) or not re.fullmatch(r"[a-z0-9.-]+", host):
        return False
    site = registered_domain("http://" + host)
    if parts.path not in ("", "/") and not (site == "wikipedia.org" and re.fullmatch(r"/wiki/[^/.][^/]*", parts.path)):
        return False
    return host.removeprefix("www.") in TRUSTED_HOSTS or site in TRUSTED_DOMAINS
