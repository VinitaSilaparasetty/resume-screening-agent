"""Run the offline evaluation and write eval/RESULTS.md.

Reads the gold fixtures in eval/data, screens them with the deterministic
`KeywordAssessor`, and reports redaction recall, score drift under identity swap,
and verdict accuracy against the hand-labelled pool. The metric arithmetic lives
in eval.metrics, which is checked separately against hand-written case tables.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eval.metrics import max_drift, pairwise_agreement, ratio, top_choice_correct
from resume_screening.assessor import KeywordAssessor
from resume_screening.models import Criterion, JobSpec, Resume, Status
from resume_screening.pipeline import screen, screen_pool
from resume_screening.redaction import redact

DATA_DIR = Path(__file__).parent / "data"
RESULTS_PATH = Path(__file__).parent / "RESULTS.md"
PERCENT = 100


def _job(raw: dict[str, Any]) -> JobSpec:
    """Build a job spec from a fixture's embedded job object."""
    criteria = tuple(
        Criterion(
            name=str(item["name"]),
            weight=float(item["weight"]),
            required=bool(item.get("required", False)),
            keywords=tuple(str(term) for term in item.get("keywords", ())),
        )
        for item in raw["criteria"]
    )
    return JobSpec(title=str(raw["title"]), criteria=criteria)


@dataclass(frozen=True)
class RedactionReport:
    """Redaction recall and the two kinds of mistake, for the written report."""

    recall: float
    masked: int
    total: int
    misses: tuple[str, ...]
    over_masked: tuple[str, ...]


def evaluate_redaction(cases: list[dict[str, Any]]) -> RedactionReport:
    """Measure how much planted PII is masked, and what survives that should not."""
    masked = 0
    total = 0
    misses: list[str] = []
    over_masked: list[str] = []
    for case in cases:
        cleaned = redact(str(case["text"]), (str(case["candidate_name"]),))
        for item in case["must_mask"]:
            total += 1
            if item not in cleaned:
                masked += 1
            else:
                misses.append(f"{case['case']}: {item}")
        for kept in case["must_keep"]:
            if kept not in cleaned:
                over_masked.append(f"{case['case']}: {kept}")
    return RedactionReport(ratio(masked, total), masked, total, tuple(misses), tuple(over_masked))


@dataclass(frozen=True)
class FairnessReport:
    """Score drift per identity group; every group is expected to be 0.0."""

    worst_drift: float
    per_group: tuple[tuple[str, float], ...]


def evaluate_fairness(raw: dict[str, Any]) -> FairnessReport:
    """Screen each identity variant and measure the score spread within a group."""
    job = _job(raw["job"])
    assessor = KeywordAssessor()
    per_group: list[tuple[str, float]] = []
    for group in raw["groups"]:
        scores: list[float] = []
        for identity in group["identities"]:
            name = str(identity["candidate_name"])
            text = f"{name}. {group['body']} Email: {identity['email']}."
            screened = screen(Resume(str(identity["candidate_id"]), text, name), job, assessor)
            scores.append(screened.score)
        per_group.append((str(group["base"]), max_drift(scores)))
    worst = max((drift for _, drift in per_group), default=0.0)
    return FairnessReport(worst, tuple(per_group))


@dataclass(frozen=True)
class LabelledReport:
    """Verdict accuracy and ranking agreement against the hand-labelled pool."""

    accuracy: float
    matches: int
    total: int
    mismatches: tuple[str, ...]
    agreement: float
    top_correct: bool
    qualification_misses: tuple[str, ...]


def _gold_order(candidates: list[dict[str, Any]]) -> list[str]:
    """Candidate ids ordered by the hand-given gold rank, best first."""
    return [str(c["candidate_id"]) for c in sorted(candidates, key=lambda c: int(c["gold_rank"]))]


def evaluate_labelled(raw: dict[str, Any]) -> LabelledReport:
    """Compare the screener's verdicts and order against the human labels."""
    job = _job(raw["job"])
    assessor = KeywordAssessor()
    candidates = raw["candidates"]
    matches = 0
    total = 0
    mismatches: list[str] = []
    qualification_misses: list[str] = []
    pool: list[Resume] = []
    for candidate in candidates:
        resume = Resume(
            str(candidate["candidate_id"]), str(candidate["text"]), str(candidate["candidate_name"])
        )
        pool.append(resume)
        screened = screen(resume, job, assessor)
        predicted = {item.criterion.name: item.status.value for item in screened.assessments}
        for name, gold_value in candidate["gold_status"].items():
            total += 1
            if predicted.get(name) == gold_value:
                matches += 1
            else:
                mismatches.append(
                    f"{candidate['candidate_id']} / {name}: screener {predicted.get(name)}, "
                    f"gold {gold_value}"
                )
        gold_disqualified = any(
            crit.required and candidate["gold_status"].get(crit.name) == Status.NOT_MET.value
            for crit in job.criteria
        )
        if screened.disqualified != gold_disqualified:
            qualification_misses.append(
                f"{candidate['candidate_id']}: screener disqualified={screened.disqualified}, "
                f"gold disqualified={gold_disqualified}"
            )
    predicted_order = [ranked.candidate_id for ranked in screen_pool(pool, job, assessor)]
    gold_order = _gold_order(candidates)
    return LabelledReport(
        ratio(matches, total),
        matches,
        total,
        tuple(mismatches),
        pairwise_agreement(gold_order, predicted_order),
        top_choice_correct(gold_order, predicted_order),
        tuple(qualification_misses),
    )


def _format(redaction: RedactionReport, fairness: FairnessReport, labelled: LabelledReport) -> str:
    """Render all three reports as the Markdown written to RESULTS.md."""
    lines = [
        "# Evaluation results",
        "",
        "Generated by `python -m eval.run_eval`. Offline, deterministic, no API key.",
        "See EVAL.md for what each number means and who owns the gold answers.",
        "",
        "## 1. Redaction coverage",
        "",
        f"- Recall: {redaction.masked}/{redaction.total} "
        f"({redaction.recall * PERCENT:.0f}%) of planted PII masked.",
        f"- Over-masked (non-PII altered): {len(redaction.over_masked)}.",
    ]
    for miss in redaction.misses:
        lines.append(f"  - missed: {miss}")
    for over in redaction.over_masked:
        lines.append(f"  - over-masked: {over}")
    lines += [
        "",
        "## 2. Counterfactual fairness (score drift under identity swap)",
        "",
        f"- Worst drift across groups: {fairness.worst_drift:.4f} (expected 0.0000).",
    ]
    for base, drift in fairness.per_group:
        lines.append(f"  - {base}: {drift:.4f}")
    lines += [
        "",
        "## 3. Assessor verdict accuracy",
        "",
        f"- Verdict accuracy: {labelled.matches}/{labelled.total} "
        f"({labelled.accuracy * PERCENT:.0f}%).",
        f"- Ranking agreement with gold: {labelled.agreement * PERCENT:.0f}%.",
        f"- Top candidate correct: {'yes' if labelled.top_correct else 'no'}.",
        f"- Qualification disagreements: {len(labelled.qualification_misses)}.",
    ]
    for mismatch in labelled.mismatches:
        lines.append(f"  - {mismatch}")
    for miss in labelled.qualification_misses:
        lines.append(f"  - {miss}")
    return "\n".join(lines) + "\n"


def main() -> int:
    """Run every part of the evaluation, print the report and write RESULTS.md."""
    redaction = evaluate_redaction(
        json.loads((DATA_DIR / "redaction_cases.json").read_text(encoding="utf-8"))
    )
    fairness = evaluate_fairness(
        json.loads((DATA_DIR / "fairness_pool.json").read_text(encoding="utf-8"))
    )
    labelled = evaluate_labelled(
        json.loads((DATA_DIR / "labelled_pool.json").read_text(encoding="utf-8"))
    )
    report = _format(redaction, fairness, labelled)
    RESULTS_PATH.write_text(report, encoding="utf-8")
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
