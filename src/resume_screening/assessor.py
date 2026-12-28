"""The agent step: judge a redacted resume against one criterion, with evidence.

Two implementations sit behind one interface. `KeywordAssessor` is deterministic
and needs no network, so the pipeline and its tests run offline. `LlmAssessor`
sends the work to a language model for real screening. Both must return a status
drawn only from the resume text, and both fall back to NOT_MET when the evidence
is absent or unreadable, so an unparseable answer can never inflate a score.
"""

from __future__ import annotations

from typing import Protocol

from resume_screening.models import Assessment, Criterion, Status

_EVIDENCE_TAG = "EVIDENCE:"
_STATUS_WORDS = {"met": Status.MET, "partial": Status.PARTIAL, "not_met": Status.NOT_MET}


class Assessor(Protocol):
    """Judges one criterion against a resume's already-redacted text."""

    def assess(self, resume_text: str, criterion: Criterion) -> Assessment:
        """Return the verdict on `criterion` for this resume."""


class ChatClient(Protocol):
    """A language model that answers a single prompt, supplied by the caller.

    Narrow on purpose, so any provider's client, or a fake in a test, fits
    without this package depending on one.
    """

    def complete(self, prompt: str) -> str:
        """Return the model's reply to `prompt`."""


def _match_count(resume_text: str, criterion: Criterion) -> int:
    """How many of the criterion's terms appear in the text, case-insensitively."""
    terms = criterion.keywords or (criterion.name,)
    haystack = resume_text.lower()
    return sum(term.lower() in haystack for term in terms)


def _first_line_with(resume_text: str, criterion: Criterion) -> str:
    """The first resume line mentioning a criterion term, as evidence."""
    terms = [term.lower() for term in (criterion.keywords or (criterion.name,))]
    for line in resume_text.splitlines():
        lowered = line.lower()
        if any(term in lowered for term in terms):
            return line.strip()
    return ""


class KeywordAssessor:
    """Deterministic baseline: status from how many criterion terms the text holds.

    All terms present is MET, some is PARTIAL, none is NOT_MET. It is a floor for
    offline runs and tests, not a substitute for the model: it cannot read a
    phrasing that avoids the terms.
    """

    def assess(self, resume_text: str, criterion: Criterion) -> Assessment:
        """Return the verdict on `criterion` from its terms in the text."""
        terms = criterion.keywords or (criterion.name,)
        matched = _match_count(resume_text, criterion)
        if matched == len(terms):
            status = Status.MET
        elif matched > 0:
            status = Status.PARTIAL
        else:
            status = Status.NOT_MET
        return Assessment(criterion, status, _first_line_with(resume_text, criterion))


def build_prompt(resume_text: str, criterion: Criterion) -> str:
    """The instruction for one criterion, with a fixed reply format and a quote."""
    return (
        "You screen a resume against one hiring criterion. Reply with exactly two "
        "lines. Line one is one of MET, PARTIAL or NOT_MET. Line two is "
        f"'{_EVIDENCE_TAG} <quote from the resume>', or '{_EVIDENCE_TAG} none' if "
        "the resume does not address it. Judge only from the resume.\n\n"
        f"Criterion: {criterion.name}\n\nResume:\n{resume_text}"
    )


def _parse(reply: str, criterion: Criterion) -> Assessment:
    """Read the model's two-line reply, defaulting to NOT_MET when unreadable."""
    lines = [line.strip() for line in reply.splitlines() if line.strip()]
    status = _STATUS_WORDS.get(lines[0].lower(), Status.NOT_MET) if lines else Status.NOT_MET
    evidence = ""
    for line in lines:
        if line.upper().startswith(_EVIDENCE_TAG):
            evidence = line[len(_EVIDENCE_TAG) :].strip()
    return Assessment(criterion, status, evidence)


class LlmAssessor:
    """Screens with a language model behind the `ChatClient` interface."""

    def __init__(self, client: ChatClient) -> None:
        """Store the client the verdicts are requested from."""
        self._client = client

    def assess(self, resume_text: str, criterion: Criterion) -> Assessment:
        """Ask the model for a verdict on `criterion`, parsed strictly."""
        reply = self._client.complete(build_prompt(resume_text, criterion))
        return _parse(reply, criterion)
