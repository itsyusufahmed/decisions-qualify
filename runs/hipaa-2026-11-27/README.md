# The HIPAA-gap funnel, 2026-11-27

The worked example of `decisions-qualify`: three staged runs for one buyer. Each stage's input is the previous stage's `fit.csv`; the rule files are `../../icps/hipaa/stage1_security.yaml`, `stage2_customers.yaml` and `stage3_growth.yaml`. Each `stage<N>/` folder here holds that stage's `funnel.md`, `funnel.json` and `manifest.json`; `stage3/` also holds `tiers.md` and `tiers.json`. The company rows (`fit.csv`, `tier1.csv`, the raw responses) are not published: the input is a company database's organization search whose terms do not allow republishing rows.

## The buyer and the list

A compliance-automation vendor wants to sell its HIPAA module. Its best prospect is a US software company that already holds SOC 2 (a compliance program and a budget exist), sells into healthcare (its customers will raise HIPAA), has not stated HIPAA compliance or a BAA (the gap is the sale), and is growing (new deals bring the procurement question). No database can produce this list. Two of the four facts, a live seller role and a recent round, exist as columns in some; the two that define the lead, SOC 2 stated and HIPAA not stated, are in none, and the list needs all four on the same company. This run built it on 2026-11-27.

| Stage | Asked of | The question (one request per company) | Passes if | Out | Cost |
|---|---|---|---|---|---|
| 0, the database | | US headquarters, software, 201 to 5,000 employees | filter | 19,476 listed, 17,801 with a website | $0 |
| 1, the security page | 17,801 | States SOC 2? States HIPAA compliance or signs BAAs? | SOC 2 yes, HIPAA no | 1,742 | $17.80 |
| 2, the customer pages | 1,742 | Markets its product to healthcare? | yes | 748 | $1.74 |
| 3, careers and funding (two requests) | 748 | A seller role live today? A round in the last 18 months? | either yes | Tier 1 **291**, Tier 2 195 | $1.50 |

Tier 1 is the call list: all four facts hold. Tier 2 holds the first three and is not growing yet. Companies whose answer was undetermined at the 0.8 floor went to review instead of a bin: 10,989 at stage 1, 506 at stage 2, 262 at stage 3. Stage 1's review is the largest bin in the run, 61.7% of the input: for 58% of its undetermined SOC 2 answers the API's leading option was `unknown`, the question's "no security, trust or compliance page found", and the rest leaned yes or no below the floor (the breakdown is under Stage 1's review below). For this buyer a company that does not clearly state SOC 2 is not a prospect yet, so that list is where a looser floor or a human look would add to Tier 1, not a loss. In all: 21,039 requests, $21.04, 36 min 48 s (2,208 s) of wall clock in paced passes at 540 requests per minute (the documented limit is 600); a stopped first pass of 107 seconds is not counted.

**The database did what databases do; Decisions was asked the rest.** Country, industry and size are database fields, so the list was filtered on them for free: every company the database has, not a sample. From there, the two defining questions have no column anywhere, and the growth questions were asked of the 748 survivors for $1.50 so that every Tier 1 row carries the same kind of receipt, a citation from the company's own careers page or funding news. Each stage asks the question that removes the most companies first and the two-request stage last, so the later, more pointed ones are paid for only on survivors: at $0.001 a request, stage 1 cost $17.80, stage 2 $1.74 and stage 3 $1.50. Asking all four topics of all 17,801 companies would have cost $71.20, and would have asked a company without SOC 2 whether it sells into healthcare, which this buyer does not need to know. Companies under 201 employees were left out on purpose: a first run of 20,000 companies on 2026-11-25, not detailed here, found SOC 2 stated by 21% of US companies labelled 11 to 50 and 33% of those labelled 51 to 200 against 45% at 201 and above, and spent two of its five requests re-reading country and size labels the database already had; this run is built on that lesson.

A request carries up to 100 questions for the same $0.001, all answered from one retrieved evidence set, so questions that live on the same page ride along free. They rank within a tier and never decide:

| Stage | The request reads | Decides on | Rides along, ranking only |
|---|---|---|---|
| 1 | the trust center or security page | SOC 2 stated (Type I or II; "in progress" does not count): must be yes. HIPAA compliance stated or BAAs signed: must be no | ISO 27001 stated; a trust center published; handles PHI or patient data (new on 2026-11-27, unmeasured) |
| 2 | solutions, industry and customer pages | Markets to the healthcare industry (a dedicated page, named healthcare customers, or an explicit statement): must be yes | Names a Fortune 500 or 5,000-plus-employee customer; names two or more customers |
| 3 | the company's own careers page or job board; dated funding news | An SDR, BDR or AE posting live today (Account Manager, Customer Success, Sales Engineer and VP titles do not count); a round announced on or after 2025-05-27 | A software-engineer posting live |

The error rate comes from the public 120-company sample in `../../sample/`, reported in the top-level README, which ships with its truth table, under the same layout and floor: 94.0% per-criterion accuracy on asserted answers across its seven criteria, of which three are asked here (SOC 2, measured there as a soft yes/no and asked here as a gate; the seller-hiring trigger; the funding trigger). Its 92.5% precision on fit is under the sample's own rule, not this one. The HIPAA, healthcare and PHI questions have no truth table and report abstention instead (below).

## The input

The input is a company database's organization search: software and SaaS keyword tags, headquarters in the United States, 201 to 5,000 employees, pulled in four disjoint size bands (19,476 listed; 17,801 unique domains with a website; 1,360 rows had no domain and 315 were duplicates). The database's size band rides along as a passthrough column and decides nothing.

| Step | Companies | Of the step before |
|---|---|---|
| Database filter: US headquarters, software, 201 to 5,000 employees | 19,476 listed | |
| With a website (unique domains) | 17,801 | 91.4% |
| Stage 1: states SOC 2 and does not state HIPAA or a BAA | 1,742 | 9.8% |
| Stage 2: markets to healthcare | 748 | 42.9% |
| Stage 3: a seller role live or a round in 18 months (Tier 1) | **291** | 38.9% |
| Stage 3: neither (Tier 2) | 195 | 26.1% |

## The stages

| | Stage 1, security | Stage 2, customers | Stage 3, careers and funding |
|---|---|---|---|
| Companies in | 17,801 | 1,742 | 748 |
| Requests (HTTP 200) | 17,801 | 1,742 | 1,496 |
| Retried after a 429 or 5xx, then succeeded | 22 | 0 | 0 |
| Companies with a request that failed after retries | 0 | 0 | 0 |
| Fit / review / dropped | 1,742 / 10,989 / 5,070 | 748 / 506 / 488 | Tier 1 291 / review 262 / Tier 2 195 |
| Auto-decided (no human) | 6,812 (38.3%) | 1,236 (71.0%) | 486 (65.0%) |
| Cost | $17.80 | $1.74 | $1.50 |
| Wall clock | 30 min 47 s (1,847 s) | 3 min 14 s (194 s) | 2 min 47 s (167 s) |
| API latency per company, median / p95 | 0.53 s / 0.76 s | 0.53 s / 0.74 s | 1.11 s / 1.45 s |
| Citations per company, median | 10 (min 0, max 10) | 10 (min 0, max 10) | 20 (min 10, max 20) |
| Input tokens per company, mean | 3,499 | 3,223 | 7,167 |

Stage 1 gates: `states_soc2` failed 2,682, unknown 10,913; `states_hipaa` (must be no) failed 2,764, unknown 10,930. Stage 2 gate: `sells_to_industry` (healthcare) failed 488, unknown 506. Stage 3 triggers: `hiring_sales_now` fired 103, unknown 273 (188 on companies where no trigger fired); `raised_since` fired 223, unknown 155 (131 where no trigger fired); both fired on 35 companies. The funnel's unknown counts for triggers are the ones that kept a company out of a bin.

**Stage 1's review.** Of the 10,913 undetermined SOC 2 answers, the API's plurality option was `unknown` (defined in the question as no security, trust or compliance page found) for 6,323, `no` for 3,363 and `yes` for 1,227; only 2,250 were `unknown` at 0.8 or above. On the 9,468 companies with both gates undetermined, the plurality pair was unknown/unknown for 5,313, no/no for 1,953 and yes/no, the gap itself, for 354. 10,855 of 10,989 review companies came back with the maximum ten citations, so pages were retrieved; whether the trust center was among them is what the undetermined answer says it could not settle. The API's own `confidence` field on the SOC 2 answer had a median of 0.99 among fit companies and 0.57 among review companies. The floor re-derives from the saved raw with no request: at 0.7 stage 1 would pass 2,016 companies, at 0.6 2,253, at 0.5 2,551, against 1,742 at 0.8. The run keeps 0.8, the API's documented floor for automatic decisions, and has no truth table for these two questions, so which floor is right is not measured here. The larger part of the review pile is the rule, not the floor: for 8,643 of the 10,989 review companies (79%) the probability that SOC 2 is stated was below 0.2, with the mass split between `no` (a security page exists and makes no claim) and `unknown` (no page found). The gate drops only on a confident `no`, so it keeps the two apart by design; for this buyer they are the same answer. A gate that also fails when its accepted option falls below one minus the floor, as the triggers already do, would re-derive those 8,643 as dropped with no request and leave 2,346 in review (1,613 hedged between 0.2 and 0.8 on SOC 2, 733 clear on SOC 2 but undetermined on HIPAA). A spot check on the run date of 105 review companies' pages, not published because it names companies, found no reachable security or trust page by URL for any of 40 the API had called no-page at 0.8 or above, and SOC 2 text on 1 of the 10 readable security pages it had cited for companies leaning `no`.

**By the database's size label.**

| Size label (employees) | In | SOC 2 yes, HIPAA no | ...and sells into healthcare | Tier 1 | Tier 2 | Review, any stage |
|---|---|---|---|---|---|---|
| 201-350 | 6,705 | 670 | 270 | **99** | 83 | 4,553 |
| 351-500 | 2,649 | 292 | 124 | **60** | 25 | 1,810 |
| 501-1000 | 4,285 | 398 | 174 | **67** | 44 | 2,831 |
| 1001-5000 | 4,162 | 382 | 180 | **65** | 43 | 2,563 |

**Abstention on the questions without a truth table.** `sells_to_industry` (healthcare) was asserted at the floor for 1,236 (71.0%) of 1,742 companies; `handles_health_data` for 13,856 (77.8%) of 17,801. Neither has been scored against truth; the first decides and the second only ranks, and this write-up says so wherever either appears.

**Cost and time.** $0.001 per request, the pricing page's $1 per 1,000 requests. An ICP of four topics is $4 per 1,000 companies if every company is asked every topic, because one request per company carrying every question, with yes/no facts as two-level scores, gave coin-flip answers on the security question (design decisions 1 and 2 in the top-level README); staged, this run paid only as far as a company got: 21,039 requests, $21.04, $1.18 per 1,000 companies in. 36 min 48 s (2,208 s) of wall clock. The first pass at 20 concurrent requests with no pacing sent 600 requests in 17 seconds, hit the one-minute limit, and every request after that failed its retries until the window rolled; it was stopped after 107 seconds at 1,325 sent (1,200 ok) and resumed with request starts paced to 540 per minute (`--rpm`), which the engine now does by default; the stage 1 wall clock above is the paced pass. Nothing saved was lost: a rerun sends only what is missing.

## Limitations of this run

- **This run has no truth table.** Its error rate is the sample's, under the same layout and floor, for the criteria the sample covers. The HIPAA, healthcare and PHI questions have none at all; the two that decide report abstention only, and SOC 2 was measured as a soft yes/no, not as the gate it is here.
- **The company rows are not published.** The input came from a company database whose terms do not allow republishing rows, so the run ships funnels, manifests and counts; Tier 1 and Tier 2 are files the tool writes on your own list.
- **The HIPAA gap is read from public pages.** A company can hold HIPAA compliance and not say so on its trust center; the gate reads what is stated, which is also what a prospect's procurement team reads.
- **Stage 1 left 61.7% of its input undetermined, mostly by the rule's design.** For 79% of those companies the API gave SOC 2 under a 0.2 chance of being stated, split between no page found and a page with no claim; the gate drops only on a confident `no`, so they went to review instead. A stricter gate rule or a looser floor re-derives them with no request (see Stage 1's review above). A trust center on a subdomain or a hosted portal can still be missed or read without confidence.
- **The input is the whole of a database filter**, and that filter is a choice, not a market.

## Regenerating the tables

Regenerate any table here from a run folder with `decisions-qualify derive --run <stage> --by pull_employee_band` and `decisions-qualify tiers --run <stage3>`; both read saved responses and make no API call. The run folders published here carry the funnels and manifests only, so these commands apply to a run of your own.
