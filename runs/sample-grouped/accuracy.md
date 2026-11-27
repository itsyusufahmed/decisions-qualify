# Accuracy against the truth table (floor 0.8)

Asserted = a confident answer at the floor. Accuracy is over asserted answers; coverage is the asserted share. Cells whose truth could not be established are left out of every rate and counted apart.

| Criterion | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| `employee_band` | 119 | 100 | 96 | 4 | 19 | 96.0% | 84.0% | 2 (82) |
| `hiring_ai_ml_now` | 114 | 73 | 59 | 14 | 41 | 80.8% | 64.0% | 4 (29) |
| `hiring_sales_now` | 118 | 86 | 64 | 22 | 32 | 74.4% | 72.9% | 8 (44) |
| `hq_country` | 119 | 111 | 111 | 0 | 8 | 100.0% | 93.3% | 0 (107) |
| `public_pricing` | 120 | 74 | 39 | 35 | 46 | 52.7% | 61.7% | 14 (31) |
| `raised_since` | 118 | 103 | 97 | 6 | 15 | 94.2% | 87.3% | 6 (94) |
| `states_soc2` | 118 | 90 | 48 | 42 | 28 | 53.3% | 76.3% | 5 (29) |
| **All** | 826 | 637 | 514 | 123 | 189 | 80.7% | 77.1% | 39 (416) |

Decisions against the truth table's own verdict (companies with a deciding fact missing are left out):

| | Count |
|---|---|
| Companies | 120 (1 unverifiable, left out) |
| Truth: fit / not fit | 55 / 64 |
| Run: fit, of which truly fit | 32, 32 (precision 100.0%) |
| Run: dropped, of which truly not fit | 58, 54 (precision 93.1%) |
| Run: dropped but truly fit | 4 |
| Run: review, of which truly fit | 29, 19 |
| Accuracy of auto-decided companies | 95.6% |
| True fits found automatically / dropped / sent to review | 32 / 4 / 19 |

By web-presence band (all criteria):

| Band | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| medium | 390 | 304 | 244 | 60 | 86 | 80.3% | 77.9% | 20 (203) |
| rich | 168 | 115 | 89 | 26 | 53 | 77.4% | 68.5% | 8 (75) |
| thin | 268 | 218 | 181 | 37 | 50 | 83.0% | 81.3% | 11 (138) |

Accuracy on asserted answers, per criterion and band:

| Criterion | medium | rich | thin |
|---|---|---|---|
| `employee_band` | 96% (48/50) | 88% (15/17) | 100% (33/33) |
| `hiring_ai_ml_now` | 70% (23/33) | 93% (13/14) | 88% (23/26) |
| `hiring_sales_now` | 77% (30/39) | 71% (10/14) | 73% (24/33) |
| `hq_country` | 100% (51/51) | 100% (23/23) | 100% (37/37) |
| `public_pricing` | 54% (20/37) | 43% (6/14) | 56% (13/23) |
| `raised_since` | 96% (49/51) | 90% (17/19) | 94% (31/33) |
| `states_soc2` | 54% (23/43) | 36% (5/14) | 61% (20/33) |
