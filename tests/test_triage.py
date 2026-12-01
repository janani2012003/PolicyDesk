"""The ML model: quality gate, safe loading and human review."""

import json
from pathlib import Path

import pytest

from app.ml.triage import MIN_MACRO_F1, Triage, load_rows, train

DATA = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    out = tmp_path_factory.mktemp("model")
    return out, train(DATA / "tickets.csv", DATA / "tickets_holdout.csv", out)


@pytest.mark.req("NFR-AI-04")
def test_model_passes_the_gate_on_unseen_wording(trained):
    _, report = trained
    assert report["promoted"]
    assert report["holdout"]["macro_f1"] >= MIN_MACRO_F1
    assert report["holdout"]["accuracy"] > report["baseline_accuracy"]


def test_holdout_sentences_are_not_in_the_training_data():
    training = set(load_rows(DATA / "tickets.csv")[0])
    assert not training & set(load_rows(DATA / "tickets_holdout.csv")[0])


@pytest.mark.req("NFR-AI-04")
def test_model_card_records_what_was_built(trained):
    out, report = trained
    card = json.loads((out / "model_card.json").read_text())
    assert card["data_sha256"] == report["data_sha256"] and card["seed"] == 42


@pytest.mark.req("FR-06")
def test_clear_tickets_are_routed(trained):
    model = Triage(trained[0])
    assert model.predict("VPN keeps disconnecting")[0] == "it"
    assert model.predict("Water leaking from the ceiling")[0] == "facilities"


@pytest.mark.req("FR-06")
def test_unclear_text_goes_to_a_person(trained):
    assert Triage(trained[0]).predict("hello there")[0] == "needs_review"


@pytest.mark.req("NFR-SEC-09")
def test_a_changed_model_file_is_refused(trained, tmp_path):
    for name in ("triage.joblib", "model_card.json"):
        (tmp_path / name).write_bytes((trained[0] / name).read_bytes())
    with (tmp_path / "triage.joblib").open("ab") as handle:
        handle.write(b"tampered")
    with pytest.raises(RuntimeError):
        Triage(tmp_path)
