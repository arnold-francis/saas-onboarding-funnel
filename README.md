# SaaS Implementation & Onboarding Funnel

**Business Analysis + Power BI + SQL/Python portfolio project — Arnold Luis Francis**

> ⚠️ **Synthetic data.** A seeded simulation (seed 11) of 960 SaaS implementations
> for 820 pseudonymous customers, kickoffs Jan 2024–Sep 2025, analysed as of
> 31 Dec 2025. No real employer, customer or person data is used, and no figure
> here is a personal performance metric. Patterns are planted to demonstrate method.

## Problem
SaaS implementation and customer-success leaders cannot see, in one trusted view,
where onboarding stalls between kickoff and go-live, why projects run late, or
whether a late go-live predicts weak adoption, churn and lost expansion.
Full requirements: [`docs/BRD.md`](docs/BRD.md).

## Stakeholders
VP Professional Services / Implementation · Customer Success leadership ·
Implementation Specialists & CSMs · Product (integrations/UAT quality) ·
Revenue Operations (ARR at risk / expansion)

## Headline results (computed, cross-validated SQL ↔ Python)
- 960 implementations · **95.2% go-live rate** on the mature cohort (n=687;
  93.1% across all cohorts incl. still-in-flight) · 43 cancelled (4.8% of mature)
- Median time-to-value **69 days** (mean 84.2) · median actual/planned ratio **1.14×** ·
  only **34.1%** of go-lives on time
- Segment TTV (median, plan): SMB **45d** (42d) · Mid-Market **86d** (74d) ·
  Enterprise **158d** (128d, 18.6% on time, mean delay 39.4d)
- **Bottlenecks:** Configuration (+4.36 mean excess days, 24.8% of all excess) and
  Data Migration (+4.24d, 23.7%) — together 48.5% of excess stage time
- **Delay Pareto:** customer resource availability 19.5%, scope change 19.2%,
  integration/API dependency 18.7%, customer data quality 13.5% (top 4 = 70.9%)
- **Late go-live, worse outcomes:** adoption at 90 days **79.4%** on-time vs
  **67.0%** very late (>1.50× plan); 12-month churn **1.3%** vs **8.2%**
- Adoption 90d **75.7%** (n=797) · health score **72.0** · churn 12m **3.8%** and
  expansion 12m **27.3%** (observable cohort n=396)

Full quantified insights + prioritised recommendations: [`findings.md`](findings.md)

## What's inside
| Folder | Contents |
|---|---|
| `docs/BRD.md` | Requirements, user stories, acceptance criteria, KPI definitions, UAT cases |
| `data/` | Synthetic CSVs: customers (820), team members (24), implementation projects (960), stage history (7,439), blockers (1,252) |
| `sql/` | `schema.sql` + 14 business queries (funnel, TTV, bottleneck, Pareto, UAT, adoption/churn…) |
| `python/` | `generate_data.py` (seed 11), `analysis.py` (pandas KPIs + 6 charts + mockup), `run_sql.py` (SQLite validation + cross-checks) |
| `powerbi/` | `DAX_measures.md`, `dashboard_spec.md`, `dashboard_mockup.html` |
| `outputs/` | `kpi_summary.json`, 6 charts (PNG) |
| `findings.md` | Insights, recommendations, limitations |

**Power BI honesty note:** a `.pbix` can't be authored in this environment, so the report
is specified (pages, visuals, slicers, drillthrough, DAX) with an HTML mockup built from
the real computed KPIs — ready to rebuild in Power BI Desktop from the CSVs in ~30 minutes.

## How to run
```bash
pip install pandas numpy matplotlib
python python/generate_data.py   # regenerate synthetic CSVs (seed 11)
python python/analysis.py        # KPIs -> outputs/kpi_summary.json + charts + mockup
python python/run_sql.py         # build SQLite, validate 14 queries, cross-check KPIs
open powerbi/dashboard_mockup.html
```

## Skills demonstrated
Business analysis (BRD, user stories, UAT, KPI/denominator design) ·
SQL (joins, CTEs, window functions, Pareto/cumulative share, censoring-aware rates) ·
Python/pandas (seeded simulation, KPI engineering, matplotlib) ·
Power BI (star schema, DAX measures, dashboard design) ·
SaaS implementation domain (stage-gate funnel, time-to-value, UAT/rework,
adoption/health, churn/expansion) · data storytelling & recommendations

## CV bullets
- Built end-to-end SaaS onboarding-funnel analytics project (synthetic dataset:
  960 implementations, 8-stage funnel kickoff→hypercare): BRD/UAT, 14 validated
  SQL queries, Python/pandas KPI pipeline and Power BI dashboard design with DAX.
- Showed Configuration + Data Migration drive 48.5% of excess stage time and that
  very-late go-lives (>1.50× plan) track 12.3 pp lower 90-day adoption and ~6×
  12-month churn vs on-time, with prioritised fixes (scope freeze, data-quality
  gate, integration readiness, training attendance).

## LinkedIn project draft
I built a SaaS implementation & onboarding funnel analytics project combining
business analysis, SQL, Python and Power BI — simulating 960 implementations
across an 8-stage funnel (kickoff → discovery → configuration → data migration →
UAT → training → go-live → hypercare) to find where onboarding stalls and whether
late go-lives predict adoption and churn. Key finding: Configuration and Data
Migration account for nearly half of all excess stage time, and very-late
go-lives show materially lower 90-day adoption. Full BRD, SQL, DAX and dashboard
spec in the repo. (Synthetic data, built for learning — no real customer data.)

## Interview talking points
1. Why synthetic data, and how the seed/patterns were designed (stage bottlenecks,
   data-quality and responsiveness drivers, lateness→adoption/churn link).
2. KPI definitions first (BRD) — time-to-value, on-time %, and censoring-aware
   denominators (mature cohort for go-live rate; 90-day/12-month observable
   cohorts for adoption/churn) before any chart.
3. Funnel honesty: raw funnel tail mixes cancellations with still-in-flight
   recent cohorts, so conversion is reported on the mature cohort.
4. Triangulation: Python KPIs = SQL KPIs = dashboard cards (18 automated
   cross-checks in `run_sql.py`; UAT-01…06 in the BRD).
5. From insight to action: scope-change control, pre-migration data-quality gate,
   integration readiness checklist, training-attendance floor — with targets.
6. Limitations and what I'd do with real PSA/CRM extracts (stage-entry audit
   trails, business-day calendars, ARR-weighted churn, PII controls).
