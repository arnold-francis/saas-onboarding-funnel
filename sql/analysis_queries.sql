-- SaaS Implementation & Onboarding Funnel -- business queries (SQLite dialect)
-- ALL DATA IS SYNTHETIC (seed 11). Validated by python/run_sql.py, which also
-- cross-checks headline KPIs against outputs/kpi_summary.json (Python/pandas).
-- Denominators matter: adoption needs a 90-day window, churn/expansion a
-- 12-month window, so those rates use only projects where the flag is not NULL.

-- Q1: Headline KPIs
SELECT
    COUNT(*)                                                        AS implementations,
    SUM(CASE WHEN actual_go_live_date IS NOT NULL THEN 1 ELSE 0 END) AS reached_go_live,
    ROUND(100.0 * AVG(CASE WHEN actual_go_live_date IS NOT NULL THEN 1.0 ELSE 0 END), 2)
                                                                    AS go_live_rate_pct_all_cohorts,
    SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END)           AS cancelled,
    ROUND(AVG(time_to_value_days), 1)                               AS mean_ttv_days,
    ROUND(100.0 * AVG(on_time_flag), 2)                             AS on_time_pct_of_live,
    ROUND(AVG(adoption_90d_pct), 2)                                 AS mean_adoption_90d_pct,
    ROUND(AVG(health_score_90d), 2)                                 AS mean_health_90d,
    ROUND(100.0 * AVG(churned_12m_flag), 2)                         AS churn_12m_pct,
    ROUND(100.0 * AVG(expanded_12m_flag), 2)                        AS expansion_12m_pct
FROM implementation_projects;

-- Q2: Funnel conversion by stage (projects entering each stage)
WITH reached AS (
    SELECT stage_order, stage, COUNT(DISTINCT project_id) AS projects_reached
    FROM stage_history
    GROUP BY stage_order, stage
)
SELECT
    stage_order,
    stage,
    projects_reached,
    ROUND(100.0 * projects_reached / MAX(projects_reached) OVER (), 2) AS pct_of_kickoffs,
    ROUND(100.0 * projects_reached
          / LAG(projects_reached) OVER (ORDER BY stage_order), 2)      AS stage_to_stage_pct
FROM reached
ORDER BY stage_order;

-- Q3: Time-to-value by segment (live projects only)
SELECT
    segment,
    COUNT(*)                                        AS implementations,
    SUM(CASE WHEN actual_go_live_date IS NOT NULL THEN 1 ELSE 0 END) AS reached_go_live,
    ROUND(AVG(planned_ttv_days), 1)                 AS mean_planned_ttv_days,
    ROUND(AVG(time_to_value_days), 1)               AS mean_actual_ttv_days,
    ROUND(AVG(delay_days), 1)                       AS mean_delay_days,
    ROUND(100.0 * AVG(on_time_flag), 2)             AS on_time_pct,
    ROUND(AVG(adoption_90d_pct), 2)                 AS mean_adoption_90d_pct,
    ROUND(100.0 * AVG(churned_12m_flag), 2)         AS churn_12m_pct,
    ROUND(100.0 * AVG(expanded_12m_flag), 2)        AS expansion_12m_pct
FROM implementation_projects
GROUP BY segment
ORDER BY mean_actual_ttv_days;

-- Q4: Time-to-value by product tier
SELECT
    product_tier,
    COUNT(*)                                AS implementations,
    ROUND(AVG(time_to_value_days), 1)       AS mean_actual_ttv_days,
    ROUND(100.0 * AVG(on_time_flag), 2)     AS on_time_pct,
    ROUND(AVG(adoption_90d_pct), 2)         AS mean_adoption_90d_pct,
    ROUND(AVG(uat_defects), 1)              AS mean_uat_defects
FROM implementation_projects
GROUP BY product_tier
ORDER BY mean_actual_ttv_days;

-- Q5: Stage bottleneck -- where excess days accumulate (completed stages)
WITH stage_stats AS (
    SELECT
        stage_order,
        stage,
        COUNT(*)                                        AS completed,
        ROUND(AVG(planned_duration_days), 1)            AS mean_planned_days,
        ROUND(AVG(duration_days), 1)                    AS mean_actual_days,
        ROUND(AVG(duration_days - planned_duration_days), 2) AS mean_excess_days,
        SUM(duration_days - planned_duration_days)      AS total_excess_days
    FROM stage_history
    WHERE stage_status = 'Completed'
    GROUP BY stage_order, stage
)
SELECT
    *,
    ROUND(100.0 * total_excess_days / SUM(total_excess_days) OVER (), 1)
        AS share_of_all_excess_pct
FROM stage_stats
ORDER BY stage_order;

-- Q6: Delay Pareto by reason (blocker-attributed days)
WITH pareto AS (
    SELECT
        delay_reason,
        COUNT(*)                    AS blocker_events,
        COUNT(DISTINCT project_id)  AS projects_affected,
        SUM(delay_days_attributed)  AS attributed_delay_days,
        ROUND(AVG(delay_days_attributed), 1) AS mean_days_per_event
    FROM blockers
    GROUP BY delay_reason
)
SELECT
    *,
    ROUND(100.0 * attributed_delay_days / SUM(attributed_delay_days) OVER (), 1)
        AS share_of_delay_pct,
    ROUND(100.0 * SUM(attributed_delay_days) OVER (ORDER BY attributed_delay_days DESC)
          / SUM(attributed_delay_days) OVER (), 1) AS cumulative_share_pct
FROM pareto
ORDER BY attributed_delay_days DESC;

-- Q7: Delay by owner type (who controls the fix)
SELECT
    owner_type,
    COUNT(*)                    AS blocker_events,
    COUNT(DISTINCT project_id)  AS projects_affected,
    SUM(delay_days_attributed)  AS attributed_delay_days,
    ROUND(100.0 * SUM(delay_days_attributed)
          / (SELECT SUM(delay_days_attributed) FROM blockers), 1) AS share_of_delay_pct
FROM blockers
GROUP BY owner_type
ORDER BY attributed_delay_days DESC;

-- Q8: UAT defects and rework by segment
SELECT
    segment,
    COUNT(uat_defects)                      AS projects_reaching_uat,
    ROUND(AVG(uat_defects), 1)              AS mean_uat_defects,
    ROUND(AVG(uat_rework_cycles), 2)        AS mean_rework_cycles,
    ROUND(100.0 * AVG(CASE WHEN uat_rework_cycles >= 2 THEN 1.0 ELSE 0 END), 1)
                                            AS pct_2plus_rework_cycles,
    ROUND(AVG(adoption_90d_pct), 2)         AS mean_adoption_90d_pct
FROM implementation_projects
WHERE uat_defects IS NOT NULL
GROUP BY segment
ORDER BY mean_uat_defects;

-- Q9: Adoption, churn and expansion by lateness band (actual vs planned TTV)
SELECT
    CASE
        WHEN time_to_value_days * 1.0 / planned_ttv_days <= 1.00 THEN '1 On time (<=1.00x plan)'
        WHEN time_to_value_days * 1.0 / planned_ttv_days <= 1.25 THEN '2 Slightly late (1.00-1.25x)'
        WHEN time_to_value_days * 1.0 / planned_ttv_days <= 1.50 THEN '3 Late (1.25-1.50x)'
        ELSE '4 Very late (>1.50x)'
    END                                             AS lateness_band,
    COUNT(*)                                        AS live_projects,
    ROUND(AVG(adoption_90d_pct), 2)                 AS mean_adoption_90d_pct,
    COUNT(churned_12m_flag)                         AS churn_observable_n,
    ROUND(100.0 * AVG(churned_12m_flag), 2)         AS churn_12m_pct,
    ROUND(100.0 * AVG(expanded_12m_flag), 2)        AS expansion_12m_pct
FROM implementation_projects
WHERE time_to_value_days IS NOT NULL
GROUP BY lateness_band
ORDER BY lateness_band;

-- Q10: Training attendance band vs adoption and health
SELECT
    CASE
        WHEN training_attendance_pct < 60 THEN '1 Low (<60%)'
        WHEN training_attendance_pct < 80 THEN '2 Medium (60-80%)'
        ELSE '3 High (>=80%)'
    END                                     AS training_attendance_band,
    COUNT(*)                                AS projects,
    ROUND(AVG(adoption_90d_pct), 2)         AS mean_adoption_90d_pct,
    ROUND(AVG(health_score_90d), 2)         AS mean_health_90d,
    ROUND(100.0 * AVG(churned_12m_flag), 2) AS churn_12m_pct
FROM implementation_projects
WHERE training_attendance_pct IS NOT NULL
  AND adoption_90d_pct IS NOT NULL
GROUP BY training_attendance_band
ORDER BY training_attendance_band;

-- Q11: Implementation specialist delivery (read with case-mix columns, not as a league table)
SELECT
    p.implementation_specialist_id,
    COUNT(*)                                            AS implementations,
    ROUND(AVG(p.complexity_score), 2)                   AS mean_complexity,
    ROUND(100.0 * AVG(CASE WHEN p.segment = 'Enterprise' THEN 1.0 ELSE 0 END), 1)
                                                        AS pct_enterprise,
    ROUND(AVG(p.time_to_value_days * 1.0 / p.planned_ttv_days), 3) AS mean_ttv_ratio,
    ROUND(100.0 * AVG(p.on_time_flag), 1)               AS on_time_pct,
    ROUND(AVG(p.adoption_90d_pct), 1)                   AS mean_adoption_90d_pct
FROM implementation_projects p
GROUP BY p.implementation_specialist_id
ORDER BY mean_ttv_ratio;

-- Q12: Kickoff-quarter cohort trend (mature cohorts only for go-live rate)
SELECT
    strftime('%Y', kickoff_date) || 'Q'
        || CAST((CAST(strftime('%m', kickoff_date) AS INTEGER) - 1) / 3 + 1 AS TEXT)
                                                        AS kickoff_quarter,
    COUNT(*)                                            AS implementations,
    ROUND(100.0 * AVG(CASE WHEN actual_go_live_date IS NOT NULL THEN 1.0 ELSE 0 END), 1)
                                                        AS go_live_rate_pct,
    ROUND(AVG(time_to_value_days * 1.0 / planned_ttv_days), 3) AS mean_ttv_ratio,
    ROUND(100.0 * AVG(on_time_flag), 1)                 AS on_time_pct,
    ROUND(AVG(adoption_90d_pct), 1)                     AS mean_adoption_90d_pct
FROM implementation_projects
GROUP BY kickoff_quarter
ORDER BY kickoff_quarter;

-- Q13: Source data quality vs Data Migration duration (within the migration stage)
SELECT
    p.segment,
    CASE
        WHEN p.data_quality_score < 55 THEN '1 Poor (<55)'
        WHEN p.data_quality_score < 75 THEN '2 Mixed (55-75)'
        ELSE '3 Clean (>=75)'
    END                                         AS data_quality_band,
    COUNT(*)                                    AS completed_migrations,
    ROUND(AVG(s.duration_days), 1)              AS mean_migration_days,
    ROUND(AVG(s.duration_days - s.planned_duration_days), 1) AS mean_excess_days
FROM stage_history s
JOIN implementation_projects p ON p.project_id = s.project_id
WHERE s.stage = 'Data Migration' AND s.stage_status = 'Completed'
GROUP BY p.segment, data_quality_band
ORDER BY p.segment, data_quality_band;

-- Q14: Revenue at risk and expansion by segment (12-month observable cohort)
-- Customers join is many-to-one (projects -> customer), so ARR is not fanned out.
SELECT
    p.segment,
    COUNT(p.churned_12m_flag)                       AS observable_projects,
    ROUND(SUM(CASE WHEN p.churned_12m_flag = 1 THEN c.arr_usd ELSE 0 END), 0)
                                                    AS churned_arr_usd,
    ROUND(SUM(p.expansion_arr_usd), 0)              AS expansion_arr_usd,
    ROUND(100.0 * AVG(p.churned_12m_flag), 2)       AS churn_12m_pct,
    ROUND(100.0 * AVG(p.expanded_12m_flag), 2)      AS expansion_12m_pct
FROM implementation_projects p
JOIN customers c ON c.customer_id = p.customer_id
WHERE p.churned_12m_flag IS NOT NULL
GROUP BY p.segment
ORDER BY p.segment;
