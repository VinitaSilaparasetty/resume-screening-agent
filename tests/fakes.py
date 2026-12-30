"""Doubles for the LLM transport and chat client, shared across tests."""

from resume_screening.llm.errors import LlmUnavailableError


class RecordingSleep:
    """Stands in for time.sleep and keeps the waits it was asked for."""

    def __init__(self):
        self.waits = []

    def __call__(self, seconds):
        self.waits.append(seconds)


class AlwaysFailsTransport:
    """A transport that raises on every call and counts the attempts."""

    def __init__(self, error=None):
        self.error = error or LlmUnavailableError("ollama unreachable")
        self.calls = 0

    def post_json(self, url, payload, timeout):
        self.calls += 1
        raise self.error


class FailsThenReplies:
    """Fail the first `failures` calls, then return a canned Ollama body."""

    def __init__(self, failures, reply):
        self.failures = failures
        self.reply = reply
        self.calls = 0

    def post_json(self, url, payload, timeout):
        self.calls += 1
        if self.calls <= self.failures:
            raise LlmUnavailableError("transient")
        return {"response": self.reply}


class CannedTransport:
    """Return a fixed response body without any network call."""

    def __init__(self, body):
        self.body = body

    def post_json(self, url, payload, timeout):
        return self.body


class StubClient:
    """A ChatClient that always answers with the same reply."""

    def __init__(self, reply):
        self.reply = reply

    def complete(self, prompt):
        return self.reply
