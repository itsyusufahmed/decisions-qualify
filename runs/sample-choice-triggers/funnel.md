# Funnel: sample-us-midmarket-seller-choice-triggers (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 120 |
| Dropped at gate `hq_country` (first failing) | 26 |
| Dropped at gate `employee_band` (first failing) | 19 |
| Dropped, no trigger | 4 |
| Sent to review | 33 |
| **Fit** | **38** |

Auto-decided at the floor: 87 of 120 (72.5%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 26 | 5 |
| `employee_band` | 22 | 7 |

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 15 | 42 |
| `raised_since` | 67 | 18 |

Review reasons:
- `unknown:hiring_sales_now`: 16
- `unknown:hiring_sales_now,raised_since`: 11
- `unknown:hq_country`: 3
- `unknown:employee_band`: 2
- `unknown:raised_since`: 1

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 600 |
| Companies with request errors | 0 |
| Cost | $0.600 ($5.0 per 1,000 companies) |
| Wall clock | 24.1 s |
| API latency per company | median 2.78 s, p95 3.32 s |
| Citations per company | median 45.0 (min 32, max 50) |
| Input tokens per company (mean) | 17737 |
| Soft score among fit | mean 0.624 (min 0.16, max 0.961) |
