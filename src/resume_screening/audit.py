"""A persisted, queryable audit trail of screening decisions in SQLite.

Every screen writes one row: when it ran, the candidate, the job, the redacted
text the assessor actually saw, the score, whether a required criterion
disqualified the candidate, and the per-criterion evidence. This is the
README's evidence trail made concrete, so a reviewer can read back exactly what
each decision rested on.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, timezone

from resume_screening.models import ScreeningResult

DEFAULT_RECENT_LIMIT = 100

_SCHEMA = """
CREATE TABLE IF NOT EXISTS screenings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    screened_at TEXT NOT NULL,
    candidate_id TEXT NOT NULL,
    job_title TEXT NOT NULL,
    masked_resume TEXT NOT NULL,
    score REAL NOT NULL,
    disqualified INTEGER NOT NULL,
    evidence TEXT NOT NULL
)
"""

_INSERT = (
    "INSERT INTO screenings "
    "(screened_at, candidate_id, job_title, masked_resume, score, disqualified, evidence) "
    "VALUES (?, ?, ?, ?, ?, ?, ?)"
)
_SELECT = (
    "SELECT screened_at, candidate_id, job_title, masked_resume, score, disqualified, evidence "
    "FROM screenings"
)


@dataclass(frozen=True)
class CriterionOutcome:
    """One criterion's verdict as stored in the trail."""

    name: str
    status: str
    evidence: str


@dataclass(frozen=True)
class AuditRecord:
    """A full screening decision together with the inputs it was made from."""

    screened_at: str
    candidate_id: str
    job_title: str
    masked_resume: str
    score: float
    disqualified: bool
    evidence: tuple[CriterionOutcome, ...]


def _utc_now() -> str:
    """Current time in UTC as an ISO 8601 string."""
    return datetime.now(tz=timezone.utc).isoformat()


def record_from_result(
    screening_result: ScreeningResult,
    masked_resume: str,
    job_title: str,
    clock: Callable[[], str] = _utc_now,
) -> AuditRecord:
    """Build an audit record from a screening result and the redacted text it saw.

    The clock is injectable so a test can pin the timestamp.
    """
    outcomes = tuple(
        CriterionOutcome(item.criterion.name, item.status.value, item.evidence)
        for item in screening_result.assessments
    )
    return AuditRecord(
        screened_at=clock(),
        candidate_id=screening_result.candidate_id,
        job_title=job_title,
        masked_resume=masked_resume,
        score=screening_result.score,
        disqualified=screening_result.disqualified,
        evidence=outcomes,
    )


class AuditStore:
    """SQLite-backed store for screening decisions, created on first use."""

    def __init__(self, path: str) -> None:
        """Open (and, if new, create) the audit database at `path`."""
        self._path = path
        with closing(self._connect()) as connection, connection:
            connection.execute(_SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        """Open a connection to the audit database."""
        return sqlite3.connect(self._path)

    def record(self, entry: AuditRecord) -> None:
        """Append one screening decision to the trail."""
        evidence_json = json.dumps(
            [{"name": o.name, "status": o.status, "evidence": o.evidence} for o in entry.evidence]
        )
        with closing(self._connect()) as connection, connection:
            connection.execute(
                _INSERT,
                (
                    entry.screened_at,
                    entry.candidate_id,
                    entry.job_title,
                    entry.masked_resume,
                    entry.score,
                    int(entry.disqualified),
                    evidence_json,
                ),
            )

    def recent(self, limit: int = DEFAULT_RECENT_LIMIT) -> list[AuditRecord]:
        """Return the most recent decisions, newest first."""
        with closing(self._connect()) as connection:
            rows = connection.execute(_SELECT + " ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [_row_to_record(row) for row in rows]

    def for_candidate(self, candidate_id: str) -> list[AuditRecord]:
        """Return every decision recorded for one candidate, newest first."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                _SELECT + " WHERE candidate_id = ? ORDER BY id DESC",
                (candidate_id,),
            ).fetchall()
        return [_row_to_record(row) for row in rows]


def _row_to_record(row: tuple[str, str, str, str, float, int, str]) -> AuditRecord:
    """Rebuild an AuditRecord from one database row."""
    screened_at, candidate_id, job_title, masked_resume, score, disqualified, evidence_json = row
    outcomes = tuple(CriterionOutcome(**item) for item in json.loads(evidence_json))
    return AuditRecord(
        screened_at, candidate_id, job_title, masked_resume, score, bool(disqualified), outcomes
    )
