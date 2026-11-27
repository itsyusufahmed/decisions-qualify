# Funnel: hipaa-gap-stage3-growth (floor 0.8, run date 2026-11-27)

| Stage | Companies |
|---|---|
| In | 748 |
| Dropped, no trigger | 195 |
| Sent to review | 262 |
| **Fit** | **291** |

Auto-decided at the floor: 486 of 748 (65.0%).

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 103 | 188 |
| `raised_since` | 223 | 131 |

Review reasons:
- `unknown:hiring_sales_now`: 131
- `unknown:raised_since`: 74
- `unknown:hiring_sales_now,raised_since`: 57

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 1496 |
| Companies with request errors | 0 |
| Cost | $1.496 ($2.0 per 1,000 companies) |
| Wall clock | 166.8 s |
| API latency per company | median 1.11 s, p95 1.45 s |
| Citations per company | median 20.0 (min 10, max 20) |
| Input tokens per company (mean) | 7167 |
| Soft score among fit | mean 0.549 (min 0.008, max 0.999) |

Funnel by `pull_employee_band` (a passthrough column of the input; the API never sees it):

| `pull_employee_band` | In | No trigger | Review | Fit | Auto-decided |
|---|---|---|---|---|---|
| 201-350 | 270 | 83 | 88 | **99** | 67.4% |
| 351-500 | 124 | 25 | 39 | **60** | 68.5% |
| 501-1000 | 174 | 44 | 63 | **67** | 63.8% |
| 1001-5000 | 180 | 43 | 72 | **65** | 60.0% |

| `pull_employee_band` |
|---|
| 201-350 |
| 351-500 |
| 501-1000 |
| 1001-5000 |

