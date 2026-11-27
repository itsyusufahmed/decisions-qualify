"""Score a derived run against a truth table. Offline.

truth.csv columns: domain, criterion (the ICP question id), truth, truth_url, as_of
  truth vocabulary: a gate's option key (united_states, 51_200, yes, no ...), yes/no for triggers and
  two-level soft criteria, or empty when the fact could not be established (left out of every rate).

Per criterion: asserted (a confident answer at the floor), correct, wrong, abstained (unknown, below the floor,
or a refusal), accuracy on asserted answers, coverage, and wrong-at-0.9. Split by any passthrough column named band.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from .engine import host_of
from .icp import icp_from_dict


def predicted(detail: dict, floor: float) -> tuple[str, float | None]:
    """A confident answer at the floor, or 'unknown'. Returns (answer, p)."""
    role = detail["role"]
    ans = detail.get("answer")
    if not ans or ans.get("type") == "refusal":
        return "unknown", None
    if role == "gate":
        probs = ans.get("probabilities") or {}
        choice = ans.get("choice")
        p = probs.get(choice)
        if choice == "unknown" or p is None or p < floor:
            return "unknown", p
        return choice, p
    if role == "trigger" and ans.get("type") == "choice":
        probs = ans.get("probabilities") or {}
        choice = ans.get("choice")
        p = probs.get(choice)
        if choice == "unknown" or p is None or p < floor:
            return "unknown", p
        return choice, p
    if role == "trigger":
        p = float(ans["noul"])
        if p >= floor:
            return "yes", p
        if p <= 1 - floor:
            return "no", 1 - p
        return "unknown", max(p, 1 - p)
    if ans.get("type") == "noul":
        p = float(ans["noul"])
        if p >= floor:
            return "yes", p
        if p <= 1 - floor:
            return "no", 1 - p
        return "unknown", max(p, 1 - p)
    if ans.get("type") == "choice":
        probs = ans.get("probabilities") or {}
        choice = ans.get("choice")
        p = probs.get(choice)
        if choice == "unknown" or p is None or p < floor:
            return "unknown", p
        return choice, p
    probs = ans.get("probabilities") or {}
    if len(probs) == 2:
        p1 = float(probs.get("1", 0))
        if p1 >= floor:
            return "yes", p1
        if p1 <= 1 - floor:
            return "no", 1 - p1
        return "unknown", max(p1, 1 - p1)
    top = max(probs, key=probs.get) if probs else None
    if top is None or probs[top] < floor:
        return "unknown", probs.get(top) if top else None
    return f"l{top}", probs[top]


def score(run_dir: str | Path, truth_csv: str | Path, out_name: str = "accuracy") -> dict:
    rd = Path(run_dir)
    manifest = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    icp = icp_from_dict(manifest["icp"])
    floor = icp.floor
    truth: dict[tuple[str, str], dict] = {}
    with open(truth_csv, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            truth[(r["domain"].lower(), r["criterion"])] = r
    cells: list[dict] = []
    for line in (rd / "decisions.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        dom = host_of(d["website"])
        band = (d.get("passthrough") or {}).get("band", "")
        for qid, det in d["detail"].items():
            t = truth.get((dom, qid))
            if t is None:
                continue
            pred, p = predicted(det, floor)
            tv = (t.get("truth") or "").strip()
            cells.append({"domain": dom, "band": band, "criterion": qid, "truth": tv, "predicted": pred,
                          "p": round(p, 4) if p is not None else "", "truth_url": t.get("truth_url", ""),
                          "as_of": t.get("as_of", ""), "citations": "|".join(d["citations"]),
                          "outcome": _outcome(tv, pred)})
    per: dict = {}
    for key in sorted({c["criterion"] for c in cells}):
        per[key] = _tally([c for c in cells if c["criterion"] == key])
        per[key]["by_band"] = {b: _tally([c for c in cells if c["criterion"] == key and c["band"] == b])
                               for b in sorted({c["band"] for c in cells if c["band"]})}
    overall = _tally(cells)
    overall["by_band"] = {b: _tally([c for c in cells if c["band"] == b]) for b in sorted({c["band"] for c in cells if c["band"]})}
    result = {"floor": floor, "criteria": per, "overall": overall,
              "decisions": decision_truth(rd, icp, truth)}
    (rd / f"{out_name}.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    with open(rd / f"{out_name}_cells.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cells[0].keys()) if cells else ["domain"])
        w.writeheader()
        w.writerows(cells)
    (rd / f"{out_name}.md").write_text(render_accuracy(result), encoding="utf-8")
    return result


def truth_decision(icp, truth_of: dict[str, str]) -> str:
    """The decision the ICP's rules give on the truth table: fit, not_fit, or unverifiable (a deciding fact is missing)."""
    from .icp import gate_accept_keys  # noqa: F401  (kept local: only the accept lists are needed here)
    gate_fail = gate_unknown = False
    for e in icp.gates:
        t = truth_of.get(e.id, "")
        acc = e.accept or ["yes"]
        if t == "":
            gate_unknown = True
        elif t not in acc:
            gate_fail = True
    if gate_fail:
        return "not_fit"
    if icp.triggers:
        vals = [truth_of.get(e.id, "") for e in icp.triggers]
        if "yes" in vals:
            trig = "yes"
        elif all(v == "no" for v in vals):
            trig = "no"
        else:
            trig = ""
        if trig == "no":
            return "not_fit"
        if trig == "" or gate_unknown:
            return "unverifiable"
        return "fit"
    return "unverifiable" if gate_unknown else "fit"


def decision_truth(rd: Path, icp, truth: dict) -> dict:
    """Run decisions against the truth-table decision: precision on fit, fit wrongly dropped, review share."""
    rows = []
    for line in (rd / "decisions.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        dom = host_of(d["website"])
        tof = {e.id: (truth.get((dom, e.id)) or {}).get("truth", "") for e in icp.entries}
        rows.append({"domain": dom, "decision": d["decision"], "reason": d["reason"], "truth_decision": truth_decision(icp, tof)})
    ver = [r for r in rows if r["truth_decision"] != "unverifiable"]
    fit = [r for r in ver if r["decision"] == "fit"]
    dropped = [r for r in ver if r["decision"] == "dropped"]
    review = [r for r in ver if r["decision"] == "review"]
    true_fit = [r for r in ver if r["truth_decision"] == "fit"]
    out = {
        "companies": len(rows), "verifiable": len(ver), "unverifiable": len(rows) - len(ver),
        "truth_fit": len(true_fit), "truth_not_fit": len(ver) - len(true_fit),
        "fit": len(fit), "fit_correct": sum(1 for r in fit if r["truth_decision"] == "fit"),
        "dropped": len(dropped), "dropped_correct": sum(1 for r in dropped if r["truth_decision"] == "not_fit"),
        "dropped_but_truth_fit": sum(1 for r in dropped if r["truth_decision"] == "fit"),
        "review": len(review), "review_truth_fit": sum(1 for r in review if r["truth_decision"] == "fit"),
        "true_fit_found": sum(1 for r in true_fit if r["decision"] == "fit"),
        "true_fit_dropped": sum(1 for r in true_fit if r["decision"] == "dropped"),
        "true_fit_in_review": sum(1 for r in true_fit if r["decision"] == "review"),
        "rows": rows,
    }
    out["precision_on_fit"] = round(out["fit_correct"] / len(fit), 3) if fit else None
    out["precision_on_dropped"] = round(out["dropped_correct"] / len(dropped), 3) if dropped else None
    out["auto_decided_accuracy"] = round((out["fit_correct"] + out["dropped_correct"]) / (len(fit) + len(dropped)), 3) if (fit or dropped) else None
    out["recall_of_true_fit_auto"] = round(out["true_fit_found"] / len(true_fit), 3) if true_fit else None
    return out


def _outcome(truth: str, pred: str) -> str:
    if truth == "":
        return "no_truth"
    if pred == "unknown":
        return "abstained"
    return "correct" if pred == truth else "wrong"


def _tally(cells: list[dict]) -> dict:
    known = [c for c in cells if c["truth"] != ""]
    asserted = [c for c in known if c["predicted"] != "unknown"]
    correct = sum(1 for c in asserted if c["outcome"] == "correct")
    wrong = len(asserted) - correct
    hi = [c for c in asserted if c["p"] != "" and float(c["p"]) >= 0.9]
    hi_wrong = sum(1 for c in hi if c["outcome"] == "wrong")
    n = len(known)
    return {"cells": len(cells), "with_truth": n, "asserted": len(asserted), "correct": correct, "wrong": wrong,
            "abstained": n - len(asserted),
            "accuracy_on_asserted": round(correct / len(asserted), 3) if asserted else None,
            "coverage": round(len(asserted) / n, 3) if n else None,
            "accuracy_over_all_with_truth": round(correct / n, 3) if n else None,
            "at_0_9": len(hi), "wrong_at_0_9": hi_wrong,
            "confident_on_no_truth": sum(1 for c in cells if c["truth"] == "" and c["predicted"] != "unknown")}


def render_accuracy(r: dict) -> str:
    L = [f"# Accuracy against the truth table (floor {r['floor']})", "",
         "Asserted = a confident answer at the floor. Accuracy is over asserted answers; coverage is the asserted share. "
         "Cells whose truth could not be established are left out of every rate and counted apart.", "",
         "| Criterion | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, t in r["criteria"].items():
        L.append(_row(f"`{k}`", t))
    L.append(_row("**All**", r["overall"]))
    L.append("")
    dt = r.get("decisions")
    if dt:
        L += ["Decisions against the truth table's own verdict (companies with a deciding fact missing are left out):", "",
              "| | Count |", "|---|---|",
              f"| Companies | {dt['companies']} ({dt['unverifiable']} unverifiable, left out) |",
              f"| Truth: fit / not fit | {dt['truth_fit']} / {dt['truth_not_fit']} |",
              f"| Run: fit, of which truly fit | {dt['fit']}, {dt['fit_correct']} (precision {_pct(dt['precision_on_fit'])}) |",
              f"| Run: dropped, of which truly not fit | {dt['dropped']}, {dt['dropped_correct']} (precision {_pct(dt['precision_on_dropped'])}) |",
              f"| Run: dropped but truly fit | {dt['dropped_but_truth_fit']} |",
              f"| Run: review, of which truly fit | {dt['review']}, {dt['review_truth_fit']} |",
              f"| Accuracy of auto-decided companies | {_pct(dt['auto_decided_accuracy'])} |",
              f"| True fits found automatically / dropped / sent to review | {dt['true_fit_found']} / {dt['true_fit_dropped']} / {dt['true_fit_in_review']} |", ""]
    bands = list(r["overall"]["by_band"].keys())
    if bands:
        L.append("By web-presence band (all criteria):")
        L.append("")
        L.append("| Band | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for b in bands:
            L.append(_row(b, r["overall"]["by_band"][b]))
        L.append("")
        L.append("Accuracy on asserted answers, per criterion and band:")
        L.append("")
        L.append("| Criterion | " + " | ".join(bands) + " |")
        L.append("|---|" + "---|" * len(bands))
        for k, t in r["criteria"].items():
            L.append(f"| `{k}` | " + " | ".join(_acc(t["by_band"].get(b)) for b in bands) + " |")
    return "\n".join(L) + "\n"


def _pct(x) -> str:
    return "-" if x is None else f"{x * 100:.1f}%"


def _acc(t: dict | None) -> str:
    if not t or t["accuracy_on_asserted"] is None:
        return "-"
    return f"{t['accuracy_on_asserted'] * 100:.0f}% ({t['correct']}/{t['asserted']})"


def _row(label: str, t: dict) -> str:
    acc = f"{t['accuracy_on_asserted'] * 100:.1f}%" if t["accuracy_on_asserted"] is not None else "-"
    cov = f"{t['coverage'] * 100:.1f}%" if t["coverage"] is not None else "-"
    return (f"| {label} | {t['with_truth']} | {t['asserted']} | {t['correct']} | {t['wrong']} | {t['abstained']} | "
            f"{acc} | {cov} | {t['wrong_at_0_9']} ({t['at_0_9']}) |")
