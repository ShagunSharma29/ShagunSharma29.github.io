"""
Builds the portfolio cover (assets/project-hr-attrition.svg) from data/employees.csv,
so every number on the cover matches the dataset. Swap the cover for a real Power BI
screenshot once the .pbix is built (see BUILD-GUIDE.md, step 6).

Run after generate_data.py:  python make_cover.py
"""
import csv
from collections import Counter
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
rows = list(csv.DictReader(open(HERE / "data/employees.csv", encoding="utf-8")))
depts = {r["DepartmentID"]: r["Department"] for r in csv.DictReader(open(HERE / "data/departments.csv", encoding="utf-8"))}
SNAP = date(2025, 12, 31)

left = [r for r in rows if r["Attrition"] == "Yes"]
rate = 100 * len(left) / len(rows)
tenure = sum(((date.fromisoformat(r["ExitDate"]) if r["ExitDate"] else SNAP) - date.fromisoformat(r["HireDate"])).days / 365.25 for r in rows) / len(rows)
ot = {k: 100 * sum(r["Attrition"] == "Yes" for r in g) / len(g)
      for k in ("Yes", "No") for g in [[r for r in rows if r["OverTime"] == k]]}
dept_rate = sorted(((n, 100 * sum(r["Attrition"] == "Yes" for r in rows if r["DepartmentID"] == d) /
                     sum(r["DepartmentID"] == d for r in rows)) for d, n in depts.items()), key=lambda x: -x[1])
months = Counter(r["ExitDate"][:7] for r in left)
trend = [months.get(f"{y}-{m:02d}", 0) for y in (2024, 2025) for m in range(1, 13)]

BG, SURF, CARD, BORDER = "#080D18", "#101827", "#151F30", "#273449"
TXT, SUB, ACC, ACC2, RISK = "#F5F7FA", "#A6B1C2", "#35C6BE", "#648CFF", "#F2A65A"
F, M = "Manrope, Inter, sans-serif", "JetBrains Mono, Consolas, monospace"

o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" width="1600" height="1000" role="img" aria-labelledby="t d">',
     '<title id="t">Employee attrition dashboard preview</title>',
     f'<desc id="d">Dashboard preview built from synthetic HR data: {len(rows)} employees, {len(left)} leavers, '
     f'{rate:.1f}% attrition. Bars show attrition by department and leavers by month.</desc>',
     f'<rect width="1600" height="1000" fill="{BG}"/>',
     f'<rect x="60" y="56" width="1480" height="888" rx="22" fill="{SURF}" stroke="{BORDER}" stroke-width="2"/>',
     f'<text x="104" y="128" font-family="{F}" font-weight="700" font-size="40" fill="{TXT}">Employee Attrition Analysis</text>',
     f'<text x="104" y="168" font-family="{M}" font-size="20" fill="{SUB}">Jan 2024 – Dec 2025 · 5 offices · synthetic data</text>']
# slicer pills
for i, s in enumerate(["Department", "Location", "Overtime"]):
    x = 1010 + i * 170
    o.append(f'<rect x="{x}" y="100" width="150" height="48" rx="10" fill="{CARD}" stroke="{BORDER}" stroke-width="2"/>'
             f'<text x="{x + 18}" y="131" font-family="{M}" font-size="17" fill="{SUB}">{s} ▾</text>')
# KPI cards
kpis = [("EMPLOYEES", f"{len(rows):,}", TXT), ("LEAVERS", f"{len(left)}", TXT), ("ATTRITION", f"{rate:.1f}%", RISK),
        ("AVG TENURE", f"{tenure:.1f} yrs", TXT), ("OT vs NO-OT", f"{ot['Yes'] / ot['No']:.1f}×", RISK)]
for i, (k, v, c) in enumerate(kpis):
    x = 104 + i * 284
    o.append(f'<rect x="{x}" y="206" width="264" height="140" rx="14" fill="{CARD}" stroke="{BORDER}" stroke-width="2"/>'
             f'<text x="{x + 24}" y="248" font-family="{M}" font-size="17" letter-spacing="2" fill="{SUB}">{k}</text>'
             f'<text x="{x + 24}" y="314" font-family="{F}" font-weight="700" font-size="52" fill="{c}">{v}</text>')
# department bars
o.append(f'<rect x="104" y="378" width="660" height="520" rx="14" fill="{CARD}" stroke="{BORDER}" stroke-width="2"/>'
         f'<text x="132" y="424" font-family="{F}" font-weight="700" font-size="24" fill="{TXT}">Attrition rate by department</text>')
mx = dept_rate[0][1]
for i, (n, v) in enumerate(dept_rate):
    y = 458 + i * 52
    w = 330 * v / mx
    o.append(f'<text x="330" y="{y + 26}" text-anchor="end" font-family="Inter, sans-serif" font-size="19" fill="{SUB}">{n.replace("&", "&amp;")}</text>'
             f'<rect x="346" y="{y + 8}" width="{w:.0f}" height="26" rx="5" fill="{RISK if v > rate else ACC2}"/>'
             f'<text x="{356 + w:.0f}" y="{y + 28}" font-family="{M}" font-size="18" fill="{TXT}">{v:.1f}%</text>')
# trend
o.append(f'<rect x="788" y="378" width="708" height="520" rx="14" fill="{CARD}" stroke="{BORDER}" stroke-width="2"/>'
         f'<text x="816" y="424" font-family="{F}" font-weight="700" font-size="24" fill="{TXT}">Leavers by month</text>'
         f'<line x1="816" x2="1468" y1="840" y2="840" stroke="{BORDER}" stroke-width="2"/>')
tm = max(trend)
for i, v in enumerate(trend):
    h = 360 * v / tm
    x = 820 + i * 27
    c = RISK if (i % 12) in (3, 4, 5) else ACC
    o.append(f'<rect x="{x}" y="{840 - h:.0f}" width="18" height="{h:.0f}" rx="3" fill="{c}"/>')
for i, lab in [(0, "Jan 24"), (12, "Jan 25"), (23, "Dec 25")]:
    o.append(f'<text x="{829 + i * 27}" y="872" text-anchor="middle" font-family="{M}" font-size="17" fill="{SUB}">{lab}</text>')
o.append("</svg>")

out = HERE.parent.parent / "assets/project-hr-attrition.svg"
out.write_text("\n".join(o), encoding="utf-8")
print("wrote", out, f"| employees={len(rows)} leavers={len(left)} rate={rate:.1f}% tenure={tenure:.1f}")
