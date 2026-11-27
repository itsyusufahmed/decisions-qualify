import json
from decisions_qualify import tiers


def _row(name, decision, reason, trig, soft=0.5, pt=None):
    det = {k: {"role": "trigger", "verdict": v, "p": 0.9} for k, v in trig.items()}
    det["hiring_engineers_now"] = {"role": "soft", "score": soft, "norm": soft, "p_top": 0.9}
    return {"name": name, "website": f"https://{name.lower()}.com", "decision": decision, "reason": reason,
            "detail": det, "citations": [f"https://{name.lower()}.com/careers"], "passthrough": pt or {}}


def test_tiers_split_and_rank(tmp_path):
    rows = [
        _row("One", "fit", "", {"hiring_sales_now": "yes", "raised_since": "no"}, pt={"pull_employee_band": "201-350"}),
        _row("Both", "fit", "", {"hiring_sales_now": "yes", "raised_since": "yes"}, pt={"pull_employee_band": "501-1000"}),
        _row("Ent", "fit", "", {"hiring_sales_now": "no", "raised_since": "yes"},
             pt={"pull_employee_band": "201-350", "s2_names_enterprise_customers": "0.95"}),
        _row("Quiet", "dropped", "no_trigger", {"hiring_sales_now": "no", "raised_since": "no"}),
        _row("Fog", "review", "unknown:raised_since", {"hiring_sales_now": "no", "raised_since": "unknown"}),
    ]
    (tmp_path / "decisions.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    s = tiers.build(tmp_path)
    assert s["counts"] == {"tier1": 3, "tier2": 1, "review": 1, "dropped_gate": 0}
    t1 = (tmp_path / "tier1.csv").read_text().splitlines()
    names = [l.split(",")[2] for l in t1[1:]]
    assert names == ["Both", "Ent", "One"]          # both triggers first, then the carried enterprise signal
    assert "names_enterprise_customers" in t1[0] and "pull_employee_band" in t1[0]
    assert (tmp_path / "tier2.csv").read_text().count("\n") == 2
    assert "Tier 1 | a trigger fired | **3**" in (tmp_path / "tiers.md").read_text()
