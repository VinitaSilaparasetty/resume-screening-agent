"""Errors a language-model provider can raise, so callers catch one base type.

The fallback assessor catches LlmError and screens with the deterministic
keyword path, so a model failure stays out of a candidate's score.
"""

from __future__ import annotations


class LlmError(RuntimeError):
    """A language-model call could not produce a usable answer."""


class LlmTimeoutError(LlmError):
    """The model did not answer within the configured time budget."""


class LlmUnavailableError(LlmError):
    """The model could not be reached, or returned an unusable response."""
