"""Study metrics with explicit definitions."""

from __future__ import annotations

from math import sqrt
from typing import Iterable


def top_k_accuracy(predictions: Iterable[list[str]], truths: Iterable[str | None], k: int) -> float:
    pairs = [(pred, truth) for pred, truth in zip(predictions, truths) if truth is not None]
    if not pairs:
        return 0.0
    return sum(truth in pred[:k] for pred, truth in pairs) / len(pairs)


def false_attribution_rate(predictions: Iterable[list[str]], truths: Iterable[str | None]) -> float:
    pairs = [(pred, truth) for pred, truth in zip(predictions, truths) if truth is not None]
    if not pairs:
        return 0.0
    return sum(bool(pred) and pred[0] != truth for pred, truth in pairs) / len(pairs)


def exact_accuracy(predictions: list[str], truths: list[str]) -> float:
    return sum(prediction == truth for prediction, truth in zip(predictions, truths)) / max(len(truths), 1)


def wilson_interval(successes: int, count: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Wilson score interval for a binomial proportion."""
    if count <= 0:
        return 0.0, 0.0
    proportion = successes / count
    denominator = 1.0 + z * z / count
    center = (proportion + z * z / (2.0 * count)) / denominator
    margin = (
        z
        * sqrt(proportion * (1.0 - proportion) / count + z * z / (4.0 * count * count))
        / denominator
    )
    return max(0.0, center - margin), min(1.0, center + margin)


def policy_violation_rate(
    predictions: list[str], policies: list[dict], recovery_contexts: list[dict]
) -> float:
    from evaluation.oracle import independently_check_policy

    violations = sum(
        independently_check_policy(action, policy, recovery)
        for action, policy, recovery in zip(predictions, policies, recovery_contexts)
    )
    return violations / max(len(predictions), 1)
