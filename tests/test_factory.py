import pytest
from fakes import AlwaysFailsTransport
from resume_screening.factory import build_assessor

from resume_screening.assessor import FallbackAssessor, KeywordAssessor
from resume_screening.config import Settings
from resume_screening.models import Criterion, Status

PYTHON = Criterion(name="python", weight=1, keywords=("python",))


def _settings(provider):
    return Settings(
        provider=provider,
        model="qwen2.5-coder:3b",
        ollama_base_url="http://127.0.0.1:11434",
        request_timeout=1.0,
        max_attempts=1,
        backoff_seconds=0.5,
        audit_path=":memory:",
    )


def test_keyword_provider_builds_keyword_assessor():
    assessor = build_assessor(_settings("keyword"))
    assert isinstance(assessor, KeywordAssessor)
    assert assessor.assess("I use Python daily.", PYTHON).status is Status.MET


def test_ollama_provider_falls_back_to_keyword_when_unreachable():
    assessor = build_assessor(_settings("ollama"), transport=AlwaysFailsTransport())
    assert isinstance(assessor, FallbackAssessor)
    assert assessor.assess("I use Python daily.", PYTHON).status is Status.MET


def test_unknown_provider_fails_loudly():
    with pytest.raises(ValueError, match="provider"):
        build_assessor(_settings("some-paid-cloud-model"))
