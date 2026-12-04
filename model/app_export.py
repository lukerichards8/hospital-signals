# Export everything the app needs into one JSON: live statewide forecasts (this week + next week, with ranges),
# hospital estimates, replay of winter 2023-24 per hospital, and signal cards with this-season vs last-season series.
import json, numpy as np, pandas as pd, requests
src = open("scripts/utah/model_hospital.py").read().split("ORDER = [")[0]
exec(src)  # data loading, TARGETS, feature groups (groups), W
from sklearn.linear_model import RidgeCV
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

ORIGIN = pd.Timestamp("2026-11-28")          # latest Saturday with features; NHSN known through 2026-11-21
KEEP = {"Beds in use": ["past years + season", "holidays"],
        "Flu admissions / wk": ["past years + season", "holidays", "searches"],
        "COVID admissions / wk": ["holidays", "searches", "surveillance", "injury drivers"],
        "RSV admissions / wk": ["past years + season", "surveillance"]}

def fit_predict(y, X, t, own_lag, h):
    cur = np.log1p(y.shift(own_lag)).ffill(); Y = np.log1p(y.shift(-h)) - cur
    X = X.loc[:, X[y.notna().values].notna().mean() > 0.6].ffill()
    tr = (W <= t - pd.Timedelta(weeks=h + own_lag)) & Y.notna() & X.notna().all(axis=1)
    if X.loc[t].isna().any() or tr.sum() < 40: return None
    m = make_pipeline(StandardScaler(), RidgeCV(alphas=[1, 3, 10, 30, 100, 300, 1000])).fit(X[tr], Y[tr])
    return float(np.expm1(m.predict(X.loc[[t]])[0] + cur[t]))

state = {}
for lab, keep in KEEP.items():
    y = TARGETS[("Utah statewide", lab)]; Gs = groups(y, 1); X = pd.concat([Gs["history"]] + [Gs[g] for g in keep], axis=1)
    out = {"last_actual": float(y.dropna().iloc[-1]), "last_week": str(y.dropna().index[-1].date()), "forecast": {}}
    for h, name in [(1, "this_week"), (2, "next_week")]:
        # empirical range: walk-forward log errors over 2025-01..2026-10
        errs = []
        for t in W[(W >= "2025-01-04") & (W <= ORIGIN - pd.Timedelta(weeks=h + 1))][::2]:
            p = fit_predict(y, X, t, 1, h); a = y.shift(-h)[t]
            if p is not None and pd.notna(a): errs.append(np.log1p(a) - np.log1p(p))
        p = fit_predict(y, X, ORIGIN, 1, h); lo, hi = np.quantile(errs, [0.1, 0.9])
        out["forecast"][name] = {"week_end": str((ORIGIN + pd.Timedelta(weeks=h)).date()), "pred": round(p, 1),
                                 "low": round(float(np.expm1(np.log1p(p) + lo)), 1), "high": round(float(np.expm1(np.log1p(p) + hi)), 1),
                                 "typical": round(float(y[[ORIGIN + pd.Timedelta(weeks=h) - pd.Timedelta(weeks=52 * k) for k in (1, 2, 3)]].mean()), 1)}
    s = y[(W > ORIGIN - pd.Timedelta(weeks=20)) & (W <= ORIGIN)]; s_ly = y[(W > ORIGIN - pd.Timedelta(weeks=20 + 52)) & (W <= ORIGIN - pd.Timedelta(weeks=52 - 4))]
    out["series"] = [None if pd.isna(v) else round(float(v), 1) for v in s.values]
    out["series_ly"] = [None if pd.isna(v) else round(float(v), 1) for v in s_ly.values]
    state[lab] = out
    print(lab, out["forecast"], flush=True)

# hospital estimates: hospital metric per statewide occupied bed, same months (Nov-Jan) of 2021-22..2023-24
sb = TARGETS[("Utah statewide", "Beds in use")]
hosp = {}
for ccn, name in HOSP.items():
    est = {}
    for lab, key in [("ED visits / wk", "ed"), ("Beds in use (avg)", "beds"), ("ICU beds in use", "icu")]:
        r = (TARGETS[(name, lab)] / sb).dropna(); r = r[r.index.month.isin([11, 12, 1])]
        ratio, sd = r.mean(), np.log(r).std()
        f = {}
        for k, v in state["Beds in use"]["forecast"].items():
            f[k] = {"week_end": v["week_end"], "pred": round(v["pred"] * ratio), "low": round(v["low"] * ratio * np.exp(-1.28 * sd)), "high": round(v["high"] * ratio * np.exp(1.28 * sd))}
        hist = TARGETS[(name, lab)].dropna()
        est[key] = {"forecast": f, "ratio_to_state_beds": round(float(ratio), 4), "last_reported": str(hist.index[-1].date()), "last_reported_value": round(float(hist.iloc[-1]))}
    hosp[name] = est

# replay: walk-forward predictions vs actual, winter 2023-24 (hospital holdout)
pr = pd.read_csv("out/utah/model_hospital_preds.csv", parse_dates=["t"])
replay = {}
for name in HOSP.values():
    rr = {}
    for lab, key in [("ED visits / wk", "ed"), ("Beds in use (avg)", "beds"), ("COVID admissions / wk", "covid")]:
        best = "selected groups"
        d = pr[pr.model == f"{name}|{lab}|{best}"].set_index("t").sort_index()
        d = d[(d.index >= "2023-09-30") & (d.index <= "2024-03-30")]
        rr[key] = {"weeks": [str((t + pd.Timedelta(weeks=1)).date()) for t in d.index], "pred": d.pred.round(1).tolist(), "actual": d.actual.round(1).tolist(),
                   "mape": round(float(((d.pred - d.actual).abs() / d.actual).mean() * 100), 1)}
    replay[name] = rr

# signals: latest vs same week in prior years, plus 20-week series this season vs last season
def card(series, ts=ORIGIN, n=20):
    s = series.reindex(W)
    cur = s[(W > ts - pd.Timedelta(weeks=n)) & (W <= ts)]; ly = s.shift(52)[(W > ts - pd.Timedelta(weeks=n)) & (W <= ts)]
    latest = s.loc[:ts].dropna(); v = float(latest.iloc[-1]); t = latest.index[-1]
    typ = np.nanmean([s.get(t - pd.Timedelta(weeks=52 * k), np.nan) for k in (1, 2, 3)])
    prev4 = float(s.loc[:t].dropna().iloc[-5:-1].mean())
    return {"latest": round(v, 2), "as_of": str(t.date()), "typical": None if np.isnan(typ) else round(float(typ), 2),
            "vs_typical_pct": None if (np.isnan(typ) or typ == 0) else round((v / typ - 1) * 100), "vs_4wk_pct": None if prev4 == 0 else round((v / prev4 - 1) * 100),
            "series": [None if pd.isna(x) else round(float(x), 2) for x in cur.values], "series_ly": [None if pd.isna(x) else round(float(x), 2) for x in ly.values]}
sig = {}
sig["searches"] = {t: card(GT[t], pd.Timestamp("2026-11-28")) for t in ["tamiflu", "instacare", "covid test", "urgent care", "rsv", "strep throat", "fever", "emergency room"]}
eds = wk(pd.read_csv(P + "utah_dhhs_ed_daily.csv")); eds = eds[(eds.geo == "Salt Lake County")].pivot_table(index="week_end", columns="target", values="value")
sig["er_visits_slco"] = {k: card(eds[f"pct_ed_visits_{k}_7dayavg"].resample("W-SAT").last()) for k in ["influenza", "covid", "rsv"]}
sig["wastewater_ut"] = {k: card(ww[f"ww_wval_{k}"]) for k in ["flu_a", "covid", "rsv"]}
sig["crashes_injury_wasatch_front"] = card(crash)
sig["snow_wasatch_depth_in"] = card(snow.snow_depth)
rel = pd.read_csv(P + "gtrends_related_ut.csv"); sig["rising_searches"] = rel[rel.section == "rising"][["seed_term", "query", "value"]].to_dict("records")

# live 7-day forecasts for Salt Lake City: weather + PM2.5 (Open-Meteo, free, no key)
try:
    wf = requests.get("https://api.open-meteo.com/v1/forecast", params={"latitude": 40.76, "longitude": -111.89, "daily": "temperature_2m_max,temperature_2m_min,snowfall_sum,precipitation_sum,wind_speed_10m_max", "temperature_unit": "fahrenheit", "precipitation_unit": "inch", "timezone": "America/Denver", "forecast_days": 8}, timeout=30).json()["daily"]
    aq = requests.get("https://air-quality-api.open-meteo.com/v1/air-quality", params={"latitude": 40.76, "longitude": -111.89, "hourly": "pm2_5,us_aqi", "timezone": "America/Denver", "forecast_days": 7}, timeout=30).json()["hourly"]
    aqd = pd.DataFrame(aq); aqd["d"] = pd.to_datetime(aqd.time).dt.date; aqd = aqd.groupby("d").agg(pm25=("pm2_5", "mean"), aqi_max=("us_aqi", "max")).round(1)
    sig["weather_fcst_slc"] = wf; sig["air_fcst_slc"] = {"date": [str(d) for d in aqd.index], "pm25": aqd.pm25.tolist(), "aqi_max": aqd.aqi_max.tolist()}
except Exception as e:
    print("live forecast fetch failed:", e)

# model accuracy (holdout) for display
R = pd.read_csv("out/utah/model_hospital_results.csv")
acc = R[R.model.isin(["selected groups", "last week (naive)"])][["where", "target", "model", "MAE", "MAPE", "vs_naive"]].round(1).to_dict("records")

out = {"generated": "2026-12-04", "origin": str(ORIGIN.date()), "state": state, "hospitals": hosp, "replay": replay, "signals": sig, "accuracy": acc}
json.dump(out, open("out/utah/app_data.json", "w"), default=lambda o: None if (isinstance(o, float) and np.isnan(o)) else (o.item() if hasattr(o, "item") else str(o)))
print(json.dumps({k: (v if k != "signals" else list(v)) for k, v in out.items() if k in ("state", "hospitals")}, indent=1)[:3000])
print({k: (v["latest"], v["vs_typical_pct"]) for k, v in sig["searches"].items()})
print({k: (v["latest"], v["vs_typical_pct"], v["as_of"]) for k, v in sig["er_visits_slco"].items()})
print({k: (v["latest"], v["vs_typical_pct"]) for k, v in sig["wastewater_ut"].items()})
print("crash", sig["crashes_injury_wasatch_front"]["latest"], sig["crashes_injury_wasatch_front"]["vs_typical_pct"], "snow", sig["snow_wasatch_depth_in"]["latest"], sig["snow_wasatch_depth_in"]["vs_typical_pct"])
print({n: {k: v["mape"] for k, v in r.items()} for n, r in replay.items()})

# ---------- what the model predicts from each signal: group contributions to next week's forecast ----------
NAMES = {"history": "Recent trend", "past years + season": "Seasonal pattern", "holidays": "Holidays", "searches": "Searches",
         "surveillance": "ER visits + wastewater", "injury drivers": "Crashes + snow", "lab + hospitalization surveillance": "Lab tests"}
def contributions(y, keep, t, own_lag=1, h=2):
    Gs = groups(y, own_lag); parts = [Gs["history"]] + [Gs[g] for g in keep]
    X = pd.concat(parts, axis=1); cur = np.log1p(y.shift(own_lag)).ffill(); Y = np.log1p(y.shift(-h)) - cur
    X = X.loc[:, X[y.notna().values].notna().mean() > 0.6].ffill()
    tr = (W <= t - pd.Timedelta(weeks=h + own_lag)) & Y.notna() & X.notna().all(axis=1)
    m = make_pipeline(StandardScaler(), RidgeCV(alphas=[1, 3, 10, 30, 100, 300, 1000])).fit(X[tr], Y[tr])
    z = m[0].transform(X.loc[[t]])[0]; coef = m[1].coef_; col = list(X.columns)
    out = {"base": float(np.expm1(cur[t])), "drift": float(m[1].intercept_), "groups": {}}
    for g, df in zip(["history"] + keep, parts):
        idx = [col.index(c) for c in df.columns if c in col]
        out["groups"][NAMES[g]] = float(sum(coef[i] * z[i] for i in idx))
    out["pred"] = float(np.expm1(cur[t] + out["drift"] + sum(out["groups"].values())))
    return out
contrib = {lab: contributions(TARGETS[("Utah statewide", lab)], keep, ORIGIN) for lab, keep in KEEP.items() if lab != "RSV admissions / wk"}
for k, v in contrib.items(): print(k, round(v["base"]), "->", round(v["pred"]), {g: round((np.exp(c) - 1) * 100, 1) for g, c in v["groups"].items()}, "drift", round(v["drift"], 3))

# weekly bars: last 8 reported weeks + this week + next week, with typical (mean of same week 1-3 years earlier)
def bars(y, fc, scale=1.0):
    rows = []
    for t in W[(W > ORIGIN - pd.Timedelta(weeks=9)) & (W <= ORIGIN - pd.Timedelta(weeks=1))]:
        rows.append({"week_end": str(t.date()), "value": None if pd.isna(y[t]) else float(y[t]) * scale, "kind": "past"})
    for k in ["this_week", "next_week"]:
        f = fc[k]; rows.append({"week_end": f["week_end"], "value": f["pred"] * scale, "low": f["low"] * scale, "high": f["high"] * scale, "kind": "forecast"})
    for r in rows:
        t = pd.Timestamp(r["week_end"]); r["typical"] = float(np.nanmean([y.get(t - pd.Timedelta(weeks=52 * k), np.nan) for k in (1, 2, 3)])) * scale
    return rows
BARS = {"ut_beds": bars(TARGETS[("Utah statewide", "Beds in use")], state["Beds in use"]["forecast"]),
        "ut_flu": bars(TARGETS[("Utah statewide", "Flu admissions / wk")], state["Flu admissions / wk"]["forecast"]),
        "ut_covid": bars(TARGETS[("Utah statewide", "COVID admissions / wk")], state["COVID admissions / wk"]["forecast"])}
for name in HOSP.values():
    BARS[name] = bars(TARGETS[("Utah statewide", "Beds in use")], state["Beds in use"]["forecast"], hosp[name]["ed"]["ratio_to_state_beds"])
out["contrib"] = contrib; out["bars"] = BARS
json.dump(out, open("out/utah/app_data.json", "w"), default=lambda o: None if (isinstance(o, float) and np.isnan(o)) else (o.item() if hasattr(o, "item") else str(o)))
print({k: [(r["week_end"][5:], round(r["value"] or 0), round(r["typical"])) for r in v[-4:]] for k, v in BARS.items()})
