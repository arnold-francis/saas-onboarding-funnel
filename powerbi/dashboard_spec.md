# Power BI — dashboard specification

> Honest note: a `.pbix` cannot be authored in this environment and must be
> rebuilt in Power BI Desktop (~30 minutes from `data/*.csv` using
> `DAX_measures.md`). `dashboard_mockup.html` shows the executive page built
> from the computed KPIs. All data is synthetic (seed 11) — label every page
> "Synthetic data — portfolio project".

## Global
- **Slicers (all pages, synced):** segment · product tier · region ·
  kickoff quarter · implementation specialist · status
- **Theme:** navy/teal/amber, matching `outputs/charts/*.png`
- **Denominator rule:** every rate card shows its n (mature cohort, live
  projects, or observable-window cohort) — see BRD §4.

## Page 1 — Executive overview
- KPI cards: Implementations (960) · Go-live rate mature (95.2%, n=687) ·
  Median TTV (69d) · On-time % (34.1%) · Adoption 90d (75.7%, n=797) ·
  Churn/expansion 12m (3.8% / 27.3%, n=396)
- Funnel bar chart: projects reaching each of the 8 stages (960 → 894),
  % of kickoffs as data labels, censoring footnote
- Segment scorecard table: projects, median TTV vs plan, on-time %,
  adoption 90d, churn, expansion (SMB / Mid-Market / Enterprise)
- Delay Pareto (top 5 reasons) with cumulative-share line

## Page 2 — Funnel & time-to-value
- Stage-to-stage conversion table (SQL Q2) with conditional formatting
- Median planned vs actual TTV by segment (clustered bars) and by product tier
- Kickoff-quarter cohort trend: mean TTV ratio + on-time % (SQL Q12),
  highlighting Q1/Q4 strain
- Status mix donut (Live 870 · In Hypercare 24 · In Progress 22 ·
  Stalled 1 · Cancelled 43) with drillthrough to project list

## Page 3 — Bottlenecks & delay
- Stage excess days: mean excess + share of all excess by stage (SQL Q5);
  Configuration and Data Migration highlighted
- Delay Pareto by reason (all 8, cumulative %) and by owner type (SQL Q6/Q7)
- Data-quality band × segment matrix of mean Data Migration duration (SQL Q13)
- Blocker table: project, stage, reason, owner, attributed days (drillthrough)

## Page 4 — Quality, adoption & outcomes
- UAT defects and rework cycles by segment (SQL Q8)
- Lateness band vs adoption 90d (bars) and churn 12m (line) (SQL Q9)
- Training-attendance band vs adoption/health (SQL Q10)
- Scatter: TTV ratio vs adoption 90d, coloured by segment, trend line
- Churned ARR vs expansion ARR by segment (SQL Q14)

## Page 5 — Delivery team (case-mix aware)
- Specialist table: implementations, mean complexity, % Enterprise,
  median TTV ratio, on-time %, adoption 90d (SQL Q11) — sorted by TTV ratio,
  with an on-page note against naive league-table reading
- CSM view: adoption/health/churn of their live portfolio

## Drillthrough
- Project detail page (from any visual): customer, segment/tier, stage
  timeline (entered/exited/planned), blockers, UAT/training, adoption/health,
  churn/expansion flags.

## Acceptance checks
UAT-01…06 in `docs/BRD.md`; unfiltered cards must match
`outputs/kpi_summary.json` exactly.
