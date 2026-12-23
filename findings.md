# Findings — SaaS Implementation & Onboarding Funnel

> All data is **synthetic** (seeded simulation, seed 11; 960 implementations,
> 820 pseudonymous customers, kickoffs Jan 2024–Sep 2025, as of 31 Dec 2025).
> Numbers below are computed by `python/analysis.py` and cross-checked by
> `sql/analysis_queries.sql` (see `outputs/kpi_summary.json`). They demonstrate
> method, not any real company, employer or customer.

## Headline KPIs

| KPI | Value | Denominator |
|---|---|---|
| Implementations | 960 (820 customers) | — |
| Reached go-live | 894 (93.1% all cohorts) | 960 |
| Go-live rate, mature cohort | 95.2% (cancelled 4.8%) | 687 kickoffs ≤ Mar 2025 |
| Median / mean time-to-value | 69 / 84.2 days | 894 live |
| Median TTV ratio (actual ÷ plan) | 1.14× | 894 live |
| On-time go-lives | 34.1% | 894 live |
| Mean adoption at 90 days | 75.7% | 797 observable |
| Mean health score at 90 days | 72.0 / 100 | 797 observable |
| Churn within 12 months | 3.8% | 396 observable |
| Expansion within 12 months | 27.3% ($2.43m synthetic expansion ARR) | 396 observable |
| Blocker events | 1,252 across 554 projects | — |

## Quantified insights

1. **Conversion is high; punctuality is not.** 95.2% of the mature cohort reaches
   go-live, but only 34.1% of live projects are on time and the median project
   runs 1.14× its plan (mean delay 15.2 days). The funnel leaks little
   (Discovery→Configuration is the largest stage-to-stage drop, 98.9%; 43
   cancellations spread across Discovery/Training/Data Migration) — the problem
   is duration, not drop-off.
2. **Enterprise plans are the least credible.** Median TTV vs plan: SMB 45d vs
   42d (42.5% on time), Mid-Market 86d vs 74d (31.2%), Enterprise 158d vs 128d
   (18.6% on time, mean delay 39.4d). Enterprise-tier projects mirror this
   (median 119d, 18.7% on time). Either Enterprise scope/complexity is
   under-estimated at sale, or delivery capacity for complex work is short.
3. **Configuration + Data Migration are the bottleneck.** Mean excess vs plan:
   Configuration +4.36d (24.8% of all excess stage days), Data Migration +4.24d
   (23.7%), UAT +2.63d (14.5%), Discovery +2.09d (12.0%) — SQL Q5. The top two
   stages alone are 48.5% of excess time, so playbook fixes there beat
   across-the-board pressure.
4. **Delay is shared, not vendor-only.** Pareto of blocker-attributed days:
   customer resource availability 19.5%, scope change 19.2%, integration/API
   dependency 18.7%, customer data quality 13.5% (top 4 = 70.9%, SQL Q6).
   By owner: Customer 37.6%, Shared 34.2%, Third party 18.7%, Vendor 9.5%
   (SQL Q7). Readiness gates aimed only at the vendor would miss ~90% of delay.
5. **Poor source data lengthens migration in every segment.** Mean Data
   Migration duration, poor (<55) vs clean (≥75) data-quality score:
   Enterprise 43.1d vs 38.4d, with the same direction in Mid-Market and SMB
   (SQL Q13). A pre-migration data-quality gate is a measurable lever.
6. **UAT load scales with segment.** Mean defects: SMB 12.3, Mid-Market 17.6,
   Enterprise 24.8; 30.4% of projects need ≥2 rework cycles (Enterprise 47.3%,
   SQL Q8). Defect count itself correlates weakly with adoption (−0.13) — its
   damage runs through delay and rework, not directly through usage.
7. **Late go-live tracks worse outcomes.** By lateness band (SQL Q9): on-time
   projects average 79.4% adoption at 90 days, 1.3% churn and 32.9% expansion
   at 12 months; very-late (>1.50× plan) projects average 67.0% adoption,
   8.2% churn and 21.3% expansion. Projects >1.25× plan churn at 8.8%
   (12/137 observable) vs 1.2% (3/259) at ≤1.25×. Correlation of TTV ratio
   with adoption is −0.43.
8. **Training attendance is the cheapest adoption lever in the data.**
   Adoption at 90 days by attendance band: low (<60%) 66.3%, medium 72.8%,
   high (≥80%) 78.8%; health 61.9 vs 74.7 (SQL Q10, correlation +0.37).
9. **Specialist spread needs case-mix context.** Median TTV ratio by
   implementation specialist ranges 0.91×–1.43× (SQL Q11). That spread is too
   wide to ignore and too confounded (complexity, % Enterprise, customer
   responsiveness) to rank naively — use it to target coaching/playbook
   sharing after case-mix adjustment, not as a league table.
10. **Seasonal strain:** Q1/Q4 kickoff cohorts run later (2024Q1 mean TTV
    ratio 1.24, 25.8% on time; 2024Q4 1.25, 28.8%) than Q3 (1.18, 40.4%) —
    SQL Q12 — consistent with year-end customer resource contention.

## Recommendations (prioritised)

| # | Recommendation | Evidence | Expected effect to test |
|---|---|---|---|
| 1 | Scope-freeze + change-control gate after Discovery; price scope changes into the plan | Insight 4 (scope change 19.2% of delay) | Configuration excess +4.36d → <2.5d |
| 2 | Pre-migration data-quality assessment with a go/no-go threshold and customer data-cleanse sprint | Insight 3, 5 | Data Migration excess +4.24d → <2.5d |
| 3 | Integration readiness checklist (API access, sandbox, third-party owner named) before Configuration starts | Insight 4 (integration 18.7%) | Fewer mid-project stalls |
| 4 | Customer resource commitment in SOW: named SME hours for Discovery/UAT/Training, escalation at 1 week of slippage | Insight 4, 10 | Customer-owned delay share 37.6% → <25% |
| 5 | Re-plan Enterprise timelines from observed medians (158d) or add complexity-based contingency; stop selling the 128d plan as-is | Insight 2 | Enterprise on-time 18.6% → ≥40% |
| 6 | Training attendance floor (≥80% of named users) as a go-live exit criterion, with recorded catch-up | Insight 8 | Adoption 90d 75.7% → ≥80% |
| 7 | CS rescue play for projects crossing 1.25× plan: executive sponsor review, adoption plan before hypercare ends | Insight 7 | Churn in >1.25× band 8.8% → <5% |
| 8 | Case-mix-adjusted specialist review (complexity/% Enterprise) + playbook sharing from fastest quartile | Insight 9 | Narrow 0.91×–1.43× spread |

## Limitations

Synthetic data with planted patterns (stage bottlenecks, data-quality and
responsiveness drivers, lateness→adoption/churn and attendance→adoption links,
Q1/Q4 strain); correlations demonstrate analysis method and must not be quoted
as real-world evidence. Calendar-day durations (no business-day calendar);
blockers recorded only for material stage excess, so attributed days understate
total delay; adoption/health are simulated composites; churn/expansion use the
396-project fully-observable cohort, so segment churn rates rest on small n
(e.g. Enterprise n=46). With real PSA/CRM extracts I would add stage-entry
audit trails, business-day calendars, ARR-weighted churn and PII controls.
