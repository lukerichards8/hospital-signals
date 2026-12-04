"""CDC data.cdc.gov (Socrata, anonymous) context series for Utah:
  - NIS weekly cumulative vaccination coverage (flu adults/children, COVID adults/children,
    RSV adults 60+/75+ at HHS Region 8 only)
  - NNDSS Weekly Data (x9gk-5huc), reporting area UTAH, all diseases
  - VSRR provisional drug overdose deaths (xkb8-kh2a), UT
  - Weekly deaths: 3yf8-kanr (2014-2019), muzy-jte6 (2020-2023), r8kw-7aab (2020-current)

Usage: .venv/bin/python -I scripts/utah/fetch_cdc_context_ut.py <raw_dir> <proc_dir>
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from socrata_util import soql  # noqa: E402

D = "data.cdc.gov"
raw, proc = sys.argv[1], sys.argv[2]
os.makedirs(raw, exist_ok=True)


def get(dsid, where, name):
    path = os.path.join(raw, f"{name}_{dsid}.csv")
    df = soql(D, dsid, where=where)
    df.to_csv(path, index=False)
    print(dsid, name, len(df))
    return df


def num(s):
    return pd.to_numeric(s, errors="coerce")


def wk(s):
    return pd.to_datetime(s.astype(str).str[:10]).dt.date.astype(str)


# ---------------- vaccination ----------------
vax = []
specs = [  # dsid, geo column, value column, signal, extra where
    ("sw5n-wg2p", "geographic_name", "estimates", "flu_vax_uptodate_adult18p_pct"),
    ("vncy-2ds7", "geographic_name", "estimate", "flu_vax_uptodate_child6m17y_pct"),
    ("ksfb-ug5d", "geographic_name", "estimate", "covid_vax_uptodate_adult18p_pct"),
    ("ker6-gs6z", "geographic_name", "estimate", "covid_vax_uptodate_child6m17y_pct"),
]
for dsid, gcol, vcol, sig in specs:
    df = get(dsid, f"{gcol}='Utah'", "vax_ut")
    df = df[(df["demographic_level"] == "Overall") & (df["indicator_category_label"].isin(["Yes"]))
            & (df.get("indicator_label", pd.Series("Up-to-date", index=df.index)).fillna("Up-to-date") == "Up-to-date")]
    season = df.get("influenza_season", df.get("covid_season", pd.Series("", index=df.index)))
    out = pd.DataFrame({"week_end": wk(df["week_ending"]), "geo": "UT", "signal": sig, "value": num(df[vcol]),
                        "season": season, "ci_half_width_95": num(df["ci_half_width_95pct"]),
                        "n_unweighted": num(df["unweighted_sample_size"]),
                        "suppressed": df.get("suppression_flag"), "source_id": dsid})
    vax.append(out)
for dsid in ["k4cb-dxd7", "qeq7-f3ir"]:  # RSV: no state rows, HHS Region 8 (CO, MT, ND, SD, UT, WY)
    df = get(dsid, "geography_name='Region 8'", "vax_rsv_region8")
    df = df[(df["demographic_level"] == "Overall") & (df["indicator_label"] == "Up-to-date")
            & (df["indicator_category_label"] == "Yes")]
    out = pd.DataFrame({"week_end": wk(df["week_ending"]), "geo": "HHS_REGION_8",
                        "signal": "rsv_vax_uptodate_" + df["age_group"].str.replace(" years", "y").str.replace(r"[^0-9a-z+\-]", "", regex=True) + "_pct",
                        "value": num(df["estimate"]), "season": "",
                        "ci_half_width_95": num(df["ci_half_width_95pct"]),
                        "n_unweighted": num(df["unweighted_sample_size"]),
                        "suppressed": df.get("suppression_flag", df.get("suppresion_flag")), "source_id": dsid})
    vax.append(out)
vax = pd.concat(vax, ignore_index=True)
# k4cb (2024-25) and qeq7 (2025-26+) may overlap; also flu adult 2021-23 has two vintages -> keep first
vax = vax.dropna(subset=["value"]).sort_values(["signal", "week_end", "source_id"])
vax = vax.drop_duplicates(["week_end", "geo", "signal"], keep="last")
vax.to_csv(os.path.join(proc, "vaccination_ut_weekly.csv"), index=False)
print("vaccination", len(vax), vax.week_end.min(), vax.week_end.max())
print(vax.groupby("signal").week_end.agg(["min", "max", "count"]))

# ---------------- NNDSS ----------------
nn = get("x9gk-5huc", "upper(states)='UTAH'", "nndss_ut")


def mmwr_week_end(year, week):
    j4 = pd.to_datetime(year.astype(int).astype(str) + "-01-04")
    start = j4 - pd.to_timedelta((j4.dt.weekday + 1) % 7, unit="D")  # Sunday on/before Jan 4
    return (start + pd.to_timedelta((week.astype(int) - 1) * 7 + 6, unit="D")).dt.date.astype(str)


nn["year"], nn["week"] = num(nn["year"]), num(nn["week"])
out = pd.DataFrame({
    "week_end": mmwr_week_end(nn["year"], nn["week"]), "mmwr_year": nn["year"], "mmwr_week": nn["week"],
    "geo": "UT", "disease": nn["label"],
    "cases_current_week": num(nn["m1"]), "flag_current_week": nn.get("m1_flag"),
    "max_prev_52wk": num(nn.get("m2")), "cum_ytd": num(nn.get("m3")), "cum_ytd_prev_year": num(nn.get("m4")),
})
out = out.sort_values(["disease", "week_end"]).drop_duplicates(["disease", "week_end"], keep="last")
out.to_csv(os.path.join(proc, "nndss_ut_weekly.csv"), index=False)
print("nndss", len(out), out.week_end.min(), out.week_end.max(), out.disease.nunique())

# ---------------- overdose ----------------
od = get("xkb8-kh2a", "state='UT'", "vsrr_overdose_ut")
mon = pd.to_datetime(od["year"].astype(str) + "-" + od["month"] + "-01", format="%Y-%B-%d")
o = pd.DataFrame({"month_end": (mon + pd.offsets.MonthEnd(0)).dt.date.astype(str), "geo": "UT",
                  "period": od["period"], "indicator": od["indicator"],
                  "deaths_reported": num(od["data_value"]), "deaths_predicted": num(od.get("predicted_value")),
                  "percent_complete": num(od["percent_complete"]),
                  "percent_pending_investigation": num(od["percent_pending_investigation"]),
                  "footnote_symbol": od.get("footnote_symbol")})
o = o.sort_values(["indicator", "month_end"])
o.to_csv(os.path.join(proc, "overdose_ut_monthly.csv"), index=False)
print("overdose", len(o), o.month_end.min(), o.month_end.max())

# ---------------- weekly deaths ----------------
rows = []
a = get("3yf8-kanr", "jurisdiction_of_occurrence='Utah'", "deaths_2014_2019_ut")
m = {"allcause": "all_cause", "naturalcause": "natural_cause", "influenza_and_pneumonia_j10": "flu_pneumonia_ucod",
     "chronic_lower_respiratory": "clrd_ucod", "other_diseases_of_respiratory": "other_resp_ucod",
     "septicemia_a40_a41": "septicemia_ucod", "diseases_of_heart_i00_i09": "heart_ucod",
     "cerebrovascular_diseases": "stroke_ucod"}
for c, s in m.items():
    rows.append(pd.DataFrame({"week_end": wk(a["weekendingdate"]), "signal": s, "value": num(a.get(c)), "source_id": "3yf8-kanr"}))
b = get("muzy-jte6", "jurisdiction_of_occurrence='Utah'", "deaths_2020_2023_ut")
m2 = {"all_cause": "all_cause", "natural_cause": "natural_cause", "influenza_and_pneumonia_j09_j18": "flu_pneumonia_ucod",
      "chronic_lower_respiratory": "clrd_ucod", "other_diseases_of_respiratory": "other_resp_ucod",
      "septicemia_a40_a41": "septicemia_ucod", "diseases_of_heart_i00_i09": "heart_ucod",
      "cerebrovascular_diseases": "stroke_ucod", "covid_19_u071_underlying_cause_of_death": "covid_ucod",
      "covid_19_u071_multiple_cause_of_death": "covid_mcod_muzy"}
for c, s in m2.items():
    rows.append(pd.DataFrame({"week_end": wk(b["week_ending_date"]), "signal": s, "value": num(b.get(c)), "source_id": "muzy-jte6"}))
r = get("r8kw-7aab", "state='Utah' and `group`='By Week'", "deaths_covid_pi_ut")
m3 = {"total_deaths": "all_cause", "covid_19_deaths": "covid_mcod", "influenza_deaths": "influenza_mcod",
      "pneumonia_deaths": "pneumonia_mcod", "pneumonia_influenza_or_covid_19_deaths": "pic_mcod",
      "percent_of_expected_deaths": "pct_of_expected_all_cause"}
for c, s in m3.items():
    rows.append(pd.DataFrame({"week_end": wk(r["week_ending_date"]), "signal": s, "value": num(r.get(c)), "source_id": "r8kw-7aab"}))
dd = pd.concat(rows, ignore_index=True)
dd["geo"] = "UT"
# all_cause: prefer r8kw (current, 2020+) over muzy for overlapping weeks
pri = dd["source_id"].map({"3yf8-kanr": 1, "muzy-jte6": 2, "r8kw-7aab": 3})
dd = dd.assign(p=pri).sort_values(["signal", "week_end", "p"]).drop_duplicates(["signal", "week_end"], keep="last").drop(columns="p")
dd = dd[["week_end", "geo", "signal", "value", "source_id"]]
dd.to_csv(os.path.join(proc, "deaths_ut_weekly.csv"), index=False)
print("deaths", len(dd))
print(dd.groupby("signal").agg(mn=("week_end", "min"), mx=("week_end", "max"), n=("value", "count")))
