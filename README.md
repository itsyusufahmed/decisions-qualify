# decisions-qualify

Cut a wide company list down to the accounts that match an ICP with Parallel's Decisions API: one typed question per criterion, asked in stages so the pointed questions are paid for only where they mean something, a receipt on every decision, and a stated error rate.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/funnel-dark.svg">
  <img alt="The three-stage funnel of the worked example: 17,801 companies in, 291 in Tier 1, $21.04" src="docs/funnel-light.svg" width="100%">
</picture>

*The worked example, `runs/hipaa-2026-11-27/`: each stage is one request per company and later stages are asked only of survivors.*

## What it does

A company database already knows country, industry and size, so a list is filtered on those for free. The questions that decide a deal mostly have no column anywhere: which frameworks a trust center states, which industries the customer pages name, whether a BAA is offered. Those are what the Decisions API is asked; a fact a database does carry can still be asked when the receipt from the company's own page is worth the request. Each criterion in an ICP file becomes one typed question; same-topic questions share a request; a gate must hold, any one trigger suffices, soft criteria only rank. Stages chain runs so that a pointed question is paid for only on the companies where its answer still matters. Every decision carries its probabilities, the citations the API returned and its cost, and the error rate is measured on a public 120-company sample that ships with its truth table.

**Worked example.** `runs/hipaa-2026-11-27/`: a compliance vendor's list of US software companies that state SOC 2, do not state HIPAA, sell into healthcare and are growing, built from 17,801 companies on 2026-11-27.

| Stage | Asked of | The question (one request per company) | Passes if | Out | Cost |
|---|---|---|---|---|---|
| 0, the database | | US headquarters, software, 201 to 5,000 employees | filter | 19,476 listed, 17,801 with a website | $0 |
| 1, the security page | 17,801 | States SOC 2? States HIPAA compliance or signs BAAs? | SOC 2 yes, HIPAA no | 1,742 | $17.80 |
| 2, the customer pages | 1,742 | Markets its product to healthcare? | yes | 748 | $1.74 |
| 3, careers and funding (two requests) | 748 | A seller role live today? A round in the last 18 months? | either yes | Tier 1 **291**, Tier 2 195 | $1.50 |

Tier 1 is the call list; Tier 2 holds the first three facts without the growth signal. 21,039 requests, $21.04, 36 min 48 s of paced wall clock. At $0.001 a request, four topics asked of every company come to $4 per 1,000 companies ($71.20 here); staged, the run paid $1.18 per 1,000. Companies undetermined at the 0.8 floor went to review instead of a bin, 10,989 of them at stage 1; the buyer, that review pile, the by-size table and the run's own limitations are in the folder's README.

Every table in this README is regenerated from saved responses with `decisions-qualify derive`, `score` and `tiers`, no API call needed. The sample runs ship with their raw responses; the worked example ships its funnels and manifests.

## Architecture

```
companies.csv   icp.yaml   criteria/library.yaml
      \            |            /
       \     render questions  /            one Decisions request per question group,
        \          |          /             per company; raw JSON saved before anything else
         +--->  decisions-qualify run  -------->  runs/<run>/raw/<company>__<group>.json
                                                   |
                       decisions-qualify derive    |   three-valued logic, no network; --by splits the funnel
                                                   v   by any passthrough column of the input
                     fit.csv   review.csv   dropped.csv   decisions.jsonl   funnel.md
                                                   |
                       decisions-qualify score     |   against sample/truth.csv (or your own)
                                                   v
                                  accuracy.md  accuracy_cells.csv
                                                   |
                       decisions-qualify review-sheet / review-score    a stratified hand check
                                                   |
                       decisions-qualify tiers    |   a staged run: the last stage's fit / no-trigger / review
                                                   v   as Tier 1 / Tier 2 / review, ranked
                        tier1.csv   tier2.csv   review.csv   tiers.md
```

- `decisions_qualify/client.py`: the HTTP call. Retries on 429 and 5xx, stops at once on 402 (prepaid balance gone).
- `decisions_qualify/icp.py`: the ICP file and the criteria library, rendered into `choice`, `noul` and `score` questions.
- `decisions_qualify/engine.py`: the run. Bounded concurrency, one raw file per request, reruns skip what is saved.
- `decisions_qualify/derive.py`: raw responses to decisions, CSVs and the funnel report, optionally split by a column of the input.
- `decisions_qualify/score.py`: accuracy, abstention and by-band tables against a truth table, plus decision-level precision.
- `decisions_qualify/review.py`: a stratified review sheet for a human check and the scores computed from it.
- `decisions_qualify/tiers.py`: Tier 1, Tier 2 and review files from the last stage of a staged run, ranked by triggers fired and the carried soft signals.
- `criteria/library.yaml`: 34 generic criteria with tested wording and a measured note on each (33 probed; `handles_health_data` added on 2026-11-27, not yet measured).
- `icps/`: the sample ICP in five layouts, a copy of it for a list of your own (`scale.yaml`, funding cutoff resolved from the run date), the three HIPAA-gap stage files in `icps/hipaa/`, and a probe that asks every library criterion once.
- `sample/`: 120 companies with a web-presence band, and a 7-criterion truth table with source URLs.
- `runs/`: the runs behind every number here. `sample-topic` keeps its raw folder open; the other sample runs pack it as `raw.tar.gz`, which `derive` reads in place; `hipaa-2026-11-27/stage1`, `stage2` and `stage3` hold the funnels and manifests of the worked example (stage 3 also its tier tables; the folder's README is the write-up); its input rows and raw responses are not published.

## Quick start

```bash
git clone https://github.com/itsyusufahmed/decisions-qualify && cd decisions-qualify
uv sync                                   # Python 3.11+, pyyaml; creates .venv and installs the decisions-qualify command

# no key, no spend: the sample run ships its raw responses, so its funnel, CSVs and accuracy tables rebuild offline
uv run decisions-qualify derive --run runs/sample-topic                                   # fit.csv, review.csv, dropped.csv, funnel.md
uv run decisions-qualify score  --run runs/sample-topic --truth sample/truth.csv          # accuracy.md against the truth table
uv run decisions-qualify show   --icp icps/sample.yaml                                    # the exact questions the API was asked

# with a key: cp .env.example .env and put PARALLEL_API_KEY in it (or export it)
uv run decisions-qualify run --companies sample/companies.csv --icp icps/sample.yaml --run runs/my-run          # plan and cost, sends nothing
uv run decisions-qualify run --companies sample/companies.csv --icp icps/sample.yaml --run runs/my-run --yes    # send: $0.60
uv run decisions-qualify score --run runs/my-run --truth sample/truth.csv                                      # your run against the truth table
uv run decisions-qualify review-sheet --run runs/my-run --n 50                                                 # a hand-check sheet
uv run pytest                                                                                                  # offline tests

# a list of your own, split the funnel by a column it carries; requests are paced to 540 per minute (--rpm; the documented limit is 600)
uv run decisions-qualify run --companies your_list.csv --icp icps/scale.yaml --run runs/my-scale --by segment --yes

# a staged funnel: each stage's input is the previous stage's fit.csv, and tiers come from the last stage
uv run decisions-qualify run --companies your_list.csv        --icp icps/hipaa/stage1_security.yaml  --run runs/hipaa/stage1 --yes
uv run decisions-qualify run --companies runs/hipaa/stage1/fit.csv --icp icps/hipaa/stage2_customers.yaml --run runs/hipaa/stage2 --yes
uv run decisions-qualify run --companies runs/hipaa/stage2/fit.csv --icp icps/hipaa/stage3_growth.yaml    --run runs/hipaa/stage3 --yes
uv run decisions-qualify tiers --run runs/hipaa/stage3                                       # tier1.csv, tier2.csv, review.csv
```

Your own list: a CSV with `name` and `website` columns (extra columns pass through to the output and can split the funnel with `--by`; a previous stage's answers pass through the same way, which is how `tiers` ranks). Your own ICP: copy `icps/sample.yaml`, pick criteria from `criteria/library.yaml`, set `accept` lists and `params`. `decisions-qualify run` without `--yes` prints the request count and cost and sends nothing; with `--yes` it prints them again and sends. Your own buyer: copy the three stage files and change the criteria, the industry and the frameworks. A run stopped by a crash or an exhausted balance resumes with the same command; saved requests are not sent twice.

## How it works

**The ICP file** sorts criteria into three roles. Gates must hold. Triggers: any one suffices. Soft criteria add a score and never route.

```yaml
floor: 0.8
params: {months_back: 18}
gates:
  - {criterion: hq_country, accept: [united_states]}
  - {criterion: employee_band, accept: ["51_200", "201_1000", "1001_plus"]}
triggers: [hiring_sales_now, raised_since]
soft: [states_soc2, public_pricing, hiring_ai_ml_now]
```

**Each criterion becomes one Decisions question.** A gate is a `choice` question with an `unknown` option, so insufficient evidence is an explicit outcome. A trigger is a `noul` question: the probability the statement is true. A soft criterion is a `score` over ordered levels, or, for a yes/no criterion, a `noul`. The library holds three kinds of criteria (predicate, categorical, scale) and the role fixes the rendering; `decisions-qualify show` prints the exact request.

**Requests are grouped by evidence.** Every criterion in the library carries an `evidence` tag (firmographics, careers, funding, security, pricing, product, customers, news, blog). The default layout sends one request per tag, so the two hiring questions share one careers-page retrieval and the security question does not compete with them. A question that sets an evidence date (`after_date`) always gets its own request, because the API applies that setting to the whole call.

**Three-valued logic, per company.** For a gate, the probabilities of the accepted options are summed; the gate passes at or above the floor, fails if the rejected options reach the floor, and is otherwise undetermined. A trigger fires at or above the floor, is confidently absent at or below one minus the floor, and is otherwise undetermined. Then:

- any gate fails: **dropped**, with the failing gate named, even if another answer is unknown;
- every trigger confidently absent: **dropped**, `no_trigger`;
- every gate passes and a trigger fires: **fit**;
- anything else: **review**, with the undetermined criteria named.

A refusal counts as undetermined. The floor is a parameter of `derive`, so a stricter or looser rule re-derives from the saved raw responses with no API call.

**Receipts.** Every output row carries every answer, its probability, the citation URLs the API returned for that company, the request count, input tokens, latency and cost. `decisions.jsonl` keeps the full answer objects. The CSVs import into any CRM or spreadsheet as they are.

**When a run stops.** Every response is on disk before anything else happens, so the recovery is always the same command again; it sends only the requests that have no saved response.

- A `429` means the per-minute limit (600 documented): the client waits 15, 30 and 45 seconds and retries. If the run was started with concurrency above the default pacing, restart it with `--rpm 540` or lower.
- A `402` means the prepaid balance is gone: the run stops at once rather than failing request by request. Top up, run the same command.
- A `5xx` or a dropped connection is retried three times, then left for the rerun.
- A refusal is a normal response: the answer is recorded as unknown and the company goes to review, with the criterion named.
- Ctrl-C, a crash or a closed laptop lose nothing; `derive` on the partial folder shows what is decided so far.

### Design decisions

Each of these was measured on the 120-company sample. The runs are in `runs/`.

1. **One request per evidence topic, not one per company.** The API shares one retrieved evidence set across every question in a request. On 120 companies, switching from one request per company to one per evidence topic (5 per company) and, in the same step, asking the three yes/no soft criteria as probabilities instead of two-level scores raised accuracy on asserted answers from 80.7% to 94.0%. These runs do not separate the two changes. The gain sits mostly on the criteria whose form also changed: SOC 2 statement 53.3% to 95.3%, public pricing 52.7% to 95.5%, while headquarters, headcount and funding stayed above 94% in both layouts. One criterion isolates the layout: the seller-hiring trigger was a probability in both runs and rose from 74.4% to 83.3%, so the layout carries part of the gain; how much of the rest is layout and how much is question form is not measured. One request per question (7 per company) added nothing measurable over topic (94.6% against 94.0% overall) for 40% more cost.

   | Layout | Requests per company | Accuracy on asserted | Asserted | Wrong at 0.9 | SOC 2 | Pricing | Cost per 1,000 |
   |---|---|---|---|---|---|---|---|
   | grouped (one request, plus one for the dated question; yes/no soft criteria as two-level scores) | 2 | 80.7% | 77.1% | 39 of 416 | 53.3% | 52.7% | $2 |
   | topic (default) | 5 | 94.0% | 80.4% | 17 of 555 | 95.3% | 95.5% | $5 |
   | split (one per question) | 7 | 94.6% | 80.5% | 19 of 534 | 93.6% | 93.4% | $7 |

2. **Yes/no soft criteria are asked as `noul`, not as a two-level `score`.** In the grouped run the three criteria asked as two-level scores were the ones that failed; in a ten-company probe the same facts asked as `noul` in their own request were right 9 of 9 times on each of the two criteria, which again changed form and request together, so the form's own share of the gain is not isolated. The library keeps real ordered scales (pricing transparency, how central AI is) as `score` questions.

3. **The evidence-date setting stays on for dated criteria.** With `after_date` on the funding question: 94.2% on asserted answers, 6 wrong. Without it: 92.3%, 8 wrong. Same coverage. All the remaining errors were confident false positives on companies whose last round predates the cutoff.

4. **Triggers default to `noul`; `choice` is available.** Asking the two triggers as `choice` with an `unknown` option (`icps/sample_choice_triggers.yaml`) cut true fits dropped from 3 to 1 but sent 33 companies to review instead of 22, because the seller-hiring question then abstained on 75% of companies. Set `trigger_as: choice` when a wrong drop costs more than a review.

5. **Raw first.** Every response is written to disk before any decision is derived. The three CSVs, the funnel and the accuracy tables are functions of the raw folder and the ICP; a rule or floor change costs nothing.

6. **A confident no on a gate beats an unknown elsewhere.** A company headquartered outside the accepted countries at 0.96 is dropped even if its headcount came back unknown. This is what makes 82% of the sample auto-decidable; the price is the 3 true fits dropped, all three on a confident wrong gate or a confident wrong no on both triggers.

7. **Stages, not one pass.** A later stage is a run whose input is the previous stage's `fit.csv`. The question that removes the most companies goes first, the two-request stage last, and the pointed ones are asked only of survivors, so the pointed stage is small (stage 3 of the HIPAA-gap run: 748 companies) and a question is never asked of a company for which its answer changes nothing. On that run the four topics cost $21.04 instead of $71.20 for all four on everyone. A re-rule inside a stage is still free, from the saved raw; a new question is a new request only on the rows that reach it.

8. **A negative gate can define the lead.** `accept: ["no"]` on a predicate gate keeps the companies that do *not* state a fact. The HIPAA-gap list is defined by what a trust center has not said, which no database records.

**Parallel's documented pattern, and this one.** The docs describe one request per entity carrying related questions, up to 100, priced to run on every record, with CRM enrichment, eligibility checks and agent guardrails as the use cases; no page describes staging or a cascade. The one rule taken from them is to group same-topic questions in one request. Three things here are findings from the runs, not from the docs: one request per evidence topic instead of per company, together with yes/no facts as probabilities (decisions 1 and 2, about 13 points on the truth table between them), stages (decision 7), and the negative gate (decision 8).

## Accuracy and cost, from the sample

All figures from the default layout (`icps/sample.yaml`, `runs/sample-topic`), 120 companies, run date 2026-11-25, truth table as of 2026-11-10. A run of your own has no truth table unless you write one; the worked example shares this layout, the floor and three of these criteria, so these are the error rates it points to.

| Measure | Value |
|---|---|
| Companies in / fit / review / dropped | 120 / 41 / 22 / 57 |
| Auto-decided (fit or dropped, no human) | 98 of 120 (81.7%) |
| Precision on fit, against the truth table's own verdict | 92.5% (37 of 40 verifiable) |
| True fits dropped by a confident wrong answer | 3 of 55 |
| True fits sent to review | 15 of 55 |
| Accuracy of auto-decided companies | 93.8% |
| Per-criterion accuracy on asserted answers, 7 criteria, 826 cells | 94.0% (624 of 664), 80.4% asserted |
| Wrong at probability 0.9 or above | 17 of 555 |
| Cost | $0.60 for 120 companies: $5 per 1,000 companies |
| Wall clock | 43.5 s at 8 concurrent requests |

**Per criterion.** Asserted means a confident answer at the 0.8 floor; accuracy is over asserted answers. Cells whose truth could not be established (14 of 840) are left out.

| Criterion | Role | With truth | Asserted | Correct | Wrong | Accuracy | Asserted share | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| `hq_country` | gate | 119 | 114 | 113 | 1 | 99.1% | 95.8% | 0 (108) |
| `employee_band` | gate | 119 | 99 | 96 | 3 | 97.0% | 83.2% | 2 (78) |
| `raised_since` (18 months) | trigger | 118 | 104 | 98 | 6 | 94.2% | 88.1% | 6 (96) |
| `hiring_sales_now` | trigger | 118 | 72 | 60 | 12 | 83.3% | 61.0% | 3 (41) |
| `states_soc2` | soft | 118 | 107 | 102 | 5 | 95.3% | 90.7% | 4 (101) |
| `public_pricing` | soft | 120 | 89 | 85 | 4 | 95.5% | 74.2% | 1 (77) |
| `hiring_ai_ml_now` | soft | 114 | 79 | 70 | 9 | 88.6% | 69.3% | 1 (54) |
| All | | 826 | 664 | 624 | 40 | 94.0% | 80.4% | 17 (555) |

**By web presence.** The sample carries a thin / medium / rich band from a count of public signals (blog, press page, funding profile, news coverage, review-site listing). Accuracy does not move with it: thin 94.6% (209 of 221), medium 93.9% (292 of 311), rich 93.2% (123 of 132). Asserted share: thin 82.5%, medium 79.7%, rich 78.6%.

**Decision level.** The truth table's own verdict under the sample rule is 55 fit, 64 not fit, 1 unverifiable.

| | Count |
|---|---|
| Fit, of which truly fit | 40, 37 (precision 92.5%) |
| Dropped, of which truly not fit | 57, 54 (precision 94.7%) |
| Dropped but truly fit | 3 |
| Review, of which truly fit | 22, 15 |
| Accuracy of auto-decided companies | 93.8% |

**The hiring criteria are live facts.** The truth table reads them as of 2026-11-10; the run is from 2026-11-25. The 21 hiring cells where the run disagreed with the truth were re-read on the run date from the company's public job board (the ATS JSON feed where there is one, else the careers page): in 14 the posting was still live and the run's confident `no` was wrong; in 1 a posting had opened since and the run was right; 6 could not be read by script. The errors on these two criteria are mostly false negatives: a `noul` question answered `no` at 0.8 or above about a board that lists the role.

**Rate limit.** The documented limit is 600 requests per minute. In the split run (840 requests, 8 concurrent) 17 requests were retried after a 429 or 5xx response before succeeding; the other sample runs had none. The worked example at 20 concurrent requests with no pacing hit the limit in 17 seconds; paced to 540 per minute (`--rpm`, now the default) it retried 22 of its 21,039 requests, all in stage 1. The limit is a rolling minute, so a 429 now waits 15, 30 and 45 seconds. A request that still fails after its retries is left for a rerun of the same command, which sends only what is missing.

**The whole library** (`icps/library_probe.yaml`, `runs/library-probe-20`): 33 criteria asked once each on 20 sample companies, 10 requests per company ($10 per 1,000), median 5.6 s per company, no refusals in 660 answers. Ten criteria abstained on more than half the companies when asked as gates (seller, AI, engineering and in-country hiring, self-hosted deployment, mobile app, model provider named, leadership change, engineering blog, partner program); the library marks each. Only the seven sample criteria have a truth table; the other 26 carry abstention counts, not accuracy. `handles_health_data` was added on 2026-11-27 for the worked example and has not been probed; it ranks and never gates.

## Limitations

- **The worked example has no truth table and does not publish its rows.** Its error rate is the sample's, for the three criteria the sample covers; its HIPAA, healthcare and PHI questions report abstention only, and 61.7% of its stage 1 input went to review, mostly by the gate rule's design. Its README has the breakdown and the limits of reading a compliance gap from public pages.
- **Citations are per request, not per answer.** The API returns one `citations` array for the call. In the default layout a request holds one to two questions, so the receipt is close to the answer, but nothing maps a URL to a specific answer.
- **Facts that are not on the public web come back unknown, or wrong.** Headcount is read from public pages and aggregators, not from a logged-in source; the three headcount errors in the sample are all one band too low on companies near a boundary. Ten library criteria abstain on most companies.
- **The two hiring criteria are live facts** and their errors are mostly confident false negatives (see above). Treat a `no` on a hiring trigger as weaker than its probability says, or ask it as `choice`.
- **The truth table is a model-judged set with human rulings on disagreements, as of 2026-11-10**, with a source URL per cell. It is not a hand-labelled gold set. Funding answers were graded against an 18-month cutoff fixed to that date.
- **One sample, one rule.** 120 B2B software companies, 76% US-headquartered, 58% in the 201 to 1,000 band. The decision-level numbers depend on the rule as much as on the API.
- **The evidence-date setting is a preference, not a filter**, per the API reference ("prefer sources published on or after"). Old rounds reported on recent pages still produce false positives on the funding criterion.
- **Probabilities are not calibrated here.** The floor of 0.8 is the API's documented pattern for automatic decisions; this repo measures what it does on this sample and does not fit a calibration curve.
- **A refusal is possible on any question** and is treated as unknown. None occurred in the 4,200 answers of the five sample runs, the 660 of the library probe or the 96,475 of the worked example.

## Changes from the plan

1. The plan was one request per company carrying every criterion, with yes/no soft criteria as two-level scores. Measured, that combination loses about 13 points of accuracy on asserted answers, most of it on two criteria; the two changes were made together (items 1 and 2). The default became one request per evidence topic; the one-request layout stays available (`layout: grouped`) and its run is published.
2. The plan asked soft yes/no criteria as two-level `score` questions. They are asked as `noul` by default; `soft_predicate_as: score` keeps the planned form.
3. The plan set `after_date` on recency criteria within the same request. The API applies it to the whole call, so such questions go in their own request in every layout.
4. The plan read the hiring truth at run time. The truth table is used as of 2026-11-10 instead, and the disagreement cells were re-read from the live boards on the run date and reported separately.
5. A `trigger_as: choice` option was added after the hiring false negatives appeared; the plan had triggers as `noul` only.
6. The API returns a `confidence` field on choice and score answers that the quickstart does not describe. It is saved in the raw responses and not used.
7. The plan was one wide list under one rule. The worked example is a staged funnel on a database filter, for which the `tiers` command, the `--rpm` pacing and the negative gate were added; `derive --by` reports any funnel against a passthrough column of the input.

## License

MIT. See `LICENSE`.
