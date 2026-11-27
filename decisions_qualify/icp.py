"""ICP files and the criteria library, rendered into Decisions questions.

A criterion in the library has a kind:
  predicate    yes / no / unknown            (SOC 2 stated, public pricing, hiring sellers now, ...)
  categorical  one of a fixed option set     (headquarters country, employee band, funding stage)
  scale        ordered levels                (pricing transparency, how central AI is to the product)

An ICP sorts criteria into roles, and the role fixes the Decisions question type:
  gate      must hold          -> choice, always with an unknown option
  trigger   any one suffices   -> noul (probability the statement is true)
  soft      preference only    -> score (probability-weighted mean over ordered levels)

Which combinations render:
  predicate   as gate (choice yes/no/unknown), trigger (noul), soft (2-level score, or its own levels)
  categorical as gate (choice over its options), trigger (noul: the answer is one of the accepted options),
              soft only when the library marks it ordered (score over its options)
  scale       as soft (score), gate (choice over its levels + unknown, with min_level), trigger (noul: level >= min_level)

Layouts (how questions are packed into requests):
  split    one request per question (default). Each question gets its own retrieved evidence set.
  topic    one request per evidence tag from the library (careers, security, pricing ...), so questions that read
           the same pages share a retrieval and the others do not compete with them.
  grouped  one request per company (plus one per distinct after_date). Cheapest; the shared evidence set is
           spread over every question.
Questions that set an evidence date (after_date) go in their own request in every layout, because Decisions
applies after_date to the whole call, not to one question.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

ROLES = ("gate", "trigger", "soft")
QNAME = re.compile(r"^[A-Za-z0-9_-]+$")
MAX_QUESTIONS_PER_REQUEST = 100
MAX_RENDERED_CHARS = 5000
UNKNOWN_DEFAULT = "The retrieved evidence does not establish the answer."


class IcpError(ValueError):
    pass


@dataclass
class Entry:
    role: str
    criterion: str
    id: str
    params: dict = field(default_factory=dict)
    accept: list | None = None      # gate on predicate/categorical: accepted option keys
    min_level: int | None = None    # gate/trigger on scale: lowest acceptable level index
    weight: float = 1.0             # soft
    after_date: Any = None          # None = library default; False = off; "YYYY-MM-DD" = explicit


@dataclass
class Icp:
    name: str
    floor: float
    gates: list[Entry]
    triggers: list[Entry]
    soft: list[Entry]
    params: dict
    state: dict
    use_after_date: bool
    location: str | None
    description: str = ""
    layout: str = "topic"              # topic (default): one request per evidence tag; split: one per question; grouped: one per after_date group
    soft_predicate_as: str = "noul"    # how a predicate used as a soft criterion is asked: noul | choice | score
    trigger_as: str = "noul"           # how a trigger is asked: noul (probability true) | choice (yes / no / unknown)

    @property
    def entries(self) -> list[Entry]:
        return [*self.gates, *self.triggers, *self.soft]


def load_library(path: str | Path) -> dict:
    lib = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    crit = lib.get("criteria", lib)
    for cid, c in crit.items():
        if not QNAME.match(cid):
            raise IcpError(f"criterion id {cid!r} must match {QNAME.pattern}")
        kind = c.get("kind")
        if kind not in ("predicate", "categorical", "scale"):
            raise IcpError(f"{cid}: kind must be predicate, categorical or scale")
        if "question" not in c:
            raise IcpError(f"{cid}: missing question")
        if kind == "categorical" and "options" not in c:
            raise IcpError(f"{cid}: categorical needs options")
        if kind == "scale" and not c.get("levels"):
            raise IcpError(f"{cid}: scale needs levels")
        if kind == "predicate" and not ("true" in c and "false" in c):
            raise IcpError(f"{cid}: predicate needs true and false descriptions")
    return crit


def _entries(raw: list | None, role: str, lib: dict, defaults: dict) -> list[Entry]:
    out: list[Entry] = []
    seen: set[str] = set()
    for item in raw or []:
        if isinstance(item, str):
            item = {"criterion": item}
        cid = item.get("criterion")
        if cid not in lib:
            raise IcpError(f"{role}: unknown criterion {cid!r}")
        qid = item.get("id", cid)
        if not QNAME.match(qid):
            raise IcpError(f"{role}: id {qid!r} must match {QNAME.pattern}")
        if qid in seen:
            raise IcpError(f"{role}: duplicate id {qid!r}; give the second use an explicit id")
        seen.add(qid)
        params = {**defaults, **(item.get("params") or {})}
        e = Entry(role=role, criterion=cid, id=qid, params=params,
                  accept=item.get("accept"), min_level=item.get("min_level"),
                  weight=float(item.get("weight", 1.0)), after_date=item.get("after_date"))
        out.append(e)
    return out


def load_icp(path: str | Path, lib: dict) -> Icp:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    name = raw.get("name") or Path(path).stem
    floor = float(raw.get("floor", 0.8))
    if not 0.5 <= floor <= 1.0:
        raise IcpError("floor must be between 0.5 and 1.0")
    params = dict(raw.get("params") or {})
    icp = Icp(name=name, floor=floor,
              gates=_entries(raw.get("gates"), "gate", lib, params),
              triggers=_entries(raw.get("triggers"), "trigger", lib, params),
              soft=_entries(raw.get("soft"), "soft", lib, params),
              params=params, state=dict(raw.get("state") or {}),
              use_after_date=bool(raw.get("use_after_date", True)),
              location=raw.get("location"), description=raw.get("description", ""),
              layout=raw.get("layout", "topic"), soft_predicate_as=raw.get("soft_predicate_as", "noul"),
              trigger_as=raw.get("trigger_as", "noul"))
    if icp.trigger_as not in ("noul", "choice"):
        raise IcpError("trigger_as must be noul or choice")
    if icp.layout not in ("grouped", "split", "topic"):
        raise IcpError("layout must be split, topic or grouped")
    if icp.soft_predicate_as not in ("noul", "choice", "score"):
        raise IcpError("soft_predicate_as must be noul, choice or score")
    ids = [e.id for e in icp.entries]
    if len(ids) != len(set(ids)):
        raise IcpError("question ids must be unique across gates, triggers and soft")
    if not icp.gates and not icp.triggers:
        raise IcpError("an ICP needs at least one gate or trigger")
    # validate each entry against its criterion now, so a bad file fails before any request
    for e in icp.entries:
        c = lib[e.criterion]
        _check_entry(e, c)
    return icp


def _check_entry(e: Entry, c: dict) -> None:
    kind = c["kind"]
    if kind == "predicate":
        if e.role == "gate" and e.accept is None:
            e.accept = ["yes"]
        if e.role == "gate" and not set(e.accept) <= {"yes", "no"}:
            raise IcpError(f"{e.id}: accept for a predicate gate must be a subset of [yes, no]")
    elif kind == "categorical":
        opts = [k for k in c["options"] if k != "unknown"]
        if e.role == "gate":
            if not e.accept:
                raise IcpError(f"{e.id}: a categorical gate needs accept: [...] listing accepted options")
            bad = set(e.accept) - set(opts)
            if bad:
                raise IcpError(f"{e.id}: accept has options not in the criterion: {sorted(bad)}")
        elif e.role == "trigger":
            if not e.accept:
                raise IcpError(f"{e.id}: a categorical trigger needs accept: [...]")
        elif e.role == "soft" and not c.get("ordered"):
            raise IcpError(f"{e.id}: {e.criterion} is not ordered, so it cannot be a soft score")
    elif kind == "scale":
        n = len(c["levels"])
        if e.role in ("gate", "trigger"):
            if e.min_level is None:
                raise IcpError(f"{e.id}: a scale used as a {e.role} needs min_level")
            if not 1 <= int(e.min_level) <= n - 1:
                raise IcpError(f"{e.id}: min_level must be between 1 and {n - 1}")
    # placeholders
    text = json.dumps(c, ensure_ascii=False)
    for ph in set(re.findall(r"\{([a-z_]+)\}", text)):
        if ph == "today" or (ph == "since" and "months_back" in e.params):
            continue
        if ph not in e.params:
            raise IcpError(f"{e.id}: criterion {e.criterion} needs params.{ph}")


def _fill(s: str, params: dict) -> str:
    out = s
    for k, v in params.items():
        out = out.replace("{" + k + "}", str(v))
    return out


def resolve_params(icp: Icp, run_date: dt.date) -> None:
    """Fill today, and turn months_back into since (ISO date) where an entry asks for it."""
    for e in icp.entries:
        p = e.params
        p["today"] = run_date.isoformat()
        if "months_back" in p and "since" not in p:
            m = int(p["months_back"])
            y, mo = run_date.year, run_date.month - m
            while mo <= 0:
                y -= 1
                mo += 12
            day = min(run_date.day, 28)
            p["since"] = dt.date(y, mo, day).isoformat()


def render_question(e: Entry, c: dict, soft_predicate_as: str = "noul", trigger_as: str = "noul") -> dict:
    """One Decisions question for one ICP entry."""
    P = e.params
    q = _fill(c["question"], P)
    kind = c["kind"]
    if kind == "predicate":
        t, f = _fill(c["true"], P), _fill(c["false"], P)
        u = _fill(c.get("unknown", UNKNOWN_DEFAULT), P)
        if e.role == "gate" or (e.role == "trigger" and trigger_as == "choice"):
            return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.",
                    "criteria": {"yes": t, "no": f, "unknown": u}}
        if e.role == "trigger" or (e.role == "soft" and soft_predicate_as == "noul" and not c.get("levels")):
            return {"type": "noul", "instructions": q, "criteria": {"true": t, "false": f}}
        if e.role == "soft" and soft_predicate_as == "choice" and not c.get("levels"):
            return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.",
                    "criteria": {"yes": t, "no": f, "unknown": u}}
        levels = [_fill(x, P) for x in (c.get("levels") or [f, t])]
        return {"type": "score", "instructions": q, "criteria": levels}
    if kind == "categorical":
        opts = {k: _fill(v, P) for k, v in c["options"].items()}
        if e.role == "gate":
            if "unknown" not in opts:
                opts["unknown"] = UNKNOWN_DEFAULT
            return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.",
                    "criteria": opts}
        if e.role == "trigger" and trigger_as == "choice":
            if "unknown" not in opts:
                opts["unknown"] = UNKNOWN_DEFAULT
            return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.", "criteria": opts}
        if e.role == "trigger":
            acc = [k for k in e.accept]
            acc_text = "; ".join(opts[k] for k in acc)
            rest = "; ".join(v for k, v in opts.items() if k not in acc and k != "unknown")
            return {"type": "noul", "instructions": q + f" Evaluate the statement: the answer is one of [{', '.join(acc)}].",
                    "criteria": {"true": acc_text, "false": rest or "The answer is none of the accepted options."}}
        levels = [v for k, v in opts.items() if k != "unknown"]
        return {"type": "score", "instructions": q, "criteria": levels}
    # scale
    levels = [_fill(x, P) for x in c["levels"]]
    if e.role == "soft":
        return {"type": "score", "instructions": q, "criteria": levels}
    if e.role == "gate":
        crit = {f"l{i}": txt for i, txt in enumerate(levels)}
        crit["unknown"] = _fill(c.get("unknown", UNKNOWN_DEFAULT), P)
        return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.", "criteria": crit}
    m = int(e.min_level)
    if trigger_as == "choice":
        crit = {f"l{i}": txt for i, txt in enumerate(levels)}
        crit["unknown"] = _fill(c.get("unknown", UNKNOWN_DEFAULT), P)
        return {"type": "choice", "instructions": q + " Select unknown when the evidence is insufficient.", "criteria": crit}
    return {"type": "noul", "instructions": q + " Evaluate the statement: the highest applicable level is at least level "
            f"{m} of {len(levels) - 1}, where the levels in order are: " + " | ".join(f"{i}: {t}" for i, t in enumerate(levels)),
            "criteria": {"true": " OR ".join(levels[m:]), "false": " OR ".join(levels[:m])}}


def gate_accept_keys(e: Entry, c: dict) -> list[str]:
    """Option keys that pass a gate."""
    if c["kind"] == "scale":
        return [f"l{i}" for i in range(int(e.min_level), len(c["levels"]))]
    return list(e.accept or ["yes"])


def entry_after_date(e: Entry, c: dict, icp: Icp) -> str | None:
    if not icp.use_after_date or e.after_date is False:
        return None
    if isinstance(e.after_date, str):
        return e.after_date
    tmpl = c.get("after_date")
    if not tmpl:
        return None
    return _fill(str(tmpl), e.params)


@dataclass
class Group:
    id: str
    advanced_settings: dict | None
    questions: dict           # qid -> question
    entries: list[Entry]


def render(icp: Icp, lib: dict, run_date: dt.date) -> list[Group]:
    """Groups of questions, one request each. Group 'main' has no after_date; others are keyed by their date."""
    resolve_params(icp, run_date)
    groups: dict[str, Group] = {}
    for e in icp.entries:
        c = lib[e.criterion]
        q = render_question(e, c, icp.soft_predicate_as, icp.trigger_as)
        rendered = len(json.dumps({e.id: q}, ensure_ascii=False))
        if rendered > MAX_RENDERED_CHARS:
            raise IcpError(f"{e.id}: rendered question is {rendered} chars, over the {MAX_RENDERED_CHARS} limit")
        ad = entry_after_date(e, c, icp)
        if icp.layout == "split":
            gid = e.id
        elif icp.layout == "topic":
            gid = c.get("evidence", "main") + ("" if ad is None else f"_after_{ad}")
        else:
            gid = "main" if ad is None else f"after_{ad}"
        g = groups.get(gid)
        if g is None:
            adv: dict = {}
            if ad:
                adv["after_date"] = ad
            if icp.location:
                adv["location"] = icp.location
            g = groups[gid] = Group(gid, adv or None, {}, [])
        g.questions[e.id] = q
        g.entries.append(e)
    for g in groups.values():
        if len(g.questions) > MAX_QUESTIONS_PER_REQUEST:
            raise IcpError(f"group {g.id} has {len(g.questions)} questions; the limit is {MAX_QUESTIONS_PER_REQUEST}")
    return list(groups.values())


def icp_to_dict(icp: Icp) -> dict:
    def ent(e: Entry) -> dict:
        d = {"role": e.role, "criterion": e.criterion, "id": e.id, "params": e.params}
        if e.accept is not None:
            d["accept"] = e.accept
        if e.min_level is not None:
            d["min_level"] = e.min_level
        if e.role == "soft":
            d["weight"] = e.weight
        if e.after_date is not None:
            d["after_date"] = e.after_date
        return d
    return {"name": icp.name, "description": icp.description, "floor": icp.floor, "params": icp.params,
            "state": icp.state, "use_after_date": icp.use_after_date, "location": icp.location,
            "layout": icp.layout, "soft_predicate_as": icp.soft_predicate_as, "trigger_as": icp.trigger_as,
            "gates": [ent(e) for e in icp.gates], "triggers": [ent(e) for e in icp.triggers],
            "soft": [ent(e) for e in icp.soft]}


def icp_from_dict(d: dict) -> Icp:
    def ent(x: dict) -> Entry:
        return Entry(role=x["role"], criterion=x["criterion"], id=x["id"], params=dict(x.get("params") or {}),
                     accept=x.get("accept"), min_level=x.get("min_level"), weight=float(x.get("weight", 1.0)),
                     after_date=x.get("after_date"))
    return Icp(name=d["name"], floor=float(d["floor"]), gates=[ent(x) for x in d["gates"]],
               triggers=[ent(x) for x in d["triggers"]], soft=[ent(x) for x in d["soft"]],
               params=dict(d.get("params") or {}), state=dict(d.get("state") or {}),
               use_after_date=bool(d.get("use_after_date", True)), location=d.get("location"),
               description=d.get("description", ""), layout=d.get("layout", "topic"),
               soft_predicate_as=d.get("soft_predicate_as", "noul"), trigger_as=d.get("trigger_as", "noul"))
