import pytest
from cases_loader import as_list, case_ids, load_cases
from fakes import (
    AlwaysFailsTransport,
    CannedTransport,
    FailsThenReplies,
    RecordingSleep,
    StubClient,
)
from resume_screening.llm.errors import LlmUnavailableError
from resume_screening.llm.ollama import OllamaChatClient

from resume_screening.assessor import FallbackAssessor, KeywordAssessor, LlmAssessor
from resume_screening.models import Criterion, Status

BACKOFF_CASES = load_cases("backoff")


def _client(transport, *, max_attempts, base, sleep):
    return OllamaChatClient(
        base_url="http://127.0.0.1:11434",
        model="qwen2.5-coder:3b",
        timeout=1.0,
        max_attempts=max_attempts,
        backoff_seconds=base,
        transport=transport,
        sleep=sleep,
    )


@pytest.mark.parametrize("row", BACKOFF_CASES, ids=case_ids(BACKOFF_CASES))
def test_retry_backoff_schedule(row):
    sleep = RecordingSleep()
    transport = AlwaysFailsTransport()
    attempts = int(row["max_attempts"])
    client = _client(transport, max_attempts=attempts, base=float(row["base"]), sleep=sleep)
    with pytest.raises(LlmUnavailableError):
        client.complete("prompt")
    assert transport.calls == attempts
    assert sleep.waits == [float(wait) for wait in as_list(row["expected_sleeps"])]


def test_succeeds_after_transient_failures():
    sleep = RecordingSleep()
    transport = FailsThenReplies(failures=2, reply="MET\nEVIDENCE: led a RAG project")
    client = _client(transport, max_attempts=3, base=0.5, sleep=sleep)
    reply = client.complete("prompt")
    assert reply == "MET\nEVIDENCE: led a RAG project"
    assert transport.calls == 3
    assert sleep.waits == [0.5, 1.0]


def test_missing_response_field_is_unavailable():
    client = _client(
        CannedTransport({"unexpected": "shape"}), max_attempts=1, base=0.5, sleep=RecordingSleep()
    )
    with pytest.raises(LlmUnavailableError):
        client.complete("prompt")


def test_fallback_uses_keyword_when_primary_raises():
    class _BrokenAssessor:
        def assess(self, resume_text, criterion):
            raise LlmUnavailableError("ollama down")

    criterion = Criterion(name="python", weight=1, keywords=("python",))
    assessor = FallbackAssessor(_BrokenAssessor(), KeywordAssessor())
    out = assessor.assess("I use Python daily.", criterion)
    assert out.status is Status.MET


def test_fallback_passes_through_primary_on_success():
    criterion = Criterion(name="rag", weight=1)
    assessor = FallbackAssessor(
        LlmAssessor(StubClient("NOT_MET\nEVIDENCE: none")), KeywordAssessor()
    )
    out = assessor.assess("no match here", criterion)
    assert out.status is Status.NOT_MET
