-- SaaS Implementation & Onboarding Funnel -- SQLite schema
-- ALL DATA IS SYNTHETIC (seeded simulation, seed 11). No real customer data.

CREATE TABLE customers (
    customer_id     TEXT PRIMARY KEY,
    customer_name   TEXT NOT NULL,          -- pseudonymous: "Synthetic Customer NNN"
    segment         TEXT NOT NULL,          -- SMB | Mid-Market | Enterprise
    industry        TEXT NOT NULL,
    region          TEXT NOT NULL,
    employees_band  TEXT NOT NULL,
    product_tier    TEXT NOT NULL,          -- Starter | Professional | Enterprise
    arr_usd         REAL NOT NULL
);

CREATE TABLE team_members (
    member_id       TEXT PRIMARY KEY,       -- IS-NN (specialist) | CSM-NN
    member_label    TEXT NOT NULL,          -- pseudonymous label
    role            TEXT NOT NULL,
    region          TEXT NOT NULL,
    tenure_band     TEXT NOT NULL
);

CREATE TABLE implementation_projects (
    project_id                    TEXT PRIMARY KEY,
    customer_id                   TEXT NOT NULL REFERENCES customers(customer_id),
    segment                       TEXT NOT NULL,
    product_tier                  TEXT NOT NULL,
    kickoff_date                  TEXT NOT NULL,   -- ISO date
    planned_go_live_date          TEXT NOT NULL,
    actual_go_live_date           TEXT,            -- NULL if not yet live / cancelled
    status                        TEXT NOT NULL,   -- Live | In Hypercare | In Progress | Stalled | Cancelled
    current_stage                 TEXT,
    planned_ttv_days              INTEGER NOT NULL,
    time_to_value_days            INTEGER,         -- kickoff -> go-live exit, NULL if not live
    delay_days                    INTEGER,         -- actual TTV - planned TTV
    on_time_flag                  INTEGER,         -- 1/0, NULL if not live
    primary_delay_reason          TEXT NOT NULL,   -- largest blocker, or 'No material blocker'
    blocker_count                 INTEGER NOT NULL,
    implementation_specialist_id  TEXT NOT NULL REFERENCES team_members(member_id),
    csm_id                        TEXT NOT NULL REFERENCES team_members(member_id),
    complexity_score              REAL NOT NULL,   -- 1-10
    integrations_count            INTEGER NOT NULL,
    data_migration_records        INTEGER NOT NULL,
    data_quality_score            REAL NOT NULL,   -- 0-100, higher = cleaner source data
    uat_defects                   INTEGER,         -- NULL if UAT not reached
    uat_rework_cycles             INTEGER,
    training_sessions             INTEGER,         -- NULL if Training not reached
    training_attendance_pct       REAL,
    adoption_30d_pct              REAL,            -- NULL if 30d window not yet observable
    adoption_90d_pct              REAL,            -- NULL if 90d window not yet observable
    health_score_90d              REAL,
    churned_12m_flag              INTEGER,         -- NULL if 12m window not yet observable
    expanded_12m_flag             INTEGER,
    expansion_arr_usd             REAL
);

CREATE TABLE stage_history (
    project_id            TEXT NOT NULL REFERENCES implementation_projects(project_id),
    stage                 TEXT NOT NULL,  -- Kickoff..Hypercare (8 stages)
    stage_order           INTEGER NOT NULL,
    entered_date          TEXT NOT NULL,
    exited_date           TEXT,           -- NULL if in progress / cancelled here
    duration_days         INTEGER,        -- NULL if not completed
    planned_duration_days INTEGER NOT NULL,
    stage_status          TEXT NOT NULL,  -- Completed | In progress | Cancelled here
    PRIMARY KEY (project_id, stage_order)
);

CREATE TABLE blockers (
    blocker_id            TEXT PRIMARY KEY,
    project_id            TEXT NOT NULL REFERENCES implementation_projects(project_id),
    stage                 TEXT NOT NULL,
    delay_reason          TEXT NOT NULL,
    owner_type            TEXT NOT NULL,  -- Customer | Vendor | Shared | Third party
    delay_days_attributed INTEGER NOT NULL,
    resolved_flag         INTEGER NOT NULL
);
