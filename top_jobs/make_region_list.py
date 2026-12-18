"""Write la_top_jobs_by_region.xlsx from region_lists.csv (made by build_data.py): every career x region,
and whether the career is in that region's top jobs for its sector. Run after build_data.py:
    python top_jobs/make_region_list.py
"""
import json
from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HERE = Path(__file__).parent
df = pd.read_csv(HERE / "region_lists.csv")
data = json.loads((HERE / "data.js").read_text().split("= ", 1)[1].rstrip().rstrip(";"))
regions = [r["name"] for r in data["regions"]]
statewide = {j["plural"] for s in data["sectors"] for j in s["jobs"] if j.get("statewide")}
sector_order = [s["name"] for s in data["sectors"]]

rows = []
for (career, sector), g in df.groupby(["Career", "Sector"], sort=False):
    g = g.set_index("Region")
    row = {"Career": career, "Sector": sector, "SOC codes": g["SOC codes"].iloc[0],
           "On the statewide list": "Yes" if career in statewide else "No"}
    for r in regions:
        row[r] = int(g.loc[r, "Openings a year in region"])
    row["Regions where it's a top job"] = int((g["In the region's top jobs"] == "Yes").sum())
    rows.append((row, {r: g.loc[r, "In the region's top jobs"] == "Yes" for r in regions}))
rank = {s: i for i, s in enumerate(sector_order)}
rows.sort(key=lambda x: (rank.get(x[0]["Sector"], 99), -x[0]["Regions where it's a top job"], -sum(x[0][r] for r in regions)))

out = HERE / "la_top_jobs_by_region.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as w:
    pd.DataFrame([r for r, _ in rows]).to_excel(w, sheet_name="Jobs by region", index=False, startrow=2)
    long = df.copy()
    long["Sector"] = pd.Categorical(long["Sector"], [*sector_order, *sorted(set(long["Sector"]) - set(sector_order))])
    long.sort_values(["Sector", "Career"], kind="stable").to_excel(w, sheet_name="Detail", index=False)
    ws = w.sheets["Jobs by region"]
    ws["A1"] = "Louisiana's Top Jobs: openings a year in each region. Green = one of that region's top jobs for its sector."
    ws["A1"].font = Font(bold=True)
    ws["A2"] = ("Each region's list: the sector's careers in demand there, most openings first; the last place goes to the "
                "region's strongest specialty; short lists are filled with the sector's next-biggest jobs. See the Detail tab.")
    green = PatternFill("solid", fgColor="C6EFCE")
    first_region_col = 5
    for i, (_, inc) in enumerate(rows):
        for j, r in enumerate(regions):
            if inc[r]:
                c = ws.cell(row=4 + i, column=first_region_col + j)
                c.fill, c.font = green, Font(bold=True)
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        ws.column_dimensions[letter].width = 34 if col == 1 else 26 if col == 2 else 13
        ws.cell(row=3, column=col).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=3, column=col).font = Font(bold=True)
    ws.freeze_panes = "B4"
    d = w.sheets["Detail"]
    for col, width in zip("ABCDEFGHI", (34, 26, 16, 14, 12, 12, 18, 14, 36)):
        d.column_dimensions[col].width = width
    for c in d[1]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    d.freeze_panes = "B2"
print(f"Wrote {out} ({len(rows)} careers x {len(regions)} regions)")
