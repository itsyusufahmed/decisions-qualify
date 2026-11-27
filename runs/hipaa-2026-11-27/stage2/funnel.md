# Funnel: hipaa-gap-stage2-customers (floor 0.8, run date 2026-11-27)

| Stage | Companies |
|---|---|
| In | 1742 |
| Dropped at gate `sells_to_industry` (first failing) | 488 |
| Sent to review | 506 |
| **Fit** | **748** |

Auto-decided at the floor: 1236 of 1742 (71.0%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `sells_to_industry` | 488 | 506 |

Review reasons:
- `unknown:sells_to_industry`: 506

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 1742 |
| Companies with request errors | 0 |
| Cost | $1.742 ($1.0 per 1,000 companies) |
| Wall clock | 193.9 s |
| API latency per company | median 0.53 s, p95 0.74 s |
| Citations per company | median 10.0 (min 0, max 10) |
| Input tokens per company (mean) | 3223 |
| Soft score among fit | mean 0.702 (min 0.017, max 1.0) |

Funnel by `pull_employee_band` (a passthrough column of the input; the API never sees it):

| `pull_employee_band` | In | Dropped at `sells_to_industry` | No trigger | Review | Fit | Auto-decided |
|---|---|---|---|---|---|---|
| 201-350 | 670 | 204 | 0 | 196 | **270** | 70.7% |
| 351-500 | 292 | 84 | 0 | 84 | **124** | 71.2% |
| 501-1000 | 398 | 103 | 0 | 121 | **174** | 69.6% |
| 1001-5000 | 382 | 97 | 0 | 105 | **180** | 72.5% |

| `pull_employee_band` | `sells_to_industry` failed / unknown |
|---|---|
| 201-350 | 204 / 196 |
| 351-500 | 84 / 84 |
| 501-1000 | 103 / 121 |
| 1001-5000 | 97 / 105 |

