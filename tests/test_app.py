"""The web demo and the command line, used as a visitor would."""
import subprocess
import sys

import pytest
from streamlit.testing.v1 import AppTest

from detector import ROOT


@pytest.fixture
def app():
    page = AppTest.from_file(str(ROOT / "src" / "app.py"), default_timeout=60).run()
    assert not page.exception
    return page


def click(page, label):
    next(button for button in page.button if button.label == label).click()
    page.run()
    assert not page.exception
    return page


def test_phishing_example(app):
    click(app, "Phishing example")
    click(app, "Check email")
    assert "Looks like phishing" in app.error[0].value


def test_ordinary_example(app):
    click(app, "Ordinary example")
    click(app, "Check email")
    assert "No warning signs" in app.success[0].value


def test_empty_email_asks_for_text(app):
    click(app, "Check email")
    assert "nothing to check" in app.info[0].value


def test_link_tab(app):
    app.text_input[0].set_value("javascript:alert(1)")
    click(app, "Check link")
    assert "not a valid link" in app.info[0].value
    app.text_input[0].set_value("http://paypal.account-verify.example.com/wp-content/login.php?id=a8f9e7d6c5b4a392")
    click(app, "Check link")
    assert "Looks like phishing" in app.error[0].value


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, *arguments], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=120
    )


def test_command_line_reads_an_eml_and_disarms_links(tmp_path):
    path = tmp_path / "message.eml"
    path.write_bytes(b"Subject: Hi\nContent-Type: text/plain\n\nLook at http://example.com/page")
    result = run_cli("src/check_email.py", str(path))
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("Verdict:")
    assert "hxxp://example.com/page" in result.stdout and "http://" not in result.stdout


def test_command_line_explains_a_link():
    result = run_cli("src/explain_url.py", "http://example.com/login")
    assert result.returncode == 0, result.stderr
    assert "How the tree's score changed" in result.stdout


def test_command_line_reports_a_missing_file():
    result = run_cli("src/check_email.py", "missing.eml")
    assert result.returncode != 0 and "File not found" in result.stderr
