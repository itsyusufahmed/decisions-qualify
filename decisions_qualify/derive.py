"""Turn saved raw responses into decisions. No network. Rerun after any rule change.

Three-valued logic, per company:
  gate      p_accept = sum of probabilities over accepted options; p_reject = sum over the other named options
            (unknown excluded). pass if p_accept >= floor, fail if p_reject >= floor, else undetermined.
  trigger   fires if noul >= floor, confidently absent if noul <= 1 - floor, else undetermined.
  soft      never routes; reported as the score and a 0-1 normalised value, weighted into soft_score.
  decision  any gate fails            -> dropped  (reason gate:<id>; a confident no beats an unknown elsewhere)
            every trigger absent      -> dropped  (reason no_trigger)
            all gates pass and a trigger fires (or no triggers) -> fit
            otherwise                 -> review   (reason names the undetermined criteria)
A refusal counts as undetermined.
"""

from __future__ import annotations

import csv
import json
import re
import statistics
from collections import Counter
from pathlib import Path

from .client import PRICE_PER_REQUEST_USD
from .icp import Entry, Icp, gate_accept_keys, icp_from_dict, load_library

FIXED_COLS = ["name", "website", "decision", "reason", "confidence"]
TAIL_COLS = ["soft_score", "citations", "requests", "input_tokens", "latency_s", "cost_usd", "decision_ids"]


def load_run(run_dir: str | Path) -> tuple[dict, dict[str, list[dict]]]:
    rd = Path(run_dir)
    manifest = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    by_company: dict[str, list[dict]] = {}
    records: list[dict] = []
    if (rd / "raw").is_dir():
        for p in sorted((rd / "raw").glob("*.json")):
            records.append(json.loads(p.read_text(encoding="utf-8")))
    elif (rd / "raw.tar.gz").exists():   # a run whose raw folder was packed to save space; derive reads it in place
        import tarfile
        with tarfile.open(rd / "raw.tar.gz", "r:gz") as tf:
            for m in sorted(tf.getmembers(), key=lambda m: m.name):
                if m.isfile() and m.name.endswith(".json") and not Path(m.name).name.startswith("._"):
                    records.append(json.loads(tf.extractfile(m).read().decode("utf-8")))
    else:
        raise SystemExit(f"{rd}: no raw/ folder and no raw.tar.gz")
    for rec in records:
        by_company.setdefault(rec["company"]["website"], []).append(rec)
    return manifest, by_company


def judge_gate(ans: dict | None, accept: list[str], floor: float) -> tuple[str, str, float | None, float, float]:
    """-> (verdict pass|fail|unknown, chosen option, p of chosen, p_accept, p_reject)"""
    if not ans or ans.get("type") != "choice":
        return "unknown", "refusal" if ans else "missing", None, 0.0, 0.0
    probs = ans.get("probabilities") or {}
    chosen = ans.get("choice")
    p_acc = sum(v for k, v in probs.items() if k in accept)
    p_rej = sum(v for k, v in probs.items() if k not in accept and k != "unknown")
    if p_acc >= floor:
        return "pass", chosen, probs.get(chosen), p_acc, p_rej
    if p_rej >= floor:
        return "fail", chosen, probs.get(chosen), p_acc, p_rej
    return "unknown", chosen, probs.get(chosen), p_acc, p_rej


def judge_trigger(ans: dict | None, floor: float, accept: list[str] | None = None) -> tuple[str, float | None]:
    """-> (yes|no|unknown, p of yes). A choice trigger fires when the accepted options together reach the floor."""
    if not ans or ans.get("type") == "refusal":
        return "unknown", None
    if ans.get("type") == "choice":
        probs = ans.get("probabilities") or {}
        acc = accept or ["yes"]
        p = sum(v for k, v in probs.items() if k in acc)
        p_rej = sum(v for k, v in probs.items() if k not in acc and k != "unknown")
        if p >= floor:
            return "yes", p
        if p_rej >= floor:
            return "no", p
        return "unknown", p
    if ans.get("type") != "noul":
        return "unknown", None
    p = float(ans["noul"])
    if p >= floor:
        return "yes", p
    if p <= 1 - floor:
        return "no", p
    return "unknown", p


def soft_value(ans: dict | None) -> tuple[float | None, float | None, float | None]:
    """-> (score, normalised 0-1, p of the top level). A soft noul or choice is normalised to the probability of yes."""
    if not ans or ans.get("type") == "refusal":
        return None, None, None
    if ans.get("type") == "noul":
        p = float(ans["noul"])
        return round(p, 4), p, max(p, 1 - p)
    if ans.get("type") == "choice":
        probs = ans.get("probabilities") or {}
        p = float(probs.get("yes", 0.0))
        return round(p, 4), p, probs.get(ans.get("choice"))
    probs = ans.get("probabilities") or {}
    n = len(ans.get("legend") or probs)
    score = float(ans["score"])
    norm = score / (n - 1) if n > 1 else None
    top = max(probs.values()) if probs else None
    return score, norm, top


def decide_company(records: list[dict], icp: Icp, lib: dict, floor: float) -> dict:
    company = records[0]["company"]
    answers: dict[str, dict | None] = {}
    citations: list[str] = []
    ok_requests = tokens = 0
    latencies: list[float] = []
    decision_ids: list[str] = []
    errors: list[str] = []
    for rec in records:
        resp = rec.get("response")
        if rec.get("http_status") != 200 or not resp:
            errors.append(f"{rec['group']}:HTTP{rec.get('http_status')}")
            continue
        ok_requests += 1
        tokens += int((resp.get("usage") or {}).get("input_tokens") or 0)
        latencies.append(float(rec.get("latency_s") or 0))
        decision_ids.append(resp.get("decision_id", ""))
        for qid, a in (resp.get("answers") or {}).items():
            answers[qid] = a
        for c in resp.get("citations") or []:
            u = c.get("url")
            if u and u not in citations:
                citations.append(u)
    row: dict = {"name": company["name"], "website": company["website"]}
    for k, v in company.items():
        if k not in ("name", "website"):
            row[k] = v
    detail: dict = {}
    failing: list[str] = []
    gate_unknown: list[str] = []
    gate_ps: list[float] = []
    for e in icp.gates:
        verdict, chosen, p, p_acc, p_rej = judge_gate(answers.get(e.id), gate_accept_keys(e, lib[e.criterion]), floor)
        row[e.id], row[f"{e.id}_p"], row[f"{e.id}_gate"] = chosen, _r(p), verdict
        detail[e.id] = {"role": "gate", "verdict": verdict, "choice": chosen, "p_choice": p, "p_accept": p_acc,
                        "p_reject": p_rej, "answer": answers.get(e.id)}
        if verdict == "fail":
            failing.append(e.id)
        elif verdict == "unknown":
            gate_unknown.append(e.id)
        else:
            gate_ps.append(p_acc)
    fired: list[tuple[str, float]] = []
    absent: list[float] = []
    trig_unknown: list[str] = []
    for e in icp.triggers:
        v, p = judge_trigger(answers.get(e.id), floor, gate_accept_keys(e, lib[e.criterion]) if lib[e.criterion]["kind"] != "predicate" else ["yes"])
        row[e.id], row[f"{e.id}_p"] = v, _r(p)
        detail[e.id] = {"role": "trigger", "verdict": v, "p": p, "answer": answers.get(e.id)}
        if v == "yes":
            fired.append((e.id, p))
        elif v == "no":
            absent.append(p)
        else:
            trig_unknown.append(e.id)
    wsum = 0.0
    wtot = 0.0
    for e in icp.soft:
        score, norm, top = soft_value(answers.get(e.id))
        row[e.id], row[f"{e.id}_p"] = _r(score), _r(top)
        detail[e.id] = {"role": "soft", "score": score, "norm": norm, "p_top": top, "answer": answers.get(e.id)}
        if norm is not None:
            wsum += e.weight * norm
            wtot += e.weight
    soft_score = round(wsum / wtot, 3) if wtot else None
    trigger_met = (not icp.triggers) or bool(fired)
    unknown = gate_unknown + ([] if trigger_met else trig_unknown)
    if errors and not answers:
        decision, reason, conf = "review", "error:" + ",".join(errors), None
    elif failing:
        decision, reason = "dropped", "gate:" + failing[0]
        conf = detail[failing[0]]["p_reject"]
    elif icp.triggers and not fired and len(absent) == len(icp.triggers):
        decision, reason = "dropped", "no_trigger"
        conf = 1.0
        for p in absent:
            conf *= (1 - p)
    elif not gate_unknown and trigger_met:
        decision, reason = "fit", ""
        conf = 1.0
        for p in gate_ps:
            conf *= p
        if fired:
            conf *= max(p for _, p in fired)
    else:
        decision, reason, conf = "review", "unknown:" + ",".join(unknown) + (";" + ",".join(errors) if errors else ""), None
    row.update(decision=decision, reason=reason, confidence=_r(conf), soft_score=soft_score,
               citations="|".join(citations), requests=ok_requests, input_tokens=tokens,
               latency_s=_r(sum(latencies)), cost_usd=round(ok_requests * PRICE_PER_REQUEST_USD, 4),
               decision_ids="|".join(decision_ids))
    return {"row": row, "detail": detail, "decision": decision, "reason": reason, "citations": citations,
            "errors": errors, "fired": [f for f, _ in fired], "failing": failing, "unknown": unknown}


def _r(x: float | None) -> float | str:
    return "" if x is None else round(float(x), 4)


def derive(run_dir: str | Path, library_path: str | None = None, floor: float | None = None,
           by: list[str] | None = None) -> dict:
    """Decisions, the three CSVs, decisions.jsonl and the funnel. `by` names passthrough columns of the companies CSV;
    the funnel is then also split by each column's values (one table per column, appended to funnel.md and funnel.json)."""
    rd = Path(run_dir)
    manifest, by_company = load_run(rd)
    icp = icp_from_dict(manifest["icp"])
    lib_path = Path(library_path) if library_path else Path(manifest["library_file"])
    if not lib_path.exists():   # a run made elsewhere: fall back to the library shipped with the package
        lib_path = Path(__file__).resolve().parent.parent / "criteria" / "library.yaml"
    lib = load_library(lib_path)
    floor = float(floor if floor is not None else icp.floor)
    results = [decide_company(recs, icp, lib, floor) for recs in by_company.values()]
    passthrough = [k for k in by_company[next(iter(by_company))][0]["company"] if k not in ("name", "website")] if by_company else []
    qcols: list[str] = []
    for e in icp.gates:
        qcols += [e.id, f"{e.id}_p", f"{e.id}_gate"]
    for e in icp.triggers + icp.soft:
        qcols += [e.id, f"{e.id}_p"]
    cols = FIXED_COLS + passthrough + qcols + TAIL_COLS
    for name in ("fit", "review", "dropped"):
        with open(rd / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            for r in results:
                if r["decision"] == name:
                    w.writerow(r["row"])
    with open(rd / "decisions.jsonl", "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps({"name": r["row"]["name"], "website": r["row"]["website"], "decision": r["decision"],
                                "reason": r["reason"], "detail": r["detail"], "citations": r["citations"],
                                "passthrough": {k: r["row"].get(k) for k in passthrough}}, ensure_ascii=False) + "\n")
    funnel = build_funnel(manifest, results, icp, floor)
    for col in by or []:
        if col not in passthrough:
            raise SystemExit(f"--by {col}: not a passthrough column of this run (have: {', '.join(passthrough) or 'none'})")
        funnel.setdefault("by", {})[col] = funnel_by(results, icp, col)
    (rd / "funnel.json").write_text(json.dumps(funnel, indent=1), encoding="utf-8")
    (rd / "funnel.md").write_text(render_funnel(funnel), encoding="utf-8")
    return funnel


def build_funnel(manifest: dict, results: list[dict], icp: Icp, floor: float) -> dict:
    n = len(results)
    dec = Counter(r["decision"] for r in results)
    gate_first = Counter(r["reason"].split(":", 1)[1] for r in results if r["reason"].startswith("gate:"))
    gate_any = Counter(g for r in results for g in r["failing"])
    gate_unknown = Counter(q for r in results for q in r["unknown"] if any(e.id == q for e in icp.gates))
    trig_unknown = Counter(q for r in results for q in r["unknown"] if any(e.id == q for e in icp.triggers))
    trig_fired = Counter(q for r in results for q in r["fired"])
    review_reasons = Counter(r["reason"] for r in results if r["decision"] == "review")
    reqs = sum(r["row"]["requests"] for r in results)
    lat = [float(r["row"]["latency_s"]) for r in results if r["row"]["latency_s"] != ""]
    cites = [len(r["citations"]) for r in results if r["row"]["requests"]]
    tokens = [r["row"]["input_tokens"] for r in results if r["row"]["requests"]]
    errors = sum(1 for r in results if r["errors"])
    auto = dec["fit"] + dec["dropped"]
    f: dict = {
        "icp": icp.name, "floor": floor, "run_date": manifest.get("run_date"),
        "companies_in": n, "requests_ok": reqs, "companies_with_request_errors": errors,
        "fit": dec["fit"], "review": dec["review"], "dropped": dec["dropped"],
        "auto_decided": auto, "auto_decided_share": round(auto / n, 3) if n else None,
        "dropped_at_gate_first_failing": dict(gate_first), "gate_failed_any": dict(gate_any),
        "dropped_no_trigger": sum(1 for r in results if r["reason"] == "no_trigger"),
        "gate_unknown": dict(gate_unknown), "trigger_unknown": dict(trig_unknown), "trigger_fired": dict(trig_fired),
        "review_reasons": dict(review_reasons.most_common()),
        "cost_usd": round(reqs * PRICE_PER_REQUEST_USD, 3),
        "cost_per_1000_companies_usd": round(reqs * PRICE_PER_REQUEST_USD / n * 1000, 2) if n else None,
        "wall_clock_s": manifest.get("wall_clock_s"),
        "latency_per_company_s": {"median": round(statistics.median(lat), 2) if lat else None,
                                  "p95": round(sorted(lat)[int(0.95 * (len(lat) - 1))], 2) if lat else None},
        "citations_per_company": {"median": statistics.median(cites) if cites else None,
                                  "min": min(cites) if cites else None, "max": max(cites) if cites else None},
        "input_tokens_per_company_mean": round(statistics.mean(tokens)) if tokens else None,
        "gates": [e.id for e in icp.gates], "triggers": [e.id for e in icp.triggers], "soft": [e.id for e in icp.soft],
    }
    if any(r["row"].get("soft_score") not in ("", None) for r in results if r["decision"] == "fit"):
        ss = [r["row"]["soft_score"] for r in results if r["decision"] == "fit" and r["row"]["soft_score"] not in ("", None)]
        f["soft_score_among_fit"] = {"mean": round(statistics.mean(ss), 3), "min": min(ss), "max": max(ss)}
    return f


def funnel_by(results: list[dict], icp: Icp, col: str) -> list[dict]:
    """The funnel split by the values of one passthrough column. Each row: companies in, dropped at each gate (first
    failing), dropped with no trigger, review, fit, auto-decided share, and for each gate how many companies failed it
    at the floor (a label such as a database's size band or country can be checked against the live gate this way)."""
    def _key(v: str):   # labels such as size bands sort by their leading number ("11-50" before "201-500"), else by text
        m = re.match(r"\s*(\d+)", v)
        return (0, int(m.group(1)), v) if m else (1, 0, v)

    rows: list[dict] = []
    for value in sorted({str(r["row"].get(col, "")) for r in results}, key=_key):
        sub = [r for r in results if str(r["row"].get(col, "")) == value]
        n = len(sub)
        dec = Counter(r["decision"] for r in sub)
        first = Counter(r["reason"].split(":", 1)[1] for r in sub if r["reason"].startswith("gate:"))
        failed_any = Counter(g for r in sub for g in r["failing"])
        unknown = Counter(q for r in sub for q in r["unknown"])
        rows.append({"value": value, "companies_in": n,
                     "dropped_at_gate_first_failing": {g.id: first.get(g.id, 0) for g in icp.gates},
                     "dropped_no_trigger": sum(1 for r in sub if r["reason"] == "no_trigger"),
                     "review": dec["review"], "fit": dec["fit"], "dropped": dec["dropped"],
                     "auto_decided_share": round((dec["fit"] + dec["dropped"]) / n, 3) if n else None,
                     "gate_failed_any": {g.id: failed_any.get(g.id, 0) for g in icp.gates},
                     "gate_unknown": {g.id: unknown.get(g.id, 0) for g in icp.gates}})
    return rows


def render_funnel_by(col: str, rows: list[dict], gates: list[str]) -> str:
    L = [f"Funnel by `{col}` (a passthrough column of the input; the API never sees it):", ""]
    head = ["`" + col + "`", "In"] + [f"Dropped at `{g}`" for g in gates] + ["No trigger", "Review", "Fit", "Auto-decided"]
    L.append("| " + " | ".join(head) + " |")
    L.append("|" + "---|" * len(head))
    for r in rows:
        cells = [r["value"] or "(blank)", str(r["companies_in"])]
        cells += [str(r["dropped_at_gate_first_failing"].get(g, 0)) for g in gates]
        cells += [str(r["dropped_no_trigger"]), str(r["review"]), f"**{r['fit']}**",
                  f"{(r['auto_decided_share'] or 0) * 100:.1f}%"]
        L.append("| " + " | ".join(cells) + " |")
    L.append("")
    head2 = ["`" + col + "`"] + [f"`{g}` failed / unknown" for g in gates]
    L.append("| " + " | ".join(head2) + " |")
    L.append("|" + "---|" * len(head2))
    for r in rows:
        L.append("| " + " | ".join([r["value"] or "(blank)"] + [f"{r['gate_failed_any'].get(g, 0)} / {r['gate_unknown'].get(g, 0)}" for g in gates]) + " |")
    L.append("")
    return "\n".join(L)


def render_funnel(f: dict) -> str:
    L = [f"# Funnel: {f['icp']} (floor {f['floor']}, run date {f['run_date']})", ""]
    L.append(f"| Stage | Companies |")
    L.append("|---|---|")
    L.append(f"| In | {f['companies_in']} |")
    for g in f["gates"]:
        L.append(f"| Dropped at gate `{g}` (first failing) | {f['dropped_at_gate_first_failing'].get(g, 0)} |")
    if f["triggers"]:
        L.append(f"| Dropped, no trigger | {f['dropped_no_trigger']} |")
    L.append(f"| Sent to review | {f['review']} |")
    L.append(f"| **Fit** | **{f['fit']}** |")
    L += ["", f"Auto-decided at the floor: {f['auto_decided']} of {f['companies_in']} ({(f['auto_decided_share'] or 0) * 100:.1f}%).", ""]
    if f["gate_failed_any"] or f["gate_unknown"]:
        L.append("| Gate | Failed (any) | Unknown |")
        L.append("|---|---|---|")
        for g in f["gates"]:
            L.append(f"| `{g}` | {f['gate_failed_any'].get(g, 0)} | {f['gate_unknown'].get(g, 0)} |")
        L.append("")
    if f["triggers"]:
        L.append("| Trigger | Fired | Unknown |")
        L.append("|---|---|---|")
        for t in f["triggers"]:
            L.append(f"| `{t}` | {f['trigger_fired'].get(t, 0)} | {f['trigger_unknown'].get(t, 0)} |")
        L.append("")
    if f["review_reasons"]:
        L.append("Review reasons:")
        for k, v in f["review_reasons"].items():
            L.append(f"- `{k}`: {v}")
        L.append("")
    lat, cit = f["latency_per_company_s"], f["citations_per_company"]
    L.append("| Measure | Value |")
    L.append("|---|---|")
    L.append(f"| Requests (HTTP 200) | {f['requests_ok']} |")
    L.append(f"| Companies with request errors | {f['companies_with_request_errors']} |")
    L.append(f"| Cost | ${f['cost_usd']:.3f} (${f['cost_per_1000_companies_usd']} per 1,000 companies) |")
    L.append(f"| Wall clock | {f['wall_clock_s']} s |")
    L.append(f"| API latency per company | median {lat['median']} s, p95 {lat['p95']} s |")
    L.append(f"| Citations per company | median {cit['median']} (min {cit['min']}, max {cit['max']}) |")
    L.append(f"| Input tokens per company (mean) | {f['input_tokens_per_company_mean']} |")
    if "soft_score_among_fit" in f:
        s = f["soft_score_among_fit"]
        L.append(f"| Soft score among fit | mean {s['mean']} (min {s['min']}, max {s['max']}) |")
    for col, rows in (f.get("by") or {}).items():
        L += ["", render_funnel_by(col, rows, f["gates"])]
    return "\n".join(L) + "\n"
