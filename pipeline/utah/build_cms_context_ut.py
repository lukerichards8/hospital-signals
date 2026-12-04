"""Build hospitals_ut_context.csv (one row per CCN) and ed_measures_ut.csv (long) from raw
CMS Provider Data (current API pull + quarterly archive releases) and HCRIS cost reports.

Usage: .venv/bin/python -I scripts/utah/build_cms_context_ut.py <raw_context_dir> <proc_dir>
  expects <raw>/cms/{gi_ut_current,te_ut_current,hcris_ut_2018plus}.csv and <raw>/cms_archive/{te,gi}_ut_*.csv
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

raw, proc = sys.argv[1], sys.argv[2]
ED = ["EDV", "ED_1b", "ED_2b", "OP_18a", "OP_18b", "OP_18c", "OP_18d", "OP_20", "OP_21", "OP_22", "OP_23"]


def canon(df):
    ren = {}
    for c in df.columns:
        k = c.strip().lower().replace("/", "").replace(" ", "_")
        k = {"provider_id": "facility_id", "hospital_name": "facility_name", "measure_start_date": "start_date",
             "measure_end_date": "end_date", "_condition": "condition", "citytown": "city"}.get(k, k)
        ren[c] = k
    df = df.rename(columns=ren)
    df["facility_id"] = df["facility_id"].astype(str).str.strip().str.zfill(6)
    return df


# ---------- Timely & Effective Care (ED measures) ----------
te = [canon(pd.read_csv(f, dtype=str)) for f in sorted(glob.glob(os.path.join(raw, "cms_archive", "te_ut_*.csv")))]
cur = canon(pd.read_csv(os.path.join(raw, "cms", "te_ut_current.csv"), dtype=str))
te = pd.concat(te + [cur], ignore_index=True)
te = te[te["measure_id"].isin(ED)].copy()
for c in ["start_date", "end_date"]:
    te[c] = pd.to_datetime(te[c], errors="coerce", format="mixed").dt.date.astype(str)
te["value_num"] = pd.to_numeric(te["score"], errors="coerce")
te = te.sort_values("release_date")
te = te.drop_duplicates(["facility_id", "measure_id", "start_date", "end_date"], keep="last")
ed = pd.DataFrame({
    "ccn": te["facility_id"], "measure": te["measure_id"], "measure_name": te["measure_name"],
    "period_start": te["start_date"], "period_end": te["end_date"],
    "period": te["start_date"] + ".." + te["end_date"],
    "value": te["score"], "value_num": te["value_num"], "sample": pd.to_numeric(te["sample"], errors="coerce"),
    "footnote": te["footnote"], "release_date": te["release_date"],
}).sort_values(["ccn", "measure", "period_end"])
ed.to_csv(os.path.join(proc, "ed_measures_ut.csv"), index=False)
print("ed_measures", len(ed), ed.period_end.min(), ed.period_end.max(), ed.ccn.nunique())

# ---------- General information (current) ----------
gi = canon(pd.read_csv(os.path.join(raw, "cms", "gi_ut_current.csv"), dtype=str))
gi = gi.rename(columns={"facility_id": "ccn", "facility_name": "cms_name", "hospital_overall_rating": "star_rating",
                        "meets_criteria_for_birthing_friendly_designation": "birthing_friendly",
                        "release_date": "cms_gi_release"})
gi = gi[["ccn", "cms_name", "city", "countyparish", "hospital_type", "hospital_ownership", "emergency_services",
         "star_rating", "birthing_friendly", "cms_gi_release"]].rename(columns={"countyparish": "county", "city": "cms_city"})
# star rating history from archives (one value per release)
hist = []
for f in sorted(glob.glob(os.path.join(raw, "cms_archive", "gi_ut_*.csv"))):
    g = canon(pd.read_csv(f, dtype=str))
    hist.append(g[["facility_id", "release_date", "hospital_overall_rating", "emergency_services"]])
hist = pd.concat(hist)
hist["r"] = pd.to_numeric(hist["hospital_overall_rating"], errors="coerce")
star_mean = hist.groupby("facility_id")["r"].mean().round(2).rename("star_rating_mean_2019on")

# latest ED values (wide)
def latest(m):
    x = ed[ed.measure == m].dropna(subset=["value"]).sort_values("period_end")
    x = x[~x["value"].isin(["Not Available"])].drop_duplicates("ccn", keep="last")
    return x.set_index("ccn")[["value", "period"]].rename(columns={"value": f"{m.lower()}_latest", "period": f"{m.lower()}_period"})


wide = latest("EDV").join(latest("OP_18b"), how="outer").join(latest("OP_22"), how="outer")
wide["op_18b_latest"] = pd.to_numeric(wide["op_18b_latest"], errors="coerce")
wide["op_22_latest"] = pd.to_numeric(wide["op_22_latest"], errors="coerce")

# ---------- HCRIS ----------
h = pd.read_csv(os.path.join(raw, "cms", "hcris_ut_2018plus.csv"), dtype=str)
h = h.drop_duplicates("rpt_rec_num")  # two catalog API ids for the 2024 file return identical rows
h["ccn"] = h["Provider CCN"].str.zfill(6)
h["file_year"] = h["hcris_file"].str.extract(r":\s*(\d{4})")[0].astype(int)
h["fy_end"] = pd.to_datetime(h["Fiscal Year End Date"])
h["fy_begin"] = pd.to_datetime(h["Fiscal Year Begin Date"])
num = {"Number of Beds": "beds", "Number of Beds + Total for all Subproviders": "beds_incl_subproviders",
       "Total Bed Days Available": "bed_days_available", "Total Days (V + XVIII + XIX + Unknown)": "inpatient_days",
       "Total Discharges (V + XVIII + XIX + Unknown)": "discharges", "FTE - Employees on Payroll": "fte_employees"}
for k, v in num.items():
    h[v] = pd.to_numeric(h[k], errors="coerce")
h["days_in_period"] = (h["fy_end"] - h["fy_begin"]).dt.days + 1
h["occupancy"] = (h["inpatient_days"] / h["bed_days_available"]).round(3)
h = h.sort_values(["ccn", "file_year", "days_in_period", "fy_end"]).drop_duplicates(["ccn", "file_year"], keep="last")
lat = h.sort_values("fy_end").drop_duplicates("ccn", keep="last").set_index("ccn")
lat = lat[["Hospital Name", "CCN Facility Type", "Rural Versus Urban", "Fiscal Year End Date", "beds",
           "beds_incl_subproviders", "bed_days_available", "inpatient_days", "discharges", "fte_employees", "occupancy"]]
lat.columns = ["hcris_name", "hcris_facility_type", "hcris_rural_urban", "hcris_fy_end", "hcris_beds",
               "hcris_beds_incl_subproviders", "hcris_bed_days_available", "hcris_inpatient_days",
               "hcris_discharges", "hcris_fte_employees", "hcris_occupancy"]
bw = h[h.file_year >= 2019].pivot_table(index="ccn", columns="file_year", values="beds", aggfunc="last")
bw.columns = [f"hcris_beds_fy{c}" for c in bw.columns]

# ---------- assemble ----------
base = pd.read_csv(os.path.join(proc, "hospitals_ut.csv"), dtype=str)[["ccn", "name", "city", "hospital_subtype"]]
base["ccn"] = base["ccn"].str.zfill(6)
base["in_hospitals_ut"] = True
allc = sorted(set(base.ccn) | set(gi.ccn) | set(lat.index))
out = pd.DataFrame({"ccn": allc}).merge(base, on="ccn", how="left").merge(gi, on="ccn", how="left")
out["in_hospitals_ut"] = out["in_hospitals_ut"].fillna(False).astype(bool)
out = out.join(star_mean, on="ccn").join(wide, on="ccn").join(lat, on="ccn").join(bw, on="ccn")
out["name"] = out["name"].fillna(out["cms_name"]).fillna(out["hcris_name"])
out.to_csv(os.path.join(proc, "hospitals_ut_context.csv"), index=False)
print("context", out.shape, "in lookup:", out.in_hospitals_ut.sum(),
      "lookup w/ GI:", out[out.in_hospitals_ut].cms_name.notna().sum(),
      "lookup w/ beds:", out[out.in_hospitals_ut].hcris_beds.notna().sum())
print(out[out.in_hospitals_ut & out.hcris_beds.isna()][["ccn", "name"]])
