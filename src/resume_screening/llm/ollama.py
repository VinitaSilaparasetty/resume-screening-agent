"""A provider-agnostic chat client with a local Ollama reference transport.

OllamaChatClient speaks the ChatClient interface the assessor expects. It owns
the resilience a model call needs: a per-call timeout, a bounded number of
attempts and an exponential backoff between them. When every attempt fails it
raises LlmUnavailableError, which the fallback assessor turns into a keyword
screen. The transport is injected, so another provider is a new transport and
the tests need no network.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from time import sleep as _default_sleep
from typing import Any, Protocol
from urllib.parse import urlsplit

from resume_screening.llm.errors import LlmError, LlmTimeoutError, LlmUnavailableError

GENERATE_PATH = "/api/generate"
BACKOFF_FACTOR = 2
_ALLOWED_SCHEMES = {"http", "https"}


class Transport(Protocol):
    """Sends one JSON request and returns the decoded JSON response."""

    def post_json(self, url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        """POST `payload` as JSON to `url` and return the parsed response body."""


class UrllibTransport:
    """The default transport: a POST over the standard library's urllib."""

    def post_json(self, url: str, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
        """POST the payload and decode the JSON reply, mapping failures to LlmError."""
        if urlsplit(url).scheme not in _ALLOWED_SCHEMES:
            raise LlmUnavailableError(f"refusing a non-http(s) model URL: {url!r}")
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(  # noqa: S310
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310
                decoded = json.loads(response.read())
        except TimeoutError as error:
            raise LlmTimeoutError(f"model call timed out after {timeout}s") from error
        except OSError as error:
            raise LlmUnavailableError(f"model call failed: {error}") from error
        except json.JSONDecodeError as error:
            raise LlmUnavailableError("model returned a non-JSON response") from error
        if not isinstance(decoded, dict):
            raise LlmUnavailableError("model response was not a JSON object")
        return decoded


class OllamaChatClient:
    """Calls a local Ollama server's generate endpoint as a ChatClient."""

    def __init__(
        self,
        *,
        base_url: str,
        model: str,
        timeout: float,
        max_attempts: int,
        backoff_seconds: float,
        transport: Transport | None = None,
        sleep: Callable[[float], None] = _default_sleep,
    ) -> None:
        """Store the endpoint and the resilience budget applied to each call."""
        self.model = model
        self._url = base_url.rstrip("/") + GENERATE_PATH
        self._timeout = timeout
        self._max_attempts = max(1, max_attempts)
        self._backoff = backoff_seconds
        self._transport = transport or UrllibTransport()
        self._sleep = sleep

    def complete(self, prompt: str) -> str:
        """Return the model's reply, retrying transient failures with backoff.

        Raises:
            LlmUnavailableError: when every attempt fails.
        """
        last_error: LlmError | None = None
        for attempt in range(self._max_attempts):
            if attempt:
                self._sleep(self._backoff * BACKOFF_FACTOR ** (attempt - 1))
            try:
                return self._ask(prompt)
            except LlmError as error:
                last_error = error
        raise LlmUnavailableError(
            f"model unavailable after {self._max_attempts} attempts"
        ) from last_error

    def _ask(self, prompt: str) -> str:
        """Make one model call and return its text, or raise LlmError."""
        payload: dict[str, Any] = {"model": self.model, "prompt": prompt, "stream": False}
        body = self._transport.post_json(self._url, payload, self._timeout)
        reply = body.get("response")
        if not isinstance(reply, str):
            raise LlmUnavailableError("model response had no text")
        return reply
