"""Scoring against a truth table, with no network."""
import shutil
from pathlib import Path

from decisions_qualify.derive import derive
from decisions_qualify.icp import Entry, Icp
from decisions_qualify.score import score, truth_decision

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"


def test_score_fixture(tmp_path):
    run = tmp_path / "run"
    shutil.copytree(FIX / "mini_run", run)
    derive(run, ROOT / "criteria" / "library.yaml")
    res = score(run, FIX / "mini_truth.csv")
    assert set(res["criteria"]) == {"hq_country", "employee_band", "hiring_sales_now", "raised_since",
                                    "states_soc2", "public_pricing", "hiring_ai_ml_now"}
    o = res["overall"]
    assert o["cells"] == 28
    assert o["asserted"] == o["correct"] + o["wrong"]
    assert o["with_truth"] == o["asserted"] + o["abstained"]
    assert set(o["by_band"]) <= {"thin", "medium", "rich"}
    assert (run / "accuracy.md").exists() and (run / "accuracy_cells.csv").exists()
    d = res["decisions"]
    assert d["companies"] == 4 and d["fit"] + d["review"] + d["dropped"] == d["verifiable"]


def _icp():
    return Icp(name="t", floor=0.8, params={}, state={}, use_after_date=True, location=None,
               gates=[Entry("gate", "hq_country", "hq_country", accept=["united_states"]),
                      Entry("gate", "employee_band", "employee_band", accept=["51_200", "201_1000", "1001_plus"])],
               triggers=[Entry("trigger", "hiring_sales_now", "hiring_sales_now"), Entry("trigger", "raised_since", "raised_since")],
               soft=[])


def test_truth_decision_three_valued():
    icp = _icp()
    assert truth_decision(icp, {"hq_country": "united_states", "employee_band": "51_200", "hiring_sales_now": "no", "raised_since": "yes"}) == "fit"
    assert truth_decision(icp, {"hq_country": "canada", "employee_band": "", "hiring_sales_now": "", "raised_since": ""}) == "not_fit"
    assert truth_decision(icp, {"hq_country": "united_states", "employee_band": "201_1000", "hiring_sales_now": "no", "raised_since": "no"}) == "not_fit"
    assert truth_decision(icp, {"hq_country": "united_states", "employee_band": "", "hiring_sales_now": "yes", "raised_since": "no"}) == "unverifiable"
    assert truth_decision(icp, {"hq_country": "united_states", "employee_band": "1_50", "hiring_sales_now": "", "raised_since": ""}) == "not_fit"
