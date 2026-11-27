"""Tests for decisions_qualify.review: the stratified sheet and its scoring, on a synthetic run folder."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import pytest

from decisions_qualify.review import _allocate, add_subcommands, build_sheet, score_sheet, wilson

ICP = {
    "name": "t", "floor": 0.8,
    "gates": [{"role": "gate", "criterion": "hq_country", "id": "hq", "accept": ["us"]}],
    "triggers": [{"role": "trigger", "criterion": "hiring_sales_now", "id": "hiring"}],
    "soft": [{"role": "soft", "criterion": "states_soc2", "id": "soc2", "weight": 1.0}],
}
# 5 fit, 3 review, 4 dropped
PLAN = ["fit"] * 5 + ["review"] * 3 + ["dropped"] * 4


def _company(i: int, decision: str) -> dict:
    site = f"https://co{i}.com"
    hq = "ca" if decision == "dropped" else "us"
    p_hq = 0.95
    p_hire = {"fit": 0.9, "review": 0.5, "dropped": 0.1}[decision]
    return {
        "name": f"Co{i}", "website": site, "decision": decision,
        "reason": {"fit": "", "review": "unknown:hiring", "dropped": "gate:hq"}[decision],
        "detail": {
            "hq": {"role": "gate", "verdict": "fail" if hq == "ca" else "pass", "choice": hq, "p_choice": p_hq,
                   "p_accept": p_hq if hq == "us" else 0.05, "p_reject": 0.05 if hq == "us" else p_hq,
                   "answer": {"type": "choice", "choice": hq, "probabilities": {hq: p_hq, "unknown": 0.05}}},
            "hiring": {"role": "trigger", "verdict": "yes" if p_hire >= 0.8 else "no" if p_hire <= 0.2 else "unknown",
                       "p": p_hire, "answer": {"type": "noul", "noul": p_hire}},
            "soc2": {"role": "soft", "score": 0.95, "norm": 0.95, "p_top": 0.95,
                     "answer": {"type": "noul", "noul": 0.95}},
        },
        "citations": [f"https://news.example.org/co{i}", f"https://www.co{i}.com/about"],
        "passthrough": {"band": "thin"},
    }


@pytest.fixture()
def run(tmp_path: Path) -> Path:
    rd = tmp_path / "run"
    (rd / "raw").mkdir(parents=True)
    (rd / "manifest.json").write_text(json.dumps({"icp": ICP, "run_date": "2026-11-24"}))
    comps = [_company(i, d) for i, d in enumerate(PLAN)]
    with open(rd / "decisions.jsonl", "w") as f:
        for c in comps:
            f.write(json.dumps(c) + "\n")
    for name in ("fit", "review", "dropped"):
        with open(rd / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["name", "website", "decision", "confidence"])
            w.writeheader()
            for c in comps:
                if c["decision"] == name:
                    w.writerow({"name": c["name"], "website": c["website"], "decision": name, "confidence": 0.81})
    for i, c in enumerate(comps):
        slug = f"co{i}.com"
        for qid in ("hq", "hiring", "soc2"):
            urls = [f"https://third{k}.example.net/{qid}" for k in range(3)] + [f"https://www.co{i}.com/{qid}",
                                                                              f"https://jobs.co{i}.com/{qid}"]
            rec = {"company": {"name": c["name"], "website": c["website"], "band": "thin"}, "group": qid,
                   "request": {"questions": {qid: {"type": "x"}}}, "http_status": 200,
                   "response": {"answers": {}, "citations": [{"url": u, "title": "", "excerpts": []} for u in urls]}}
            (rd / "raw" / f"{slug}__{qid}.json").write_text(json.dumps(rec))
    return rd


def _read(p: Path) -> list[dict]:
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def test_wilson() -> None:
    lo, hi = wilson(8, 10)
    assert lo == pytest.approx(0.490, abs=1e-3)
    assert hi == pytest.approx(0.943, abs=1e-3)
    assert wilson(0, 0) == (0.0, 1.0)


def test_allocate() -> None:
    a = _allocate({"fit": 1000, "review": 100, "dropped": 8900}, 300)
    assert sum(a.values()) == 300 and a["review"] == 30 and a["fit"] == 30
    a = _allocate({"fit": 10, "review": 5, "dropped": 400}, 100)
    assert a == {"fit": 10, "review": 5, "dropped": 85}
    assert _allocate({"fit": 2, "review": 1, "dropped": 3}, 300) == {"fit": 2, "review": 1, "dropped": 3}


def test_sheet_shape_and_determinism(run: Path) -> None:
    p = build_sheet(run, n=9, seed=7)
    rows = _read(p)
    cols = list(rows[0].keys())
    assert cols == ["sample_id", "stratum", "name", "website", "decision", "reason", "confidence",
                    "hq", "hq_p", "hq_citations", "hq_human",
                    "hiring", "hiring_p", "hiring_citations", "hiring_human",
                    "soc2", "soc2_p", "soc2_citations", "soc2_human",
                    "decision_human", "notes", "all_citations"]
    assert len(rows) == 9
    assert {r["stratum"] for r in rows} == {"fit", "review", "dropped"}
    assert [r["sample_id"] for r in rows] == [str(i) for i in range(1, 10)]
    assert (run / "review_sheet_README.md").read_text().count("\n") >= 10
    first = p.read_text()
    build_sheet(run, n=9, seed=7)
    assert p.read_text() == first

    full = _read(build_sheet(run, n=100, seed=1))
    assert len(full) == 12
    by_site = {r["website"]: r for r in full}
    fit = next(r for r in full if r["decision"] == "fit")
    assert fit["hq"] == "us" and fit["hiring"] == "yes" and fit["hiring_p"] == "0.9" and fit["confidence"] == "0.81"
    drop = next(r for r in full if r["decision"] == "dropped")
    assert drop["hiring"] == "no" and float(drop["hiring_p"]) == pytest.approx(0.9)
    assert next(r for r in full if r["decision"] == "review")["hiring"] == "unknown"
    r0 = by_site["https://co0.com"]
    assert r0["hq_citations"].split("|") == ["https://www.co0.com/hq", "https://jobs.co0.com/hq",
                                             "https://third0.example.net/hq"]
    assert r0["all_citations"] == "https://news.example.org/co0|https://www.co0.com/about"


def test_score(run: Path) -> None:
    p = build_sheet(run, n=100, seed=1)
    rows = _read(p)
    fits = [r for r in rows if r["stratum"] == "fit"]
    drops = [r for r in rows if r["stratum"] == "dropped"]
    revs = [r for r in rows if r["stratum"] == "review"]
    for i, r in enumerate(fits):
        r["decision_human"] = "fit" if i < 4 else "dropped"
        r["hq_human"] = "us"
        r["hiring_human"] = "yes" if i < 3 else "no"
    for i, r in enumerate(drops[:3]):
        r["decision_human"] = "fit" if i == 0 else "dropped"
        r["hq_human"] = "ca" if i else "us"
    for i, r in enumerate(revs):
        r["decision_human"] = ["fit", "dropped", "unknown"][i]
        r["hiring_human"] = "yes"
    revs[2]["soc2_human"] = "unknown"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    res = score_sheet(p, run)
    assert (run / "review_scores.json").exists() and (run / "review_scores.md").exists()
    assert res["rows_checked"] == 11 and res["rows_not_checked"] == 1
    pf = res["precision_on_fit"]
    assert (pf["k"], pf["n"], pf["share"]) == (4, 5, 0.8)
    assert pf["ci95"] == pytest.approx(list(wilson(4, 5)), abs=1e-4)
    wd = res["fit_wrongly_dropped"]
    assert (wd["k"], wd["n"]) == (1, 3)
    assert (res["review_called_fit"]["k"], res["review_called_dropped"]["k"], res["review_called_fit"]["n"]) == (1, 1, 3)
    assert res["strata"]["fit"]["agree"] == 4 and res["strata"]["fit"]["disagree"] == 1
    d = res["strata"]["dropped"]
    assert (d["checked"], d["agree"], d["disagree"], d["not_checked"]) == (3, 2, 1, 1)

    crit = {c["id"]: c for c in res["criteria"]}
    assert (crit["hq"]["n"], crit["hq"]["correct"], crit["hq"]["wrong"]) == (8, 7, 1)
    # hiring: fits shown yes (3 yes-human right, 2 no-human wrong); reviews shown unknown -> abstained
    assert (crit["hiring"]["n"], crit["hiring"]["correct"], crit["hiring"]["wrong"], crit["hiring"]["abstained"]) == (8, 3, 2, 3)
    assert crit["hiring"]["accuracy_on_asserted"]["share"] == 0.6
    assert (crit["soc2"]["filled"], crit["soc2"]["human_unknown"], crit["soc2"]["n"]) == (1, 1, 0)
    # every asserted cell has p >= 0.9 here: hq 0.95 (8), hiring yes 0.9 (5)
    fh = res["floor_held"]
    assert (fh["at_floor"]["k"], fh["at_floor"]["n"]) == (10, 13)
    assert (fh["at_0.9"]["k"], fh["at_0.9"]["n"]) == (10, 13)

    w = res["weighted"]
    assert w["stratum_sizes"] == {"fit": 5, "review": 3, "dropped": 4}
    assert w["est_true_fits"] == {"fit": 4.0, "review": 1.0, "dropped": pytest.approx(1.3, abs=0.05)}
    assert w["share_of_true_fits_dropped"] == pytest.approx((4 / 3) / (4 + 1 + 4 / 3), abs=1e-3)
    assert "Precision on fit" in (run / "review_scores.md").read_text()


def test_subcommands(run: Path) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    add_subcommands(sub)
    a = ap.parse_args(["review-sheet", "--run", str(run), "--n", "6"])
    assert a.func(a) == 0 and len(_read(run / "review_sheet.csv")) == 6
    a = ap.parse_args(["review-score", "--run", str(run)])
    assert a.func(a) == 0
