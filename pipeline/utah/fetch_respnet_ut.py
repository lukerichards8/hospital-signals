"""Utah RESP-NET hospitalization rates (Salt Lake County catchment) + NREVSS positivity (HHS Region 8).

Outputs:
  data/raw/utah/surv/respnet_*.csv, nrevss_*.csv, delphi_flusurv_ut.csv
  data/proc/utah/respnet_ut.csv  (week_end, geo, signal, value, network, age, rate_type)
  data/proc/utah/nrevss_ut.csv   (week_end, geo, signal, value)
"""
import os, sys, time, datetime as dt
import pandas as pd
import requests

sys.path.insert(0, os.path.dirname(__file__))
from socrata_util import soql

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data/raw/utah/surv")
PROC = os.path.join(ROOT, "data/proc/utah")
D = "data.cdc.gov"
out = []

# --- RESP-NET combined (kvib-3txy): Utah only Overall age/race/sex ---
k = soql(D, "kvib-3txy", where="state='Utah' AND date_type='Week Ending Date'")
k.to_csv(f"{RAW}/respnet_kvib_ut.csv", index=False)
k = k[k.data_type == "Weekly Rate"]
out.append(pd.DataFrame({"week_end": pd.to_datetime(k.date).dt.date, "network": k.surveillance_network,
                         "age": k.age_category, "rate_type": k.rate_type,
                         "value": pd.to_numeric(k.estimate, errors="coerce")}))

# --- RSV-NET (29hc-w46k) by age, all race/sex ---
r = soql(D, "29hc-w46k", where="state='UT' AND date_type='Week Ending Date' AND race='All' AND sex='All'")
r.to_csv(f"{RAW}/respnet_rsvnet_ut.csv", index=False)
r = r[r.data_type == "Weekly Rate"]
out.append(pd.DataFrame({"week_end": pd.to_datetime(r.date).dt.date, "network": "RSV-NET",
                         "age": r.age_category, "rate_type": r.get("rate_type", "Observed"),
                         "value": pd.to_numeric(r.estimate, errors="coerce")}))

# --- COVID-NET (6jg4-xsqq) by age ---
c = soql(D, "6jg4-xsqq", where="state='UT' AND date_type='Week Ending Date' AND race_label='All' AND sex_label='All'")
c.to_csv(f"{RAW}/respnet_covidnet_ut.csv", index=False)
print("covidnet data_types:", c.data_type.unique()[:10] if len(c) else None)
c = c[c.data_type == "Weekly Rate"] if len(c) else c
if len(c):
    out.append(pd.DataFrame({"week_end": pd.to_datetime(c.date).dt.date, "network": "COVID-NET",
                             "age": c.agecat_label, "rate_type": "Observed",
                             "value": pd.to_numeric(c.estimate, errors="coerce")}))

# --- FluSurv-NET by age via Delphi flusurv (location UT), anonymous ---
def epiweek_sat(ew):
    y, w = divmod(int(ew), 100)
    jan4 = dt.date(y, 1, 4)
    start = jan4 - dt.timedelta(days=(jan4.weekday() + 1) % 7)
    return start + dt.timedelta(days=7 * (w - 1) + 6)

fp = f"{RAW}/delphi_flusurv_ut.csv"
if not os.path.exists(fp):
    for attempt in range(5):
        j = requests.get("https://api.delphi.cmu.edu/epidata/flusurv/",
                         params={"locations": "UT", "epiweeks": "200301-202653"}, timeout=120)
        if j.status_code in (401, 429):
            time.sleep(90 * (attempt + 1)); continue
        j = j.json(); break
    print("flusurv:", j.get("result"), j.get("message"))
    pd.DataFrame(j.get("epidata") or []).to_csv(fp, index=False)
try:
    fs = pd.read_csv(fp)
except pd.errors.EmptyDataError:
    fs = pd.DataFrame()
if len(fs):
    rc = [x for x in fs.columns if x.startswith("rate_")]
    fs = fs.melt(id_vars=["epiweek"], value_vars=rc, var_name="age", value_name="value").dropna(subset=["value"])
    out.append(pd.DataFrame({"week_end": fs.epiweek.map(epiweek_sat), "network": "FluSurv-NET (Delphi)",
                             "age": fs.age.str.replace("rate_", ""), "rate_type": "Observed", "value": fs.value}))

rn = pd.concat(out, ignore_index=True).dropna(subset=["value"])
rn["geo"] = "UT (Salt Lake Co. catchment)"
slug = lambda s: s.lower().replace("-net", "net").replace(" (delphi)", "").replace(" ", "")
rn["signal"] = "hosp_rate_" + rn.network.map(slug) + "_" + rn.age.str.replace(r"[^0-9A-Za-z+<>≥]+", "_", regex=True).str.strip("_")
rn = rn[["week_end", "geo", "signal", "value", "network", "age", "rate_type"]].drop_duplicates()
rn = rn.sort_values(["signal", "week_end"])
rn.to_csv(f"{PROC}/respnet_ut.csv", index=False)
print(rn.groupby(["network"]).agg(start=("week_end", "min"), end=("week_end", "max"), rows=("value", "size"),
                                  ages=("age", "nunique")).to_string())

# --- NREVSS ---
nv = []
a = soql(D, "rgnm-fkqb", where="level in ('Region 8','8','HHS Region 8') OR state in ('Utah','UT')")
if a.empty:
    lv = soql(D, "rgnm-fkqb", select="level,count(*)", group="level")
    print("rgnm levels:", lv.to_dict("records"))
a.to_csv(f"{RAW}/nrevss_rgnm_r8.csv", index=False)
if len(a):
    a["pv"] = pd.to_numeric(a.percent_pos, errors="coerce")
    a["sig"] = "nrevss_pctpos_" + a.pathogen.str.lower().str.replace(r"[^a-z0-9]+", "_", regex=True) + \
        a.get("subtype", pd.Series("", index=a.index)).fillna("").map(lambda s: f"_{s}" if s and s.lower() not in ("all", "") else "").str.lower().str.replace(r"[^a-z0-9_]+", "_", regex=True)
    nv.append(pd.DataFrame({"week_end": pd.to_datetime(a.mmwrweek_end).dt.date,
                            "geo": a.level.where(a.state.isna() if "state" in a else True, a.get("state")),
                            "signal": a.sig, "value": a.pv}))
for dsid, tag in [("3cxc-4k8q", "rsv"), ("gvsb-yw6g", "covid")]:
    b = soql(D, dsid, where="level='Region 8'")
    # multiple 'posted' vintages per week: keep the latest posting
    b = b.sort_values("posted").drop_duplicates("mmwrweek_end", keep="last")
    b.to_csv(f"{RAW}/nrevss_{tag}_r8.csv", index=False)
    col = "pcr_percent_positive" if "pcr_percent_positive" in b else "percent_pos"
    nv.append(pd.DataFrame({"week_end": pd.to_datetime(b.mmwrweek_end).dt.date, "geo": "HHS Region 8",
                            "signal": f"nrevss_{tag}_pctpos_{dsid}", "value": pd.to_numeric(b[col], errors="coerce")}))
b = soql(D, "52kb-ccu2", where="hhs_region='8'")
b.to_csv(f"{RAW}/nrevss_rsv_legacy_r8.csv", index=False)
b["week_end"] = pd.to_datetime(b.repweekdate, format="%d%b%Y").dt.date
b[["rsvpos", "rsvtest"]] = b[["rsvpos", "rsvtest"]].apply(pd.to_numeric)
g = b[b.testtype.str.contains("PCR", case=False)].groupby("week_end")[["rsvpos", "rsvtest"]].sum()
nv.append(pd.DataFrame({"week_end": g.index, "geo": "HHS Region 8", "signal": "nrevss_rsv_pcr_pctpos_legacy",
                        "value": 100 * g.rsvpos / g.rsvtest.where(g.rsvtest > 0)}).reset_index(drop=True))
n = pd.concat(nv, ignore_index=True).dropna(subset=["value"]).drop_duplicates()
# NREVSS dates may be Saturday already; enforce Saturday
n["week_end"] = pd.to_datetime(n.week_end)
n["week_end"] = (n.week_end + pd.to_timedelta((5 - n.week_end.dt.dayofweek) % 7, unit="D")).dt.date
n["geo"] = n.geo.replace({"Region 8": "HHS Region 8"})
n = n.sort_values(["signal", "geo", "week_end"])
n.to_csv(f"{PROC}/nrevss_ut.csv", index=False)
print(n.groupby(["signal", "geo"]).agg(start=("week_end", "min"), end=("week_end", "max"), rows=("value", "size")).to_string())
