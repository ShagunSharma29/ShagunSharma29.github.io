"""
Generates the synthetic HR dataset for the Employee Attrition dashboard.

Company: a fictional ~1,200-person IT services firm with 5 Indian offices.
Analysis window: 1 Jan 2024 - 31 Dec 2025 (snapshot date 31 Dec 2025).

Built-in (explainable) patterns, so the dashboard has real findings:
  - Overtime roughly doubles exit risk
  - Employees in their first 2 years leave more often
  - Sales and Customer Support have the highest attrition
  - Low job satisfaction (1-2) and no promotion for 4+ years raise risk
  - Lower salary bands leave more

Outputs (in ./data):
  employees.csv    fact table, one row per employee
  departments.csv  dimension
  locations.csv    dimension
  summary.json     headline numbers, used to check the preview/DAX agree

Run:  python generate_data.py
"""
import csv, json, math, random
from datetime import date, timedelta
from pathlib import Path

random.seed(2025)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

WIN_START, WIN_END = date(2024, 1, 1), date(2025, 12, 31)

DEPARTMENTS = [  # id, name, function, share of staff, base risk multiplier
    ("D01", "Engineering", "Technology", 0.34, 0.85),
    ("D02", "Customer Support", "Operations", 0.18, 1.45),
    ("D03", "Sales", "Revenue", 0.14, 1.55),
    ("D04", "Data & Analytics", "Technology", 0.10, 0.90),
    ("D05", "Marketing", "Revenue", 0.08, 1.05),
    ("D06", "Finance", "Corporate", 0.06, 0.75),
    ("D07", "Human Resources", "Corporate", 0.05, 0.80),
    ("D08", "Operations", "Operations", 0.05, 1.10),
]
ROLES = {
    "Engineering": ["Software Engineer", "Senior Software Engineer", "QA Engineer", "Engineering Manager"],
    "Customer Support": ["Support Associate", "Senior Support Associate", "Support Team Lead"],
    "Sales": ["Sales Executive", "Account Manager", "Sales Manager"],
    "Data & Analytics": ["Data Analyst", "Data Engineer", "Analytics Manager"],
    "Marketing": ["Marketing Executive", "Content Specialist", "Marketing Manager"],
    "Finance": ["Accountant", "Financial Analyst", "Finance Manager"],
    "Human Resources": ["HR Executive", "Recruiter", "HR Manager"],
    "Operations": ["Operations Executive", "Operations Manager"],
}
LOCATIONS = [  # id, city, region, share
    ("L1", "Bengaluru", "South", 0.32), ("L2", "Pune", "West", 0.20),
    ("L3", "Hyderabad", "South", 0.20), ("L4", "Gurugram", "North", 0.16),
    ("L5", "Chennai", "South", 0.12),
]
EXIT_REASONS = [  # reason, weight
    ("Better Compensation", 0.30), ("Career Growth", 0.22), ("Work-Life Balance", 0.17),
    ("Manager / Team Issues", 0.11), ("Relocation", 0.08), ("Higher Studies", 0.06),
    ("Involuntary", 0.06),
]
EDU = [("Bachelor's", .55), ("Master's", .35), ("Diploma", .07), ("Doctorate", .03)]


def pick(weighted):
    r = random.random() * sum(item[-1] for item in weighted)
    for item in weighted:
        r -= item[-1]
        if r <= 0:
            return item
    return weighted[-1]


def rand_date(a, b):
    return a + timedelta(days=random.randint(0, (b - a).days))


rows = []
N = 1200
for i in range(1, N + 1):
    d = pick([(x[0], x[1], x[2], x[4], x[3]) for x in DEPARTMENTS])
    dept_id, dept, _, dept_risk = d[0], d[1], d[2], d[3]
    loc = pick([(x[0], x[1], x[3]) for x in LOCATIONS])
    role_list = ROLES[dept]
    role = random.choices(role_list, weights=[5, 3, 2, 1][: len(role_list)])[0]
    is_mgr = "Manager" in role or "Lead" in role
    gender = random.choices(["Male", "Female", "Other"], weights=[58, 40, 2])[0]

    # hire date: most staff hired 2016-2025; skew recent (growing company)
    yrs_back = min(random.expovariate(1 / 3.2), 9.5)
    hire = WIN_END - timedelta(days=int(yrs_back * 365))
    age = max(21, min(58, int(random.gauss(30, 6)) + int(yrs_back * 0.6) + (6 if is_mgr else 0)))
    edu = pick(EDU)[0]

    base_sal = {"Engineering": 13, "Data & Analytics": 12, "Sales": 8, "Customer Support": 5,
                "Marketing": 8, "Finance": 10, "Human Resources": 7, "Operations": 7}[dept]
    salary = round(base_sal * (1.9 if is_mgr else 1) * (1 + 0.06 * yrs_back) * random.uniform(.8, 1.25), 1)
    overtime = "Yes" if random.random() < (0.38 if dept in ("Customer Support", "Sales", "Engineering") else 0.22) else "No"
    satisfaction = random.choices([1, 2, 3, 4], weights=[14, 22, 36, 28])[0]
    wlb = random.choices([1, 2, 3, 4], weights=[10, 24, 44, 22] if overtime == "No" else [24, 34, 30, 12])[0]
    perf = random.choices([2, 3, 4], weights=[12, 70, 18])[0]
    yrs_since_promo = min(int(yrs_back), random.choice([0, 0, 1, 1, 2, 2, 3, 4, 5, 6]))
    training = random.choices([0, 1, 2, 3, 4], weights=[10, 25, 35, 20, 10])[0]

    # ---- exit probability over the 2-year window (logistic) ----
    logit = -1.85 + math.log(dept_risk)
    logit += 0.80 if overtime == "Yes" else 0
    logit += 0.70 if yrs_back < 2 else (0.25 if yrs_back < 4 else -0.35)
    logit += {1: 0.85, 2: 0.40, 3: -0.10, 4: -0.45}[satisfaction]
    logit += {1: 0.45, 2: 0.15, 3: -0.10, 4: -0.25}[wlb]
    logit += 0.45 if yrs_since_promo >= 4 else 0
    logit += 0.40 if salary < 7 else (-0.30 if salary > 20 else 0)
    logit += -0.25 if is_mgr else 0
    logit += 0.20 if age < 26 else 0
    p_exit = 1 / (1 + math.exp(-logit))

    start = max(hire, WIN_START)
    exit_date, reason = "", ""
    if random.random() < p_exit:
        # some 2025 exits a bit more frequent (spike after appraisal cycle in Apr-Jun)
        ed = rand_date(start, WIN_END)
        if random.random() < 0.25:
            y = random.choice([2024, 2025])
            ed = max(start, date(y, random.choice([4, 5, 6]), random.randint(1, 28)))
        exit_date = ed.isoformat()
        w = [(r, wt) for r, wt in EXIT_REASONS]
        if overtime == "Yes":
            w = [(r, wt * (1.8 if r == "Work-Life Balance" else 1)) for r, wt in w]
        if yrs_since_promo >= 4:
            w = [(r, wt * (1.8 if r == "Career Growth" else 1)) for r, wt in w]
        if salary < 7:
            w = [(r, wt * (1.5 if r == "Better Compensation" else 1)) for r, wt in w]
        reason = pick(w)[0]

    rows.append({
        "EmployeeID": f"E{i:04d}", "DepartmentID": dept_id, "JobRole": role, "LocationID": loc[0],
        "Gender": gender, "Age": age, "Education": edu, "HireDate": hire.isoformat(),
        "ExitDate": exit_date, "ExitReason": reason, "Attrition": "Yes" if exit_date else "No",
        "AnnualSalaryLPA": salary, "OverTime": overtime, "JobSatisfaction": satisfaction,
        "WorkLifeBalance": wlb, "PerformanceRating": perf, "YearsSinceLastPromotion": yrs_since_promo,
        "TrainingsLastYear": training,
    })

# CSV writers -----------------------------------------------------------
with open(OUT / "employees.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
with open(OUT / "departments.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["DepartmentID", "Department", "Function"])
    w.writerows([(d[0], d[1], d[2]) for d in DEPARTMENTS])
with open(OUT / "locations.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["LocationID", "City", "Region"])
    w.writerows([(l[0], l[1], l[2]) for l in LOCATIONS])

# Headline summary (same definitions as the DAX measures) ----------------
dept_name = {d[0]: d[1] for d in DEPARTMENTS}
leavers = [r for r in rows if r["Attrition"] == "Yes"]
def tenure_years(r):
    end = date.fromisoformat(r["ExitDate"]) if r["ExitDate"] else WIN_END
    return (end - date.fromisoformat(r["HireDate"])).days / 365.25
def rate(sub):
    return round(100 * sum(r["Attrition"] == "Yes" for r in sub) / len(sub), 1) if sub else 0
summary = {
    "employees": len(rows),
    "leavers": len(leavers),
    "active": len(rows) - len(leavers),
    "attrition_rate_pct": rate(rows),
    "avg_tenure_yrs": round(sum(map(tenure_years, rows)) / len(rows), 1),
    "overtime_rate_pct": {k: rate([r for r in rows if r["OverTime"] == k]) for k in ("Yes", "No")},
    "dept_rate_pct": {dept_name[k]: rate([r for r in rows if r["DepartmentID"] == k]) for k in dept_name},
    "top_exit_reason": max({r["ExitReason"] for r in leavers},
                           key=lambda x: sum(l["ExitReason"] == x for l in leavers)),
}
(OUT / "summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))

# Compact copy of the data for the web preview (dashboard.html) ----------
cols = ["EmployeeID", "DepartmentID", "JobRole", "LocationID", "Gender", "Age", "HireDate",
        "ExitDate", "ExitReason", "AnnualSalaryLPA", "OverTime", "JobSatisfaction",
        "WorkLifeBalance", "YearsSinceLastPromotion"]
payload = {
    "snapshot": WIN_END.isoformat(), "windowStart": WIN_START.isoformat(),
    "departments": {d[0]: d[1] for d in DEPARTMENTS},
    "locations": {l[0]: l[1] for l in LOCATIONS},
    "cols": cols, "rows": [[r[c] for c in cols] for r in rows],
}
(OUT / "dashboard-data.js").write_text(
    "// Generated by generate_data.py - do not edit by hand\nwindow.HR_DATA = "
    + json.dumps(payload, separators=(",", ":")) + ";\n", encoding="utf-8")
