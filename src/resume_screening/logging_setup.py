"""Structured JSON logging: one object per line, for machine-readable logs.

Each record becomes a single JSON line with a UTC timestamp, level, logger name
and message. A caller adds structured fields by passing `extra={"fields": {..}}`,
which keeps the screening context (candidate, score, provider) queryable in a
log pipeline rather than buried in a formatted string.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import TextIO

FIELDS_KEY = "fields"


class JsonLogFormatter(logging.Formatter):
    """Render a log record as one JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        """Return the record as a JSON line, merging any structured fields."""
        payload: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if record.exc_info:
            payload["error"] = self.formatException(record.exc_info)
        fields = getattr(record, FIELDS_KEY, None)
        if isinstance(fields, dict):
            payload.update(fields)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str | int = "INFO", stream: TextIO | None = None) -> logging.Handler:
    """Install the JSON formatter on the root logger and return its handler.

    Any handlers already on the root logger are removed, so every line of output
    is one JSON object whatever a library set up before.
    """
    log_handler = logging.StreamHandler(stream)
    log_handler.setFormatter(JsonLogFormatter())
    root = logging.getLogger()
    for existing in list(root.handlers):
        root.removeHandler(existing)
    root.addHandler(log_handler)
    root.setLevel(level)
    return log_handler
