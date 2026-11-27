# Funnel: sample-us-midmarket-seller-grouped (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 120 |
| Dropped at gate `hq_country` (first failing) | 25 |
| Dropped at gate `employee_band` (first failing) | 18 |
| Dropped, no trigger | 16 |
| Sent to review | 29 |
| **Fit** | **32** |

Auto-decided at the floor: 91 of 120 (75.8%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 25 | 7 |
| `employee_band` | 23 | 6 |

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 12 | 15 |
| `raised_since` | 64 | 14 |

Review reasons:
- `unknown:hiring_sales_now`: 9
- `unknown:raised_since`: 7
- `unknown:hq_country`: 4
- `unknown:employee_band`: 4
- `unknown:hiring_sales_now,raised_since`: 3
- `unknown:employee_band,raised_since`: 1
- `unknown:hq_country,hiring_sales_now`: 1

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 240 |
| Companies with request errors | 0 |
| Cost | $0.240 ($2.0 per 1,000 companies) |
| Wall clock | 18.5 s |
| API latency per company | median 1.17 s, p95 1.47 s |
| Citations per company | median 18.0 (min 13, max 20) |
| Input tokens per company (mean) | 7828 |
| Soft score among fit | mean 0.259 (min 0.107, max 0.526) |
