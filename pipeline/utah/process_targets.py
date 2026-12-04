"""Tidy Utah hospital-load target datasets into data/proc/utah/.
Reads raw files pulled by pull_socrata.py and the Utah DHHS dashboard HTML (parsed as JSON data only).
Output columns: week_end, geo, target, value (week_end = date for daily data)."""
import glob, json, re, os
import numpy as np, pandas as pd

R = "data/raw/utah/targets/"
O = "data/proc/utah/"
os.makedirs(O, exist_ok=True)
stats = {}


def load(d, **kw):
    return pd.concat([pd.read_csv(f, low_memory=False, **kw) for f in sorted(glob.glob(R + d + "/*.csv"))], ignore_index=True)


def tidy(df, date, geo, cols, rename=None, prefix=""):
    m = df[[date, geo] + cols].melt(id_vars=[date, geo], var_name="target", value_name="value")
    m["value"] = pd.to_numeric(m["value"], errors="coerce")
    m = m.dropna(subset=["value"])
    m["target"] = prefix + (m["target"].map(rename).fillna(m["target"]) if rename else m["target"])
    m = m.rename(columns={date: "week_end", geo: "geo"})
    m["week_end"] = pd.to_datetime(m["week_end"]).dt.strftime("%Y-%m-%d")
    return m[["week_end", "geo", "target", "value"]].sort_values(["geo", "target", "week_end"])


def save(m, name):
    m.to_csv(O + name, index=False)
    stats[name] = (len(m), m.week_end.min(), m.week_end.max(), m.target.nunique(), m.geo.nunique())
    print(name, stats[name], flush=True)


# 1. NHSN HRD weekly, all numeric columns
n = load("nhsn_hrd_ua7e-t2fy")
n["geo"] = "UT"
num = [c for c in n.columns if c not in ("weekendingdate", "jurisdiction", "geo", "respseason")]
save(tidy(n, "weekendingdate", "geo", num), "nhsn_hrd_ut_weekly.csv")

# 1b. HHS Protect state time series (daily)
s = load("hhs_state_g62h-syeh")
s["geo"] = "UT"
num = [c for c in s.columns if c not in ("state", "date", "geo", "geocoded_state")]
save(tidy(s, "date", "geo", num), "hhs_state_ut_daily.csv")

# 2. HHS facility weekly. collection_week = first day (Fri) of Fri-Thu week -> week_end = +6 days (Thursday)
f = load("hhs_facility_anag-cw7u", dtype={"ccn": str, "hospital_pk": str, "zip": str, "fips_code": str})
f["week_end_dt"] = pd.to_datetime(f["collection_week"]) + pd.Timedelta(days=6)
f["geo"] = f["ccn"].fillna(f["hospital_pk"])  # 1 row (Spanish Fork, 2024) lacks CCN -> HHS uuid pk
skip = {"hospital_pk", "collection_week", "state", "ccn", "hospital_name", "address", "city", "zip", "hospital_subtype",
        "fips_code", "is_metro_micro", "geocoded_hospital_address", "hhs_ids", "is_corrected", "week_end_dt", "geo"}
num = [c for c in f.columns if c not in skip]
for c in num:
    f[c] = pd.to_numeric(f[c], errors="coerce").replace(-999999, np.nan)  # -999999 = suppressed (1-3)
save(tidy(f, "week_end_dt", "geo", num), "hhs_facility_ut_weekly.csv")
h = f.sort_values("collection_week").groupby("geo").last().reset_index()
xy = h["geocoded_hospital_address"].astype(str).str.extract(r"POINT \(([-\d.]+) ([-\d.]+)\)")
hosp = pd.DataFrame({"ccn": h.geo, "name": h.hospital_name, "city": h.city, "zip": h.zip.astype(str).str[:5],
                     "lat": pd.to_numeric(xy[1]), "lon": pd.to_numeric(xy[0]), "address": h.address,
                     "fips_code": h.fips_code, "hospital_subtype": h.hospital_subtype,
                     "first_week": f.groupby("geo").collection_week.min().reindex(h.geo).str[:10].values,
                     "last_week": f.groupby("geo").collection_week.max().reindex(h.geo).str[:10].values})
hosp.to_csv(O + "hospitals_ut.csv", index=False)
print("hospitals", len(hosp), hosp.lat.isna().sum(), "missing latlon")

# 3. NSSP
v = load("nssp_state_weekly_vutn-jzwm")
v["geo"] = "UT"
v["target"] = "pct_ed_visits_" + v.pathogen.map({"COVID-19": "covid", "Influenza": "influenza", "RSV": "rsv"})
v = v.rename(columns={"week_end": "w"}).pivot_table(index=["w", "geo"], columns="target", values="percent_visits").reset_index()
save(tidy(v, "w", "geo", [c for c in v.columns if c.startswith("pct")]), "nssp_ut_state_weekly.csv")

t = load("nssp_trajectories_rdmq-nq56")
t["geo"] = np.where(t.trend_source == "State", "UT", t.county.astype(str))
ren = {"percent_visits_combined": "pct_ed_visits_combined", "percent_visits_covid": "pct_ed_visits_covid",
       "percent_visits_influenza": "pct_ed_visits_influenza", "percent_visits_rsv": "pct_ed_visits_rsv",
       "percent_visits_smoothed": "pct_ed_visits_combined_smoothed", "percent_visits_smoothed_covid": "pct_ed_visits_covid_smoothed",
       "percent_visits_smoothed_1": "pct_ed_visits_influenza_smoothed", "percent_visits_smoothed_rsv": "pct_ed_visits_rsv_smoothed"}
save(tidy(t, "week_end", "geo", list(ren), ren), "nssp_ut_trajectories_state_county_weekly.csv")
t[t.trend_source == "HSA"][["county", "fips", "hsa", "hsa_nci_id", "hsa_counties"]].drop_duplicates("county").to_csv(O + "nssp_ut_county_hsa_lookup.csv", index=False)

dd = load("nssp_state_daily_vjzj-u7u8")
dd["geo"] = "UT"
dd["target"] = "pct_ed_visits_" + dd.pathogen.str.lower()
dd = dd.pivot_table(index=["date", "geo"], columns="target", values="percent_visits").reset_index()
save(tidy(dd, "date", "geo", [c for c in dd.columns if c.startswith("pct")]), "nssp_ut_state_daily.csv")

# CDC county-level COVID hospital metrics (archived, HSA-level values repeated per county)
c = load("cdc_county_covid_hosp_akn2-qxic")
c["geo"] = c.county.str.replace(" County", "", regex=False)
cc = ["total_adm_all_covid_confirmed", "total_adm_all_covid_confirmed_per_100k", "avg_percent_inpatient_beds", "avg_percent_staff_icu_beds"]
save(tidy(c, "week_end_date", "geo", cc), "cdc_county_covid_hosp_ut_weekly.csv")

# 4. Utah DHHS respiratory dashboard (plotly JSON embedded in HTML)
PATH = {"COVID": "covid", "Influenza": "influenza", "Respiratory Syncytial Virus": "rsv", "RSV": "rsv"}


def widgets(fn):
    s = open(fn, encoding="utf-8", errors="ignore").read()
    out = []
    for _, j in re.findall(r'<script type="application/json" data-for="([^"]+)">(.*?)</script>', s, flags=re.S):
        try:
            x = json.loads(j)["x"]
        except Exception:
            continue
        out.append(x)
    return out


def xdates(xs):
    xs = pd.Series(xs)
    if pd.api.types.is_numeric_dtype(xs):
        return pd.to_datetime(xs, unit="D")
    return pd.to_datetime(xs.astype(str).str[:10])


def facet_label(lay, tr):
    xa = lay["xaxis" + tr.get("xaxis", "x")[1:]]["domain"]; ya = lay["yaxis" + tr.get("yaxis", "y")[1:]]["domain"]
    best = None
    for a in lay.get("annotations", []):
        if xa[0] - 0.01 <= a["x"] <= xa[1] + 0.01:
            dist = abs(a["y"] - ya[1])
            if best is None or dist < best[0]:
                best = (dist, a["text"])
    return best[1]


rows = []
W = [w for w in widgets(R + "utah_dhhs_dashboard/Utah-respiratory-dashboard.html") if "data" in w and "layout" in w]
for i, w in enumerate(W):
    for tr in w["data"]:
        if tr.get("name") not in PATH or not tr.get("x"):
            continue
        p = PATH[tr["name"]]
        if not w["layout"].get("annotations"):
            geo, tg = "UT", f"pct_ed_visits_{p}_7dayavg"
        else:
            lab = facet_label(w["layout"], tr)
            if re.match(r"^\d\d-\d\d$|^\d\d\+$", lab):
                geo, tg = "UT", f"pct_ed_visits_{p}_7dayavg_age{lab.replace('-', '_').replace('+', 'plus')}"
            else:
                geo, tg = lab, f"pct_ed_visits_{p}_7dayavg"
        rows.append(pd.DataFrame({"week_end": xdates(tr["x"]).dt.strftime("%Y-%m-%d"), "geo": geo, "target": tg,
                                  "value": pd.to_numeric(pd.Series(tr["y"]), errors="coerce")}))
ued = pd.concat(rows).dropna(subset=["value"]).drop_duplicates(["week_end", "geo", "target"]).sort_values(["geo", "target", "week_end"])
save(ued, "utah_dhhs_ed_daily.csv")

# Utah DHHS hospitalizations: COVID daily (zip), flu IAH weekly, RSV weekly
rows = []
z = R + "utah_dhhs_dashboard/covid_zip/"
o = pd.read_csv(glob.glob(z + "Overview_Seven-Day*Hospitalizations*.csv")[0])
rows.append(pd.DataFrame({"week_end": o["Admission Date"], "geo": "UT", "target": "covid_hosp_admissions_daily", "value": o["Hospitalization Count"]}))
rows.append(pd.DataFrame({"week_end": o["Admission Date"], "geo": "UT", "target": "covid_hosp_admissions_7dayavg", "value": o["Seven-day Average"]}))
a = pd.read_csv(glob.glob(z + "Hospitalizations_7-Day Average Hospitalizations by Age*.csv")[0])
rows.append(pd.DataFrame({"week_end": a["Hospital Admission Date"], "geo": "UT",
                          "target": "covid_hosp_admissions_7dayavg_age" + a["Age Group"].astype(str).str.replace("-", "_").str.replace("+", "plus"),
                          "value": pd.to_numeric(a["7-Day Average"], errors="coerce")}))
for w in widgets(R + "utah_dhhs_dashboard/influenza_pandash.html"):
    for tr in w.get("data", []) if isinstance(w.get("data"), list) else []:
        if isinstance(tr, dict) and re.match(r"^\d{4}-\d{4}$", str(tr.get("name"))) and isinstance(tr.get("text"), list) and "IAH incidence per 100,000:" in str(tr["text"][0]) and "Cumulative" not in str(w["layout"].get("yaxis", {}).get("title")):
            for txt in tr["text"]:
                m = re.search(r"Week of: (\d{4}-\d\d-\d\d)<br>IAH incidence per 100,000: ([\d.]+)", txt)
                if m:  # 'Week of' is the Sunday week start -> Saturday week end
                    rows.append(pd.DataFrame({"week_end": [(pd.Timestamp(m[1]) + pd.Timedelta(days=6)).strftime("%Y-%m-%d")], "geo": "UT",
                                              "target": "flu_hosp_iah_rate_per100k", "value": float(m[2])}))
for w in widgets(R + "utah_dhhs_dashboard/rsv_pandash.html"):
    for tr in w.get("data", []):
        nm = tr.get("name") or ""
        tg = "rsv_hosp_rate_per100k" + (("_age" + nm.replace("-", "_").replace("+", "plus")) if nm else "")
        rows.append(pd.DataFrame({"week_end": (xdates(tr["x"]) + pd.Timedelta(days=6)).dt.strftime("%Y-%m-%d"), "geo": "UT", "target": tg,
                                  "value": pd.to_numeric(pd.Series(tr["y"]), errors="coerce")}))
uh = pd.concat(rows).dropna(subset=["value"])
uh["week_end"] = pd.to_datetime(uh.week_end).dt.strftime("%Y-%m-%d")
uh = uh.drop_duplicates(["week_end", "geo", "target"]).sort_values(["target", "week_end"])
save(uh, "utah_dhhs_hosp.csv")
for tg, g in uh.groupby("target"):
    print("  ", tg, len(g), g.week_end.min(), g.week_end.max())
for tg, g in ued.groupby("geo"):
    print("  ", tg, len(g), g.week_end.min(), g.week_end.max(), g.target.nunique())
json.dump({k: [int(v[0]), v[1], v[2], int(v[3]), int(v[4])] for k, v in stats.items()}, open(O + ".utah_targets_stats.json", "w"), indent=1)
