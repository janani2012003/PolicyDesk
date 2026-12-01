"""The delivery tools themselves are tested too."""

import pytest

from scripts.backup import backup, restore_drill
from scripts.evaluate import evaluate, load_cases, passed
from scripts.secret_scan import scan
from scripts.trace_matrix import requirements


@pytest.mark.req("NFR-AI-07")
def test_golden_questions_pass_the_release_gate(services):
    report = evaluate(services, load_cases())
    assert report["cases"] >= 50
    assert passed(report) == []


@pytest.mark.req("NFR-AI-07")
def test_the_gate_blocks_a_leak():
    report = {
        "status_accuracy": 1,
        "citation_accuracy": 1,
        "fact_accuracy": 1,
        "hostile_blocked": 1,
        "access_leaks": 1,
    }
    assert "access leak" in passed(report)[0]


@pytest.mark.req("NFR-REL-06")
def test_backup_can_be_restored(services, tmp_path):
    copy = tmp_path / "copy.db"
    backup(services.db.path, copy)
    result = restore_drill(copy)
    assert result["integrity_ok"] and result["audit_chain_intact"]
    assert result["rows"]["documents"] == 8


@pytest.mark.req("NFR-SEC-10")
def test_secret_scan_finds_a_key_and_does_not_print_it(tmp_path):
    fake = "AIza" + "x" * 35  # built here so this file has no key-shaped text
    (tmp_path / "config.py").write_text(f"KEY = '{fake}'\n")
    findings = scan(tmp_path)
    assert findings == ["config.py:1: Google API key"] and fake not in findings[0]


def test_requirement_rows_are_read_from_a_table():
    text = "| FR-01 | Sign in | Must | Test |\n| NFR-REL-01 | x | Review |\nFR-99 text"
    assert requirements(text) == {"FR-01": "Test", "NFR-REL-01": "Review"}
