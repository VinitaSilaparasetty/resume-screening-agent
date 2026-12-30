import json

import pytest
from cases_loader import case_ids, load_cases

from resume_screening.models import Resume
from resume_screening.validation import (
    MAX_CRITERIA,
    MAX_RESUME_CHARS,
    MAX_RESUMES,
    InvalidInputError,
    validate_job,
    validate_resumes,
)

JOB_CASES = load_cases("validation_job")
RESUME_CASES = load_cases("validation_resumes")


@pytest.mark.parametrize("row", JOB_CASES, ids=case_ids(JOB_CASES))
def test_validate_job_cases(row):
    payload = json.loads(row["raw"])
    if row["expected"] == "ok":
        job = validate_job(payload)
        assert job.title == payload["title"]
        assert [c.name for c in job.criteria] == [c["name"] for c in payload["criteria"]]
    else:
        with pytest.raises(InvalidInputError) as caught:
            validate_job(payload)
        assert caught.value.field == row["expected"]


@pytest.mark.parametrize("row", RESUME_CASES, ids=case_ids(RESUME_CASES))
def test_validate_resumes_cases(row):
    payload = json.loads(row["raw"])
    if row["expected"] == "ok":
        resumes = validate_resumes(payload)
        assert [r.candidate_id for r in resumes] == [row["candidate_id"] for row in payload]
        assert all(isinstance(candidate, Resume) for candidate in resumes)
    else:
        with pytest.raises(InvalidInputError) as caught:
            validate_resumes(payload)
        assert caught.value.field == row["expected"]


def test_rejects_too_many_criteria():
    job = {
        "title": "E",
        "criteria": [{"name": f"c{i}", "weight": 1} for i in range(MAX_CRITERIA + 1)],
    }
    with pytest.raises(InvalidInputError) as caught:
        validate_job(job)
    assert caught.value.field == "criteria"


def test_rejects_oversized_resume_text():
    rows = [{"candidate_id": "c1", "text": "x" * (MAX_RESUME_CHARS + 1)}]
    with pytest.raises(InvalidInputError) as caught:
        validate_resumes(rows)
    assert caught.value.field == "text"


def test_accepts_resume_text_at_the_limit():
    rows = [{"candidate_id": "c1", "text": "x" * MAX_RESUME_CHARS}]
    resumes = validate_resumes(rows)
    assert len(resumes[0].text) == MAX_RESUME_CHARS


def test_rejects_too_many_resumes():
    rows = [{"candidate_id": f"c{i}", "text": "x"} for i in range(MAX_RESUMES + 1)]
    with pytest.raises(InvalidInputError) as caught:
        validate_resumes(rows)
    assert caught.value.field == "root"
