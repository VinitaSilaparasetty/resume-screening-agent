"""Turn per-criterion verdicts into one score, and rank candidates."""

from __future__ import annotations

from collections.abc import Sequence

from resume_screening.models import CREDIT, Assessment, ScreeningResult, Status


def score(assessments: Sequence[Assessment]) -> float:
    """Weighted share of the criteria met, between 0 and 1.

    A met criterion earns its full weight, a partial one half, an unmet one
    nothing. With no criteria, or weights summing to nothing, there is nothing
    to judge, so the score is 0.
    """
    total_weight = sum(item.criterion.weight for item in assessments)
    if total_weight <= 0:
        return 0.0
    earned = sum(CREDIT[item.status] * item.criterion.weight for item in assessments)
    return earned / total_weight


def is_disqualified(assessments: Sequence[Assessment]) -> bool:
    """True when a required criterion is unmet, whatever the overall score."""
    return any(item.criterion.required and item.status is Status.NOT_MET for item in assessments)


def _ordering(candidate: ScreeningResult) -> tuple[bool, float]:
    """Sort key: qualified candidates first, then higher score first."""
    return (not candidate.disqualified, candidate.score)


def rank(candidates: Sequence[ScreeningResult]) -> list[ScreeningResult]:
    """Order candidates by score, with disqualified ones last.

    The sort is stable, so candidates that tie keep the order they came in.
    """
    return sorted(candidates, key=_ordering, reverse=True)
