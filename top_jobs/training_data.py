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
ETP = "https://www.trainingproviderresults.gov/data/DownloadPrograms.xlsx"  # U.S. DOL, state Eligible Training Provider lists

# Parish for each Louisiana city that appears in the training-provider data (extend as new cities appear)
CITY_PARISH = {
    "addis": "West Baton Rouge", "alexandria": "Rapides", "baker": "East Baton Rouge", "baton rouge": "East Baton Rouge",
    "bossier city": "Bossier", "calhoun": "Ouachita", "chalmette": "St. Bernard", "covington": "St. Tammany",
    "denham springs": "Livingston", "eunice": "St. Landry", "franklin": "St. Mary", "gonzales": "Ascension",
    "grambling": "Lincoln", "greensburg": "St. Helena", "gretna": "Jefferson", "hammond": "Tangipahoa", "harvey": "Jefferson",
    "houma": "Terrebonne", "kenner": "Jefferson", "kentwood": "Tangipahoa", "lacombe": "St. Tammany", "lafayette": "Lafayette",
    "lake charles": "Calcasieu", "laplace": "St. John the Baptist", "leesville": "Vernon", "livonia": "Pointe Coupee",
    "marksville": "Avoyelles", "marrero": "Jefferson", "metairie": "Jefferson", "minden": "Webster", "monroe": "Ouachita",
    "natchitoches": "Natchitoches", "new iberia": "Iberia", "new orleans": "Orleans", "olla": "LaSalle",
    "opelousas": "St. Landry", "pineville": "Rapides", "prairieville": "Ascension", "ruston": "Lincoln",
    "schriever": "Terrebonne", "shreveport": "Caddo", "slidell": "St. Tammany", "st. rose": "St. Charles",
    "thibodaux": "Lafourche", "walker": "Livingston", "west monroe": "Ouachita", "winnsboro": "Franklin",
}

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

    etp_info = add_approved_programs(jobs, regions)

    return {"year": f"{year - 1}–{str(year)[2:]}", "approved": etp_info,
            "label": f"U.S. Department of Education, IPEDS Completions {year - 1}–{str(year)[2:]} and CIP–SOC crosswalk",
            "url": "https://nces.ed.gov/ipeds/"}


def _norm_name(n: str) -> str:
    return "".join(ch for ch in str(n).lower() if ch.isalnum())


def _num(v):
    try:
        f = float(v)
        return f if f > 0 else None
    except (TypeError, ValueError):
        return None


def load_approved() -> pd.DataFrame:
    """Louisiana's Eligible Training Provider List programs (WIOA-approved), from the U.S. DOL bulk file."""
    import openpyxl
    blob = _get(ETP, "ETP_DownloadPrograms.xlsx")
    if not blob:
        raise RuntimeError("Could not download the training provider file")
    wb = openpyxl.load_workbook(io.BytesIO(blob), read_only=True)
    rows = wb[wb.sheetnames[0]].iter_rows(values_only=True)
    hdr = next(rows)
    keep = [dict(zip(hdr, r)) for r in rows]
    df = pd.DataFrame(keep)
    return df[(df["reportingstate"] == "LA") & (df["state"].astype(str).str.strip() == "LA")]


def add_approved_programs(jobs: list[dict], regions: list[dict]) -> dict:
    """Merge state-approved training programs (non-credit courses, private schools, college workforce programs)
    into each job's training list, matched by the occupation codes each program lists."""
    try:
        etp = load_approved()
    except Exception as e:  # noqa: BLE001
        print(f"Approved training programs unavailable ({e})")
        return {}
    parish_region = {_norm_parish(p): r["id"] for r in regions for p in r["parishes"]}
    soc_cols = ["d117_program_soc_occupation_1", "d118_program_soc_occupation_2", "d119_program_soc_occupation_3"]
    etp = etp.copy()
    etp["socs"] = etp[soc_cols].apply(lambda r: {str(v)[:7] for v in r if v and str(v) != "nan"}, axis=1)
    etp["region"] = etp["city"].map(lambda c: parish_region.get(_norm_parish(CITY_PARISH.get(str(c).strip().lower(), ""))))
    unmapped = sorted(set(etp.loc[etp["region"].isna(), "city"].astype(str)))
    if unmapped:
        print("  Cities with no parish yet (add to CITY_PARISH):", ", ".join(unmapped))
    for job in jobs:
        codes = set(job["codes"])
        hits = etp[etp["socs"].map(lambda s: bool(s & codes)) & etp["region"].notna()]
        for r in hits.itertuples():
            region_list = job.setdefault("training", {}).setdefault(r.region, [])
            key = _norm_name(r.d101_eligible_training_provider)
            school = next((x for x in region_list if _norm_name(x["name"]) == key), None)
            if school is None:
                url = str(r.d107_program_url or "").strip()
                school = {"name": str(r.d101_eligible_training_provider).strip(), "city": str(r.city).strip().title(),
                          "url": url if url.startswith("http") else "", "grads": 0, "programs": []}
                region_list.append(school)
            title = str(r.d105_program_name).strip()
            if any(p["title"].lower() == title.lower() for p in school["programs"]):
                continue
            weeks, hours, cost = _num(r.d114_program_length_weeks), _num(r.d113_program_length_hours), _num(r.d111_non_wioa_tuition_cost)
            length = f"{int(weeks)} weeks" if weeks else (f"{int(hours)} hours" if hours else "")
            school["programs"].append({"title": title, "awards": [x for x in [length, f"about ${int(round(cost, -2)):,}" if cost else ""] if x],
                                       "grads": 0, "approved": True})
            school["approved"] = True
        for region_list in job.get("training", {}).values():
            region_list.sort(key=lambda x: (-x["grads"], x["name"]))
    return {"label": "Louisiana Eligible Training Provider List (via U.S. Department of Labor, TrainingProviderResults.gov)",
            "url": "https://www.trainingproviderresults.gov/"}
