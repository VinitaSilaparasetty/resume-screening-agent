"""Check the evaluation arithmetic against the hand-written case tables.

The expected values come from tests/cases/*.csv, worked out by hand. This test
only types them up, so a bug in metrics.py cannot hide behind a test that shares
its assumptions.
"""

import pytest
from cases_loader import as_list, case_ids, load_cases

from eval.metrics import max_drift, pairwise_agreement, ratio, top_choice_correct

RATIO_CASES = load_cases("ratio")
DRIFT_CASES = load_cases("drift")
RANK_CASES = load_cases("rank_agreement")


@pytest.mark.parametrize("row", RATIO_CASES, ids=case_ids(RATIO_CASES))
def test_ratio(row):
    share = ratio(int(row["hits"]), int(row["total"]))
    assert share == pytest.approx(float(row["expected"])), row["why"]


@pytest.mark.parametrize("row", DRIFT_CASES, ids=case_ids(DRIFT_CASES))
def test_max_drift(row):
    scores = [float(value) for value in as_list(row["scores"])]
    assert max_drift(scores) == pytest.approx(float(row["expected"])), row["why"]


@pytest.mark.parametrize("row", RANK_CASES, ids=case_ids(RANK_CASES))
def test_pairwise_agreement(row):
    agreement = pairwise_agreement(as_list(row["gold"]), as_list(row["predicted"]))
    assert agreement == pytest.approx(float(row["expected"])), row["why"]


def test_top_choice_correct_when_first_matches():
    assert top_choice_correct(["a", "b", "c"], ["a", "c", "b"]) is True


def test_top_choice_correct_when_first_differs():
    assert top_choice_correct(["a", "b"], ["b", "a"]) is False
