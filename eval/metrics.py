"""Evaluation arithmetic, kept free of resume logic so it can be verified alone.

The expected answers are hand-written in tests/cases/*.csv and checked by
tests/test_eval_metrics.py.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import combinations

_MIN_TO_COMPARE = 2


def ratio(hits: int, total: int) -> float:
    """Share of hits in total; an empty total scores 0.0 rather than raising."""
    if total <= 0:
        return 0.0
    return hits / total


def max_drift(scores: Sequence[float]) -> float:
    """Spread between the highest and lowest score; under two scores it is 0.0."""
    if len(scores) < _MIN_TO_COMPARE:
        return 0.0
    return max(scores) - min(scores)


def pairwise_agreement(gold_order: Sequence[str], predicted_order: Sequence[str]) -> float:
    """Share of candidate pairs the predicted order ranks the same way as the gold.

    Both arguments are candidate ids, best first. For every unordered pair the two
    orders either agree or disagree on which candidate comes first, and the result
    is the agreeing share: Kendall's rank agreement read as a fraction, so a perfect
    match is 1.0 and a full reversal 0.0.
    """
    gold_position = {candidate: place for place, candidate in enumerate(gold_order)}
    predicted_position = {candidate: place for place, candidate in enumerate(predicted_order)}
    concordant = 0
    pairs = 0
    for first, second in combinations(gold_order, 2):
        pairs += 1
        gold_first = gold_position[first] < gold_position[second]
        predicted_first = predicted_position[first] < predicted_position[second]
        if gold_first == predicted_first:
            concordant += 1
    return ratio(concordant, pairs)


def top_choice_correct(gold_order: Sequence[str], predicted_order: Sequence[str]) -> bool:
    """True when both orders put the same candidate first."""
    return bool(gold_order) and bool(predicted_order) and gold_order[0] == predicted_order[0]
