# Business Requirements Document — SaaS Implementation & Onboarding Funnel

**Version:** 1.0 · **Author:** Arnold Luis Francis (portfolio project) · **Data:** Synthetic only (seed 11)

## 1. Problem statement
Implementation and customer-success leadership cannot see, in one place, where
onboarding stalls between kickoff and go-live, which delay reasons and owners
drive lateness, or whether late go-lives predict weak adoption, churn and lost
expansion. Reporting is manual, stage definitions differ by team, and recent
cohorts are compared with mature ones as if both were fully observable.

## 2. Stakeholders
| Stakeholder | Interest |
|---|---|
| VP Professional Services / Implementation | Time-to-value, on-time %, capacity, stage bottlenecks |
| Customer Success leadership | Adoption/health at 30/90 days, churn & expansion risk |
| Implementation Specialists / CSMs | Project-level blockers, UAT rework, training attendance |
| Product / Integrations | UAT defect drivers, integration/API dependency delays |
| Revenue Operations | ARR churned vs expansion ARR by segment |

## 3. Scope
**In:** 960 implementations, 820 customers, kickoffs Jan 2024–Sep 2025, analysed
as of 31 Dec 2025; 8-stage funnel (Kickoff → Discovery → Configuration →
Data Migration → UAT → Training → Go-Live → Hypercare); KPI dashboard
(Power BI), SQL analysis layer, Python KPI pipeline.
**Out:** real customer PII, live CRM/PSA integration, billing/finance systems,
predictive ML churn modelling.

## 4. KPI definitions (single source of truth)
| KPI | Definition | Denominator / censoring rule | Target |
|---|---|---|---|
| Go-live rate | Projects reaching go-live ÷ cohort | Mature cohort only (kickoff ≤ 2025-03-31) | ≥ 95% |
| Time-to-value (TTV) | Calendar days, kickoff → go-live stage exit | Live projects only; report median + mean | By segment plan |
| TTV ratio | Actual TTV ÷ planned TTV | Live projects only | ≤ 1.10× median |
| On-time % | Live projects with delay ≤ 0 days ÷ live projects | Live projects only | ≥ 60% |
| Stage excess days | Actual − planned duration, completed stages | Completed stage rows only | — |
| Delay share % | Blocker-attributed days by reason/owner ÷ total attributed | Blocker events (material excess only) | — |
| UAT defects / rework | Defect count; rework cycles per project | Projects reaching UAT | — |
| Adoption 30d/90d % | Active-usage adoption after go-live | Only if window elapsed by as-of date | ≥ 80% at 90d |
| Health score 90d | Composite 0–100 at 90 days | Same as adoption 90d | ≥ 75 |
| Churn / expansion 12m % | Flag within 12 months of go-live | Only if full 12m window elapsed | Churn < 5% |

Planned TTV by segment (sum of planned stage durations, kickoff→go-live):
SMB 42 days · Mid-Market 74 days · Enterprise 128 days.

## 5. Functional requirements
- FR1: Filter all visuals by segment, product tier, region, kickoff quarter,
  implementation specialist and status.
- FR2: Executive page with KPI cards (mature go-live rate, median TTV, on-time %,
  adoption 90d, churn/expansion 12m) each showing its denominator n.
- FR3: Funnel page: projects entering each stage, % of kickoffs, stage-to-stage
  conversion, with a censoring note for recent cohorts.
- FR4: Bottleneck page: stage excess days, delay Pareto by reason and owner.
- FR5: Outcomes page: lateness band and training-attendance band vs adoption,
  health, churn and expansion.
- FR6: Segment scorecard and specialist view with case-mix columns
  (complexity, % Enterprise) alongside delivery ratios.
- FR7: Drillthrough from any aggregate to the underlying project list.

## 6. User stories & acceptance criteria
**US1 — As VP Implementation**, I want TTV and on-time % by segment so I can set
credible plans and capacity.
- AC: Given a segment filter, median TTV/on-time % match `outputs/kpi_summary.json`
  (SMB 45d/42.5%, Mid-Market 86d/31.2%, Enterprise 158d/18.6%).

**US2 — As an Implementation Lead**, I want stage excess days and the delay Pareto
so I can attack the biggest bottleneck first.
- AC: Configuration and Data Migration rank #1/#2 by total excess days (SQL Q5);
  Pareto cumulative share reaches 70.9% at the 4th reason (SQL Q6).

**US3 — As CS leadership**, I want adoption/churn by lateness band so I can
prioritise rescue plays for late go-lives.
- AC: On-time band shows 79.4% adoption / 1.3% churn; very-late band 67.0% / 8.2%
  (SQL Q9), each with its observable n.

**US4 — As RevOps**, I want churned vs expansion ARR by segment.
- AC: Values reconcile to SQL Q14 with no ARR fan-out from repeat implementations.

**US5 — As a CSM**, I want training attendance vs adoption so I can enforce an
attendance floor before go-live.
- AC: High-attendance (≥80%) adoption 78.8% vs low (<60%) 66.3% (SQL Q10).

## 7. UAT test cases
| ID | Test | Expected |
|---|---|---|
| UAT-01 | Clear all filters (executive page) | 960 implementations, 894 live, median TTV 69d, on-time 34.1% |
| UAT-02 | Mature-cohort card | n=687, go-live rate 95.2%, cancelled 4.8% |
| UAT-03 | Filter segment = Enterprise | 188 projects, median TTV 158d vs 128d plan, on-time 18.6% |
| UAT-04 | Funnel page totals | Kickoff 960 → Hypercare 894, stage-to-stage % as SQL Q2 |
| UAT-05 | Delay Pareto page | Top reason customer resource availability, 3,043 days (19.5%) |
| UAT-06 | Refresh with regenerated data (seed 11) | Identical KPIs (reproducibility); `run_sql.py` 18/18 cross-checks PASS |

## 8. Assumptions & risks
Synthetic data with planted patterns; stage durations are calendar days (no
business-day/holiday calendar); a blocker is recorded only for material stage
excess, so attributed days understate total delay; adoption/health are simulated
composites, not product telemetry. Risk: stakeholders quoting synthetic figures
as real, or ranking specialists without case-mix adjustment — mitigated by
labelling on every page/output and showing complexity/% Enterprise beside
specialist ratios.
