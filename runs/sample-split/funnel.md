# Funnel: sample-us-midmarket-seller-split (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 120 |
| Dropped at gate `hq_country` (first failing) | 27 |
| Dropped at gate `employee_band` (first failing) | 18 |
| Dropped, no trigger | 11 |
| Sent to review | 30 |
| **Fit** | **34** |

Auto-decided at the floor: 90 of 120 (75.0%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 27 | 4 |
| `employee_band` | 21 | 16 |

| Trigger | Fired | Unknown |
|---|---|---|
| `hiring_sales_now` | 29 | 23 |
| `raised_since` | 67 | 14 |

Review reasons:
- `unknown:hiring_sales_now`: 9
- `unknown:hiring_sales_now,raised_since`: 7
- `unknown:employee_band`: 6
- `unknown:raised_since`: 3
- `unknown:hq_country`: 3
- `unknown:employee_band,hiring_sales_now`: 2

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 840 |
| Companies with request errors | 0 |
| Cost | $0.840 ($7.0 per 1,000 companies) |
| Wall clock | 96.3 s |
| API latency per company | median 3.83 s, p95 4.28 s |
| Citations per company | median 56.0 (min 34, max 67) |
| Input tokens per company (mean) | 23980 |
| Soft score among fit | mean 0.629 (min 0.28, max 0.948) |
