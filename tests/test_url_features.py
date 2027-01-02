"""Links turned into numbers. No model is used here."""
import pytest

from url_features import (
    FREE_HOSTS, feature_table, is_free_host, is_web_link, mixed_code_length, popularity, registered_domain, slug_words,
    url_features,
)


@pytest.mark.parametrize("url, expected", [
    ("https://www.example.com/login", "example.com"),
    ("https://a.b.co.uk/x", "b.co.uk"),
    ("http://paypal.com.evil.com/", "evil.com"),
    ("http://10.0.0.1/", "10.0.0.1"),
])
def test_registered_domain(url, expected):
    assert registered_domain(url) == expected


@pytest.mark.parametrize("host, expected", [
    ("someone.github.io", True),
    ("github.io", True),
    ("shop.blogspot.co.uk", True),  # "blogspot." matches every country ending
    ("notgithub.io", False),
    ("github.io.example.com", False),
])
def test_free_hosts_match_whole_names_only(host, expected):
    assert is_free_host(host) is expected


@pytest.mark.parametrize("url, expected", [
    ("https://paypal.com/", 0),
    ("https://servicepaypal.com/", 1),
    ("https://paypal.example.com/", 1),
    ("https://example.com/paypal/apple", 2),
])
def test_brand_counts_only_outside_its_own_site(url, expected):
    assert url_features(url)["misplaced_brands"] == expected


@pytest.mark.parametrize("url, name, expected", [
    ("http://192.168.0.1/x", "is_ip", 1),
    ("http://example.com/", "is_ip", 0),
    ("http://xn--pypal-4ve.com/", "has_punycode", 1),
    ("http://good.com@evil.com/", "has_at", 1),
    ("http://a.b.c.example.com/", "subdomains", 3),
    ("http://www.example.com/", "subdomains", 0),
    ("http://example.com/wp-content/x", "hacked_site_path", 1),
    ("http://example.com/a/b/c", "path_depth", 3),
    ("http://example.com/?a=1&b=2", "query_params", 2),
    ("http://example.com/login.PHP", "script_page", 1),
])
def test_single_features(url, name, expected):
    assert url_features(url)[name] == expected


def test_missing_scheme_gives_the_same_numbers():
    assert url_features("example.com/login") == url_features("http://example.com/login")


def test_mixed_code_length_ignores_plain_words_and_numbers():
    assert mixed_code_length("abc123 zz 99 a1b2c3d4") == 8
    assert mixed_code_length("only words 2026") == 0


def test_slug_words():
    assert slug_words("/excel-insert-hyperlink.html/a") == 3
    assert slug_words("") == 0


def test_popularity_says_nothing_about_open_services():
    assert popularity("youtube.com") == 3
    assert popularity("a-site-nobody-has-visited.com") == 0
    assert popularity("someone.github.io") == 0


def test_long_service_list_is_never_used_in_training():
    """ADR-003: training with it teaches the model that popular sites missing from the list are safe."""
    url = "https://form.jotform.com/123"
    assert "jotform.com" not in FREE_HOSTS
    assert feature_table([url]).iloc[0]["free_host"] == 1
    assert feature_table([url], training=True).iloc[0]["free_host"] == 0


@pytest.mark.parametrize("url", [
    "example.com", "https://example.com/a", "http://192.168.0.1/x", "http://[::1]/",
    "http://2130706433/", "http://0x7f000001",  # browsers read these numbers as an address
    "http://a\u3002com",  # and this character as a dot
])
def test_web_links(url):
    assert is_web_link(url)


@pytest.mark.parametrize("url", [
    "", "hello", "http://localhost", "http://.", "http://[bad", "ftp://example.com",
    "javascript:alert(1)", "data:text/html,x", "mailto:a@example.com",
])
def test_not_web_links(url):
    assert not is_web_link(url)
