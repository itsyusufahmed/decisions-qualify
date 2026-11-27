"""decisions-qualify command line.

  decisions-qualify run    --companies companies.csv --icp icps/sample.yaml --run runs/my-run [--yes] [--limit N] [--workers 8] [--rpm 540]
  decisions-qualify derive --run runs/my-run [--floor 0.8] [--by <passthrough column>]
  decisions-qualify score  --run runs/my-run --truth sample/truth.csv
  decisions-qualify review-sheet --run runs/my-run --n 300  # stratified sample for a hand check
  decisions-qualify review-score --run runs/my-run          # precision and per-criterion accuracy from the filled sheet
  decisions-qualify tiers  --run runs/stage3                # Tier 1 / Tier 2 / review CSVs from the last stage of a staged run
  decisions-qualify show   --icp icps/sample.yaml           # print the rendered questions, no request
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

from . import derive as derive_mod
from . import engine, review, score as score_mod, tiers as tiers_mod
from .icp import load_icp, load_library, render

DEFAULT_LIBRARY = str(Path(__file__).resolve().parent.parent / "criteria" / "library.yaml")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="decisions-qualify", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="send one request per company per question group; raw responses saved first")
    r.add_argument("--companies", required=True)
    r.add_argument("--icp", required=True)
    r.add_argument("--library", default=DEFAULT_LIBRARY)
    r.add_argument("--run", required=True, help="run folder, created if missing")
    r.add_argument("--yes", action="store_true", help="actually send (otherwise print the plan and cost)")
    r.add_argument("--limit", type=int)
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--rpm", type=int, default=540, help="requests per minute across all workers; the documented limit is 600 (0 = no pacing)")
    r.add_argument("--run-date", help="YYYY-MM-DD, default today; fills {today} and months_back")
    r.add_argument("--no-derive", action="store_true")
    r.add_argument("--by", action="append", default=[], metavar="COLUMN", help="passed to derive after the run")
    d = sub.add_parser("derive", help="decisions, three CSVs and the funnel from saved raw responses")
    d.add_argument("--run", required=True)
    d.add_argument("--library")
    d.add_argument("--floor", type=float)
    d.add_argument("--by", action="append", default=[], metavar="COLUMN",
                   help="also split the funnel by this passthrough column of the companies CSV (repeatable)")
    s = sub.add_parser("score", help="accuracy, abstention and by-band tables against a truth table")
    s.add_argument("--run", required=True)
    s.add_argument("--truth", required=True)
    s.add_argument("--out", default="accuracy")
    review.add_subcommands(sub)
    tiers_mod.add_subcommands(sub)
    sh = sub.add_parser("show", help="print the rendered questions for an ICP")
    sh.add_argument("--icp", required=True)
    sh.add_argument("--library", default=DEFAULT_LIBRARY)
    sh.add_argument("--run-date")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run_date = dt.date.fromisoformat(a.run_date) if a.run_date else None
        engine.run(a.companies, a.icp, a.library, a.run, workers=a.workers, limit=a.limit, yes=a.yes, run_date=run_date, rpm=a.rpm or None)
        if a.yes and not a.no_derive:
            f = derive_mod.derive(a.run, a.library, by=a.by)
            print(derive_mod.render_funnel(f))
        return 0
    if a.cmd == "derive":
        f = derive_mod.derive(a.run, a.library, a.floor, by=a.by)
        print(derive_mod.render_funnel(f))
        return 0
    if a.cmd == "score":
        res = score_mod.score(a.run, a.truth, a.out)
        print(score_mod.render_accuracy(res))
        return 0
    if hasattr(a, "func"):
        return a.func(a) or 0
    if a.cmd == "show":
        lib = load_library(a.library)
        icp = load_icp(a.icp, lib)
        run_date = dt.date.fromisoformat(a.run_date) if a.run_date else dt.date.today()
        for g in render(icp, lib, run_date):
            print(f"## group {g.id}  advanced_settings={g.advanced_settings}")
            print(json.dumps(g.questions, indent=1, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
