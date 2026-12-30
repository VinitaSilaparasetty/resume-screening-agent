"""Screen a pool and persist every decision to the audit trail.

This ties the three guarantees together in one place the CLI and the API both
call: redact once, score from the redacted text, and record exactly that text
with the verdict, so the stored trail matches what the assessor saw.
"""

from __future__ import annotations

from collections.abc import Sequence

from resume_screening.assessor import Assessor
from resume_screening.audit import AuditStore, record_from_result
from resume_screening.models import JobSpec, Resume, ScreeningResult
from resume_screening.pipeline import assess_masked, mask_resume
from resume_screening.scoring import rank


def screen_and_record(
    resumes: Sequence[Resume], job: JobSpec, assessor: Assessor, store: AuditStore
) -> list[ScreeningResult]:
    """Screen every candidate, write each decision to `store`, return the ranking."""
    ranked_input: list[ScreeningResult] = []
    for resume in resumes:
        masked_text = mask_resume(resume)
        verdict = assess_masked(masked_text, resume.candidate_id, job, assessor)
        store.record(record_from_result(verdict, masked_text, job.title))
        ranked_input.append(verdict)
    return rank(ranked_input)
