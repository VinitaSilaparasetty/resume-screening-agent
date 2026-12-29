"""Build the configured assessor, defaulting to offline and never to a paid API."""

from __future__ import annotations

from resume_screening.assessor import Assessor, FallbackAssessor, KeywordAssessor, LlmAssessor
from resume_screening.config import Settings
from resume_screening.llm.ollama import OllamaChatClient, Transport

KEYWORD = "keyword"
OLLAMA = "ollama"


def build_assessor(settings: Settings, transport: Transport | None = None) -> Assessor:
    """Return the assessor named by settings.provider.

    "keyword" is the offline, deterministic path. "ollama" screens with a local
    model and falls back to the keyword path when the model is unreachable. No
    provider here reaches a paid API, and an unknown name is refused rather than
    guessed.

    Args:
        settings: Runtime settings, including the provider name and model.
        transport: An optional transport for the Ollama client, injected by tests.
    """
    if settings.provider == KEYWORD:
        return KeywordAssessor()
    if settings.provider == OLLAMA:
        client = OllamaChatClient(
            base_url=settings.ollama_base_url,
            model=settings.model,
            timeout=settings.request_timeout,
            max_attempts=settings.max_attempts,
            backoff_seconds=settings.backoff_seconds,
            transport=transport,
        )
        return FallbackAssessor(LlmAssessor(client), KeywordAssessor())
    raise ValueError(f"unknown provider {settings.provider!r}; use 'keyword' or 'ollama'")
