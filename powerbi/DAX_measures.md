# Power BI — DAX measures

> Honest note: a `.pbix` cannot be authored in this environment. This file plus
> `dashboard_spec.md` and `dashboard_mockup.html` define the report so it can be
> built in Power BI Desktop in ~30 minutes by importing `data/*.csv`
> (or the SQLite tables from `sql/schema.sql`). All data is synthetic (seed 11).

## Model
- Fact tables: `implementation_projects` (1 row/project), `stage_history`
  (1 row/project-stage), `blockers` (1 row/delay event)
- Dimensions: `customers` (1-to-many to projects on `customer_id`),
  `team_members` (role-playing: specialist and CSM — duplicate the table or use
  inactive relationships), a `Date` table related to `kickoff_date`
  (inactive relationships to go-live dates as needed), a `Stage` dimension
  (`stage_order`, `stage`) for funnel ordering.
- Calculated columns on `implementation_projects`:
  `TTV Ratio = DIVIDE ( [time_to_value_days], [planned_ttv_days] )`,
  `Is Live = IF ( ISBLANK ( [actual_go_live_date] ), 0, 1 )`,
  `Is Mature = IF ( [kickoff_date] <= DATE ( 2025, 3, 31 ), 1, 0 )`.

## Measures
```dax
Implementations = COUNTROWS ( implementation_projects )

Live Projects =
CALCULATE ( [Implementations], implementation_projects[Is Live] = 1 )

Go-Live Rate % (all cohorts) = DIVIDE ( [Live Projects], [Implementations] )

-- Headline conversion uses the mature cohort so recent in-flight
-- projects are not counted as failures (right-censoring).
Mature Implementations =
CALCULATE ( [Implementations], implementation_projects[Is Mature] = 1 )

Go-Live Rate % (mature) =
DIVIDE (
    CALCULATE ( [Live Projects], implementation_projects[Is Mature] = 1 ),
    [Mature Implementations] )

Cancelled % (mature) =
DIVIDE (
    CALCULATE ( [Implementations],
        implementation_projects[Is Mature] = 1,
        implementation_projects[status] = "Cancelled" ),
    [Mature Implementations] )

Median TTV (days) = MEDIAN ( implementation_projects[time_to_value_days] )

Mean TTV (days) = AVERAGE ( implementation_projects[time_to_value_days] )

Median TTV Ratio = MEDIAN ( implementation_projects[TTV Ratio] )

On-Time % = AVERAGE ( implementation_projects[on_time_flag] )
-- AVERAGE ignores blanks, so the denominator is live projects only.

Mean Delay (days) = AVERAGE ( implementation_projects[delay_days] )

-- Funnel: projects entering the stage in context (Stage dimension slicer/axis)
Projects Reached Stage = DISTINCTCOUNT ( stage_history[project_id] )

Funnel % of Kickoffs =
DIVIDE ( [Projects Reached Stage],
    CALCULATE ( [Projects Reached Stage], ALL ( Stage ), Stage[stage] = "Kickoff" ) )

-- Bottleneck: excess days on completed stages only
Stage Excess Days =
CALCULATE (
    SUMX ( stage_history,
        stage_history[duration_days] - stage_history[planned_duration_days] ),
    stage_history[stage_status] = "Completed" )

Mean Stage Excess Days =
DIVIDE ( [Stage Excess Days],
    CALCULATE ( COUNTROWS ( stage_history ),
        stage_history[stage_status] = "Completed" ) )

-- Delay Pareto
Attributed Delay Days = SUM ( blockers[delay_days_attributed] )

Delay Share % =
DIVIDE ( [Attributed Delay Days],
    CALCULATE ( [Attributed Delay Days], ALL ( blockers[delay_reason] ) ) )

Blocker Events = COUNTROWS ( blockers )

Projects With Blocker = DISTINCTCOUNT ( blockers[project_id] )

-- UAT quality
Mean UAT Defects = AVERAGE ( implementation_projects[uat_defects] )

Pct 2+ Rework Cycles =
DIVIDE (
    CALCULATE ( [Implementations], implementation_projects[uat_rework_cycles] >= 2 ),
    CALCULATE ( [Implementations],
        NOT ISBLANK ( implementation_projects[uat_rework_cycles] ) ) )

-- Outcomes: AVERAGE over non-blank flags automatically restricts to the
-- observable cohort (90-day / 12-month windows elapsed). Always show the n.
Adoption 90d % = AVERAGE ( implementation_projects[adoption_90d_pct] ) / 100

Adoption 90d n =
CALCULATE ( [Implementations],
    NOT ISBLANK ( implementation_projects[adoption_90d_pct] ) )

Health Score 90d = AVERAGE ( implementation_projects[health_score_90d] )

Churn 12m % = AVERAGE ( implementation_projects[churned_12m_flag] )

Expansion 12m % = AVERAGE ( implementation_projects[expanded_12m_flag] )

Churn Observable n =
CALCULATE ( [Implementations],
    NOT ISBLANK ( implementation_projects[churned_12m_flag] ) )

Expansion ARR = SUM ( implementation_projects[expansion_arr_usd] )

Churned ARR =
CALCULATE ( SUM ( customers[arr_usd] ),
    implementation_projects[churned_12m_flag] = 1 )
-- Customers->projects is 1-to-many, so ARR sums once per churned project;
-- repeat implementations of one customer are separate rows by design.

On-Time % vs Target = [On-Time %] - 0.60   -- conditional formatting: red if < 0
```

Validation: unfiltered cards must read Implementations 960 · Live 894 ·
Go-Live Rate (mature) 95.2% (n=687) · Median TTV 69 · On-Time 34.1% ·
Adoption 90d 75.7% (n=797) · Churn 12m 3.8% / Expansion 27.3% (n=396)
(see `outputs/kpi_summary.json`).
