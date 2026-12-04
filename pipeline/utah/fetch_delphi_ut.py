"""Delphi Epidata (anonymous, no key) for Utah: fluview ILINet, fluview_clinical, covidcast signals.

Outputs:
  data/raw/utah/surv/delphi_*.csv (raw API rows)
  data/proc/utah/ilinet_ut.csv   (fluview ILINet + clinical lab, weekly)
  data/proc/utah/delphi_ut.csv   (covidcast signals, state + county, weekly)
"""
import os, sys, time, datetime as dt
import requests
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data/raw/utah/surv")
PROC = os.path.join(ROOT, "data/proc/utah")
API = "https://api.delphi.cmu.edu/epidata"
UA = {"User-Agent": "daentra-hackathon-utah-surv/0.1"}
SLEEP = 6
UT_COUNTIES = ",".join(f"49{n:03d}" for n in range(1, 58, 2))  # 29 Utah county FIPS


CACHE = os.path.join(RAW, "delphi_cache")
os.makedirs(CACHE, exist_ok=True)


def call(endpoint, **params):
    import hashlib, json
    key = hashlib.md5(json.dumps([endpoint, params], sort_keys=True).encode()).hexdigest()
    cp = os.path.join(CACHE, key + ".json")
    if os.path.exists(cp):
        j = json.load(open(cp))
        return pd.DataFrame(j.get("epidata") or [])
    for attempt in range(3):
        r = requests.get(f"{API}/{endpoint}/", params=params, headers=UA, timeout=300)
        if r.status_code in (401, 429):  # anonymous rate limit
            print("  rate limited, backing off", attempt); time.sleep(90 * (attempt + 1)); continue
        r.raise_for_status()
        j = r.json()
        json.dump(j, open(cp, "w"))
        time.sleep(SLEEP)
        if j.get("result") == 2:
            print("  WARNING truncated:", endpoint, params)
        if j.get("result") not in (1, 2):
            print("  no data:", endpoint, params, j.get("message"))
            return pd.DataFrame()
        return pd.DataFrame(j["epidata"])
    raise RuntimeError("rate limited")


def epiweek_sat(ew):
    y, w = divmod(int(ew), 100)
    jan4 = dt.date(y, 1, 4)
    start = jan4 - dt.timedelta(days=(jan4.weekday() + 1) % 7)  # Sunday of MMWR week 1
    return start + dt.timedelta(days=7 * (w - 1) + 6)


def day_to_sat(d):
    d = pd.to_datetime(d.astype(str), format="%Y%m%d")
    return d + pd.to_timedelta((5 - d.dt.dayofweek) % 7, unit="D")


# ---------------- fluview ----------------
ew_range = "199740-205301"
ili = call("fluview", regions="ut,hhs8", epiweeks=ew_range)
ili.to_csv(f"{RAW}/delphi_fluview_ut_hhs8.csv", index=False)
clin = call("fluview_clinical", regions="ut,hhs8", epiweeks=ew_range)
clin.to_csv(f"{RAW}/delphi_fluview_clinical_ut_hhs8.csv", index=False)

rows = []
for df, cols in [(ili, ["ili", "wili", "num_ili", "num_patients", "num_providers"]),
                 (clin, ["percent_positive", "percent_a", "percent_b", "total_specimens", "total_a", "total_b"])]:
    if df.empty: continue
    src = "ilinet" if "ili" in df else "clinlab"
    for c in cols:
        if c not in df: continue
        t = df[["epiweek", "region", c]].rename(columns={c: "value"})
        t["signal"] = f"fluview_{src}_{c}"
        rows.append(t)
flu = pd.concat(rows)
flu["week_end"] = flu["epiweek"].map(epiweek_sat)
flu["geo"] = flu["region"].str.upper().replace({"HHS8": "HHS8"})
flu = flu.dropna(subset=["value"])[["week_end", "geo", "signal", "value", "epiweek"]].sort_values(["signal", "geo", "week_end"])
flu.to_csv(f"{PROC}/ilinet_ut.csv", index=False)
print(flu.groupby(["signal", "geo"]).week_end.agg(["min", "max", "size"]).to_string())

# ---------------- covidcast ----------------
# (signal spec, time_type, geo_type, weekly-aggregation rule)
GS = ",".join([f"s0{i}_smoothed_search" for i in range(1, 8)] +
              ["scontrol_smoothed_search", "anosmia_smoothed_search", "ageusia_smoothed_search",
               "sum_anosmia_ageusia_smoothed_search"])
REQ = [
    # state daily
    ("google-symptoms:" + GS, "day", "state", "sat"),
    ("doctor-visits:smoothed_adj_cli,smoothed_cli", "day", "state", "sat"),
    ("chng:smoothed_adj_outpatient_covid,smoothed_adj_outpatient_flu,smoothed_adj_outpatient_cli", "day", "state", "sat"),
    ("hospital-admissions:smoothed_adj_covid19_from_claims,smoothed_adj_flu_from_claims", "day", "state", "sat"),
    ("hhs:confirmed_admissions_covid_1d,confirmed_admissions_influenza_1d,sum_confirmed_suspected_admissions_covid_1d", "day", "state", "sum"),
    ("beta_health_system_partners:claims_inpatient_adm_pct_claims_covid,claims_inpatient_adm_pct_claims_flu,"
     "claims_inpatient_adm_pct_ari_other,claims_outpatient_ov_pct_claims_covid,claims_outpatient_ov_pct_claims_flu,"
     "claims_outpatient_ov_pct_ari_other", "day", "state", "mean"),
    # state weekly
    ("nhsn:confirmed_admissions_covid_ew,confirmed_admissions_flu_ew,confirmed_admissions_rsv_ew,"
     "hosprep_confirmed_admissions_covid_ew,hosprep_confirmed_admissions_flu_ew,hosprep_confirmed_admissions_rsv_ew",
     "week", "state", "week"),
    ("nssp:pct_ed_visits_covid,pct_ed_visits_influenza,pct_ed_visits_rsv,pct_ed_visits_combined", "week", "state", "week"),
    ("beta_nssp:pct_ed_visits_covid,pct_ed_visits_influenza,pct_ed_visits_rsv,pct_ed_visits_combined", "week", "state", "week"),
    ("beta_pophive:epic_pct_covid_total,epic_pct_flu_total,epic_pct_rsv_total,epic_n_covid_total,epic_n_flu_total,"
     "epic_n_rsv_total,epic_n_all_encounters_weekly_total", "week", "state", "week"),
    # county
    ("doctor-visits:smoothed_adj_cli", "day", "county", "sat"),
    ("hospital-admissions:smoothed_adj_covid19_from_claims,smoothed_adj_flu_from_claims", "day", "county", "sat"),
    ("chng:smoothed_adj_outpatient_covid,smoothed_adj_outpatient_flu,smoothed_adj_outpatient_cli", "day", "county", "sat"),
    ("google-symptoms:s01_smoothed_search,s02_smoothed_search,s03_smoothed_search,s04_smoothed_search,"
     "s05_smoothed_search,s06_smoothed_search,s07_smoothed_search,sum_anosmia_ageusia_smoothed_search", "day", "county", "sat"),
    ("beta_nssp:pct_ed_visits_covid,pct_ed_visits_influenza,pct_ed_visits_rsv,pct_ed_visits_combined", "week", "county", "week"),
]

# anonymous access rejects (HTTP 401) requests with many signal x geo combos: split county requests per signal
REQ2 = []
for spec, tt, gt, rule in REQ:
    if gt == "county":
        src, sigs = spec.split(":")
        REQ2 += [(f"{src}:{sg}", tt, gt, rule) for sg in sigs.split(",")]
    else:
        REQ2.append((spec, tt, gt, rule))

out, ranges = [], []
for spec, tt, gt, rule in REQ2:
    tv = "20170101-20261231" if tt == "day" else "201701-202653"
    gv = "ut" if gt == "state" else UT_COUNTIES
    # chunk county daily pulls by period to stay under row caps
    periods = [tv] if not (gt == "county" and tt == "day") else \
        ["20170101-20201231", "20210101-20221231", "20230101-20261231"]
    parts = [call("covidcast", signal=spec.replace(":", ":", 1), time_type=tt, geo_type=gt,
                  geo_values=gv, time_values=p) for p in periods]
    d = pd.concat([p for p in parts if not p.empty], ignore_index=True) if any(not p.empty for p in parts) else pd.DataFrame()
    tag = spec.split(":")[0] if gt == "state" else spec.replace(":", "_")
    print(f"{tag} {gt} {tt}: {len(d)} rows")
    if d.empty:
        continue
    d.to_csv(f"{RAW}/delphi_covidcast_{tag}_{gt}.csv", index=False)
    d = d[["geo_value", "source", "signal", "time_value", "value"]].dropna(subset=["value"])
    if tt == "week":
        d["week_end"] = d["time_value"].map(epiweek_sat)
        w = d
    else:
        d["week_end"] = day_to_sat(d["time_value"]).dt.date
        d["date"] = pd.to_datetime(d["time_value"].astype(str), format="%Y%m%d").dt.date
        g = d.groupby(["geo_value", "source", "signal", "week_end"])
        if rule == "sat":   # 7-day smoothed signal: value on the Saturday (= 7d avg ending Sat)
            w = d[d["date"] == d["week_end"]]
        elif rule == "sum":
            w = g.agg(value=("value", "sum"), n=("value", "size")).reset_index()
            w = w[w.n == 7]
        else:
            w = g["value"].mean().reset_index()
    w = w.assign(geo=w["geo_value"].str.upper() if gt == "state" else w["geo_value"],
                 signal=w["source"] + ":" + w["signal"] + ("_wk" if rule == "sum" else ""))
    out.append(w[["week_end", "geo", "signal", "value"]])

dl = pd.concat(out, ignore_index=True)
dl["geo_type"] = dl["geo"].map(lambda g: "state" if g == "UT" else "county")
dl = dl.sort_values(["signal", "geo", "week_end"])
dl.to_csv(f"{PROC}/delphi_ut.csv", index=False)
summ = dl.groupby(["signal", "geo_type"]).agg(start=("week_end", "min"), end=("week_end", "max"),
                                              rows=("value", "size"), geos=("geo", "nunique"))
summ.to_csv(f"{RAW}/delphi_signal_ranges.csv")
print(summ.to_string())
