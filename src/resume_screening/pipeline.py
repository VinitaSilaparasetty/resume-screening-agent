"""Run the full screen for one candidate or a whole pool."""

from __future__ import annotations

from collections.abc import Sequence

from resume_screening.assessor import Assessor
from resume_screening.models import JobSpec, Resume, ScreeningResult
from resume_screening.redaction import redact
from resume_screening.scoring import is_disqualified, rank, score


def mask_resume(resume: Resume) -> str:
    """Return the resume text with the candidate's name and contacts masked."""
    names = (resume.candidate_name,) if resume.candidate_name else ()
    return redact(resume.text, names)


def assess_masked(
    masked_text: str, candidate_id: str, job: JobSpec, assessor: Assessor
) -> ScreeningResult:
    """Assess already-redacted text against the job and score the candidate."""
    assessments = tuple(assessor.assess(masked_text, criterion) for criterion in job.criteria)
    return ScreeningResult(
        candidate_id=candidate_id,
        score=score(assessments),
        disqualified=is_disqualified(assessments),
        assessments=assessments,
    )


def screen(resume: Resume, job: JobSpec, assessor: Assessor) -> ScreeningResult:
    """Redact the resume, then assess and score it.

    Redaction runs before the assessor, so the name cannot reach the verdict.
    """
    return assess_masked(mask_resume(resume), resume.candidate_id, job, assessor)


def screen_pool(
    resumes: Sequence[Resume], job: JobSpec, assessor: Assessor
) -> list[ScreeningResult]:
    """Screen every candidate and return them ranked best first."""
    return rank([screen(resume, job, assessor) for resume in resumes])
