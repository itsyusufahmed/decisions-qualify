# Funnel: library-probe (floor 0.8, run date 2026-11-25)

| Stage | Companies |
|---|---|
| In | 20 |
| Dropped at gate `hq_country` (first failing) | 2 |
| Dropped at gate `employee_band` (first failing) | 15 |
| Dropped at gate `company_type` (first failing) | 0 |
| Dropped at gate `funding_stage` (first failing) | 2 |
| Dropped at gate `primary_offering` (first failing) | 0 |
| Dropped at gate `raised_since` (first failing) | 1 |
| Dropped at gate `independent_operating` (first failing) | 0 |
| Dropped at gate `hiring_sales_now` (first failing) | 0 |
| Dropped at gate `hiring_ai_ml_now` (first failing) | 0 |
| Dropped at gate `hiring_engineers_now` (first failing) | 0 |
| Dropped at gate `hiring_in_country_now` (first failing) | 0 |
| Dropped at gate `states_soc2` (first failing) | 0 |
| Dropped at gate `states_iso27001` (first failing) | 0 |
| Dropped at gate `states_hipaa` (first failing) | 0 |
| Dropped at gate `has_trust_center` (first failing) | 0 |
| Dropped at gate `public_pricing` (first failing) | 0 |
| Dropped at gate `has_free_tier_or_trial` (first failing) | 0 |
| Dropped at gate `has_enterprise_plan` (first failing) | 0 |
| Dropped at gate `has_public_api` (first failing) | 0 |
| Dropped at gate `has_public_docs` (first failing) | 0 |
| Dropped at gate `lists_integration_with` (first failing) | 0 |
| Dropped at gate `sells_to_industry` (first failing) | 0 |
| Dropped at gate `names_customers_publicly` (first failing) | 0 |
| Dropped at gate `names_enterprise_customers` (first failing) | 0 |
| Dropped at gate `offers_self_hosted` (first failing) | 0 |
| Dropped at gate `has_partner_program` (first failing) | 0 |
| Dropped at gate `has_mobile_app` (first failing) | 0 |
| Dropped at gate `names_model_provider` (first failing) | 0 |
| Dropped at gate `launched_since` (first failing) | 0 |
| Dropped at gate `leadership_change_since` (first failing) | 0 |
| Dropped at gate `has_engineering_blog` (first failing) | 0 |
| Sent to review | 0 |
| **Fit** | **0** |

Auto-decided at the floor: 20 of 20 (100.0%).

| Gate | Failed (any) | Unknown |
|---|---|---|
| `hq_country` | 2 | 1 |
| `employee_band` | 16 | 1 |
| `company_type` | 0 | 2 |
| `funding_stage` | 19 | 1 |
| `primary_offering` | 0 | 1 |
| `raised_since` | 8 | 2 |
| `independent_operating` | 0 | 1 |
| `hiring_sales_now` | 3 | 15 |
| `hiring_ai_ml_now` | 6 | 11 |
| `hiring_engineers_now` | 3 | 11 |
| `hiring_in_country_now` | 2 | 11 |
| `states_soc2` | 0 | 3 |
| `states_iso27001` | 3 | 4 |
| `states_hipaa` | 11 | 2 |
| `has_trust_center` | 0 | 2 |
| `public_pricing` | 1 | 4 |
| `has_free_tier_or_trial` | 1 | 3 |
| `has_enterprise_plan` | 3 | 8 |
| `has_public_api` | 0 | 3 |
| `has_public_docs` | 0 | 3 |
| `lists_integration_with` | 5 | 7 |
| `sells_to_industry` | 3 | 5 |
| `names_customers_publicly` | 0 | 7 |
| `names_enterprise_customers` | 1 | 7 |
| `offers_self_hosted` | 0 | 18 |
| `has_partner_program` | 3 | 12 |
| `has_mobile_app` | 0 | 19 |
| `names_model_provider` | 1 | 16 |
| `launched_since` | 0 | 0 |
| `leadership_change_since` | 0 | 18 |
| `has_engineering_blog` | 4 | 15 |

| Measure | Value |
|---|---|
| Requests (HTTP 200) | 200 |
| Companies with request errors | 0 |
| Cost | $0.200 ($10.0 per 1,000 companies) |
| Wall clock | 19.3 s |
| API latency per company | median 5.59 s, p95 6.01 s |
| Citations per company | median 79.5 (min 63, max 88) |
| Input tokens per company (mean) | 35775 |
