"""Metrics for evaluating retrieval quality."""

from collections import Counter


def recall_at_k(expected, results, k):
    if not expected:
        return 0.0

    found = sum(
        1 for target, ranking in zip(expected, results)
        if target in ranking[:k]
    )
    return found / len(expected)


def mean_reciprocal_rank(expected, results):
    if not expected:
        return 0.0

    total = 0.0

    for target, ranking in zip(expected, results):
        for position, result in enumerate(ranking, start=1):
            if result == target:
                total += 1 / position
                break

    return total / len(expected)


def precision_recall_f1(truth, guess, label):
    truth_count = Counter(truth)[label]
    guess_count = Counter(guess)[label]

    true_positive = min(truth_count, guess_count)
    false_positive = guess_count - true_positive
    false_negative = truth_count - true_positive

    precision = (
        true_positive / (true_positive + false_positive)
        if true_positive + false_positive else 0.0
    )

    recall = (
        true_positive / (true_positive + false_negative)
        if true_positive + false_negative else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return precision, recall, f1


def percentile(values, percent):
    if not values:
        return 0.0

    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")

    ordered = sorted(values)
    index = round((len(ordered) - 1) * percent / 100)
    return ordered[index]
