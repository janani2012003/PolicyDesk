"""Quality checks for the web page."""

import shutil

import pytest

from scripts.ui_check import WEB, check, contrast


@pytest.mark.req("NFR-ACC-01")
def test_the_page_passes_the_ui_checks():
    assert check(WEB) == []


@pytest.mark.req("NFR-ACC-01")
def test_contrast_formula():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#777777", "#ffffff") < 4.5


@pytest.mark.req("NFR-ACC-01")
def test_the_checker_catches_problems(tmp_path):
    shutil.copytree(WEB / "src", tmp_path / "src")
    (tmp_path / "index.html").write_text(
        "<html><title>Vite + React</title><p>Lorem ipsum</p></html>"
    )
    found = " ".join(check(tmp_path))
    for word in ("language", "title", "favicon", "phones", "placeholder"):
        assert word in found
