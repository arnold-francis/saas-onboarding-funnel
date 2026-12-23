"""KPI pipeline for the SaaS Implementation & Onboarding Funnel project.

Reads synthetic CSVs in ../data/, writes outputs/kpi_summary.json, charts in
outputs/charts/, and the Power BI HTML mockup (powerbi/dashboard_mockup.html)
built from the computed KPIs. Headline KPIs are cross-checked against SQL by
python/run_sql.py. ALL DATA IS SYNTHETIC (seed 11).
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA, OUT = os.path.join(ROOT, "data"), os.path.join(ROOT, "outputs")
CHARTS = os.path.join(OUT, "charts")
os.makedirs(CHARTS, exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "axes.titlesize": 11, "axes.labelsize": 9,
                     "xtick.labelsize": 8, "ytick.labelsize": 8})
NAVY, TEAL, AMBER, GREY = "#1f3a5f", "#1b9aaa", "#e8a13a", "#8a94a6"

projects = pd.read_csv(os.path.join(DATA, "implementation_projects.csv"),
                       parse_dates=["kickoff_date", "actual_go_live_date"])
stages = pd.read_csv(os.path.join(DATA, "stage_history.csv"))
blockers = pd.read_csv(os.path.join(DATA, "blockers.csv"))
customers = pd.read_csv(os.path.join(DATA, "customers.csv"))

live = projects.dropna(subset=["time_to_value_days"]).copy()
live["ttv_ratio"] = live["time_to_value_days"] / live["planned_ttv_days"]
# Mature cohort: kicked off early enough that go-live/cancellation is observable
mature = projects[projects["kickoff_date"] <= "2025-03-31"]
adopt = projects.dropna(subset=["adoption_90d_pct"])
churn_obs = projects.dropna(subset=["churned_12m_flag"])


def r(x, n=2):
    return round(float(x), n)


# --------------------------------------------------------------------- funnel
funnel = (stages.groupby(["stage_order", "stage"])["project_id"].nunique()
          .reset_index(name="projects_reached").sort_values("stage_order"))
funnel["pct_of_kickoffs"] = (100 * funnel["projects_reached"] / len(projects)).round(2)
funnel["stage_to_stage_pct"] = (100 * funnel["projects_reached"]
                                / funnel["projects_reached"].shift(1)).round(2)
funnel["stage_to_stage_pct"] = funnel["stage_to_stage_pct"].astype(object)
funnel.loc[funnel["stage_to_stage_pct"].isna(), "stage_to_stage_pct"] = None

# ------------------------------------------------------------- segment / tier
def group_kpis(df, key):
    out = {}
    for name, g in df.groupby(key):
        gl = g.dropna(subset=["time_to_value_days"])
        out[name] = dict(
            implementations=int(len(g)), reached_go_live=int(len(gl)),
            median_ttv_days=r(gl["time_to_value_days"].median(), 1),
            mean_ttv_days=r(gl["time_to_value_days"].mean(), 1),
            median_planned_ttv_days=r(g["planned_ttv_days"].median(), 1),
            mean_delay_days=r(gl["delay_days"].mean(), 1),
            on_time_pct=r(100 * gl["on_time_flag"].mean()),
            mean_adoption_90d_pct=r(g["adoption_90d_pct"].mean()),
            churn_12m_pct=r(100 * g["churned_12m_flag"].mean()),
            expansion_12m_pct=r(100 * g["expanded_12m_flag"].mean()),
            mean_uat_defects=r(g["uat_defects"].mean(), 1))
    return out


# ------------------------------------------------------------------ bottleneck
completed = stages[stages["stage_status"] == "Completed"].copy()
completed["excess_days"] = completed["duration_days"] - completed["planned_duration_days"]
bottleneck = (completed.groupby(["stage_order", "stage"])
              .agg(completed=("project_id", "count"),
                   median_days=("duration_days", "median"),
                   mean_days=("duration_days", "mean"),
                   mean_planned_days=("planned_duration_days", "mean"),
                   mean_excess_days=("excess_days", "mean"),
                   total_excess_days=("excess_days", "sum"))
              .reset_index().sort_values("stage_order"))
bottleneck["share_of_all_excess_pct"] = (
    100 * bottleneck["total_excess_days"] / bottleneck["total_excess_days"].sum()).round(1)

# ---------------------------------------------------------------------- pareto
pareto = (blockers.groupby("delay_reason")
          .agg(blocker_events=("blocker_id", "count"),
               projects_affected=("project_id", "nunique"),
               attributed_delay_days=("delay_days_attributed", "sum"))
          .reset_index().sort_values("attributed_delay_days", ascending=False))
pareto["share_pct"] = (100 * pareto["attributed_delay_days"]
                       / pareto["attributed_delay_days"].sum()).round(1)
pareto["cumulative_share_pct"] = pareto["share_pct"].cumsum().round(1)
owner = (blockers.groupby("owner_type")["delay_days_attributed"].sum()
         .sort_values(ascending=False))

# ------------------------------------------------------- lateness / training
live["lateness_band"] = pd.cut(
    live["ttv_ratio"], [0, 1.0, 1.25, 1.5, np.inf],
    labels=["On time (<=1.00x)", "Slightly late (1.00-1.25x)",
            "Late (1.25-1.50x)", "Very late (>1.50x)"])
lateness = (live.groupby("lateness_band", observed=True)
            .agg(live_projects=("project_id", "count"),
                 mean_adoption_90d_pct=("adoption_90d_pct", "mean"),
                 churn_observable_n=("churned_12m_flag", "count"),
                 churn_12m_pct=("churned_12m_flag", lambda s: 100 * s.mean()),
                 expansion_12m_pct=("expanded_12m_flag", lambda s: 100 * s.mean()))
            .round(2))
train = adopt.dropna(subset=["training_attendance_pct"]).copy()
train["attendance_band"] = pd.cut(train["training_attendance_pct"], [0, 60, 80, 101],
                                  labels=["Low (<60%)", "Medium (60-80%)", "High (>=80%)"])
training = (train.groupby("attendance_band", observed=True)
            .agg(projects=("project_id", "count"),
                 mean_adoption_90d_pct=("adoption_90d_pct", "mean"),
                 mean_health_90d=("health_score_90d", "mean")).round(2))

# ------------------------------------------------------------------ specialists
spec = (live.groupby("implementation_specialist_id")
        .agg(live_projects=("project_id", "count"),
             median_ttv_ratio=("ttv_ratio", "median"),
             on_time_pct=("on_time_flag", lambda s: 100 * s.mean()),
             mean_complexity=("complexity_score", "mean")).round(3))

kpi = {
    "data_note": "ALL DATA SYNTHETIC (seed 11). No real employer/customer data.",
    "as_of_date": "2025-12-31",
    "implementations": int(len(projects)),
    "customers": int(projects["customer_id"].nunique()),
    "kickoff_window": [str(projects["kickoff_date"].min().date()),
                       str(projects["kickoff_date"].max().date())],
    "status_mix": projects["status"].value_counts().to_dict(),
    "reached_go_live": int(len(live)),
    "go_live_rate_pct_all_cohorts": r(100 * len(live) / len(projects)),
    "mature_cohort": {
        "definition": "kickoff <= 2025-03-31 (go-live/cancel observable by 2025-12-31)",
        "implementations": int(len(mature)),
        "go_live_rate_pct": r(100 * mature["time_to_value_days"].notna().mean()),
        "cancelled_pct": r(100 * (mature["status"] == "Cancelled").mean()),
    },
    "cancelled": int((projects["status"] == "Cancelled").sum()),
    "median_ttv_days": r(live["time_to_value_days"].median(), 1),
    "mean_ttv_days": r(live["time_to_value_days"].mean(), 1),
    "median_planned_ttv_days": r(live["planned_ttv_days"].median(), 1),
    "median_ttv_ratio": r(live["ttv_ratio"].median(), 3),
    "mean_delay_days": r(live["delay_days"].mean(), 1),
    "on_time_pct_of_live": r(100 * live["on_time_flag"].mean()),
    "funnel": funnel.to_dict("records"),
    "by_segment": group_kpis(projects, "segment"),
    "by_product_tier": group_kpis(projects, "product_tier"),
    "stage_bottleneck": bottleneck.round(2).to_dict("records"),
    "delay_pareto": pareto.to_dict("records"),
    "delay_by_owner_days": {k: int(v) for k, v in owner.items()},
    "blocker_events": int(len(blockers)),
    "projects_with_blocker": int(blockers["project_id"].nunique()),
    "mean_uat_defects": r(projects["uat_defects"].mean(), 1),
    "mean_uat_rework_cycles": r(projects["uat_rework_cycles"].mean()),
    "pct_2plus_rework_cycles": r(100 * (projects["uat_rework_cycles"] >= 2).mean(), 1),
    "adoption_90d": {"n": int(len(adopt)),
                     "mean_pct": r(adopt["adoption_90d_pct"].mean()),
                     "mean_health_score": r(adopt["health_score_90d"].mean())},
    "churn_expansion_12m": {
        "observable_n": int(len(churn_obs)),
        "churn_pct": r(100 * churn_obs["churned_12m_flag"].mean()),
        "expansion_pct": r(100 * churn_obs["expanded_12m_flag"].mean()),
        "expansion_arr_usd": r(churn_obs["expansion_arr_usd"].sum(), 0),
    },
    "lateness_bands": {str(k): {c: (int(v) if c in ("live_projects", "churn_observable_n")
                                    else r(v)) for c, v in row.items()}
                       for k, row in lateness.iterrows()},
    "training_bands": {str(k): {c: (int(v) if c == "projects" else r(v))
                                for c, v in row.items()}
                       for k, row in training.iterrows()},
    "correlations_with_adoption_90d": {
        "ttv_ratio": r(live[["ttv_ratio", "adoption_90d_pct"]].corr().iloc[0, 1], 3),
        "training_attendance_pct": r(
            live[["training_attendance_pct", "adoption_90d_pct"]].corr().iloc[0, 1], 3),
        "uat_defects": r(live[["uat_defects", "adoption_90d_pct"]].corr().iloc[0, 1], 3),
    },
    "specialist_median_ttv_ratio_range": [r(spec["median_ttv_ratio"].min(), 3),
                                          r(spec["median_ttv_ratio"].max(), 3)],
}
with open(os.path.join(OUT, "kpi_summary.json"), "w") as f:
    json.dump(kpi, f, indent=2)
print(json.dumps({k: kpi[k] for k in
                  ["implementations", "reached_go_live", "median_ttv_days",
                   "on_time_pct_of_live"]}, indent=2))
print("adoption 90d:", kpi["adoption_90d"], "| churn/expansion:", kpi["churn_expansion_12m"])

# ---------------------------------------------------------------------- charts
def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(CHARTS, name), bbox_inches="tight")
    plt.close(fig)
    print("chart:", name)


fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.barh(funnel["stage"][::-1], funnel["projects_reached"][::-1], color=NAVY)
for i, (n, pct) in enumerate(zip(funnel["projects_reached"][::-1],
                                 funnel["pct_of_kickoffs"][::-1])):
    ax.text(n + 12, i, f"{n} ({pct:.1f}%)", va="center", fontsize=8)
ax.set_xlim(0, len(projects) * 1.18)
ax.set_xlabel("Projects entering stage")
ax.set_title("Implementation funnel — projects reaching each stage (synthetic, n=960)")
save(fig, "funnel_conversion.png")

seg = kpi["by_segment"]
order = ["SMB", "Mid-Market", "Enterprise"]
x = np.arange(len(order))
fig, ax = plt.subplots(figsize=(7.5, 4.2))
ax.bar(x - 0.2, [seg[s]["median_planned_ttv_days"] for s in order], 0.4,
       label="Median planned TTV", color=GREY)
ax.bar(x + 0.2, [seg[s]["median_ttv_days"] for s in order], 0.4,
       label="Median actual TTV", color=TEAL)
for i, s in enumerate(order):
    ax.text(i + 0.2, seg[s]["median_ttv_days"] + 3,
            f"{seg[s]['median_ttv_days']:.0f}d\n{seg[s]['on_time_pct']:.0f}% on time",
            ha="center", fontsize=8)
ax.set_xticks(x, order); ax.set_ylabel("Days, kickoff to go-live")
ax.set_title("Time-to-value by segment: plan vs actual (synthetic)")
ax.legend(frameon=False)
save(fig, "ttv_by_segment.png")

fig, ax = plt.subplots(figsize=(7.5, 4.2))
b = bottleneck[bottleneck["stage"] != "Hypercare"]
ax.bar(b["stage"], b["mean_excess_days"], color=[AMBER if v == b["mean_excess_days"].max()
                                                 else NAVY for v in b["mean_excess_days"]])
ax.set_ylabel("Mean excess days vs plan (completed stages)")
ax.set_title("Stage bottleneck: mean excess days by stage (synthetic)")
plt.setp(ax.get_xticklabels(), rotation=28, ha="right")
save(fig, "stage_bottleneck.png")

fig, ax = plt.subplots(figsize=(7.5, 4.4))
ax.bar(pareto["delay_reason"], pareto["attributed_delay_days"], color=NAVY)
ax2 = ax.twinx()
ax2.plot(pareto["delay_reason"], pareto["cumulative_share_pct"], color=AMBER,
         marker="o", linewidth=2)
ax2.set_ylim(0, 108); ax2.set_ylabel("Cumulative share of attributed delay %")
ax.set_ylabel("Blocker-attributed delay days")
ax.set_title("Delay Pareto by reason (synthetic blocker events)")
plt.setp(ax.get_xticklabels(), rotation=28, ha="right")
save(fig, "delay_pareto.png")

fig, ax = plt.subplots(figsize=(7.5, 4.4))
colors = {"SMB": TEAL, "Mid-Market": NAVY, "Enterprise": AMBER}
plot_df = live.dropna(subset=["adoption_90d_pct"])
for s in order:
    g = plot_df[plot_df["segment"] == s]
    ax.scatter(g["ttv_ratio"], g["adoption_90d_pct"], s=14, alpha=0.55,
               color=colors[s], label=s)
z = np.polyfit(plot_df["ttv_ratio"], plot_df["adoption_90d_pct"], 1)
xs = np.linspace(plot_df["ttv_ratio"].min(), plot_df["ttv_ratio"].max(), 50)
ax.plot(xs, np.polyval(z, xs), color="crimson", linewidth=1.6, label="Trend")
ax.axvline(1.0, color=GREY, linestyle="--", linewidth=1)
ax.set_xlabel("Time-to-value ratio (actual / planned, 1.0 = on plan)")
ax.set_ylabel("Adoption at 90 days %")
ax.set_title("Later go-live, lower adoption (synthetic, planted pattern)")
ax.legend(frameon=False, fontsize=8)
save(fig, "adoption_vs_ttv.png")

fig, ax = plt.subplots(figsize=(7.5, 4.2))
bands = list(kpi["lateness_bands"].keys())
ax.bar([b.replace(" (", "\n(") for b in bands],
       [kpi["lateness_bands"][b]["mean_adoption_90d_pct"] for b in bands],
       color=TEAL, label="Mean adoption 90d %")
ax2 = ax.twinx()
ax2.plot(bands, [kpi["lateness_bands"][b]["churn_12m_pct"] for b in bands],
         color="crimson", marker="o", linewidth=2, label="Churn 12m %")
ax2.set_ylabel("Churn within 12 months %")
ax.set_ylabel("Mean adoption at 90 days %")
ax.set_ylim(0, 100)
ax.set_title("Lateness band: adoption falls, churn rises (synthetic)")
save(fig, "lateness_outcomes.png")

# ------------------------------------------------- Power BI mockup (from KPIs)
def funnel_bars():
    rows = []
    for rec in kpi["funnel"]:
        pct = rec["pct_of_kickoffs"]
        rows.append(f'<div class="frow"><span>{rec["stage"]}</span>'
                    f'<div class="bar" style="width:{pct:.1f}%"></div>'
                    f'<b>{rec["projects_reached"]} · {pct:.1f}%</b></div>')
    return "\n".join(rows)


def seg_rows():
    return "\n".join(
        f"<tr><td>{s}</td><td>{seg[s]['implementations']}</td>"
        f"<td>{seg[s]['median_ttv_days']:.0f}d (plan {seg[s]['median_planned_ttv_days']:.0f}d)</td>"
        f"<td>{seg[s]['on_time_pct']:.1f}%</td>"
        f"<td>{seg[s]['mean_adoption_90d_pct']:.1f}%</td>"
        f"<td>{seg[s]['churn_12m_pct']:.1f}%</td>"
        f"<td>{seg[s]['expansion_12m_pct']:.1f}%</td></tr>" for s in order)


def pareto_rows():
    return "\n".join(
        f"<tr><td>{p['delay_reason']}</td><td>{p['blocker_events']}</td>"
        f"<td>{p['attributed_delay_days']:,}</td><td>{p['share_pct']:.1f}%</td>"
        f"<td>{p['cumulative_share_pct']:.1f}%</td></tr>"
        for p in kpi["delay_pareto"][:5])


html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>SaaS Onboarding Funnel — Power BI dashboard mockup (synthetic data)</title>
<style>
body{{font-family:system-ui,Segoe UI,Arial,sans-serif;background:#f4f6fa;color:#1c2733;margin:0;padding:24px}}
h1{{font-size:20px;margin:0 0 4px}} .sub{{color:#5a6a7d;font-size:13px;margin-bottom:16px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:16px}}
.card{{background:#fff;border:1px solid #dde4ee;border-radius:10px;padding:14px}}
.card .v{{font-size:24px;font-weight:700;color:#1f3a5f}} .card .l{{font-size:12px;color:#5a6a7d}}
.panel{{background:#fff;border:1px solid #dde4ee;border-radius:10px;padding:16px;margin-bottom:16px}}
.panel h2{{font-size:15px;margin:0 0 12px;color:#1f3a5f}}
.frow{{display:grid;grid-template-columns:140px 1fr 130px;align-items:center;gap:10px;margin:5px 0;font-size:13px}}
.bar{{background:#1b9aaa;height:16px;border-radius:3px;min-width:2px}}
table{{border-collapse:collapse;width:100%;font-size:13px}}
th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid #e6ebf2}}
th{{color:#5a6a7d;font-weight:600}} .note{{font-size:12px;color:#5a6a7d}}
</style></head><body>
<h1>SaaS Implementation &amp; Onboarding Funnel</h1>
<div class="sub">Power BI dashboard mockup built from computed KPIs
(outputs/kpi_summary.json) · <b>ALL DATA SYNTHETIC</b> (seed 11, kickoffs
{kpi['kickoff_window'][0]} to {kpi['kickoff_window'][1]}, as of {kpi['as_of_date']}) ·
Slicers in the .pbix rebuild: segment · product tier · region · kickoff quarter ·
implementation specialist · status</div>
<div class="cards">
<div class="card"><div class="v">{kpi['implementations']}</div><div class="l">Implementations</div></div>
<div class="card"><div class="v">{kpi['mature_cohort']['go_live_rate_pct']:.1f}%</div><div class="l">Go-live rate, mature cohort (n={kpi['mature_cohort']['implementations']})</div></div>
<div class="card"><div class="v">{kpi['median_ttv_days']:.0f} days</div><div class="l">Median time-to-value (plan {kpi['median_planned_ttv_days']:.0f}d)</div></div>
<div class="card"><div class="v">{kpi['on_time_pct_of_live']:.1f}%</div><div class="l">On-time go-lives (of {kpi['reached_go_live']} live)</div></div>
<div class="card"><div class="v">{kpi['adoption_90d']['mean_pct']:.1f}%</div><div class="l">Mean adoption at 90 days (n={kpi['adoption_90d']['n']})</div></div>
<div class="card"><div class="v">{kpi['churn_expansion_12m']['churn_pct']:.1f}% / {kpi['churn_expansion_12m']['expansion_pct']:.1f}%</div><div class="l">Churn / expansion, 12m (n={kpi['churn_expansion_12m']['observable_n']})</div></div>
</div>
<div class="panel"><h2>Onboarding funnel — projects entering each stage</h2>
{funnel_bars()}
<p class="note">Recent cohorts are right-censored (still in flight at {kpi['as_of_date']});
use the mature-cohort card for conversion, not the raw funnel tail.</p></div>
<div class="panel"><h2>Segment scorecard</h2>
<table><tr><th>Segment</th><th>Projects</th><th>Median TTV</th><th>On time</th>
<th>Adoption 90d</th><th>Churn 12m</th><th>Expansion 12m</th></tr>
{seg_rows()}</table></div>
<div class="panel"><h2>Delay Pareto — top 5 reasons (blocker-attributed days)</h2>
<table><tr><th>Delay reason</th><th>Events</th><th>Attributed days</th>
<th>Share</th><th>Cumulative</th></tr>
{pareto_rows()}</table></div>
<p class="note">Honesty note: a .pbix cannot be authored in this environment. This mockup
plus DAX_measures.md and dashboard_spec.md define the report for rebuild in Power BI
Desktop from data/*.csv. No real employer or customer data is used anywhere.</p>
</body></html>"""
with open(os.path.join(ROOT, "powerbi", "dashboard_mockup.html"), "w") as f:
    f.write(html)
print("mockup: powerbi/dashboard_mockup.html")
print("Wrote outputs/kpi_summary.json + 6 charts")
