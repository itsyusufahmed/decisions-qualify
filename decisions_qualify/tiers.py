"""Tiers from the last stage of a staged run.

A staged funnel runs an ICP per stage, each stage's `--companies` being the previous stage's fit.csv. The last stage
usually carries triggers only (is the company growing?), so its three outcomes map onto a seller's list:

  fit      (a trigger fired)                      -> Tier 1, the call list
  dropped  (every trigger absent, reason no_trigger) -> Tier 2, worth nurturing
  review   (a trigger unknown)                    -> review, a human looks

Within a tier, rows are ranked by: triggers fired (both before one), then any carried soft signals from earlier
stages that the companies CSV passed through as columns named s<N>_<criterion> (a value at or above the floor counts
as yes), then the stage's own soft score. Columns absent from the input are simply skipped, so the command works on
a plain run too. Writes tier1.csv, tier2.csv, review.csv, tiers.json and tiers.md into the run folder.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

# Carried columns are looked up with and without a stage prefix: a previous stage's fit.csv used directly as the
# next stage's input carries them unprefixed; a slimmed input may prefix them s1_, s2_.
RANK_SIGNALS = ["names_enterprise_customers", "handles_health_data", "has_trust_center", "states_iso27001",
                "names_customers_publicly"]
CARRIED = ["pull_employee_band", "pull_state", "states_soc2_p", "states_hipaa", "states_hipaa_p", "states_iso27001",
           "has_trust_center", "handles_health_data", "sells_to_industry_p", "names_enterprise_customers",
           "names_customers_publicly"]
PREFIXES = ("", "s1_", "s2_", "s3_")


def _carried(pt: dict, col: str):
    for pre in PREFIXES:
        if pre + col in pt:
            return pt[pre + col]
    return None


def _f(v) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _yes(v, floor: float) -> bool:
    x = _f(v)
    return x is not None and x >= floor


def tier_of(row: dict) -> str:
    if row["decision"] == "fit":
        return "tier1"
    if row["decision"] == "dropped" and row.get("reason") == "no_trigger":
        return "tier2"
    if row["decision"] == "review":
        return "review"
    return "dropped_gate"


def rank_key(row: dict, floor: float) -> tuple:
    det = row.get("detail") or {}
    fired = sum(1 for d in det.values() if d.get("role") == "trigger" and d.get("verdict") == "yes")
    pt = row.get("passthrough") or {}
    signals = sum(1 for c in RANK_SIGNALS if _yes(_carried(pt, c), floor))
    soft = [d.get("score") for d in det.values() if d.get("role") == "soft" and d.get("score") is not None]
    soft_mean = sum(soft) / len(soft) if soft else 0.0
    return (-fired, -signals, -soft_mean, row["name"].lower())


def build(run_dir: str | Path, floor: float = 0.8) -> dict:
    run = Path(run_dir)
    rows = [json.loads(l) for l in open(run / "decisions.jsonl", encoding="utf-8") if l.strip()]
    trig_ids = sorted({k for r in rows for k, d in (r.get("detail") or {}).items() if d.get("role") == "trigger"})
    soft_ids = sorted({k for r in rows for k, d in (r.get("detail") or {}).items() if d.get("role") == "soft"})
    buckets: dict[str, list[dict]] = {"tier1": [], "tier2": [], "review": [], "dropped_gate": []}
    for r in rows:
        buckets[tier_of(r)].append(r)
    cols = ["tier", "rank", "name", "website", "triggers_fired", *trig_ids, *soft_ids,
            *[c for c in CARRIED if any(_carried(r.get("passthrough") or {}, c) is not None for r in rows)], "reason", "citations"]
    summary: dict = {"floor": floor, "companies_in": len(rows), "counts": {}, "by_band": {}, "rank_rule":
                     "triggers fired, then carried signals " + ", ".join(RANK_SIGNALS) + f" at or above {floor}, then the soft score"}
    for tier in ("tier1", "tier2", "review"):
        rs = sorted(buckets[tier], key=lambda r: rank_key(r, floor))
        summary["counts"][tier] = len(rs)
        summary["by_band"][tier] = dict(Counter((r.get("passthrough") or {}).get("pull_employee_band", "") for r in rs))
        with open(run / f"{tier}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            for i, r in enumerate(rs, 1):
                det, pt = r.get("detail") or {}, r.get("passthrough") or {}
                out = {"tier": tier, "rank": i, "name": r["name"], "website": r["website"],
                       "triggers_fired": sum(1 for d in det.values() if d.get("role") == "trigger" and d.get("verdict") == "yes"),
                       "reason": r.get("reason", ""), "citations": "|".join(r.get("citations") or [])}
                for t in trig_ids:
                    out[t] = (det.get(t) or {}).get("verdict", "")
                for s in soft_ids:
                    out[s] = (det.get(s) or {}).get("score", "")
                for c in CARRIED:
                    if c in cols:
                        out[c] = _carried(pt, c) or ""
                w.writerow(out)
    summary["counts"]["dropped_gate"] = len(buckets["dropped_gate"])
    (run / "tiers.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    (run / "tiers.md").write_text(render(summary), encoding="utf-8")
    return summary


def render(s: dict) -> str:
    L = [f"# Tiers ({s['companies_in']} companies in)", "", "| Tier | Meaning | Companies |", "|---|---|---|",
         f"| Tier 1 | a trigger fired | **{s['counts']['tier1']}** |",
         f"| Tier 2 | every trigger absent | {s['counts']['tier2']} |",
         f"| Review | a trigger unknown | {s['counts']['review']} |"]
    if s["counts"].get("dropped_gate"):
        L.append(f"| Dropped at a gate | | {s['counts']['dropped_gate']} |")
    bands = sorted({b for t in s["by_band"].values() for b in t})
    if any(bands):
        L += ["", "| Band | Tier 1 | Tier 2 | Review |", "|---|---|---|---|"]
        for b in bands:
            L.append(f"| {b or '(none)'} | {s['by_band']['tier1'].get(b, 0)} | {s['by_band']['tier2'].get(b, 0)} | {s['by_band']['review'].get(b, 0)} |")
    L += ["", f"Rank within a tier: {s['rank_rule']}."]
    return "\n".join(L) + "\n"


def _cmd(a: argparse.Namespace) -> int:
    s = build(a.run, a.floor)
    print(render(s))
    return 0


def add_subcommands(sub: argparse._SubParsersAction) -> None:
    t = sub.add_parser("tiers", help="Tier 1 / Tier 2 / review CSVs from the last stage of a staged run")
    t.add_argument("--run", required=True, help="the last stage's run folder")
    t.add_argument("--floor", type=float, default=0.8)
    t.set_defaults(func=_cmd)
