from resume_screening.assessor import KeywordAssessor
from resume_screening.models import Criterion, JobSpec, Resume
from resume_screening.pipeline import screen, screen_pool

JOB = JobSpec(
    title="ML Engineer",
    criteria=(
        Criterion(name="python", weight=2, keywords=("python",)),
        Criterion(name="rag", weight=1, keywords=("rag",), required=True),
    ),
)


def test_ranks_stronger_candidate_first():
    strong = Resume("c1", "Python and RAG pipelines in production.")
    weak = Resume("c2", "Some Python scripting.")
    ranking = screen_pool([weak, strong], JOB, KeywordAssessor())
    assert [candidate.candidate_id for candidate in ranking] == ["c1", "c2"]


def test_missing_required_criterion_disqualifies():
    out = screen(Resume("c3", "Python only."), JOB, KeywordAssessor())
    assert out.disqualified


def test_name_does_not_change_the_score():
    with_name = screen(
        Resume("c4", "Priya builds Python RAG systems.", "Priya"), JOB, KeywordAssessor()
    )
    without_name = screen(Resume("c4", "builds Python RAG systems."), JOB, KeywordAssessor())
    assert with_name.score == without_name.score
