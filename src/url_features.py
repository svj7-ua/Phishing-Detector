# file: src/url_features.py
import gzip
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pandas as pd
import tldextract

EXTRACT = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
# Treats someone.github.io as its own site instead of a part of github.io
EXTRACT_OWNER = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None, include_psl_private_domains=True)
# Most visited sites in order (Tranco list). Built by prepare_data.py
POPULAR_FILE = Path(__file__).resolve().parents[1] / "models" / "popular_sites.txt.gz"
SITE_RANK = {site: rank for rank, site in enumerate(gzip.decompress(POPULAR_FILE.read_bytes()).decode().split(), 1)}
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
# More such services, used only when checking a link, never in training. They were found by looking at which training
# sites host phishing. Training with them would hide that phishing from the "popularity" feature, and the model would
# learn that a popular site missing from the list is safe. See ADR-003.
OPEN_SERVICES = FREE_HOSTS + (
    # website builders and app hosting
    "vercel.app", "pages.dev", "workers.dev", "r2.dev", "surge.sh", "gitbook.io", "ghost.io", "craftum.io", "bolt.host",
    "teemill.com", "weeblysite.com", "systeme.io", "studio.site", "onepage.me", "webcindario.com", "codesandbox.io",
    "my-free.website", "moonfruit.com", "creatorlink.net", "bitrix24.site", "mytemp.website", "temporary.site",
    # forms, documents and shared files
    "jotform.com", "typeform.com", "hsforms.com", "surveymonkey.com", "cognitoforms.com", "paperform.co", "powr.io",
    "dropbox.com", "evernote.com", "visme.co", "miricanvas.com", "forms.office.com", "campaign-archive.com",
    # QR codes, shorteners and link pages
    "qrco.de", "q-r.to", "ead.me", "wl.co", "scanned.page", "scan.page", "flowcode.com", "linkin.bio", "campsite.bio",
    "bio.site", "linktr.ee", "tr.ee", "komi.io", "link.space", "app.link", "onelink.me", "reurl.cc", "urlz.fr", "surl.li",
    "tiny.cc", "ppt.cc", "vk.cc", "href.li", "twil.io", "ht.ly", "bit.do", "gg.gg", "j.mp",
    # shared web hosting and app hosting
    "mixh.jp", "free.fr", "nazwa.pl", "secureserver.net", "inmotionhosting.com", "tw1.ru", "netsolhost.com",
    "ionoscloud.com", "myqcloud.com", "vot.pl", "mybluehost.me", "mybluehostin.me", "ovh.net", "serv00.net",
    "site.com", "company.site", "wz.cz", "backblazeb2.com", "regruhosting.ru", "wix.com", "ipfs.io",
    "strato-hosting.eu", "rf.gd", "wuaze.com", "jimdofree.com", "nxcli.net", "squarespace.com", "liveblog365.com",
    "webflow.com", "framer.com", "meusitehostgator.com.br", "misitiohostgator.com", "unaux.com", "webs.com",
    "lovestoblog.com", "contaboserver.net", "stackstaging.com", "windows.net", "4fan.cz", "doodlekit.com", "at.ua",
    "temporary.link", "scalingo.io", "nicepage.io", "gamma.site", "mystrikingly.com", "comunidades.net",
    "atwebpages.com", "es.tl", "home.blog", "infinityfreeapp.com", "mystagingwebsite.com", "icp0.io",
    "over-blog.com", "arvixeshared.com", "tmweb.ru", "b-cdn.net", "run.place", "e-monsite.com", "narod.ru",
    "rackcdn.com", "az.pl", "1gb.ru", "kesug.com", "epizy.com", "nichost.ru", "hostwindsdns.com", "frappe.cloud",
    "acquia-sites.com", "goserver.host", "jigsy.com", "web-hosting.com", "fastwebserver.de", "adalo.com",
    "ampproject.org",
    # dynamic DNS and free subdomains
    "intnet.mu", "us.cc", "eu.cc", "cc.cd", "wikaba.com", "xxuz.com", "itsaol.com", "zzux.com", "zyns.com",
    "25u.com", "qzz.io", "fr.nf", "ocry.com", "jkub.com", "otzo.com", "myddns.com", "mrbonus.com", "sslip.io",
    "nip.io", "qpoe.com", "ezua.com", "serveusers.com", "x24hr.com", "fartit.com", "my03.com", "ns01.info",
    "dynamic-dns.net", "ygto.com", "ftp1.biz",
    # forms, documents and shared files, continued
    "onedrive.live.com", "app.box.com", "docs.zoom.us", "sway.cloud.microsoft", "forms.cloud.microsoft",
    "spikenow.com", "surveysparrow.com", "fibery.io", "whimsical.com", "opinionstage.com", "mikecrm.com",
    "123formbuilder.com", "pdfhost.io", "issuu.com", "telegra.ph", "airtable.com", "wufoo.com", "smore.com",
    "scribehow.com", "qualtrics.com", "files.fm", "kobotoolbox.org", "workdrive.zoho.com", "zohopublic.com",
    "zohopublic.eu", "outgrow.us", "flipsnack.com", "coda.io", "forms.clickup.com", "surveymars.com", "menti.com",
    "imgbox.com", "gofile.io", "padlet.com", "drive.proton.me", "quickshare.samsungcloud.com", "prntscr.com",
    "new.express.adobe.com", "indd.adobe.com", "adobesign.com", "hellosign.com", "genspark.ai",
    # shorteners and link pages, continued
    "u.to", "odesli.co", "mez.ink", "share.google", "about.me", "snip.ly", "hyperurl.co", "linkbio.co",
    "biolinky.co", "geni.us", "conta.cc", "buff.ly", "joy.link", "tap.bio", "taplink.cc", "hubs.ly", "s.id",
    "goo.su", "goo.gl", "msha.ke", "sng.link", "ushort.company", "disq.us", "wa.me",
    # newsletters, landing pages and the click trackers inside emails
    "activehosted.com", "sendgrid.net", "awstrack.me", "soundestlink.com", "constantcontact.com", "edgepilot.com",
    "list-manage.com", "phplist.com", "maillist-manage.eu", "trackingservice.monday.com",
    "emailmarketing.locaweb.com.br", "m-pages.com", "ck.page", "ac-page.com", "sendibm3.com", "customeriomail.com",
    "hubspotlinks.com", "exct.net", "benchmarkemail.com", "mjt.lu", "go.pardot.com", "samcart.com",
    "gotrackier.com",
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


def is_free_host(host, services=OPEN_SERVICES):
    padded = "." + host
    return any(("." + name) in padded if name.endswith(".") else padded.endswith("." + name) for name in services)


def misplaced_brands(names, parts):
    """Count brand names anywhere except as the site's own name: paypal.com is fine, servicepaypal.com is not."""
    outside = len(BRANDS.findall(f"{names.subdomain} {parts.path} {parts.query}"))
    lookalike = bool(BRANDS.search(names.domain)) and not BRANDS.fullmatch(names.domain)
    return outside + int(lookalike)


def registered_domain(url):
    parts = EXTRACT(url)
    return (parts.top_domain_under_public_suffix or parts.domain or url).lower()


def popularity(host, services=OPEN_SERVICES):
    """3 = among the 1,000 most visited sites, 2 = 10,000, 1 = 100,000, 0 = none of them.

    Sites where anyone can publish a page get 0: a visitor count says nothing about who wrote the page.
    """
    if is_free_host(host, services):
        return 0
    rank = SITE_RANK.get(EXTRACT_OWNER(host).top_domain_under_public_suffix)
    return 0 if rank is None else 3 if rank <= 1000 else 2 if rank <= 10_000 else 1


def url_features(url, services=OPEN_SERVICES):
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
        "free_host": int(is_free_host(host, services)),
        "hacked_site_path": int(bool(HACKED_SITE_PATH.search(parts.path))),
        "script_page": int(bool(re.search(r"\.(?:php|html?|aspx?)$", parts.path, re.I))),
        "slug_words": slug_words(unquote(parts.path)),
        "content_words": len(CONTENT_WORDS.findall(host + unquote(parts.path))),
        "mixed_code_length": mixed_code_length(unquote(parts.path) + " " + parts.query),
        "has_fragment": int(bool(parts.fragment)),
        "popularity": popularity(host, services),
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


def feature_table(urls, training=False):
    """One row of numbers per link. Training must pass training=True; see OPEN_SERVICES."""
    services = FREE_HOSTS if training else OPEN_SERVICES
    return pd.DataFrame([url_features(u, services) for u in urls])
