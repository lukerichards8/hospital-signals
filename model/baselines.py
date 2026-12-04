# Compare the model's held-out forecasts with simple planning rules on the same weeks (evaluation only; model unchanged).
import pandas as pd, numpy as np
exec(open("scripts/utah/model_hospital.py").read().split("def holiday_flags")[0])  # data loading + TARGETS only
pr = pd.read_csv("out/utah/model_hospital_preds.csv", parse_dates=["t"])
rows = []
for (where, lab), y in TARGETS.items():
    d = pr[pr.model == f"{where}|{lab}|selected groups"].set_index("t")
    if d.empty: continue
    own_lag = 0 if where != "Utah statewide" else 1
    tgt = d.index + pd.Timedelta(weeks=1)                       # week being predicted
    act = d.actual.values
    last_week = y.reindex(d.index - pd.Timedelta(weeks=own_lag)).values
    last_year = y.reindex(tgt - pd.Timedelta(weeks=52)).values
    avg_years = np.nanmean(np.vstack([y.reindex(tgt - pd.Timedelta(weeks=52 * k)).values for k in (1, 2, 3)]), axis=0)
    # last year's shape at this year's level: last year's value x (latest known this year / same week last year)
    known = d.index - pd.Timedelta(weeks=own_lag)
    shape = last_year * (y.reindex(known).values / y.reindex(known - pd.Timedelta(weeks=52)).values)
    def mae(p): ok = ~np.isnan(p) & ~np.isnan(act); return np.abs(p[ok] - act[ok]).mean(), ok.sum()
    m, n = mae(d.pred.values)
    r = {"where": where, "target": lab, "weeks": n, "model": m}
    for k, p in [("last_week", last_week), ("same_week_last_year", last_year), ("avg_same_week_3y", avg_years), ("last_year_shape", shape)]:
        b, nb = mae(p); r[k] = b; r[k + "_n"] = nb
    rows.append(r)
R = pd.DataFrame(rows)
for k in ["last_week", "same_week_last_year", "avg_same_week_3y", "last_year_shape"]:
    R["vs_" + k] = (1 - R.model / R[k]) * 100
R.to_csv("out/utah/baseline_comparison.csv", index=False)
pd.set_option("display.width", 250)
print(R[["where", "target", "weeks", "model", "last_week", "same_week_last_year", "avg_same_week_3y", "last_year_shape"]].round(1).to_string(index=False))
print(R[["where", "target", "vs_last_week", "vs_same_week_last_year", "vs_avg_same_week_3y", "vs_last_year_shape"]].round(0).to_string(index=False))
