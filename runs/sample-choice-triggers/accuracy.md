# Accuracy against the truth table (floor 0.8)

Asserted = a confident answer at the floor. Accuracy is over asserted answers; coverage is the asserted share. Cells whose truth could not be established are left out of every rate and counted apart.

| Criterion | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| `employee_band` | 119 | 99 | 96 | 3 | 20 | 97.0% | 83.2% | 2 (78) |
| `hiring_ai_ml_now` | 114 | 80 | 69 | 11 | 34 | 86.3% | 70.2% | 2 (57) |
| `hiring_sales_now` | 118 | 30 | 28 | 2 | 88 | 93.3% | 25.4% | 2 (19) |
| `hq_country` | 119 | 114 | 113 | 1 | 5 | 99.1% | 95.8% | 0 (108) |
| `public_pricing` | 120 | 89 | 85 | 4 | 31 | 95.5% | 74.2% | 1 (77) |
| `raised_since` | 118 | 97 | 88 | 9 | 21 | 90.7% | 82.2% | 7 (92) |
| `states_soc2` | 118 | 107 | 102 | 5 | 11 | 95.3% | 90.7% | 4 (101) |
| **All** | 826 | 616 | 581 | 35 | 210 | 94.3% | 74.6% | 18 (532) |

Decisions against the truth table's own verdict (companies with a deciding fact missing are left out):

| | Count |
|---|---|
| Companies | 120 (1 unverifiable, left out) |
| Truth: fit / not fit | 55 / 64 |
| Run: fit, of which truly fit | 37, 34 (precision 91.9%) |
| Run: dropped, of which truly not fit | 49, 48 (precision 98.0%) |
| Run: dropped but truly fit | 1 |
| Run: review, of which truly fit | 33, 20 |
| Accuracy of auto-decided companies | 95.3% |
| True fits found automatically / dropped / sent to review | 34 / 1 / 20 |

By web-presence band (all criteria):

| Band | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| medium | 390 | 290 | 268 | 22 | 100 | 92.4% | 74.4% | 9 (247) |
| rich | 168 | 126 | 121 | 5 | 42 | 96.0% | 75.0% | 3 (114) |
| thin | 268 | 200 | 192 | 8 | 68 | 96.0% | 74.6% | 6 (171) |

Accuracy on asserted answers, per criterion and band:

| Criterion | medium | rich | thin |
|---|---|---|---|
| `employee_band` | 94% (44/47) | 100% (18/18) | 100% (34/34) |
| `hiring_ai_ml_now` | 78% (32/41) | 93% (14/15) | 96% (23/24) |
| `hiring_sales_now` | 92% (12/13) | 100% (9/9) | 88% (7/8) |
| `hq_country` | 98% (52/53) | 100% (23/23) | 100% (38/38) |
| `public_pricing` | 95% (35/37) | 94% (17/18) | 97% (33/34) |
| `raised_since` | 92% (45/49) | 90% (17/19) | 90% (26/29) |
| `states_soc2` | 96% (48/50) | 96% (23/24) | 94% (31/33) |
