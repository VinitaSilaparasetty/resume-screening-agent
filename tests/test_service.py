from resume_screening.assessor import KeywordAssessor
from resume_screening.audit import AuditStore
from resume_screening.models import Criterion, JobSpec, Resume
from resume_screening.service import screen_and_record

JOB = JobSpec(
    title="ML Engineer",
    criteria=(
        Criterion(name="python", weight=2, keywords=("python",)),
        Criterion(name="rag", weight=1, keywords=("rag",), required=True),
    ),
)


def test_screen_and_record_ranks_and_persists_masked_text(tmp_path):
    store = AuditStore(str(tmp_path / "s.db"))
    resumes = [
        Resume("c1", "Priya does Python and RAG.", "Priya"),
        Resume("c2", "Only Python here."),
    ]
    ranking = screen_and_record(resumes, JOB, KeywordAssessor(), store)
    assert [candidate.candidate_id for candidate in ranking] == ["c1", "c2"]
    saved = store.for_candidate("c1")
    assert len(saved) == 1
    assert "Priya" not in saved[0].masked_resume
    assert saved[0].evidence[0].name == "python"


def test_disqualified_candidate_is_still_recorded(tmp_path):
    store = AuditStore(str(tmp_path / "dq.db"))
    screen_and_record([Resume("c3", "Python only, no retrieval.")], JOB, KeywordAssessor(), store)
    saved = store.for_candidate("c3")
    assert saved[0].disqualified is True
