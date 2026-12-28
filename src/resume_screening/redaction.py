"""First-layer fairness guardrail: mask identifying details before assessment.

The assessor must never see a candidate's name or contact details, because
those signals correlate with protected attributes and have no place in whether
someone meets a job requirement. This removes the ones that follow a fixed
pattern. It is a floor, not a trained redaction model: a free-text mention of,
say, a country of birth still needs human review before the text is trusted.
"""

from __future__ import annotations

import re

REDACTED = "[redacted]"

# A one or two letter token ("Jo", "Al") matches too much ordinary prose to
# mask safely, so names shorter than this are left for human review instead.
_MIN_NAME_TOKEN = 3

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
_URL = re.compile(r"https?://\S+")
# A run of digits with the usual phone punctuation. It over-matches long
# numbers on purpose: a masked order number is a smaller harm than a leaked one.
_PHONE = re.compile(r"\+?\d[\d\s().-]{7,}\d")


def _mask_names(text: str, names: tuple[str, ...]) -> str:
    """Mask each whole-word name token that is long enough to be safe."""
    masked = text
    for name in names:
        for token in name.split():
            if len(token) < _MIN_NAME_TOKEN:
                continue
            masked = re.sub(rf"\b{re.escape(token)}\b", REDACTED, masked, flags=re.IGNORECASE)
    return masked


def redact(text: str, names: tuple[str, ...] = ()) -> str:
    """Return `text` with emails, links, phone numbers and the given names masked.

    Args:
        text: The resume text.
        names: Candidate names to mask, each split into word tokens.
    """
    masked = _EMAIL.sub(REDACTED, text)
    masked = _URL.sub(REDACTED, masked)
    masked = _PHONE.sub(REDACTED, masked)
    return _mask_names(masked, names)
