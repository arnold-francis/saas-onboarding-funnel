"""Generate seeded synthetic SaaS implementation & onboarding data.

ALL DATA IS SYNTHETIC. No real employer, customer or person is represented.
Customer and team-member labels are pseudonymous (e.g. "Synthetic Customer 001",
"Specialist 01"). Patterns (stage bottlenecks, delay drivers, adoption/churn
links) are planted to demonstrate analysis method, not to describe any company.

Seed 11 -> fully reproducible. Run: python python/generate_data.py
Outputs CSVs in ../data/.
"""
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd

SEED = 11
rng = np.random.default_rng(SEED)
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)

AS_OF = date(2025, 12, 31)          # analysis / censoring date
N_CUSTOMERS = 820
N_PROJECTS = 960                    # implementations, kickoffs Jan-2024..Sep-2025
KICKOFF_START = date(2024, 1, 1)
KICKOFF_END = date(2025, 9, 30)

STAGES = ["Kickoff", "Discovery", "Configuration", "Data Migration",
          "UAT", "Training", "Go-Live", "Hypercare"]
# Median stage durations (days) by segment; planned durations = these medians.
BASE_DAYS = {
    "SMB":        [3, 7, 10, 7, 7, 5, 3, 14],
    "Mid-Market": [5, 12, 18, 14, 12, 8, 5, 21],
    "Enterprise": [7, 20, 30, 28, 22, 14, 7, 30],
}
SEGMENTS = ["SMB", "Mid-Market", "Enterprise"]
INDUSTRIES = ["Healthcare", "Financial Services", "Retail", "Manufacturing",
              "Hospitality", "Professional Services", "Education", "Logistics"]
REGIONS = ["North America", "Europe", "APAC", "LATAM", "Middle East"]
REGION_P = [0.38, 0.27, 0.20, 0.08, 0.07]

# Delay reasons most likely to be attributed to excess time in each stage.
STAGE_DELAY_REASONS = {
    "Kickoff":        [("Customer resource availability", .45), ("Vendor capacity", .30),
                       ("Security / compliance review", .25)],
    "Discovery":      [("Customer resource availability", .35), ("Scope change", .35),
                       ("Security / compliance review", .30)],
    "Configuration":  [("Scope change", .40), ("Integration / API dependency", .35),
                       ("Vendor capacity", .25)],
    "Data Migration": [("Customer data quality", .55), ("Integration / API dependency", .25),
                       ("Customer resource availability", .20)],
    "UAT":            [("UAT defects / rework", .50), ("Customer resource availability", .30),
                       ("Scope change", .20)],
    "Training":       [("Training attendance / scheduling", .60),
                       ("Customer resource availability", .40)],
    "Go-Live":        [("Integration / API dependency", .40), ("UAT defects / rework", .30),
                       ("Security / compliance review", .30)],
    "Hypercare":      [("UAT defects / rework", .45), ("Vendor capacity", .30),
                       ("Customer resource availability", .25)],
}
REASON_OWNER = {
    "Customer data quality": "Customer",
    "Customer resource availability": "Customer",
    "Training attendance / scheduling": "Customer",
    "Scope change": "Shared",
    "UAT defects / rework": "Shared",
    "Integration / API dependency": "Third party",
    "Security / compliance review": "Shared",
    "Vendor capacity": "Vendor",
}


def choice(options, p=None):
    return options[rng.choice(len(options), p=p)]


def weighted_reason(stage):
    opts = STAGE_DELAY_REASONS[stage]
    return choice([o for o, _ in opts], [w for _, w in opts])


# ---------------------------------------------------------------- team members
team_rows = []
specialists, csms = [], []
for i in range(1, 15):  # 14 implementation specialists, varying delivery speed
    mid = f"IS-{i:02d}"
    specialists.append((mid, float(rng.normal(1.0, 0.09))))  # speed multiplier (hidden)
    team_rows.append(dict(member_id=mid, member_label=f"Specialist {i:02d}",
                          role="Implementation Specialist", region=choice(REGIONS, REGION_P),
                          tenure_band=choice(["0-1 yr", "1-3 yrs", "3-5 yrs", "5+ yrs"],
                                             [.18, .38, .28, .16])))
for i in range(1, 11):  # 10 CSMs
    mid = f"CSM-{i:02d}"
    csms.append(mid)
    team_rows.append(dict(member_id=mid, member_label=f"CSM {i:02d}",
                          role="Customer Success Manager", region=choice(REGIONS, REGION_P),
                          tenure_band=choice(["0-1 yr", "1-3 yrs", "3-5 yrs", "5+ yrs"],
                                             [.15, .40, .30, .15])))
team = pd.DataFrame(team_rows)

# ------------------------------------------------------------------- customers
cust_rows = []
for i in range(1, N_CUSTOMERS + 1):
    seg = choice(SEGMENTS, [.45, .35, .20])
    if seg == "SMB":
        tier = choice(["Starter", "Professional", "Enterprise"], [.62, .34, .04])
        arr = float(rng.lognormal(np.log(18000), 0.45))
        employees = choice(["11-50", "51-200"], [.7, .3])
    elif seg == "Mid-Market":
        tier = choice(["Starter", "Professional", "Enterprise"], [.12, .63, .25])
        arr = float(rng.lognormal(np.log(75000), 0.45))
        employees = choice(["201-500", "501-1000"], [.6, .4])
    else:
        tier = choice(["Professional", "Enterprise"], [.28, .72])
        arr = float(rng.lognormal(np.log(260000), 0.50))
        employees = choice(["1001-5000", "5000+"], [.65, .35])
    cust_rows.append(dict(
        customer_id=f"CUST-{i:04d}", customer_name=f"Synthetic Customer {i:03d}",
        segment=seg, industry=choice(INDUSTRIES), region=choice(REGIONS, REGION_P),
        employees_band=employees, product_tier=tier, arr_usd=round(arr, 2)))
customers = pd.DataFrame(cust_rows)

# -------------------------------------------------------------------- projects
span_days = (KICKOFF_END - KICKOFF_START).days
project_rows, stage_rows, blocker_rows = [], [], []
blocker_seq = 0
# Every customer gets at least one implementation; remaining projects are
# repeat implementations (second product / expansion) for existing customers.
customer_order = rng.permutation(N_CUSTOMERS)

for p in range(1, N_PROJECTS + 1):
    pid = f"PROJ-{p:04d}"
    cust = customers.iloc[customer_order[p - 1] if p <= N_CUSTOMERS
                          else rng.integers(0, N_CUSTOMERS)]
    seg, tier = cust["segment"], cust["product_tier"]
    kickoff = KICKOFF_START + timedelta(days=int(rng.integers(0, span_days + 1)))

    # Latent drivers (some exposed as columns, some only shape the simulation)
    seg_complexity = {"SMB": 3.5, "Mid-Market": 5.5, "Enterprise": 7.5}[seg]
    complexity = float(np.clip(rng.normal(seg_complexity, 1.6), 1, 10))
    integrations = int(np.clip(rng.poisson({"SMB": 1.2, "Mid-Market": 3.0,
                                           "Enterprise": 5.5}[seg]
                                          + max(complexity - 5, 0) * 0.5), 0, 14))
    data_quality = float(np.clip(rng.normal(72, 16), 15, 99))       # 0-100, higher=cleaner
    responsiveness = float(np.clip(rng.normal(70, 17), 15, 99))     # customer responsiveness
    spec_id, spec_speed = specialists[rng.integers(0, len(specialists))]
    csm_id = csms[rng.integers(0, len(csms))]
    # Mild capacity strain in Q1/Q4 kickoff cohorts (planted seasonality)
    quarter_strain = 1.10 if kickoff.month in (1, 2, 10, 11) else 1.0
    project_speed = float(rng.lognormal(0, 0.22))                    # shared project factor

    planned = list(BASE_DAYS[seg])
    planned_ttv = sum(planned[:7])                                   # kickoff -> go-live exit
    planned_go_live = kickoff + timedelta(days=planned_ttv)

    durations = []
    for si, stage in enumerate(STAGES):
        mult = project_speed * spec_speed * quarter_strain
        mult *= 1 + (complexity - 5) * 0.030
        if stage in ("Configuration", "Data Migration", "Go-Live"):
            mult *= 1 + integrations * 0.025
        if stage in ("Data Migration", "UAT"):
            mult *= 1 + max(70 - data_quality, 0) * 0.011            # dirty data hurts
        if stage in ("Discovery", "UAT", "Training", "Kickoff"):
            mult *= 1 + max(70 - responsiveness, 0) * 0.008
        if tier == "Enterprise" and stage in ("Configuration", "Discovery"):
            mult *= 1.06
        days = BASE_DAYS[seg][si] * mult * float(rng.lognormal(0, 0.30))
        durations.append(max(1, int(round(days))))

    # Cancellation: ~6% overall, more likely when slow/complex; stops mid-funnel.
    p_cancel = 0.035 + max(complexity - 6, 0) * 0.012 + max(project_speed - 1.25, 0) * 0.08
    cancelled = rng.random() < p_cancel
    cancel_stage = int(rng.integers(1, 6)) if cancelled else None  # Discovery..Training

    # Build stage timeline with censoring at AS_OF
    cursor, reached_go_live, go_live_date = kickoff, False, None
    hypercare_exit, last_stage, status = None, None, None
    excess_by_stage = {}
    for si, stage in enumerate(STAGES):
        entered = cursor
        if entered > AS_OF:
            break
        exited = entered + timedelta(days=durations[si])
        last_stage = stage
        if cancelled and si == cancel_stage:
            stage_rows.append(dict(project_id=pid, stage=stage, stage_order=si + 1,
                                   entered_date=entered, exited_date=None,
                                   duration_days=None, planned_duration_days=planned[si],
                                   stage_status="Cancelled here"))
            status = "Cancelled"
            break
        if exited > AS_OF:  # still in this stage at censoring date
            stage_rows.append(dict(project_id=pid, stage=stage, stage_order=si + 1,
                                   entered_date=entered, exited_date=None,
                                   duration_days=None, planned_duration_days=planned[si],
                                   stage_status="In progress"))
            if stage == "Hypercare":
                status = "In Hypercare"
            elif (AS_OF - entered).days > 1.8 * planned[si] + 14:
                status = "Stalled"
            else:
                status = "In Progress"
            break
        stage_rows.append(dict(project_id=pid, stage=stage, stage_order=si + 1,
                               entered_date=entered, exited_date=exited,
                               duration_days=durations[si],
                               planned_duration_days=planned[si],
                               stage_status="Completed"))
        excess_by_stage[stage] = durations[si] - planned[si]
        if stage == "Go-Live":
            reached_go_live, go_live_date = True, exited
        if stage == "Hypercare":
            hypercare_exit = exited
        cursor = exited
    if status is None:
        status = "Live" if hypercare_exit else "In Hypercare"

    ttv = (go_live_date - kickoff).days if go_live_date else None
    delay_days = (ttv - planned_ttv) if ttv is not None else None
    on_time = int(delay_days <= 0) if delay_days is not None else None

    # Blockers: one event per stage with material excess (> max(4d, 35% of plan))
    project_blockers = []
    for stage, excess in excess_by_stage.items():
        if stage == "Hypercare":
            continue
        if excess > max(4, 0.35 * planned[STAGES.index(stage)]):
            reason = weighted_reason(stage)
            project_blockers.append((stage, reason, int(excess)))
    for stage, reason, days in project_blockers:
        blocker_seq += 1
        blocker_rows.append(dict(
            blocker_id=f"BLK-{blocker_seq:05d}", project_id=pid, stage=stage,
            delay_reason=reason, owner_type=REASON_OWNER[reason],
            delay_days_attributed=days, resolved_flag=1))
    primary_reason = (max(project_blockers, key=lambda b: b[2])[1]
                      if project_blockers else "No material blocker")

    # UAT / training quality (observed once the stage is reached)
    reached = [r["stage"] for r in stage_rows if r["project_id"] == pid]
    uat_defects = uat_rework = None
    if "UAT" in reached:
        lam = 4 + complexity * 1.6 + integrations * 1.1 + max(70 - data_quality, 0) * 0.22
        uat_defects = int(rng.poisson(lam))
        uat_rework = int(np.clip(rng.poisson(uat_defects / 14), 0, 6))
    training_sessions = training_attendance = None
    if "Training" in reached:
        training_sessions = int({"SMB": 2, "Mid-Market": 4, "Enterprise": 7}[seg]
                                + rng.integers(0, 3))
        training_attendance = round(float(np.clip(
            rng.normal(52 + responsiveness * 0.42, 11), 18, 100)), 1)

    # Post-go-live outcomes, censored by observation window
    adoption_30 = adoption_90 = health_90 = None
    churned = expanded = None
    expansion_arr = None
    if go_live_date:
        ttv_ratio = ttv / planned_ttv
        base_adoption = (78 - max(ttv_ratio - 1, 0) * 18
                         + ((training_attendance or 65) - 70) * 0.28
                         - min(uat_defects or 0, 60) * 0.16
                         + (6 if tier == "Enterprise" else 0)
                         + rng.normal(0, 9))
        if go_live_date + timedelta(days=30) <= AS_OF:
            adoption_30 = round(float(np.clip(base_adoption - rng.uniform(4, 12), 3, 98)), 1)
        if go_live_date + timedelta(days=90) <= AS_OF:
            adoption_90 = round(float(np.clip(base_adoption, 3, 98)), 1)
            health_90 = round(float(np.clip(
                adoption_90 * 0.82 + rng.normal(12, 7) - max(ttv_ratio - 1, 0) * 8,
                2, 100)), 1)
        if go_live_date + timedelta(days=365) <= AS_OF:  # full 12-month window
            adopt = adoption_90 if adoption_90 is not None else base_adoption
            p_churn = 1 / (1 + np.exp(-(-2.6 - (adopt - 60) * 0.055
                                        + max(ttv_ratio - 1, 0) * 1.1)))
            churned = int(rng.random() < p_churn)
            p_expand = 1 / (1 + np.exp(-(-1.9 + (adopt - 60) * 0.045
                                         + (0.7 if seg == "Enterprise" else 0))))
            expanded = int((not churned) and rng.random() < p_expand)
            expansion_arr = round(float(cust["arr_usd"] * rng.uniform(0.12, 0.45)), 2) \
                if expanded else 0.0

    project_rows.append(dict(
        project_id=pid, customer_id=cust["customer_id"], segment=seg, product_tier=tier,
        kickoff_date=kickoff, planned_go_live_date=planned_go_live,
        actual_go_live_date=go_live_date, status=status, current_stage=last_stage,
        planned_ttv_days=planned_ttv, time_to_value_days=ttv, delay_days=delay_days,
        on_time_flag=on_time, primary_delay_reason=primary_reason,
        blocker_count=len(project_blockers),
        implementation_specialist_id=spec_id, csm_id=csm_id,
        complexity_score=round(complexity, 1), integrations_count=integrations,
        data_migration_records=int(rng.lognormal(
            np.log({"SMB": 8000, "Mid-Market": 60000, "Enterprise": 320000}[seg]), 0.8)),
        data_quality_score=round(data_quality, 1),
        uat_defects=uat_defects, uat_rework_cycles=uat_rework,
        training_sessions=training_sessions,
        training_attendance_pct=training_attendance,
        adoption_30d_pct=adoption_30, adoption_90d_pct=adoption_90,
        health_score_90d=health_90, churned_12m_flag=churned,
        expanded_12m_flag=expanded, expansion_arr_usd=expansion_arr))

projects = pd.DataFrame(project_rows)
stages = pd.DataFrame(stage_rows)
blockers = pd.DataFrame(blocker_rows)

for name, df in [("customers", customers), ("team_members", team),
                 ("implementation_projects", projects),
                 ("stage_history", stages), ("blockers", blockers)]:
    df.to_csv(os.path.join(DATA, f"{name}.csv"), index=False)
    print(f"{name}.csv: {len(df)} rows")

print("\nStatus mix:\n", projects["status"].value_counts().to_string())
print("\nSegment mix:\n", projects["segment"].value_counts().to_string())
live = projects.dropna(subset=["time_to_value_days"])
print(f"\nReached go-live: {len(live)}/{len(projects)} "
      f"({len(live)/len(projects):.1%}); median TTV {live['time_to_value_days'].median():.0f}d; "
      f"on-time {live['on_time_flag'].mean():.1%}")
