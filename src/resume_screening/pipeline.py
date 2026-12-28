"""Run the full screen for one candidate or a whole pool."""

from __future__ import annotations

from collections.abc import Sequence

from resume_screening.assessor import Assessor
from resume_screening.models import JobSpec, Resume, ScreeningResult
from resume_screening.redaction import redact
from resume_screening.scoring import is_disqualified, rank, score


def screen(resume: Resume, job: JobSpec, assessor: Assessor) -> ScreeningResult:
    """Redact the resume, assess every criterion, then score the candidate.

    Redaction runs before the assessor sees the text, so the name and contact
    details cannot reach the verdict.
    """
    names = (resume.candidate_name,) if resume.candidate_name else ()
    clean_text = redact(resume.text, names)
    assessments = tuple(assessor.assess(clean_text, criterion) for criterion in job.criteria)
    return ScreeningResult(
        candidate_id=resume.candidate_id,
        score=score(assessments),
        disqualified=is_disqualified(assessments),
        assessments=assessments,
    )


def screen_pool(
    resumes: Sequence[Resume], job: JobSpec, assessor: Assessor
) -> list[ScreeningResult]:
    """Screen every candidate and return them ranked best first."""
    return rank([screen(resume, job, assessor) for resume in resumes])
