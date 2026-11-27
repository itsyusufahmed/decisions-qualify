"""Human review of a run: a stratified sample sheet to fill by hand, and the scores computed from it. No network.

Sampling (build_sheet)
  The strata are the three decisions, fit, review and dropped, with sizes N_s taken from decisions.jsonl.
  The target is n (or every company, if fewer). Each stratum first gets a proportional share n * N_s / N
  (largest remainder), then is raised to a minimum of min(30, N_s); when those minimums alone exceed the target
  they are cut back to an equal split. The total is then brought back to the target by taking from the largest
  allocations above their minimum, or adding to the strata with companies left. Within a stratum the companies are
  sorted by website and drawn with random.Random(seed), so the same run and seed give the same sheet.

Shown answers on the sheet
  gate     the option key the API chose ("refusal" or "missing" when there is none); _p is the probability of it
  trigger  yes | no | unknown at the run's floor; _p is the probability of the shown answer (p for yes, 1 - p for no)
  soft     a yes/no soft (noul) reads like a trigger; a score soft shows its level; a choice soft shows the option
  _citations holds up to k URLs from the raw response that carried that question, the company's own host first.

Scoring (score_sheet)
  A row is checked when decision_human is filled; a criterion cell is checked when <id>_human is filled.
  precision on fit       checked fit rows the human calls fit / checked fit rows
  fit wrongly dropped    checked dropped rows the human calls fit / checked dropped rows (and the same for review)
  per criterion          cells with <id>_human filled and not unknown; abstained = the shown answer was unknown,
                         refusal or missing; accuracy on asserted = correct / (correct + wrong)
  floor held             asserted cells whose shown _p >= the run's floor (and >= 0.9): share correct
  Every share carries a 95% Wilson interval. Because the sample is stratified, the population-weighted figures
  scale each stratum's sample share by its size N_s: the estimated number of true fits in each stratum, and the
  share of all true fits that the run dropped or sent to review.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path
from urllib.parse import urlparse

STRATA = ("fit", "review", "dropped")
MIN_PER_STRATUM = 30
ABSTAIN = {"unknown", "refusal", "missing", ""}
Z95 = 1.959963984540054

README_TEXT = """# How to fill review_sheet.csv

1. Each row is one sampled company; `stratum` is the run's decision for it. Use the citations and the web to check it.
2. Gate columns (`<id>`): write the true option key in `<id>_human`, from the same option set as the shown answer.
3. Trigger columns: write `yes` or `no` in `<id>_human` (is the statement true for this company today?).
4. Soft columns: a yes/no soft takes `yes` or `no`; a score soft takes the true level as a number; a choice soft takes the option key.
5. Write `unknown` in any `_human` cell when you looked and could not tell. It is counted as checked but not scored.
6. Leave a `_human` cell blank when you did not check it. Blank means not checked, never "agree".
7. `decision_human`: `fit` if the company truly meets every gate and at least one trigger, `dropped` if it does not, `unknown` if you cannot tell.
8. A row with a blank `decision_human` is reported as not checked, whatever else is filled.
9. `_p` is the model's probability for the shown answer; `all_citations` lists every URL the run retrieved for the company.
10. Use `notes` for anything that explains a disagreement (wrong entity, stale page, ambiguous criterion).
"""


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials; (0.0, 1.0) when n is 0."""
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    z2 = z * z
    denom = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def _host(url: str) -> str:
    h = (urlparse(url if "://" in url else "https://" + url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def _same_host(url: str, company_host: str) -> bool:
    h = _host(url)
    return bool(company_host) and (h == company_host or h.endswith("." + company_host))


def _icp_ids(icp: dict) -> list[tuple[str, str]]:
    return [(e["id"], role) for role, key in (("gate", "gates"), ("trigger", "triggers"), ("soft", "soft"))
            for e in icp.get(key) or []]


def _load_decisions(run_dir: Path) -> list[dict]:
    with open(run_dir / "decisions.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _load_confidence(run_dir: Path) -> dict[str, str]:
    conf: dict[str, str] = {}
    for name in STRATA:
        p = run_dir / f"{name}.csv"
        if p.exists():
            with open(p, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    conf[row.get("website", "")] = row.get("confidence", "")
    return conf


def _load_raw_citations(run_dir: Path) -> dict[str, dict[str, list[str]]]:
    """website -> question id -> citation URLs of the raw response whose request carried that question."""
    out: dict[str, dict[str, list[str]]] = {}
    for p in sorted((run_dir / "raw").glob("*.json")):
        rec = json.loads(p.read_text(encoding="utf-8"))
        site = (rec.get("company") or {}).get("website", "")
        qids = list(((rec.get("request") or {}).get("questions") or {}).keys())
        urls = [c.get("url") for c in ((rec.get("response") or {}).get("citations") or []) if c.get("url")]
        per = out.setdefault(site, {})
        for q in qids:
            lst = per.setdefault(q, [])
            lst.extend(u for u in urls if u not in lst)
    return out


def _fmt(x: float | None) -> str:
    return "" if x is None else f"{round(float(x), 4)}"


def shown_answer(role: str, d: dict | None, floor: float) -> tuple[str, str]:
    """-> (shown answer, probability of the shown answer) for one criterion's detail entry."""
    if not d:
        return "missing", ""
    ans = d.get("answer")
    if role == "gate":
        return str(d.get("choice") or ("refusal" if ans else "missing")), _fmt(d.get("p_choice"))
    if not ans:
        return "missing", ""
    t = ans.get("type")
    if t == "refusal":
        return "refusal", ""
    if t == "noul":
        p = float(ans["noul"])
        if p >= floor:
            return "yes", _fmt(p)
        if p <= 1 - floor:
            return "no", _fmt(1 - p)
        return "unknown", _fmt(max(p, 1 - p))
    if t == "choice":
        c = ans.get("choice")
        return str(c), _fmt((ans.get("probabilities") or {}).get(c))
    if t == "score":
        s = float(ans["score"])
        level = str(int(round(s)))
        probs = ans.get("probabilities") or {}
        return level, _fmt(probs.get(level, max(probs.values()) if probs else None))
    return "missing", ""


def _allocate(sizes: dict[str, int], n: int) -> dict[str, int]:
    total = sum(sizes.values())
    target = min(n, total)
    keys = [k for k in STRATA if sizes.get(k, 0) > 0]
    if not keys or target <= 0:
        return {k: 0 for k in STRATA}
    raw = {k: target * sizes[k] / total for k in keys}
    alloc = {k: int(raw[k]) for k in keys}
    for k in sorted(keys, key=lambda k: (-(raw[k] - alloc[k]), STRATA.index(k)))[: target - sum(alloc.values())]:
        alloc[k] += 1
    floors = {k: min(MIN_PER_STRATUM, sizes[k]) for k in keys}
    if sum(floors.values()) > target:
        floors = {k: 0 for k in keys}
        left = target
        while left > 0:
            for k in keys:
                if left and floors[k] < sizes[k]:
                    floors[k] += 1
                    left -= 1
    alloc = {k: min(sizes[k], max(alloc[k], floors[k])) for k in keys}
    while sum(alloc.values()) > target:
        k = max((k for k in keys if alloc[k] > floors[k]), key=lambda k: (alloc[k], -STRATA.index(k)))
        alloc[k] -= 1
    while sum(alloc.values()) < target:
        k = max((k for k in keys if alloc[k] < sizes[k]), key=lambda k: (sizes[k] - alloc[k], -STRATA.index(k)))
        alloc[k] += 1
    return {k: alloc.get(k, 0) for k in STRATA}


def sheet_columns(icp: dict) -> list[str]:
    cols = ["sample_id", "stratum", "name", "website", "decision", "reason", "confidence"]
    for qid, _ in _icp_ids(icp):
        cols += [qid, f"{qid}_p", f"{qid}_citations", f"{qid}_human"]
    return cols + ["decision_human", "notes", "all_citations"]


def build_sheet(run_dir: str | Path, n: int = 300, seed: int = 1, out: str | Path | None = None,
                per_criterion_citations: int = 3) -> Path:
    """Write the stratified review sheet and its README into the run folder; returns the sheet path."""
    rd = Path(run_dir)
    manifest = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    icp = manifest["icp"]
    floor = float(icp.get("floor", 0.8))
    decisions = _load_decisions(rd)
    conf = _load_confidence(rd)
    cites = _load_raw_citations(rd)
    by_stratum = {s: sorted((d for d in decisions if d["decision"] == s), key=lambda d: (d["website"], d["name"]))
                  for s in STRATA}
    alloc = _allocate({s: len(v) for s, v in by_stratum.items()}, n)
    rng = random.Random(seed)
    picked: list[dict] = []
    for s in STRATA:
        picked += rng.sample(by_stratum[s], alloc[s]) if alloc[s] else []
    cols = sheet_columns(icp)
    path = Path(out) if out else rd / "review_sheet.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for i, d in enumerate(picked, 1):
            host = _host(d["website"])
            row = {"sample_id": i, "stratum": d["decision"], "name": d["name"], "website": d["website"],
                   "decision": d["decision"], "reason": d.get("reason", ""), "confidence": conf.get(d["website"], "")}
            for qid, role in _icp_ids(icp):
                a, p = shown_answer(role, (d.get("detail") or {}).get(qid), floor)
                urls = cites.get(d["website"], {}).get(qid, [])
                ordered = [u for u in urls if _same_host(u, host)] + [u for u in urls if not _same_host(u, host)]
                row.update({qid: a, f"{qid}_p": p, f"{qid}_citations": "|".join(ordered[:per_criterion_citations]),
                            f"{qid}_human": ""})
            row.update(decision_human="", notes="", all_citations="|".join(d.get("citations") or []))
            w.writerow(row)
    (path.parent / "review_sheet_README.md").write_text(README_TEXT, encoding="utf-8")
    return path


def _share(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "share": round(k / n, 4) if n else None, "ci95": [round(lo, 4), round(hi, 4)]}


def _norm(v: str | None) -> str:
    return (v or "").strip().lower()


def _equal(a: str, b: str) -> bool:
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except ValueError:
        return False


def _float(v: str | None) -> float | None:
    try:
        return float(v) if v not in (None, "") else None
    except ValueError:
        return None


def score_sheet(sheet_csv: str | Path, run_dir: str | Path, out: str | Path | None = None) -> dict:
    """Score a filled review sheet; writes review_scores.json and review_scores.md and returns the scores."""
    rd = Path(run_dir)
    manifest = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    icp = manifest["icp"]
    floor = float(icp.get("floor", 0.8))
    sizes = {s: 0 for s in STRATA}
    for d in _load_decisions(rd):
        if d["decision"] in sizes:
            sizes[d["decision"]] += 1
    with open(sheet_csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    strata: dict[str, dict] = {}
    for s in STRATA:
        sampled = [r for r in rows if r["stratum"] == s]
        checked = [r for r in sampled if _norm(r.get("decision_human"))]
        calls = [_norm(r["decision_human"]) for r in checked]
        agree = sum(1 for c in calls if c == s) if s != "review" else 0
        strata[s] = {"population": sizes[s], "sampled": len(sampled), "checked": len(checked),
                     "not_checked": len(sampled) - len(checked),
                     "human_fit": calls.count("fit"), "human_dropped": calls.count("dropped"),
                     "human_unknown": calls.count("unknown"), "agree": agree,
                     "disagree": (len(checked) - agree - calls.count("unknown")) if s != "review" else None}

    def rate(s: str, call: str) -> dict:
        return _share(strata[s][f"human_{call}"], strata[s]["checked"])

    res: dict = {"sheet": str(sheet_csv), "floor": floor, "rows": len(rows),
                 "rows_checked": sum(v["checked"] for v in strata.values()),
                 "rows_not_checked": sum(v["not_checked"] for v in strata.values()), "strata": strata,
                 "precision_on_fit": rate("fit", "fit"), "fit_wrongly_dropped": rate("dropped", "fit"),
                 "review_called_fit": rate("review", "fit"), "review_called_dropped": rate("review", "dropped")}

    est_fit = {s: (strata[s]["human_fit"] / strata[s]["checked"] * sizes[s]) if strata[s]["checked"] else None
               for s in STRATA}
    known = [v for v in est_fit.values() if v is not None]
    total_true_fit = sum(known) if len(known) == len(STRATA) else None
    res["weighted"] = {
        "stratum_sizes": sizes,
        "precision_on_fit": res["precision_on_fit"]["share"],
        "fit_wrongly_dropped": res["fit_wrongly_dropped"]["share"],
        "est_true_fits": {s: (round(v, 1) if v is not None else None) for s, v in est_fit.items()},
        "est_true_fits_total": round(total_true_fit, 1) if total_true_fit is not None else None,
        "share_of_true_fits_dropped": round(est_fit["dropped"] / total_true_fit, 4) if total_true_fit else None,
        "share_of_true_fits_in_review": round(est_fit["review"] / total_true_fit, 4) if total_true_fit else None,
        "share_of_true_fits_kept_as_fit": round(est_fit["fit"] / total_true_fit, 4) if total_true_fit else None,
    }

    criteria: list[dict] = []
    held = {floor: [0, 0], 0.9: [0, 0]}
    for qid, role in _icp_ids(icp):
        c = {"id": qid, "role": role, "filled": 0, "human_unknown": 0, "n": 0, "correct": 0, "wrong": 0,
             "abstained": 0}
        for r in rows:
            human = _norm(r.get(f"{qid}_human"))
            if not human:
                continue
            c["filled"] += 1
            if human == "unknown":
                c["human_unknown"] += 1
                continue
            c["n"] += 1
            shown = _norm(r.get(qid))
            if shown in ABSTAIN:
                c["abstained"] += 1
                continue
            ok = _equal(shown, human)
            c["correct" if ok else "wrong"] += 1
            p = _float(r.get(f"{qid}_p"))
            for t in held:
                if p is not None and p >= t:
                    held[t][0] += int(ok)
                    held[t][1] += 1
        c["accuracy_on_asserted"] = _share(c["correct"], c["correct"] + c["wrong"])
        criteria.append(c)
    res["criteria"] = criteria
    res["floor_held"] = {"at_floor": {"threshold": floor, **_share(*held[floor])},
                         "at_0.9": {"threshold": 0.9, **_share(*held[0.9])}}

    out_dir = Path(out) if out else rd
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "review_scores.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    (out_dir / "review_scores.md").write_text(render_scores(res), encoding="utf-8")
    return res


def _pct(s: dict) -> str:
    if not s["n"]:
        return "n/a (0 checked)"
    lo, hi = s["ci95"]
    return f"{s['share'] * 100:.1f}% ({s['k']}/{s['n']}; 95% CI {lo * 100:.1f}-{hi * 100:.1f}%)"


def _w(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.1f}%"


def render_scores(res: dict) -> str:
    """Markdown tables for a score_sheet result."""
    st, w = res["strata"], res["weighted"]
    L = [f"# Review scores (floor {res['floor']})", "",
         f"Rows sampled {res['rows']}, checked {res['rows_checked']}, not checked {res['rows_not_checked']}.", "",
         "| Stratum | Population | Sampled | Checked | Not checked | Agree | Disagree | Human unknown |",
         "|---|---|---|---|---|---|---|---|"]
    for s in STRATA:
        v = st[s]
        agree = v["agree"] if s != "review" else "-"
        disagree = v["disagree"] if s != "review" else "-"
        L.append(f"| {s} | {v['population']} | {v['sampled']} | {v['checked']} | {v['not_checked']} | {agree} | "
                 f"{disagree} | {v['human_unknown']} |")
    L += ["", "| Measure | Sample share | Population-weighted |", "|---|---|---|",
          f"| Precision on fit | {_pct(res['precision_on_fit'])} | {_w(w['precision_on_fit'])} |",
          f"| Fit wrongly dropped (dropped rows a human calls fit) | {_pct(res['fit_wrongly_dropped'])} | "
          f"{_w(w['fit_wrongly_dropped'])} |",
          f"| Review rows a human calls fit | {_pct(res['review_called_fit'])} | - |",
          f"| Review rows a human calls dropped | {_pct(res['review_called_dropped'])} | - |",
          "", "| Estimated true fits | fit | review | dropped | total |", "|---|---|---|---|---|",
          f"| Companies | {w['est_true_fits']['fit']} | {w['est_true_fits']['review']} | "
          f"{w['est_true_fits']['dropped']} | {w['est_true_fits_total']} |",
          f"| Share of all true fits | {_w(w['share_of_true_fits_kept_as_fit'])} | "
          f"{_w(w['share_of_true_fits_in_review'])} | {_w(w['share_of_true_fits_dropped'])} | 100% |",
          "", "| Criterion | Role | Scored | Correct | Wrong | Abstained | Human unknown | Accuracy on asserted |",
          "|---|---|---|---|---|---|---|---|"]
    for c in res["criteria"]:
        L.append(f"| `{c['id']}` | {c['role']} | {c['n']} | {c['correct']} | {c['wrong']} | {c['abstained']} | "
                 f"{c['human_unknown']} | {_pct(c['accuracy_on_asserted'])} |")
    fh = res["floor_held"]
    L += ["", "| Floor held (asserted cells with shown p at or above) | Correct |", "|---|---|",
          f"| {fh['at_floor']['threshold']} | {_pct(fh['at_floor'])} |",
          f"| {fh['at_0.9']['threshold']} | {_pct(fh['at_0.9'])} |"]
    return "\n".join(L) + "\n"


def _cmd_sheet(a: argparse.Namespace) -> int:
    p = build_sheet(a.run, n=a.n, seed=a.seed, out=a.out, per_criterion_citations=a.citations)
    print(p)
    return 0


def _cmd_score(a: argparse.Namespace) -> int:
    res = score_sheet(a.sheet or Path(a.run) / "review_sheet.csv", a.run, a.out)
    print(render_scores(res))
    return 0


def add_subcommands(sub: argparse._SubParsersAction) -> None:
    """Register review-sheet and review-score on an argparse subparsers object; each sets func."""
    s = sub.add_parser("review-sheet", help="stratified sample sheet for a human check of a run")
    s.add_argument("--run", required=True)
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--out", help="sheet path, default <run>/review_sheet.csv")
    s.add_argument("--citations", type=int, default=3, help="URLs per criterion")
    s.set_defaults(func=_cmd_sheet)
    r = sub.add_parser("review-score", help="precision, wrongly dropped and per-criterion accuracy from a filled sheet")
    r.add_argument("--run", required=True)
    r.add_argument("--sheet", help="default <run>/review_sheet.csv")
    r.add_argument("--out", help="output folder, default the run folder")
    r.set_defaults(func=_cmd_score)
