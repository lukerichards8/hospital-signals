"""Utah wastewater: CDC NWSS WVAL (state+site) and site-level sample concentrations.

Outputs:
  data/raw/utah/surv/nwss_wval_ut.csv, nwss_samples_ut_<target>.csv, nwss_metric_ut.csv
  data/proc/utah/wastewater_ut.csv  (state-level weekly: WVAL mean over sites; also refreshed copy of ww_state Utah rows)
  data/proc/utah/wastewater_sites_ut.csv (site-level weekly)
"""
import sys, os
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from socrata_util import soql, to_saturday

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW = os.path.join(ROOT, "data/raw/utah/surv")
PROC = os.path.join(ROOT, "data/proc/utah")
D = "data.cdc.gov"
PATH = {"SARS-CoV-2": "covid", "Influenza A virus": "flu_a", "RSV": "rsv"}

# ---- 1. WVAL (site-level, Utah) ----
wv = soql(D, "atcp-73re", where="state_territory='Utah'", order="week_end,site,pathogen_target")
wv.to_csv(f"{RAW}/nwss_wval_ut.csv", index=False)
wv["site_wval"] = pd.to_numeric(wv["site_wval"], errors="coerce")
wv["week_end"] = pd.to_datetime(wv["week_end"])
wv["pt"] = wv["pathogen_target"].map(PATH)

# state aggregate = mean of site WVALs (matches data/raw/ww_state.csv construction)
st = (wv.groupby(["week_end", "pt"]).agg(value=("site_wval", "mean"), nsites=("site", "nunique"))
        .reset_index())
st["geo"] = "UT"
st["signal"] = "ww_wval_" + st["pt"]
state_rows = st[["week_end", "geo", "signal", "value", "nsites"]]

# also compare against legacy all-states file
legacy = pd.read_csv(os.path.join(ROOT, "data/raw/ww_state.csv"))
legacy = legacy[legacy.state_territory == "Utah"]
print("legacy ww_state Utah rows:", len(legacy), legacy.week_end.min(), legacy.week_end.max())

# site-level WVAL rows
site_wv = wv.assign(geo="UT", signal="ww_wval_" + wv["pt"], value=wv["site_wval"],
                    site_id=wv["site"], county=wv["counties_served"],
                    population_served=pd.to_numeric(wv["population_served"], errors="coerce"),
                    ww_source=wv["source"])[
    ["week_end", "geo", "signal", "value", "site_id", "county", "population_served", "ww_source"]]
site_wv["county_fips"] = np.nan

# ---- 2. Sample-level concentrations (site-level) ----
TARGETS = {"j9g8-acpt": "covid", "ymmh-divb": "flu_a", "45cq-cw4i": "rsv"}
cols = ("site,source,county_fips,counties_served,population_served,sample_collect_date,pcr_target,"
        "pcr_gene_target_agg,pcr_target_avg_conc_lin,pcr_target_flowpop_lin,pcr_target_units,pcr_target_detect,"
        "flow_rate,lod_sewage")
site_conc = []
for dsid, tag in TARGETS.items():
    s = soql(D, dsid, where="state_territory='ut'", select=cols, order="sample_collect_date,site")
    s.to_csv(f"{RAW}/nwss_samples_ut_{tag}.csv", index=False)
    print(dsid, tag, len(s), s.sample_collect_date.min(), s.sample_collect_date.max())
    s["conc"] = pd.to_numeric(s["pcr_target_avg_conc_lin"], errors="coerce")
    s["fp"] = pd.to_numeric(s["pcr_target_flowpop_lin"], errors="coerce")
    s["week_end"] = to_saturday(s["sample_collect_date"])
    s["population_served"] = pd.to_numeric(s["population_served"], errors="coerce")
    s["source"] = s["source"] + " [" + s["pcr_target_units"].fillna("") + "]"
    g = (s.groupby(["week_end", "site", "source", "county_fips", "counties_served"], dropna=False)
          .agg(conc=("conc", "mean"), fp=("fp", "mean"), population_served=("population_served", "max"))
          .reset_index())
    for col, sig in [("conc", f"ww_conc_lin_{tag}"), ("fp", f"ww_flowpop_lin_{tag}")]:
        t = g.dropna(subset=[col]).assign(geo="UT", signal=sig, value=lambda x, c=col: x[c])
        site_conc.append(t.rename(columns={"site": "site_id", "counties_served": "county", "source": "ww_source"})[
            ["week_end", "geo", "signal", "value", "site_id", "county", "county_fips", "population_served", "ww_source"]])

# ---- 3. Legacy NWSS metric data (percentile, 2ew6-ywp6, frozen ~2025-09) ----
m = soql(D, "2ew6-ywp6", where="wwtp_jurisdiction='Utah'", order="date_end,wwtp_id")
m.to_csv(f"{RAW}/nwss_metric_ut.csv", index=False)
m["week_end"] = to_saturday(m["date_end"])
m["value"] = pd.to_numeric(m["percentile"], errors="coerce")
m = m.dropna(subset=["value"])
m["population_served"] = pd.to_numeric(m["population_served"], errors="coerce")
m = (m.sort_values("date_end").groupby(["week_end", "wwtp_id"]).agg(
        value=("value", "mean"), population_served=("population_served", "max"),
        county_names=("county_names", "last"), county_fips=("county_fips", "last")).reset_index())
m_rows = m.assign(geo="UT", signal="ww_percentile_covid", ww_source="NWSS metric")\
          .rename(columns={"wwtp_id": "site_id", "county_names": "county"})[
    ["week_end", "geo", "signal", "value", "site_id", "county", "county_fips", "population_served", "ww_source"]]

sites = pd.concat([site_wv] + site_conc + [m_rows], ignore_index=True)
sites["week_end"] = pd.to_datetime(sites["week_end"]).dt.date
sites = sites.sort_values(["signal", "site_id", "week_end"])
sites.to_csv(f"{PROC}/wastewater_sites_ut.csv", index=False)

# state-level population-weighted log10 concentration (from sample data), as a longer-history covid series
sc = pd.concat(site_conc)
sc = sc[sc.signal.str.startswith("ww_conc_lin_") & (sc.value >= 0)]
sc["lv"] = np.log10(sc["value"] + 1)
# units differ (copies/L wastewater vs WastewaterSCAN copies/g dry sludge): z-score log10 conc within site+unit
sc["lv"] = sc.groupby(["signal", "site_id", "ww_source"])["lv"].transform(lambda v: (v - v.mean()) / (v.std() or 1))
sc["w"] = sc["population_served"].fillna(sc["population_served"].median())
agg = (sc.groupby(["week_end", "signal"]).apply(lambda x: pd.Series({
        "value": np.average(x.lv, weights=x.w), "nsites": x.site_id.nunique()}), include_groups=False).reset_index())
agg["signal"] = agg["signal"].str.replace("ww_conc_lin_", "ww_zlog10conc_popw_")
agg["geo"] = "UT"
state = pd.concat([state_rows, agg[["week_end", "geo", "signal", "value", "nsites"]]], ignore_index=True)
state["week_end"] = pd.to_datetime(state["week_end"]).dt.date
state = state.sort_values(["signal", "week_end"])
state.to_csv(f"{PROC}/wastewater_ut.csv", index=False)

for name, df in [("state", state), ("sites", sites)]:
    print(name, len(df))
    print(df.groupby("signal").agg(rows=("value", "size"), start=("week_end", "min"), end=("week_end", "max"),
                                   sites=(("site_id" if "site_id" in df else "nsites"), "nunique")).to_string())
