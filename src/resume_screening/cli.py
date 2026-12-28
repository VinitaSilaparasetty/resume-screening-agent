"""Screen a pool of resumes from JSON files and write the ranking to stdout.

Runs with the offline `KeywordAssessor` so it works with no API key. Swap in
`LlmAssessor` with a real client for model-backed screening.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from resume_screening.assessor import KeywordAssessor
from resume_screening.models import Criterion, JobSpec, Resume, ScreeningResult
from resume_screening.pipeline import screen_pool

PERCENT = 100


def _criterion(raw: dict[str, Any]) -> Criterion:
    """Build a criterion from one JSON object, with sensible defaults."""
    return Criterion(
        name=str(raw["name"]),
        weight=float(raw["weight"]),
        required=bool(raw.get("required", False)),
        keywords=tuple(str(term) for term in raw.get("keywords", ())),
    )


def load_job(path: Path) -> JobSpec:
    """Read a job spec from a JSON file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return JobSpec(title=str(raw["title"]), criteria=tuple(_criterion(c) for c in raw["criteria"]))


def load_resumes(path: Path) -> list[Resume]:
    """Read a list of resumes from a JSON file."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [
        Resume(
            candidate_id=str(row["candidate_id"]),
            text=str(row["text"]),
            candidate_name=str(row.get("candidate_name", "")),
        )
        for row in rows
    ]


def format_report(ranking: list[ScreeningResult]) -> str:
    """Render the ranking as plain text, best candidate first."""
    lines: list[str] = []
    for place, candidate in enumerate(ranking, start=1):
        flag = " (disqualified: a required criterion is unmet)" if candidate.disqualified else ""
        lines.append(f"{place}. {candidate.candidate_id}: {candidate.score * PERCENT:.0f}%{flag}")
        for item in candidate.assessments:
            lines.append(f"     {item.criterion.name}: {item.status.value}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Screen the resumes against the job and write the ranking to stdout."""
    parser = argparse.ArgumentParser(description="Screen resumes against a job spec.")
    parser.add_argument("job", type=Path, help="job spec JSON file")
    parser.add_argument("resumes", type=Path, help="resumes JSON file")
    args = parser.parse_args(argv)

    ranking = screen_pool(load_resumes(args.resumes), load_job(args.job), KeywordAssessor())
    sys.stdout.write(format_report(ranking))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
