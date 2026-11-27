# Funnel: sample-us-midmarket-seller-no-date (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 120 |
| Dropped at gate `hq_country` (first failing) | 26 |
| Dropped at gate `employee_band` (first failing) | 19 |
| Dropped, no trigger | 15 |
| Sent to review | 20 |
| **Fit** | **40** |

Auto-decided at the floor: 100 of 120 (83.3%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 26 | 5 |
| `employee_band` | 22 | 7 |

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 22 | 21 |
| `raised_since` | 68 | 9 |

Review reasons:
- `unknown:hiring_sales_now`: 9
- `unknown:hiring_sales_now,raised_since`: 4
- `unknown:hq_country`: 3
- `unknown:employee_band`: 2
- `unknown:raised_since`: 2

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 600 |
| Companies with request errors | 0 |
| Cost | $0.600 ($5.0 per 1,000 companies) |
| Wall clock | 8.6 s |
| API latency per company | median 2.78 s, p95 3.38 s |
| Citations per company | median 45.0 (min 31, max 50) |
| Input tokens per company (mean) | 17656 |
| Soft score among fit | mean 0.633 (min 0.096, max 0.988) |
