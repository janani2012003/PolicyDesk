
"""Search quality and metrics."""

import pytest

from app.evaluation import (
    mean_reciprocal_rank,
    percentile,
    precision_recall_f1,
    recall_at_k,
)
from app.retrieval import bm25_scores, reciprocal_rank_fusion


CASES = [
    ("asha", "How many days of annual leave do I get?", "leave-policy"),
    ("asha", "How long must a password be?", "password-policy"),
    ("asha", "What is the hotel limit per night?", "travel-policy"),
    ("asha", "How fast must I acknowledge a severity 1 alert?", "oncall-policy"),
    ("farid", "Who approves large vendor payments?", "vendor-payments"),
    ("sunita", "When are leaver accounts disabled?", "access-runbook"),

    # Custom retrieval questions
    ("asha", "How many days can employees work remotely each week?", "workplace-policy"),
    ("asha", "What must visitors do when entering the office?", "workplace-policy"),
    ("farid", "How should changes to vendor bank details be verified?", "vendor-payments"),
]


@pytest.mark.req("NFR-AI-01")
def test_recall_at_3_meets_the_target(services, users):
    expected = [doc for _, _, doc in CASES]
    got = [
        [h.chunk.doc_id for h in services.rag.find(users[who], q)]
        for who, q, _ in CASES
    ]

    assert recall_at_k(expected, got, 3) >= 0.9
    assert mean_reciprocal_rank(expected, got) >= 0.8


@pytest.mark.req("FR-04")
def test_unrelated_questions_find_nothing(services, users):
    for question in (
        "What is the capital of France?",
        "Can I bring my dog?",
        "??",
    ):
        assert services.rag.find(users["asha"], question) == []


@pytest.mark.req("FR-02")
def test_search_never_returns_a_forbidden_document(services, users):
    hits = services.rag.find(
        users["asha"],
        "vendor payment approval limit",
    )

    assert all(
        h.chunk.department in {"general", "engineering"}
        for h in hits
    )


@pytest.mark.req("FR-03")
def test_rare_words_score_higher():
    docs = [
        ["leave", "policy"],
        ["leave", "payroll"],
        ["leave", "policy"],
    ]

    common = bm25_scores(["leave"], docs)
    rare = bm25_scores(["payroll"], docs)

    assert rare[1] > common[1] and rare[0] == 0


def test_rank_fusion_rewards_agreement():
    fused = reciprocal_rank_fusion([
        [1, 2, 3],
        [2, 3, 1],
    ])

    assert max(fused, key=fused.get) == 2


def test_metrics_by_hand():
    assert recall_at_k(
        ["a", "b"],
        [["a"], ["x", "b"]],
        1,
    ) == 0.5

    assert mean_reciprocal_rank(
        ["a", "b"],
        [["a"], ["x", "b"]],
    ) == 0.75

    assert precision_recall_f1(
        ["a", "a", "b"],
        ["a", "b", "b"],
        "a",
    )[:2] == (1.0, 0.5)

    assert percentile(
        [float(n) for n in range(1, 101)],
        95,
    ) == 95
