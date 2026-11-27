# Accuracy against the truth table (floor 0.8)

Asserted = a confident answer at the floor. Accuracy is over asserted answers; coverage is the asserted share. Cells whose truth could not be established are left out of every rate and counted apart.

| Criterion | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| `employee_band` | 119 | 99 | 96 | 3 | 20 | 97.0% | 83.2% | 2 (78) |
| `hiring_ai_ml_now` | 114 | 79 | 70 | 9 | 35 | 88.6% | 69.3% | 1 (54) |
| `hiring_sales_now` | 118 | 72 | 60 | 12 | 46 | 83.3% | 61.0% | 3 (41) |
| `hq_country` | 119 | 114 | 113 | 1 | 5 | 99.1% | 95.8% | 0 (108) |
| `public_pricing` | 120 | 89 | 85 | 4 | 31 | 95.5% | 74.2% | 1 (77) |
| `raised_since` | 118 | 104 | 96 | 8 | 14 | 92.3% | 88.1% | 6 (98) |
| `states_soc2` | 118 | 107 | 102 | 5 | 11 | 95.3% | 90.7% | 4 (101) |
| **All** | 826 | 664 | 622 | 42 | 162 | 93.7% | 80.4% | 17 (557) |

Decisions against the truth table's own verdict (companies with a deciding fact missing are left out):

| | Count |
|---|---|
| Companies | 120 (1 unverifiable, left out) |
| Truth: fit / not fit | 55 / 64 |
| Run: fit, of which truly fit | 39, 35 (precision 89.7%) |
| Run: dropped, of which truly not fit | 60, 55 (precision 91.7%) |
| Run: dropped but truly fit | 5 |
| Run: review, of which truly fit | 20, 15 |
| Accuracy of auto-decided companies | 90.9% |
| True fits found automatically / dropped / sent to review | 35 / 5 / 15 |

By web-presence band (all criteria):

| Band | With truth | Asserted | Correct | Wrong | Abstained | Accuracy | Coverage | Wrong at 0.9 (of) |
|---|---|---|---|---|---|---|---|---|
| medium | 390 | 311 | 289 | 22 | 79 | 92.9% | 79.7% | 10 (259) |
| rich | 168 | 132 | 124 | 8 | 36 | 93.9% | 78.6% | 2 (118) |
| thin | 268 | 221 | 209 | 12 | 47 | 94.6% | 82.5% | 5 (180) |

Accuracy on asserted answers, per criterion and band:

| Criterion | medium | rich | thin |
|---|---|---|---|
| `employee_band` | 94% (44/47) | 100% (18/18) | 100% (34/34) |
| `hiring_ai_ml_now` | 88% (35/40) | 88% (14/16) | 91% (21/23) |
| `hiring_sales_now` | 88% (29/33) | 77% (10/13) | 81% (21/26) |
| `hq_country` | 98% (52/53) | 100% (23/23) | 100% (38/38) |
| `public_pricing` | 95% (35/37) | 94% (17/18) | 97% (33/34) |
| `raised_since` | 90% (46/51) | 95% (19/20) | 94% (31/33) |
| `states_soc2` | 96% (48/50) | 96% (23/24) | 94% (31/33) |
