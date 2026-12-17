"""Louisiana training programs for each spotlight job, from federal college data.

Sources (U.S. Department of Education, National Center for Education Statistics):
  - IPEDS Completions (C{year}_A): every program (CIP code) and award level each school granted, with graduate counts
  - IPEDS Institutional Characteristics (HD{year}): school name, city, parish, website
  - CIP 2020 to SOC 2018 crosswalk: which programs prepare for which occupations

A job's programs are the CIP codes the crosswalk links to its SOC code(s), kept only at the award levels in the
job's `awards` list in content.json. Schools are placed in LA Works regions by parish. Downloads are cached in
top_jobs/.cache/ (git-ignored).
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).parent
CACHE = HERE / ".cache"
IPEDS = "https://nces.ed.gov/ipeds/datacenter/data/{name}.zip"
XWALK = "https://nces.ed.gov/ipeds/cipcode/Files/CIP2020_SOC2018_Crosswalk.xlsx"
YEARS = (2024, 2023)  # newest first; the first year that downloads is used

# IPEDS award levels, grouped the way the site talks about them
AWARD_GROUP = {20: "cert", 21: "cert", 1: "cert", 2: "cert", 4: "cert", 3: "assoc", 5: "bach",
               6: "grad", 7: "grad", 8: "grad", 17: "grad", 18: "grad", 19: "grad"}
AWARD_LABEL = {20: "Certificate (under 12 weeks)", 21: "Certificate (under 1 year)", 1: "Certificate (under 1 year)",
               2: "Certificate (1–2 years)", 4: "Certificate (2–4 years)", 3: "Associate degree (2 years)",
               5: "Bachelor's degree (4 years)", 6: "Graduate certificate", 7: "Master's degree",
               8: "Graduate certificate", 17: "Doctoral degree", 18: "Doctoral degree", 19: "Doctoral degree"}
AWARD_ORDER = [20, 21, 1, 2, 4, 3, 5, 6, 7, 8, 17, 18, 19]


def _get(url: str, name: str) -> bytes | None:
    CACHE.mkdir(exist_ok=True)
    f = CACHE / name
    if f.exists():
        return f.read_bytes()
    r = requests.get(url, timeout=300)
    if r.status_code != 200 or len(r.content) < 1000:
        return None
    f.write_bytes(r.content)
    return r.content


def _csv_from_zip(blob: bytes) -> pd.DataFrame:
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv") and "_rv" not in n.lower()]
        with z.open(names[0]) as fh:
            return pd.read_csv(fh, encoding="utf-8-sig", encoding_errors="replace", low_memory=False)


def _cip(v) -> str:
    try:
        return f"{float(v):07.4f}"
    except (TypeError, ValueError):
        return ""


def _norm_parish(name: str) -> str:
    return "".join(ch for ch in str(name).lower().replace(" parish", "") if ch.isalnum())


def load(year_hint: tuple = YEARS):
    for y in year_hint:
        comp, hd = _get(IPEDS.format(name=f"C{y}_A"), f"C{y}_A.zip"), _get(IPEDS.format(name=f"HD{y}"), f"HD{y}.zip")
        if comp and hd:
            break
    else:
        raise RuntimeError("Could not download IPEDS completions/directory files")
    xw = _get(XWALK, "CIP2020_SOC2018_Crosswalk.xlsx")
    if not xw:
        raise RuntimeError("Could not download the CIP-SOC crosswalk")
    comp, hd = _csv_from_zip(comp), _csv_from_zip(hd)
    xwalk = pd.read_excel(io.BytesIO(xw), sheet_name="SOC-CIP")
    return y, comp, hd, xwalk


def build(jobs: list[dict], regions: list[dict]) -> dict:
    """Adds job['training'] = {region_id: [school, ...]} and returns source info."""
    year, comp, hd, xwalk = load()
    hd = hd[(hd["STABBR"] == "LA") & (hd.get("CYACTIVE", 1) == 1)]
    parish_region = {_norm_parish(p): r["id"] for r in regions for p in r["parishes"]}
    schools = {}
    for r in hd.itertuples():
        region = parish_region.get(_norm_parish(r.COUNTYNM))
        url = str(r.WEBADDR).split(" ")[0].strip()
        if url and not url.startswith("http"):
            url = "https://" + url
        schools[r.UNITID] = {"name": r.INSTNM, "city": r.CITY, "region": region, "url": url if url != "https://nan" else ""}

    comp = comp[comp["UNITID"].isin(schools) & (comp["MAJORNUM"] == 1) & (comp["CTOTALT"] > 0)].copy()
    comp["cip"] = comp["CIPCODE"].map(_cip)
    xwalk["cip"] = xwalk["CIP2020Code"].map(_cip)
    cip_title = dict(zip(xwalk["cip"], xwalk["CIP2020Title"].str.rstrip(".")))

    for job in jobs:
        codes = job["codes"]
        cips = set(xwalk.loc[xwalk["SOC2018Code"].isin(codes), "cip"])
        allowed = set(job.get("awards") or AWARD_GROUP.values())
        rows = comp[comp["cip"].isin(cips) & comp["AWLEVEL"].map(lambda a: AWARD_GROUP.get(a) in allowed)]
        by_school: dict = {}
        for r in rows.itertuples():
            s = by_school.setdefault(r.UNITID, {**schools[r.UNITID], "grads": 0, "programs": []})
            s["grads"] += int(r.CTOTALT)
            s["programs"].append({"title": cip_title.get(r.cip, r.cip), "award": AWARD_LABEL.get(r.AWLEVEL, "Award"),
                                  "order": AWARD_ORDER.index(r.AWLEVEL) if r.AWLEVEL in AWARD_ORDER else 99,
                                  "grads": int(r.CTOTALT)})
        training: dict = {}
        for s in sorted(by_school.values(), key=lambda s: -s["grads"]):
            # one line per program title, listing each award level it is offered at (shortest first)
            merged: dict = {}
            for p in sorted(s["programs"], key=lambda p: p["order"]):
                m = merged.setdefault(p["title"], {"title": p["title"], "awards": [], "grads": 0, "order": p["order"]})
                if p["award"] not in m["awards"]:
                    m["awards"].append(p["award"])
                m["grads"] += p["grads"]
            s["programs"] = sorted(merged.values(), key=lambda m: (m["order"], -m["grads"]))
            for m in s["programs"]:
                m.pop("order")
            region = s.pop("region")
            if region:
                training.setdefault(region, []).append(s)
        job["training"] = training

    return {"year": f"{year - 1}–{str(year)[2:]}",
            "label": f"U.S. Department of Education, IPEDS Completions {year - 1}–{str(year)[2:]} and CIP–SOC crosswalk",
            "url": "https://nces.ed.gov/ipeds/"}
