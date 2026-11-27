"""Run an ICP over a company list: one Decisions request per company per question group, raw responses saved first.

runs/<run>/
  manifest.json     the ICP as rendered, the run date, groups, counts, timing
  raw/<slug>__<group>.json   one file per request: company row, request body, response, status, latency
A rerun skips every request that already has a successful raw file, so a crash or a 402 costs nothing twice.
"""

from __future__ import annotations

import concurrent.futures as cf
import csv
import datetime as dt
import json
import re
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

from . import client
from .icp import Group, Icp, icp_to_dict, load_icp, load_library, render


def host_of(website: str) -> str:
    w = website.strip()
    if not re.match(r"^[a-z]+://", w):
        w = "https://" + w
    host = urlparse(w).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def slug_of(website: str) -> str:
    return re.sub(r"[^a-z0-9.-]+", "_", host_of(website)) or "company"


def read_companies(path: str | Path, limit: int | None = None) -> list[dict]:
    rows: list[dict] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = {c.lower().strip(): c for c in reader.fieldnames or []}
        if "website" not in cols and "domain" not in cols:
            raise SystemExit("companies CSV needs a website (or domain) column")
        name_col, web_col = cols.get("name"), cols.get("website") or cols.get("domain")
        seen: set[str] = set()
        for r in reader:
            website = (r.get(web_col) or "").strip()
            if not website:
                continue
            h = host_of(website)
            if h in seen:
                continue
            seen.add(h)
            row = {"name": (r.get(name_col) or h).strip() if name_col else h, "website": website if "://" in website else "https://" + website}
            for k, v in r.items():
                if k not in (name_col, web_col) and k:
                    row[k] = v
            rows.append(row)
            if limit and len(rows) >= limit:
                break
    return rows


def _rel(p: str | Path) -> str:
    """A path as written into the manifest: relative to the working directory when it is inside it."""
    p = Path(p)
    try:
        return str(p.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(p)


def raw_path(run_dir: Path, company: dict, group_id: str) -> Path:
    return run_dir / "raw" / f"{slug_of(company['website'])}__{group_id}.json"



class RateLimiter:
    """Spaces request starts evenly across all workers: at most `rpm` per minute. None means no pacing."""

    def __init__(self, rpm: int | None):
        self.interval = 60.0 / rpm if rpm else 0.0
        self._next = time.monotonic()
        self._lock = threading.Lock()

    def wait(self) -> None:
        if not self.interval:
            return
        with self._lock:
            now = time.monotonic()
            start = max(now, self._next)
            self._next = start + self.interval
        delay = start - now
        if delay > 0:
            time.sleep(delay)

def is_done(p: Path) -> bool:
    if not p.exists():
        return False
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("http_status") == 200
    except Exception:
        return False


def _one(api_key: str, company: dict, group: Group, icp: Icp, run_date: dt.date, out: Path) -> dict:
    state = {"company": company["name"], "website": company["website"], "today": run_date.isoformat(), **icp.state}
    rec = {"company": company, "group": group.id, "run_date": run_date.isoformat(),
           "request": {"state": state, "questions": group.questions, "advanced_settings": group.advanced_settings},
           "requested_at": dt.datetime.now().astimezone().isoformat(timespec="seconds")}
    try:
        res = client.decide(api_key, state, group.questions, group.advanced_settings)
        rec.update(http_status=res.http_status, latency_s=round(res.latency_s, 3), attempts=res.attempts, response=res.response)
    except client.PaymentRequired:
        raise
    except client.DecisionsError as e:
        rec.update(http_status=e.status, error=e.body[:2000], response=None)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(out)
    return rec


def run(companies_csv: str, icp_path: str, library_path: str, run_dir: str, *, workers: int = 8,
        limit: int | None = None, yes: bool = False, run_date: dt.date | None = None, rpm: int | None = 540) -> dict:
    run_date = run_date or dt.date.today()
    lib = load_library(library_path)
    icp = load_icp(icp_path, lib)
    groups = render(icp, lib, run_date)
    companies = read_companies(companies_csv, limit)
    rd = Path(run_dir)
    rd.mkdir(parents=True, exist_ok=True)
    todo = [(c, g) for c in companies for g in groups if not is_done(raw_path(rd, c, g.id))]
    total = len(companies) * len(groups)
    manifest_path = rd / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    manifest.update({
        "icp": icp_to_dict(icp), "icp_file": _rel(icp_path), "library_file": _rel(library_path),
        "companies_file": _rel(companies_csv), "run_date": run_date.isoformat(),
        "groups": [{"id": g.id, "advanced_settings": g.advanced_settings, "questions": g.questions,
                    "question_ids": [e.id for e in g.entries]} for g in groups],
        "companies": len(companies), "requests_planned": total, "price_per_request_usd": client.PRICE_PER_REQUEST_USD,
    })
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(companies)} companies x {len(groups)} request(s) each = {total} requests "
          f"(~${total * client.PRICE_PER_REQUEST_USD:.2f}); {len(todo)} still to send", file=sys.stderr)
    for g in groups:
        print(f"  group {g.id}: {len(g.questions)} questions, advanced_settings={g.advanced_settings}", file=sys.stderr)
    if not yes:
        print("dry run: pass --yes to send", file=sys.stderr)
        return manifest
    if not todo:
        print("nothing to send", file=sys.stderr)
        return manifest
    api_key = client.load_api_key()
    started = time.monotonic()
    manifest.setdefault("started_at", dt.datetime.now().astimezone().isoformat(timespec="seconds"))
    stop = threading.Event()
    ok = fail = 0
    lock = threading.Lock()
    limiter = RateLimiter(rpm)
    manifest["workers"], manifest["rpm"] = workers, rpm

    def job(c: dict, g: Group):
        if stop.is_set():
            return None
        limiter.wait()
        return _one(api_key, c, g, icp, run_date, raw_path(rd, c, g.id))

    payment_stop = False
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(job, c, g) for c, g in todo]
        for i, fut in enumerate(cf.as_completed(futs), 1):
            try:
                rec = fut.result()
            except client.PaymentRequired:
                if not payment_stop:
                    print("\nHTTP 402 Payment Required: the prepaid balance is exhausted. Stopping; "
                          "nothing already saved is lost.", file=sys.stderr)
                payment_stop = True
                stop.set()
                continue
            if rec is None:
                continue
            with lock:
                if rec.get("http_status") == 200:
                    ok += 1
                else:
                    fail += 1
            if i % 25 == 0 or i == len(todo):
                print(f"  {i}/{len(todo)} sent, {ok} ok, {fail} failed, {time.monotonic() - started:.0f}s", file=sys.stderr)
    manifest["finished_at"] = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    manifest["wall_clock_s"] = round(manifest.get("wall_clock_s", 0) + time.monotonic() - started, 1)
    manifest["requests_ok"] = sum(1 for c in companies for g in groups if is_done(raw_path(rd, c, g.id)))
    manifest["requests_failed_last_pass"] = fail
    manifest["stopped_on_402"] = payment_stop
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    if payment_stop:
        sys.exit(2)
    return manifest
