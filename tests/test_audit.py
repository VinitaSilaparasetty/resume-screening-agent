from resume_screening.audit import (
    AuditRecord,
    AuditStore,
    CriterionOutcome,
    record_from_result,
)
from resume_screening.models import Assessment, Criterion, ScreeningResult, Status


def _store(tmp_path, name="audit.db"):
    return AuditStore(str(tmp_path / name))


def test_record_and_read_back(tmp_path):
    store = _store(tmp_path)
    store.record(
        AuditRecord(
            screened_at="2026-12-29T00:00:00+00:00",
            candidate_id="c1",
            job_title="ML Engineer",
            masked_resume="[redacted] builds RAG pipelines",
            score=0.75,
            disqualified=False,
            evidence=(CriterionOutcome("Python", "met", "Python daily"),),
        )
    )
    saved = store.recent(limit=10)
    assert len(saved) == 1
    assert saved[0].candidate_id == "c1"
    assert saved[0].score == 0.75
    assert saved[0].masked_resume == "[redacted] builds RAG pipelines"
    assert saved[0].evidence[0].status == "met"


def test_for_candidate_filters_and_keeps_bool(tmp_path):
    store = _store(tmp_path, "filter.db")
    store.record(AuditRecord("t", "c1", "ML", "x", 1.0, False, ()))
    store.record(AuditRecord("t", "c2", "ML", "y", 0.0, True, ()))
    rows = store.for_candidate("c2")
    assert [row.candidate_id for row in rows] == ["c2"]
    assert rows[0].disqualified is True


def test_record_from_result_mirrors_the_verdict():
    verdict = ScreeningResult(
        candidate_id="c1",
        score=0.5,
        disqualified=False,
        assessments=(Assessment(Criterion("Python", 1), Status.MET, "Python line"),),
    )
    record = record_from_result(
        verdict,
        masked_resume="[redacted] Python",
        job_title="ML",
        clock=lambda: "2026-01-01T00:00:00+00:00",
    )
    assert record.screened_at == "2026-01-01T00:00:00+00:00"
    assert record.score == 0.5
    assert record.masked_resume == "[redacted] Python"
    assert record.evidence[0].status == "met"
