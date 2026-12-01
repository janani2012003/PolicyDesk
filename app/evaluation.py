"""Small metric functions used by tests, model training and release gates."""


def recall_at_k(expected: list[str], results: list[list[str]], k: int) -> float:
    """Share of questions whose correct document appears in the top k."""
    if not expected:
        return 0.0
    hits = sum(want in got[:k] for want, got in zip(expected, results, strict=True))
    return hits / len(expected)


def mean_reciprocal_rank(expected: list[str], results: list[list[str]]) -> float:
    """1 if the right document is first, 1/2 if second, and so on."""
    if not expected:
        return 0.0
    total = 0.0
    for want, got in zip(expected, results, strict=True):
        if want in got:
            total += 1 / (got.index(want) + 1)
    return total / len(expected)


def precision_recall_f1(truth: list[str], guess: list[str], label: str) -> tuple[float, ...]:
    pairs = list(zip(truth, guess, strict=True))
    true_positive = sum(t == label and g == label for t, g in pairs)
    predicted = sum(g == label for _, g in pairs)
    actual = sum(t == label for t, _ in pairs)
    precision = true_positive / predicted if predicted else 0.0
    recall = true_positive / actual if actual else 0.0
    total = precision + recall
    return precision, recall, 2 * precision * recall / total if total else 0.0


def percentile(values: list[float], percent: float) -> float:
    """Nearest-rank percentile: p95 is the value 95% of requests stay under."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, -(-len(ordered) * percent // 100))
    return ordered[int(rank) - 1]
