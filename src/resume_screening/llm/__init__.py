"""Language-model adapters behind the ChatClient interface."""

from resume_screening.llm.errors import LlmError, LlmTimeoutError, LlmUnavailableError
from resume_screening.llm.ollama import OllamaChatClient

__all__ = ["LlmError", "LlmTimeoutError", "LlmUnavailableError", "OllamaChatClient"]
