# Utah hospital-load model: each Saturday, use everything known that day to predict next week's load.
# Targets: two hospitals (HHS facility file, 2020-04..2024-04) and statewide NHSN (2020-08..now).
# Feature groups are added one at a time (cumulative) in a walk-forward ridge model so each group's value is measurable.
import pandas as pd, numpy as np, warnings, sys
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
warnings.filterwarnings("ignore")
P = "data/proc/utah/"
W = pd.date_range("2016-01-02", "2026-11-28", freq="W-SAT")

def wk(df, col="week_end"):
    df[col] = pd.to_datetime(df[col]); return df

# ---------- targets ----------
fac = wk(pd.read_csv(P + "hhs_facility_ut_weekly.csv", dtype={"geo": str}))
def fac_series(ccn, t): return fac[(fac.geo == ccn) & (fac.target == t)].set_index("week_end").value.reindex(W)
HOSP = {"460010": "Intermountain Medical Center", "463301": "Primary Children's"}
TARGETS = {}
for ccn, name in HOSP.items():
    covid_t = "previous_day_admission_pediatric_covid_confirmed_7_day_sum" if ccn == "463301" else "previous_day_admission_adult_covid_confirmed_7_day_sum"
    TARGETS[(name, "ED visits / wk")] = fac_series(ccn, "previous_day_total_ed_visits_7_day_sum")
    TARGETS[(name, "Beds in use (avg)")] = fac_series(ccn, "inpatient_beds_used_7_day_avg")
    TARGETS[(name, "ICU beds in use")] = fac_series(ccn, "icu_beds_used_7_day_avg")
    TARGETS[(name, "Flu patients in beds (7-day sum)")] = fac_series(ccn, "total_patients_hospitalized_confirmed_influenza_7_day_sum")  # flu admissions field is suppressed to 0
    TARGETS[(name, "COVID admissions / wk")] = fac_series(ccn, covid_t)
n = wk(pd.read_csv(P + "nhsn_hrd_ut_weekly.csv")).pivot_table(index="week_end", columns="target", values="value").reindex(W)
okrep = n.numinptbedshosprep >= 0.8 * n.numinptbedshosprep.median()
for lab, col in [("Beds in use", "numinptbedsocc"), ("Flu admissions / wk", "totalconfflunewadm"),
                 ("COVID admissions / wk", "totalconfc19newadm"), ("RSV admissions / wk", "totalconfrsvnewadm")]:
    TARGETS[("Utah statewide", lab)] = n[col].where(okrep)

# ---------- feature groups (each row = what is known on Saturday t) ----------
def splice_trends():
    g = wk(pd.read_csv(P + "gtrends_ut.csv"))
    g = g[(g.geo == "US-UT-770") & g.group.isin(["G1", "G2", "G3", "G4", "G5"])]
    out = {}
    for term, d in g.groupby("term"):
        s = {w[:4] + ("b" if w.startswith("2021-01") else ""): x.set_index("week_end").value for w, x in d.groupby("window")}
        a, b, c = s.get("2016"), s.get("2021b"), s.get("2021")
        if c is None: continue
        ov = b.index.intersection(c.index)
        b = b * (c[ov].mean() + .5) / (b[ov].mean() + .5)
        a = a * (b.iloc[:4].mean() + .5) / (a.iloc[-4:].mean() + .5)
        out[term] = pd.concat([a, b[b.index < c.index.min()], c]).groupby(level=0).last()
    return pd.DataFrame(out).reindex(W)
GT = splice_trends()
SEARCH_TERMS = ["tamiflu", "instacare", "covid test", "urgent care", "fever", "strep throat", "rsv", "emergency room", "flu"]

ed = wk(pd.read_csv(P + "utah_dhhs_ed_daily.csv"))
ed = ed[ed.geo.isin(["Salt Lake County", "UT"]) & ed.target.isin(["pct_ed_visits_influenza_7dayavg", "pct_ed_visits_covid_7dayavg", "pct_ed_visits_rsv_7dayavg"])]
ed = ed.pivot_table(index="week_end", columns=["geo", "target"], values="value").resample("W-SAT").last().reindex(W)  # 7-day avg as of Saturday
ed.columns = [f"ed_{'slco' if a == 'Salt Lake County' else 'ut'}_{b.split('_')[3]}" for a, b in ed.columns]
ww = wk(pd.read_csv(P + "wastewater_ut.csv")).pivot_table(index="week_end", columns="signal", values="value").reindex(W)
ili = wk(pd.read_csv(P + "ilinet_ut.csv")); ili = ili[(ili.geo == "UT") & (ili.signal == "fluview_ilinet_wili")].set_index("week_end").value.reindex(W)
wx = wk(pd.read_csv(P + "weather_weekly.csv")); wx = wx[wx.location.str.contains("salt", case=False)].set_index("week_end").reindex(W)
air = wk(pd.read_csv(P + "air_weekly.csv")); air = air[air.county == "Salt Lake"].set_index("week_end").reindex(W)

# injury drivers: Salt Lake + Utah county injury crashes, Wasatch snow (ski days), satellite smoke over Salt Lake County
cr = pd.read_csv(P + "crashes_ut_daily.csv", parse_dates=["date"])
cr = cr[cr.county.isin(["Salt Lake", "Utah", "Davis"]) & cr.severity.isin(["fatal", "serious_injury", "minor_injury", "possible_injury"])]
crash = cr.groupby("date").n.sum().resample("W-SAT").sum().reindex(W).where(W >= "2019-01-05")
sn = pd.read_csv(P + "snow_wasatch_daily.csv", parse_dates=["date"]); sn = sn[sn.station == "WASATCH_MEAN"].set_index("date")
snow = pd.DataFrame({"snow_depth": sn.snow_depth_in.resample("W-SAT").mean(), "new_snow": sn.new_snow_in.resample("W-SAT").sum()}).reindex(W)
sm = pd.read_csv(P + "smoke_hms_ut_daily.csv", parse_dates=["date"]); sm = sm[sm.county == "Salt Lake"].set_index("date")
smoke = sm.density.map({"none": 0, "light": 1, "medium": 2, "heavy": 3}).resample("W-SAT").sum().reindex(W).rename("smoke")

# lab + hospitalization surveillance: Salt Lake County RESP-NET rates, Region 8 lab % positive (both ~1 week reporting lag)
rn = wk(pd.read_csv(P + "respnet_ut.csv")).pivot_table(index="week_end", columns="signal", values="value").reindex(W)
nr = wk(pd.read_csv(P + "nrevss_ut.csv")).pivot_table(index="week_end", columns="signal", values="value").reindex(W)
LAB = pd.concat([rn[[c for c in ["hosp_rate_combined_Overall", "hosp_rate_covidnet_Overall", "hosp_rate_flusurvnet_Overall", "hosp_rate_rsvnet_Overall"] if c in rn]],
                 nr[["nrevss_pctpos_rsv", "nrevss_pctpos_sars_cov_2", "nrevss_pctpos_hmpv"]]], axis=1).shift(1)

def holiday_flags(idx):
    f = pd.DataFrame(index=idx)
    def has(md_list):
        return np.array([any(((d - pd.Timedelta(days=k)).month, (d - pd.Timedelta(days=k)).day) in md_list for k in range(7)) for d in idx]).astype(int)
    f["xmas_ny"] = has([(12, 25), (1, 1)])
    f["july"] = has([(7, 4), (7, 24)])
    f["thanksgiving"] = np.array([any((d - pd.Timedelta(days=k)).month == 11 and (d - pd.Timedelta(days=k)).weekday() == 3 and 22 <= (d - pd.Timedelta(days=k)).day <= 28 for k in range(7)) for d in idx]).astype(int)
    f["post_holiday"] = pd.Series(f.xmas_ny.values, index=idx).shift(1).fillna(0).values  # the week after New Year
    return f

def groups(y, own_lag):
    """Feature groups for target series y. own_lag = weeks until the target's own value is known (0 = hospital's own data)."""
    ly = np.log1p(y)
    G = {}
    G["history"] = pd.DataFrame({f"y{L}": ly.shift(own_lag + L) for L in range(3)})
    nxt = W + pd.Timedelta(weeks=1); wkno = nxt.isocalendar().week.astype(int).values
    cyc = pd.DataFrame({"s1": np.sin(2 * np.pi * wkno / 52.18), "c1": np.cos(2 * np.pi * wkno / 52.18),
                        "s2": np.sin(4 * np.pi * wkno / 52.18), "c2": np.cos(4 * np.pi * wkno / 52.18)}, index=W)
    cyc["ly52"] = ly.shift(51); cyc["ly104"] = ly.shift(103)      # same week last year / two years ago (the week being predicted)
    cyc["ly52_chg"] = ly.shift(51) - ly.shift(52)                 # how last year moved into that week
    G["past years + season"] = cyc
    G["holidays"] = holiday_flags(nxt).set_index(W)
    s = np.log1p(GT[SEARCH_TERMS]); G["searches"] = pd.concat([s.add_prefix("q_"), (s - s.shift(1)).add_prefix("dq_")], axis=1)
    sv = pd.concat([ed, (ed - ed.shift(1)).add_prefix("d_"),
                    np.log1p(n[["totalconfflunewadm", "totalconfc19newadm", "totalconfrsvnewadm", "numinptbedsocc"]].where(okrep)).shift(1).add_prefix("st_"),
                    ww[["ww_wval_covid", "ww_wval_flu_a", "ww_wval_rsv"]].shift(1), ili.shift(1).rename("ili")], axis=1)
    G["surveillance"] = sv
    G["weather + air"] = pd.concat([wx[["tmax_mean_c", "tmin_min_c", "snow_total_cm", "cold_days_tmin_lt_m10", "hot_days_feels_gt35"]],
                                    air[["pm25_mean", "pm25_gt35_days", "slco_inversion_days"]]], axis=1)
    G["lab + hospitalization surveillance"] = pd.concat([LAB, (LAB - LAB.shift(1)).add_prefix("d_")], axis=1)
    G["injury drivers"] = pd.concat([np.log1p(crash).rename("crashes"), snow, smoke], axis=1)
    return G

def walk(y, X, test_start, test_end, own_lag):
    cur = np.log1p(y.shift(own_lag)).ffill()
    Y = np.log1p(y.shift(-1)) - cur  # next week's change vs. latest known value
    X = X.loc[:, X[y.notna().values].notna().mean() > 0.6]  # drop features mostly missing where the target exists
    good_x = X.notna().all(axis=1) if X.shape[1] else pd.Series(True, index=W)
    out = []
    for t in W[(W >= test_start) & (W <= test_end)]:
        if pd.isna(Y[t]): continue
        tr = (W <= t - pd.Timedelta(weeks=1 + own_lag)) & Y.notna()
        Xt = X.ffill()  # carry last known value of slow/irregular features
        tr = tr & Xt.notna().all(axis=1)
        if tr.sum() < 40 or Xt.loc[t].isna().any(): continue
        if X.shape[1] == 0:
            pr = 0.0
        else:
            m = make_pipeline(StandardScaler(), RidgeCV(alphas=[1, 3, 10, 30, 100, 300, 1000])).fit(Xt[tr], Y[tr]); pr = m.predict(Xt.loc[[t]])[0]
        out.append((t, np.expm1(pr + cur[t]), np.expm1(Y[t] + cur[t])))
    return pd.DataFrame(out, columns=["t", "pred", "actual"]).set_index("t")

ORDER = ["history", "past years + season", "holidays", "searches", "surveillance", "weather + air", "injury drivers", "lab + hospitalization surveillance"]
def score(p):
    e = (p.pred - p.actual).abs(); return e.mean(), (e / p.actual.replace(0, np.nan)).mean() * 100
rows, preds = [], {}
for (where, lab), y in TARGETS.items():
    hosp = where != "Utah statewide"; own_lag = 0 if hosp else 1
    sel = (pd.Timestamp("2022-07-02"), pd.Timestamp("2023-04-29")) if hosp else (pd.Timestamp("2023-10-07"), pd.Timestamp("2024-12-28"))
    hold = (pd.Timestamp("2023-05-06"), pd.Timestamp("2024-04-20")) if hosp else (pd.Timestamp("2025-01-04"), pd.Timestamp("2026-11-21"))
    Gs = groups(y, own_lag)
    # 1) selection period: does each group help on top of history?
    base_sel, _ = score(walk(y, Gs["history"], *sel, own_lag)); keep = ["history"]; gain = {}
    for g in ORDER[1:]:
        e, _ = score(walk(y, pd.concat([Gs["history"], Gs[g]], axis=1), *sel, own_lag)); gain[g] = (e / base_sel - 1) * 100
        if gain[g] < -2: keep.append(g)
    # 2) holdout: last-week naive, history only, history + selected groups, all groups
    naive = walk(y, pd.DataFrame(index=W), *hold, own_lag)
    models = {"last week (naive)": naive, "history only": walk(y, Gs["history"], *hold, own_lag),
              "selected groups": walk(y, pd.concat([Gs[g] for g in keep], axis=1), *hold, own_lag),
              "all groups": walk(y, pd.concat([Gs[g] for g in ORDER], axis=1), *hold, own_lag)}
    nv, _ = score(naive)
    for mname, p in models.items():
        mae, mape = score(p)
        rows.append(dict(where=where, target=lab, model=mname, holdout_weeks=len(p), mean_actual=p.actual.mean(), MAE=mae, MAPE=mape,
                         vs_naive=(mae / nv - 1) * 100, kept="+".join(keep[1:]) if mname == "selected groups" else "",
                         **{f"sel:{g}": gain[g] for g in ORDER[1:]}))
        preds[(where, lab, mname)] = p
    print(where, lab, "kept:", keep[1:], {k: round(v, 1) for k, v in gain.items()}, flush=True)
R = pd.DataFrame(rows); R.to_csv("out/utah/model_hospital_results.csv", index=False)
pd.concat({f"{a}|{b}|{c}": v for (a, b, c), v in preds.items()}, names=["model", "t"]).to_csv("out/utah/model_hospital_preds.csv")
pd.set_option("display.width", 250)
print(R[["where", "target", "model", "holdout_weeks", "mean_actual", "MAE", "MAPE", "vs_naive", "kept"]].round(1).to_string(index=False))
