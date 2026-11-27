"""Rendering: criteria + ICP -> Decisions questions, with no network."""
import datetime as dt
from pathlib import Path

import pytest

from decisions_qualify.icp import IcpError, load_icp, load_library, render, render_question, Entry

ROOT = Path(__file__).resolve().parent.parent
LIB = load_library(ROOT / "criteria" / "library.yaml")


def test_library_shape():
    assert len(LIB) >= 30
    for cid, c in LIB.items():
        assert c["kind"] in ("predicate", "categorical", "scale")
        assert "evidence" in c, cid
        if c["kind"] == "categorical":
            assert "unknown" in c["options"], cid


def test_sample_icp_renders_topic_groups():
    icp = load_icp(ROOT / "icps" / "sample.yaml", LIB)
    groups = render(icp, LIB, dt.date(2026, 11, 25))
    ids = {g.id for g in groups}
    assert ids == {"firmographics", "careers", "funding_after_2025-05-10", "security", "pricing"}
    funding = next(g for g in groups if g.id.startswith("funding"))
    assert funding.advanced_settings == {"after_date": "2025-05-10"}
    q = funding.questions["raised_since"]
    assert q["type"] == "noul" and "2025-05-10" in q["instructions"] and "2026-11-25" in q["instructions"]
    firm = next(g for g in groups if g.id == "firmographics")
    assert firm.questions["hq_country"]["type"] == "choice"
    assert "unknown" in firm.questions["hq_country"]["criteria"]
    assert set(firm.questions["employee_band"]["criteria"]) == {"1_50", "51_200", "201_1000", "1001_plus", "unknown"}


def test_split_and_grouped_layouts():
    split = load_icp(ROOT / "icps" / "sample_split.yaml", LIB)
    assert len(render(split, LIB, dt.date(2026, 11, 25))) == 7
    grouped = load_icp(ROOT / "icps" / "sample_grouped.yaml", LIB)
    gs = render(grouped, LIB, dt.date(2026, 11, 25))
    assert len(gs) == 2
    main = next(g for g in gs if g.id == "main")
    assert main.questions["states_soc2"]["type"] == "score" and len(main.questions["states_soc2"]["criteria"]) == 2


def test_predicate_roles_and_trigger_as():
    c = LIB["states_soc2"]
    gate = render_question(Entry("gate", "states_soc2", "states_soc2"), c)
    assert gate["type"] == "choice" and set(gate["criteria"]) == {"yes", "no", "unknown"}
    trig = render_question(Entry("trigger", "states_soc2", "states_soc2"), c)
    assert trig["type"] == "noul" and set(trig["criteria"]) == {"true", "false"}
    trig_choice = render_question(Entry("trigger", "states_soc2", "states_soc2"), c, trigger_as="choice")
    assert trig_choice["type"] == "choice"
    soft = render_question(Entry("soft", "states_soc2", "states_soc2"), c, soft_predicate_as="score")
    assert soft["type"] == "score" and len(soft["criteria"]) == 2


def test_months_back_and_params(tmp_path):
    f = tmp_path / "icp.yaml"
    f.write_text("""
name: t
gates:
  - {criterion: hq_country, accept: [canada]}
triggers:
  - {criterion: raised_since, params: {months_back: 18}}
  - {criterion: lists_integration_with, params: {tool: Salesforce}}
""")
    icp = load_icp(f, LIB)
    groups = render(icp, LIB, dt.date(2026, 11, 25))
    funding = next(g for g in groups if "raised_since" in g.questions)
    assert funding.advanced_settings["after_date"] == "2025-05-25"
    integ = next(g for g in groups if "lists_integration_with" in g.questions)
    assert "Salesforce" in integ.questions["lists_integration_with"]["instructions"]
    assert icp.layout == "topic"  # the default layout
    assert len(groups) == 3  # topic: one request per evidence tag, a dated question in its own


@pytest.mark.parametrize("body,msg", [
    ("name: t\ngates:\n  - {criterion: nope}\n", "unknown criterion"),
    ("name: t\ngates:\n  - {criterion: hq_country}\n", "needs accept"),
    ("name: t\ngates:\n  - {criterion: hq_country, accept: [mars]}\n", "not in the criterion"),
    ("name: t\ntriggers:\n  - {criterion: lists_integration_with}\n", "needs params.tool"),
    ("name: t\nsoft:\n  - {criterion: hq_country}\n", "at least one gate or trigger"),
    ("name: t\ngates:\n  - {criterion: states_soc2}\nsoft:\n  - {criterion: hq_country}\n", "not ordered"),
    ("name: t\nfloor: 0.2\ngates:\n  - {criterion: states_soc2}\n", "floor"),
])
def test_validation_errors(tmp_path, body, msg):
    f = tmp_path / "icp.yaml"
    f.write_text(body)
    with pytest.raises(IcpError, match=msg):
        load_icp(f, LIB)
