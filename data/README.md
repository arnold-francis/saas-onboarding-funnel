# Data

All data in this project is **synthetic** — a seeded simulation (seed 11) built
for portfolio purposes. No real employer, customer or person data is used.
Customers are pseudonymous (`Synthetic Customer 001`…) and team members are
labelled (`Specialist 01`, `CSM 01`…).

## Files

| File | Rows | Grain / contents |
|---|---:|---|
| `customers.csv` | 820 | One row per synthetic customer: segment, industry, region, employees band, product tier, ARR (USD) |
| `team_members.csv` | 24 | 14 implementation specialists + 10 CSMs: role, region, tenure band |
| `implementation_projects.csv` | 960 | One row per implementation: kickoff/planned/actual go-live dates, status, planned vs actual time-to-value, delay, primary delay reason, specialist/CSM, complexity, integrations, data-migration records, data-quality score, UAT defects/rework, training sessions/attendance, adoption 30d/90d, health 90d, churn/expansion 12m flags |
| `stage_history.csv` | 7,439 | One row per project × stage entered (8 stages: Kickoff → Discovery → Configuration → Data Migration → UAT → Training → Go-Live → Hypercare): entered/exited dates, duration vs planned, stage status |
| `blockers.csv` | 1,252 | One row per material delay event: stage, delay reason, owner type (Customer/Vendor/Shared/Third party), attributed delay days |

Kickoffs run Jan 2024–Sep 2025 (21 months); outcomes are censored at the
analysis date **31 Dec 2025**. That censoring is deliberate and realistic:
`actual_go_live_date`, adoption and churn/expansion fields are blank (NULL)
until their observation window has elapsed — adoption 90d is observable for
797 projects, churn/expansion 12m for 396. Every rate in this project states
its denominator; see KPI definitions in `../docs/BRD.md`.

## How the synthetic data was generated

`python/generate_data.py` (NumPy `default_rng`, seed 11) simulates:

- **Customers/segments:** SMB 45% / Mid-Market 35% / Enterprise 20% of the
  customer base, product tier and ARR correlated with segment. Every customer
  gets ≥1 implementation; the remaining projects are repeat implementations.
- **Stage durations:** lognormal around segment medians (planned TTV: SMB 42d,
  Mid-Market 74d, Enterprise 128d), stretched by project complexity,
  integration count, poor source-data quality (Data Migration/UAT), low
  customer responsiveness (Discovery/UAT/Training), specialist speed and
  Q1/Q4 capacity strain.
- **Cancellations** (~4–5% of mature cohort, likelier for complex/slow
  projects) stop the funnel mid-stage; recent cohorts are right-censored
  in flight (In Progress / Stalled / In Hypercare).
- **Blockers:** recorded where a stage's excess over plan is material, with a
  stage-appropriate delay reason and owner.
- **Outcomes:** adoption/health fall as TTV ratio and UAT defects rise and
  rise with training attendance; churn/expansion probabilities follow
  adoption and lateness. These planted links demonstrate method — they are
  not evidence about any real product.

## Regeneration (deterministic)

```bash
python python/generate_data.py   # recreates all CSVs in data/ (seed 11)
python python/analysis.py        # recreates outputs/kpi_summary.json, charts, mockup
python python/run_sql.py         # validates SQL + cross-checks KPIs (18 checks)
```

Re-running produces byte-identical CSVs and identical KPIs. The PNG charts in
`outputs/charts/` are regenerable and excluded via `.gitignore`.
