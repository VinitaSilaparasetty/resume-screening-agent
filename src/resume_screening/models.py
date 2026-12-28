"""Typed records shared across the screening pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Status(Enum):
    """How well a resume meets one criterion."""

    MET = "met"
    PARTIAL = "partial"
    NOT_MET = "not_met"


# A partial match earns half weight: enough to separate a near miss from a
# blank, not enough to rank it with a full match.
CREDIT: dict[Status, float] = {Status.MET: 1.0, Status.PARTIAL: 0.5, Status.NOT_MET: 0.0}


@dataclass(frozen=True)
class Criterion:
    """A hiring requirement and the weight it carries in the score.

    Args:
        name: What the requirement is, shown in the audit trail.
        weight: Relative importance; the score is weighted by it.
        required: A role cannot be filled without it, so an unmet required
            criterion disqualifies the candidate whatever the overall score.
        keywords: Terms the offline assessor looks for; falls back to `name`.
    """

    name: str
    weight: float
    required: bool = False
    keywords: tuple[str, ...] = ()


@dataclass(frozen=True)
class JobSpec:
    """A role and the criteria a candidate is screened against."""

    title: str
    criteria: tuple[Criterion, ...]


@dataclass(frozen=True)
class Resume:
    """A candidate's application text.

    The name is kept apart from the text so the pipeline can mask it before the
    assessor ever sees it.
    """

    candidate_id: str
    text: str
    candidate_name: str = ""


@dataclass(frozen=True)
class Assessment:
    """The verdict on one criterion, with the resume text that supports it."""

    criterion: Criterion
    status: Status
    evidence: str


@dataclass(frozen=True)
class ScreeningResult:
    """A candidate's score and the evidence behind every criterion."""

    candidate_id: str
    score: float
    disqualified: bool
    assessments: tuple[Assessment, ...]
