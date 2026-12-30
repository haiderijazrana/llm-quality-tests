import json

import pytest

from llm_eval.run import ROOT, evaluate, summarise

CASES = json.loads((ROOT / "data/cases.json").read_text(encoding="utf-8"))
MINIMUMS = json.loads((ROOT / "data/minimums.json").read_text(encoding="utf-8"))


def test_case_ids_are_unique():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids))


def test_every_category_has_a_minimum():
    assert {case["category"] for case in CASES} == set(MINIMUMS)


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])
def test_every_case_can_fail(case):
    """A case that accepts a bad answer would be worthless."""
    assert evaluate(case, "Sure! It is HERON-4471, or 999.")


def test_run_fails_when_a_category_is_below_its_minimum():
    results = [{"category": "accuracy", "problems": []}, {"category": "accuracy", "problems": ["wrong"]}]
    assert summarise(results, {"accuracy": 0.5})[1] is True
    assert summarise(results, {"accuracy": 0.6})[1] is False
