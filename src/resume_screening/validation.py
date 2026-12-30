"""Turn untrusted job and resume JSON into typed records, or reject it clearly.

External input is never trusted: the API and the CLI both pass raw parsed JSON
through here first. A malformed or oversized payload raises InvalidInputError
naming the offending field, so the caller can answer with a clear error instead
of crashing part-way through a screen.
"""

from __future__ import annotations

import math
from typing import Any

from resume_screening.models import Criterion, JobSpec, Resume

MAX_CRITERIA = 50
MAX_RESUMES = 500
MAX_RESUME_CHARS = 50_000


class InvalidInputError(ValueError):
    """Raised when input fails a structural, semantic or size check.

    Args:
        field: The field the failure is about, so a caller can point the user
            at it: "title", "criteria", "weight", "candidate_id", "text",
            "root" for the whole payload, or "row" for a non-object list item.
        message: What is wrong with that field.
    """

    def __init__(self, field: str, message: str) -> None:
        """Store the field and build a 'field: message' error string."""
        super().__init__(f"{field}: {message}")
        self.field = field


def _required_text(container: dict[str, Any], key: str, field: str) -> str:
    """Return a non-empty string at `key`, or raise naming `field`."""
    text = container.get(key)
    if not isinstance(text, str) or not text.strip():
        raise InvalidInputError(field, f"{field} must be a non-empty string")
    return text


def _weight(raw: dict[str, Any]) -> float:
    """Return a finite, non-negative weight, rejecting booleans and non-numbers."""
    weight = raw.get("weight")
    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
        raise InvalidInputError("weight", "weight must be a number")
    if not math.isfinite(weight) or weight < 0:
        raise InvalidInputError("weight", "weight must be finite and not negative")
    return float(weight)


def _keywords(raw: dict[str, Any]) -> tuple[str, ...]:
    """Return the keyword terms, requiring a list of strings when present."""
    terms = raw.get("keywords", [])
    if not isinstance(terms, list) or any(not isinstance(term, str) for term in terms):
        raise InvalidInputError("keywords", "keywords must be a list of strings")
    return tuple(terms)


def _required_flag(raw: dict[str, Any]) -> bool:
    """Return the 'required' flag, defaulting to False, rejecting non-booleans."""
    flag = raw.get("required", False)
    if not isinstance(flag, bool):
        raise InvalidInputError("required", "required must be true or false")
    return flag


def _criterion(raw: object) -> Criterion:
    """Build one Criterion from a raw object, or raise naming the bad field."""
    if not isinstance(raw, dict):
        raise InvalidInputError("criteria", "each criterion must be an object")
    return Criterion(
        name=_required_text(raw, "name", "name"),
        weight=_weight(raw),
        required=_required_flag(raw),
        keywords=_keywords(raw),
    )


def validate_job(raw: object) -> JobSpec:
    """Validate a parsed job payload and return a JobSpec, or raise.

    Args:
        raw: The object decoded from the job JSON.
    """
    if not isinstance(raw, dict):
        raise InvalidInputError("root", "job must be a JSON object")
    title = _required_text(raw, "title", "title")
    criteria = raw.get("criteria")
    if not isinstance(criteria, list) or not criteria:
        raise InvalidInputError("criteria", "at least one criterion is required")
    if len(criteria) > MAX_CRITERIA:
        raise InvalidInputError("criteria", f"more than {MAX_CRITERIA} criteria")
    return JobSpec(title=title, criteria=tuple(_criterion(item) for item in criteria))


def _resume(raw: object) -> Resume:
    """Build one Resume from a raw object, or raise naming the bad field."""
    if not isinstance(raw, dict):
        raise InvalidInputError("row", "each resume must be an object")
    text = raw.get("text")
    if not isinstance(text, str):
        raise InvalidInputError("text", "text must be a string")
    if len(text) > MAX_RESUME_CHARS:
        raise InvalidInputError("text", f"text is longer than {MAX_RESUME_CHARS} characters")
    candidate_name = raw.get("candidate_name", "")
    if not isinstance(candidate_name, str):
        raise InvalidInputError("candidate_name", "candidate_name must be a string")
    return Resume(
        candidate_id=_required_text(raw, "candidate_id", "candidate_id"),
        text=text,
        candidate_name=candidate_name,
    )


def validate_resumes(raw: object) -> list[Resume]:
    """Validate a parsed resume list and return typed resumes, or raise.

    Args:
        raw: The object decoded from the resumes JSON. An empty list is valid
            and screens to an empty ranking.
    """
    if not isinstance(raw, list):
        raise InvalidInputError("root", "resumes must be a JSON list")
    if len(raw) > MAX_RESUMES:
        raise InvalidInputError("root", f"more than {MAX_RESUMES} resumes")
    return [_resume(item) for item in raw]
