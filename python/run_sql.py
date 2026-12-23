"""Build SQLite from the synthetic CSVs, validate every SQL query, and
cross-check headline KPIs: SQL (Q1/Q2/Q6) vs Python (outputs/kpi_summary.json).
Exits non-zero on any mismatch. Run after python/analysis.py.
"""
import json
import os
import sqlite3
import sys

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
con = sqlite3.connect(":memory:")
with open(os.path.join(ROOT, "sql", "schema.sql")) as f:
    con.executescript(f.read())

for table in ["customers", "team_members", "implementation_projects",
              "stage_history", "blockers"]:
    df = pd.read_csv(os.path.join(ROOT, "data", f"{table}.csv"))
    df.to_sql(table, con, if_exists="append", index=False)
    print(f"loaded {table}: {len(df)} rows")

with open(os.path.join(ROOT, "sql", "analysis_queries.sql")) as f:
    sql = f.read()
queries = [q.strip() for q in sql.split(";") if "SELECT" in q.upper()]
print(f"\n{len(queries)} queries found")
results = []
for i, q in enumerate(queries, 1):
    cur = con.execute(q)
    rows = cur.fetchall()
    cols = [d[0] for d in cur.description]
    results.append((cols, rows))
    print(f"\nQ{i} OK - {len(rows)} rows, cols={cols}")
    for r in rows[:4]:
        print("   ", r)

# ------------------------------------------------------- Python <-> SQL checks
with open(os.path.join(ROOT, "outputs", "kpi_summary.json")) as f:
    kpi = json.load(f)
q1 = dict(zip(results[0][0], results[0][1][0]))
checks = [
    ("implementations", q1["implementations"], kpi["implementations"], 0),
    ("reached_go_live", q1["reached_go_live"], kpi["reached_go_live"], 0),
    ("cancelled", q1["cancelled"], kpi["cancelled"], 0),
    ("mean_ttv_days", q1["mean_ttv_days"], kpi["mean_ttv_days"], 0.11),
    ("on_time_pct", q1["on_time_pct_of_live"], kpi["on_time_pct_of_live"], 0.01),
    ("mean_adoption_90d", q1["mean_adoption_90d_pct"],
     kpi["adoption_90d"]["mean_pct"], 0.01),
    ("churn_12m_pct", q1["churn_12m_pct"], kpi["churn_expansion_12m"]["churn_pct"], 0.01),
    ("expansion_12m_pct", q1["expansion_12m_pct"],
     kpi["churn_expansion_12m"]["expansion_pct"], 0.01),
]
# Funnel: SQL Q2 stage counts vs Python funnel
sql_funnel = {r[1]: r[2] for r in results[1][1]}
for rec in kpi["funnel"]:
    checks.append((f"funnel[{rec['stage']}]", sql_funnel[rec["stage"]],
                   rec["projects_reached"], 0))
# Pareto top reason: SQL Q6 first row vs Python
top_sql = results[5][1][0]
top_py = kpi["delay_pareto"][0]
checks.append(("pareto_top_days", top_sql[3], top_py["attributed_delay_days"], 0))

print("\nCross-checks (SQL vs Python kpi_summary.json):")
failed = 0
for name, sql_val, py_val, tol in checks:
    ok = abs(float(sql_val) - float(py_val)) <= tol
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: SQL={sql_val} Python={py_val}")
if top_sql[0] != top_py["delay_reason"]:
    failed += 1
    print(f"  FAIL  pareto_top_reason: SQL={top_sql[0]} Python={top_py['delay_reason']}")
else:
    print(f"  PASS  pareto_top_reason: {top_sql[0]}")

if failed:
    print(f"\n{failed} cross-check(s) FAILED")
    sys.exit(1)
print(f"\nAll {len(queries)} queries validated; all {len(checks) + 1} cross-checks PASS.")
