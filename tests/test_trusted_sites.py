"""The trusted list skips the models, so a link that only looks trusted must never pass."""
import pytest

from trusted_sites import is_trusted


@pytest.mark.parametrize("url", [
    "paypal.com", "https://www.paypal.com/", "https://PAYPAL.com", " https://paypal.com ",
    "https://accounts.google.com/", "https://en.wikipedia.org/wiki/Paella",
])
def test_trusted(url):
    assert is_trusted(url)


@pytest.mark.parametrize("url", [
    "https://paypal.com.evil.com/",
    "https://evil.com/paypal.com",
    "https://paypal.com@evil.com/",
    "https://paypal.com\\@evil.com/",
    "https://p\u0430ypal.com/",  # Cyrillic letter
    "https://paypal.com:8080/",
    "ftp://paypal.com/",
    "http://[bad",
])
def test_imitations_are_not_trusted(url):
    assert not is_trusted(url)


@pytest.mark.parametrize("url", [
    "https://paypal.com/paypalme/someone",
    "https://google.com/url?q=http://evil.com",
    "https://paypal.com/?next=http://evil.com",
    "https://paypal.com/#http://evil.com",
    "https://docs.google.com/",
    "https://en.wikipedia.org/wiki/../w/index.php",
])
def test_pages_that_others_can_create_or_redirect_are_not_trusted(url):
    assert not is_trusted(url)
