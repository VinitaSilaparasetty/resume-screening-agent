import pytest
from cases_loader import as_list, case_ids, load_cases
from hypothesis import given
from hypothesis import strategies as st

from resume_screening.models import Assessment, Criterion, Status
from resume_screening.scoring import score

STATUS = {"met": Status.MET, "partial": Status.PARTIAL, "not_met": Status.NOT_MET}
CASES = load_cases("scoring")


def _assessments(statuses, weights):
    pairs = zip(as_list(statuses), as_list(weights), strict=True)
    return [
        Assessment(Criterion(name=f"c{index}", weight=float(weight)), STATUS[status], "")
        for index, (status, weight) in enumerate(pairs)
    ]


@pytest.mark.parametrize("row", CASES, ids=case_ids(CASES))
def test_score_matches_cases(row):
    got = score(_assessments(row["statuses"], row["weights"]))
    assert got == pytest.approx(float(row["expected"])), row["why"]


@given(
    statuses=st.lists(st.sampled_from(list(STATUS.values())), min_size=1, max_size=6),
    weights=st.lists(st.floats(min_value=0.1, max_value=10.0), min_size=1, max_size=6),
)
def test_score_stays_in_unit_range(statuses, weights):
    size = min(len(statuses), len(weights))
    items = [
        Assessment(Criterion(name=f"c{index}", weight=weights[index]), statuses[index], "")
        for index in range(size)
    ]
    assert 0.0 <= score(items) <= 1.0
