# Funnel: sample-us-midmarket-seller (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 120 |
| Dropped at gate `hq_country` (first failing) | 26 |
| Dropped at gate `employee_band` (first failing) | 19 |
| Dropped, no trigger | 12 |
| Sent to review | 22 |
| **Fit** | **41** |

Auto-decided at the floor: 98 of 120 (81.7%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 26 | 5 |
| `employee_band` | 22 | 7 |

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 22 | 20 |
| `raised_since` | 66 | 12 |

Review reasons:
- `unknown:hiring_sales_now`: 8
- `unknown:raised_since`: 5
- `unknown:hiring_sales_now,raised_since`: 4
- `unknown:hq_country`: 3
- `unknown:employee_band`: 2

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 600 |
| Companies with request errors | 0 |
| Cost | $0.600 ($5.0 per 1,000 companies) |
| Wall clock | 43.5 s |
| API latency per company | median 2.81 s, p95 3.37 s |
| Citations per company | median 45.0 (min 32, max 50) |
| Input tokens per company (mean) | 17619 |
| Soft score among fit | mean 0.631 (min 0.096, max 0.988) |
