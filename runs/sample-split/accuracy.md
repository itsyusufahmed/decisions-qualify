# Accuracy against the truth table (floor 0.8)

Asserted = a confident answer at the floor. Accuracy is over asserted answers; coverage is the asserted share. Cells whose truth could not be established are left out of every rate and counted apart.

| Criterion | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| `employee_band` | 119 | 96 | 96 | 0 | 23 | 100.0% | 80.7% | 0 (72) |
| `hiring_ai_ml_now` | 114 | 73 | 68 | 5 | 41 | 93.2% | 64.0% | 1 (36) |
| `hiring_sales_now` | 118 | 77 | 69 | 8 | 41 | 89.6% | 65.3% | 3 (45) |
| `hq_country` | 119 | 114 | 113 | 1 | 5 | 99.1% | 95.8% | 1 (109) |
| `public_pricing` | 120 | 91 | 85 | 6 | 29 | 93.4% | 75.8% | 3 (77) |
| `raised_since` | 118 | 104 | 95 | 9 | 14 | 91.3% | 88.1% | 7 (94) |
| `states_soc2` | 118 | 110 | 103 | 7 | 8 | 93.6% | 93.2% | 4 (101) |
| **All** | 826 | 665 | 629 | 36 | 161 | 94.6% | 80.5% | 19 (534) |

Decisions against the truth table's own verdict (companies with a deciding fact missing are left out):

| | Count |
|---|---|
| Companies | 120 (1 unverifiable, left out) |
| Truth: fit / not fit | 55 / 64 |
| Run: fit, of which truly fit | 34, 33 (precision 97.1%) |
| Run: dropped, of which truly not fit | 55, 50 (precision 90.9%) |
| Run: dropped but truly fit | 5 |
| Run: review, of which truly fit | 30, 17 |
| Accuracy of auto-decided companies | 93.3% |
| True fits found automatically / dropped / sent to review | 33 / 5 / 17 |

By web-presence band (all criteria):

| Band | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| medium | 390 | 316 | 298 | 18 | 74 | 94.3% | 81.0% | 9 (257) |
| rich | 168 | 132 | 125 | 7 | 36 | 94.7% | 78.6% | 5 (107) |
| thin | 268 | 217 | 206 | 11 | 51 | 94.9% | 81.0% | 5 (170) |

Accuracy on asserted answers, per criterion and band:

| Criterion | medium | rich | thin |
|---|---|---|---|
| `employee_band` | 100% (45/45) | 100% (18/18) | 100% (33/33) |
| `hiring_ai_ml_now` | 91% (32/35) | 100% (15/15) | 91% (21/23) |
| `hiring_sales_now` | 92% (35/38) | 81% (13/16) | 91% (21/23) |
| `hq_country` | 98% (53/54) | 100% (23/23) | 100% (37/37) |
| `public_pricing` | 90% (36/40) | 94% (16/17) | 97% (33/34) |
| `raised_since` | 91% (48/53) | 90% (17/19) | 94% (30/32) |
| `states_soc2` | 96% (49/51) | 96% (23/24) | 89% (31/35) |
