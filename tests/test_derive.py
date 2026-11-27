"""Decisions from saved raw responses: the three-valued logic and the funnel, with no network."""
import json
import shutil
from pathlib import Path

from decisions_qualify.derive import derive, judge_gate, judge_trigger, soft_value
from decisions_qualify.icp import Entry, Icp

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures" / "mini_run"


def choice(probs):
    best = max(probs, key=probs.get)
    return {"type": "choice", "choice": best, "probabilities": probs}


def test_gate_sums_accepted_options():
    ans = choice({"51_200": 0.5, "201_1000": 0.45, "1_50": 0.03, "unknown": 0.02})
    verdict, chosen, p, p_acc, p_rej = judge_gate(ans, ["51_200", "201_1000", "1001_plus"], 0.8)
    assert verdict == "pass" and chosen == "51_200" and round(p_acc, 2) == 0.95
    verdict, *_ = judge_gate(choice({"united_kingdom": 0.9, "united_states": 0.05, "unknown": 0.05}), ["united_states"], 0.8)
    assert verdict == "fail"
    verdict, *_ = judge_gate(choice({"unknown": 0.7, "united_states": 0.3}), ["united_states"], 0.8)
    assert verdict == "unknown"
    assert judge_gate({"type": "refusal"}, ["yes"], 0.8)[0] == "unknown"
    assert judge_gate(None, ["yes"], 0.8)[0] == "unknown"


def test_trigger_three_values():
    assert judge_trigger({"type": "noul", "noul": 0.85}, 0.8) == ("yes", 0.85)
    assert judge_trigger({"type": "noul", "noul": 0.1}, 0.8) == ("no", 0.1)
    assert judge_trigger({"type": "noul", "noul": 0.5}, 0.8)[0] == "unknown"
    assert judge_trigger({"type": "refusal"}, 0.8) == ("unknown", None)
    assert judge_trigger(choice({"yes": 0.9, "no": 0.05, "unknown": 0.05}), 0.8)[0] == "yes"
    assert judge_trigger(choice({"unknown": 0.6, "no": 0.3, "yes": 0.1}), 0.8)[0] == "unknown"


def test_soft_value_types():
    score, norm, top = soft_value({"type": "score", "score": 1.7, "legend": {"0": "a", "1": "b", "2": "c"},
                                   "probabilities": {"0": 0.1, "1": 0.1, "2": 0.8}})
    assert (score, round(norm, 2), top) == (1.7, 0.85, 0.8)
    assert soft_value({"type": "noul", "noul": 0.3})[1] == 0.3
    assert soft_value({"type": "refusal"}) == (None, None, None)


def test_derive_fixture_run(tmp_path):
    run = tmp_path / "run"
    shutil.copytree(FIX, run)
    funnel = derive(run, ROOT / "criteria" / "library.yaml")
    assert funnel["companies_in"] == 4
    assert funnel["fit"] + funnel["review"] + funnel["dropped"] == 4
    assert funnel["requests_ok"] == 20
    assert funnel["cost_usd"] == 0.02
    for name in ("fit.csv", "review.csv", "dropped.csv", "decisions.jsonl", "funnel.md", "funnel.json"):
        assert (run / name).exists()
    rows = [json.loads(l) for l in (run / "decisions.jsonl").read_text().splitlines()]
    by = {r["website"]: r for r in rows}
    # a confident non-US headquarters drops the company at the first gate, whatever else is unknown
    assert by["https://askethos.com"]["decision"] == "dropped"
    assert by["https://askethos.com"]["reason"] == "gate:hq_country"
    head = (run / "fit.csv").read_text().splitlines()[0].split(",")
    assert head[:5] == ["name", "website", "decision", "reason", "confidence"]
    assert "hq_country_gate" in head and "raised_since_p" in head and head[-1] == "decision_ids"


def test_derive_floor_change_needs_no_network(tmp_path):
    run = tmp_path / "run"
    shutil.copytree(FIX, run)
    strict = derive(run, ROOT / "criteria" / "library.yaml", floor=0.95)
    loose = derive(run, ROOT / "criteria" / "library.yaml", floor=0.6)
    assert strict["review"] >= loose["review"]


def test_derive_reads_packed_raw(tmp_path):
    import tarfile
    run = tmp_path / "run"
    shutil.copytree(FIX, run)
    with tarfile.open(run / "raw.tar.gz", "w:gz") as tf:
        tf.add(run / "raw", arcname="raw")
    shutil.rmtree(run / "raw")
    funnel = derive(run, ROOT / "criteria" / "library.yaml")
    assert funnel["companies_in"] == 4


def test_derive_by_passthrough_column(tmp_path):
    run = tmp_path / "run"
    shutil.copytree(FIX, run)
    funnel = derive(run, ROOT / "criteria" / "library.yaml", by=["band"])
    rows = funnel["by"]["band"]
    assert sum(r["companies_in"] for r in rows) == 4
    assert all(r["fit"] + r["review"] + r["dropped"] == r["companies_in"] for r in rows)
    assert "Funnel by `band`" in (run / "funnel.md").read_text()
    import pytest
    with pytest.raises(SystemExit):
        derive(run, ROOT / "criteria" / "library.yaml", by=["no_such_column"])
