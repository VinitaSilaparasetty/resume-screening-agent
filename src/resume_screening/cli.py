"""Screen a pool of resumes from JSON files and write the ranking to stdout.

Input is validated before anything runs, so a malformed file is reported
clearly rather than crashing part-way. The default provider is the offline
keyword assessor, which needs no network and is deterministic; pass
--provider ollama (or set SCREENING_PROVIDER) for model-backed screening, which
falls back to the keyword path when the model is unreachable. Every run is
written to the SQLite audit trail.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from resume_screening.audit import AuditStore
from resume_screening.config import load_settings
from resume_screening.factory import build_assessor
from resume_screening.logging_setup import configure_logging
from resume_screening.models import JobSpec, Resume, ScreeningResult
from resume_screening.service import screen_and_record
from resume_screening.validation import InvalidInputError, validate_job, validate_resumes

PERCENT = 100
INPUT_ERROR = 2


def format_report(ranking: list[ScreeningResult]) -> str:
    """Render the ranking as plain text, best candidate first."""
    lines: list[str] = []
    for place, candidate in enumerate(ranking, start=1):
        flag = " (disqualified: a required criterion is unmet)" if candidate.disqualified else ""
        lines.append(f"{place}. {candidate.candidate_id}: {candidate.score * PERCENT:.0f}%{flag}")
        for item in candidate.assessments:
            lines.append(f"     {item.criterion.name}: {item.status.value}")
    return "\n".join(lines) + "\n"


def _resolve_provider(chosen: str | None, env: Mapping[str, str]) -> str:
    """Pick the provider: the flag, else SCREENING_PROVIDER, else offline keyword."""
    if chosen:
        return chosen
    return env.get("SCREENING_PROVIDER", "keyword")


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    """Define and read the command-line arguments."""
    parser = argparse.ArgumentParser(description="Screen resumes against a job spec.")
    parser.add_argument("job", type=Path, help="job spec JSON file")
    parser.add_argument("resumes", type=Path, help="resumes JSON file")
    parser.add_argument(
        "--provider",
        choices=["keyword", "ollama"],
        default=None,
        help="assessor to use; defaults to SCREENING_PROVIDER or keyword",
    )
    parser.add_argument("--audit", type=Path, default=None, help="SQLite audit file to write to")
    parser.add_argument("--log-level", default="WARNING", help="logging level, e.g. INFO")
    return parser.parse_args(argv)


def _load_inputs(args: argparse.Namespace) -> tuple[JobSpec, list[Resume]]:
    """Read and validate both input files, raising on anything malformed."""
    job = validate_job(json.loads(args.job.read_text(encoding="utf-8")))
    resumes = validate_resumes(json.loads(args.resumes.read_text(encoding="utf-8")))
    return job, resumes


def main(argv: list[str] | None = None) -> int:
    """Screen the resumes against the job and write the ranking to stdout."""
    args = _parse_args(argv)
    configure_logging(level=args.log_level, stream=sys.stderr)
    try:
        job, resumes = _load_inputs(args)
    except (InvalidInputError, json.JSONDecodeError) as error:
        sys.stderr.write(f"input error: {error}\n")
        return INPUT_ERROR
    except OSError as error:
        sys.stderr.write(f"cannot read input: {error}\n")
        return INPUT_ERROR

    base = load_settings()
    provider = _resolve_provider(args.provider, os.environ)
    audit_path = str(args.audit) if args.audit else base.audit_path
    settings = replace(base, provider=provider, audit_path=audit_path)

    ranking = screen_and_record(resumes, job, build_assessor(settings), AuditStore(audit_path))
    sys.stdout.write(format_report(ranking))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
