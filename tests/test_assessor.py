from resume_screening.assessor import KeywordAssessor, LlmAssessor
from resume_screening.models import Criterion, Status


def test_keyword_all_terms_present_is_met():
    criterion = Criterion(name="python", weight=1, keywords=("python", "pytest"))
    out = KeywordAssessor().assess("I use Python and pytest daily.", criterion)
    assert out.status is Status.MET


def test_keyword_some_terms_is_partial():
    criterion = Criterion(name="python", weight=1, keywords=("python", "kubernetes"))
    out = KeywordAssessor().assess("I use Python daily.", criterion)
    assert out.status is Status.PARTIAL


def test_keyword_no_terms_is_not_met():
    criterion = Criterion(name="rust", weight=1, keywords=("rust",))
    out = KeywordAssessor().assess("I use Python daily.", criterion)
    assert out.status is Status.NOT_MET


class _FakeClient:
    def __init__(self, reply):
        self._reply = reply

    def complete(self, prompt):
        return self._reply


def test_llm_parses_status_and_evidence():
    client = _FakeClient("MET\nEVIDENCE: led an agentic RAG project")
    out = LlmAssessor(client).assess("resume text", Criterion(name="rag", weight=1))
    assert out.status is Status.MET
    assert "agentic RAG" in out.evidence


def test_llm_unreadable_reply_defaults_to_not_met():
    out = LlmAssessor(_FakeClient("maybe?")).assess("resume text", Criterion(name="rag", weight=1))
    assert out.status is Status.NOT_MET
