# Explain next week's forecast in admissions vs. a typical year (model unchanged).
# Typical-year forecast = same model, inputs set to their values at this week in the past 3 years.
# Because the model is linear on the log scale, the log gap splits exactly by input group; admissions are split in proportion.
import json, numpy as np, pandas as pd
src = open("scripts/utah/app_export.py").read()
exec(src.split("state = {}")[0])   # data, TARGETS, groups(), KEEP, ORIGIN, fit setup
NAMES = {"history": "Recent level", "past years + season": "Seasonal pattern", "holidays": "Holidays", "searches": "Searches",
         "surveillance": "ER visits + wastewater", "injury drivers": "Crashes + snow"}
def explain(lab, keep, t=ORIGIN, own_lag=1, h=2):
    y = TARGETS[("Utah statewide", lab)]; Gs = groups(y, own_lag); parts = [Gs["history"]] + [Gs[g] for g in keep]
    X = pd.concat(parts, axis=1); cur = np.log1p(y.shift(own_lag)).ffill(); Y = np.log1p(y.shift(-h)) - cur
    X = X.loc[:, X[y.notna().values].notna().mean() > 0.6].ffill()
    tr = (W <= t - pd.Timedelta(weeks=h + own_lag)) & Y.notna() & X.notna().all(axis=1)
    m = make_pipeline(StandardScaler(), RidgeCV(alphas=[1, 3, 10, 30, 100, 300, 1000])).fit(X[tr], Y[tr])
    past = [t - pd.Timedelta(weeks=52 * k) for k in (1, 2, 3) if t - pd.Timedelta(weeks=52 * k) in X.index and X.loc[t - pd.Timedelta(weeks=52 * k)].notna().all()]
    xt, xtyp = X.loc[t], X.loc[past].mean()
    sc, coef = m[0].scale_, m[1].coef_; col = list(X.columns)
    logp = cur[t] + m[1].intercept_ + float(((xt - m[0].mean_) / sc) @ coef)
    cur_typ = float(np.mean([cur[p] for p in past]))
    logb = cur_typ + m[1].intercept_ + float(((xtyp - m[0].mean_) / sc) @ coef)
    d = {}
    for g, df in zip(["history"] + keep, parts):
        idx = [col.index(c) for c in df.columns if c in col]
        d[NAMES[g]] = float(sum(coef[i] * (xt.iloc[i] - xtyp.iloc[i]) / sc[i] for i in idx))
    d["Recent level"] += cur[t] - cur_typ          # where this season already is vs. a typical year
    pred, base = float(np.expm1(logp)), float(np.expm1(logb)); gap = pred - base; tot = sum(d.values())
    adm = {k: gap * v / tot if tot else 0 for k, v in d.items()}
    return {"pred": pred, "typical_forecast": base, "gap": gap, "by_group": adm, "years_used": [str(p.date()) for p in past]}
OUT = {lab: explain(lab, keep) for lab, keep in KEEP.items() if lab != "RSV admissions / wk"}
json.dump(OUT, open("out/utah/explain_vs_typical.json", "w"), indent=1)
for k, v in OUT.items():
    print(f"{k}: forecast {v['pred']:.0f} vs typical-year {v['typical_forecast']:.0f} (gap {v['gap']:+.0f})", {g: round(a) for g, a in v["by_group"].items()}, v["years_used"])
