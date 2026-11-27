# Funnel: hipaa-gap-stage1-security (floor 0.8, run date 2026-11-27)

| Stage | Companies |
|---|---|
| In | 17801 |
| Dropped at gate `states_soc2` (first failing) | 2682 |
| Dropped at gate `states_hipaa` (first failing) | 2388 |
| Sent to review | 10989 |
| **Fit** | **1742** |

Auto-decided at the floor: 6812 of 17801 (38.3%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `states_soc2` | 2682 | 10913 |
| `states_hipaa` | 2764 | 10930 |

Review reasons:
- `unknown:states_soc2,states_hipaa`: 9468
- `unknown:states_soc2`: 788
- `unknown:states_hipaa`: 733

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 17801 |
| Companies with request errors | 0 |
| Cost | $17.801 ($1.0 per 1,000 companies) |
| Wall clock | 1846.8 s |
| API latency per company | median 0.53 s, p95 0.76 s |
| Citations per company | median 10 (min 0, max 10) |
| Input tokens per company (mean) | 3499 |
| Soft score among fit | mean 0.531 (min 0.059, max 0.996) |

Funnel by `pull_employee_band` (a passthrough column of the input; the API never sees it):

| `pull_employee_band` | In | Dropped at `states_soc2` | Dropped at `states_hipaa` | No trigger | Review | Fit | Auto-decided |
|---|---|---|---|---|---|---|---|
| 201-350 | 6705 | 866 | 900 | 0 | 4269 | **670** | 36.3% |
| 351-500 | 2649 | 343 | 327 | 0 | 1687 | **292** | 36.3% |
| 501-1000 | 4285 | 676 | 564 | 0 | 2647 | **398** | 38.2% |
| 1001-5000 | 4162 | 797 | 597 | 0 | 2386 | **382** | 42.7% |

| `pull_employee_band` | `states_soc2` failed / unknown | `states_hipaa` failed / unknown |
|---|---|---|
| 201-350 | 866 / 4237 | 1047 / 4176 |
| 351-500 | 343 / 1679 | 384 / 1636 |
| 501-1000 | 676 / 2619 | 651 / 2650 |
| 1001-5000 | 797 / 2378 | 682 / 2468 |

