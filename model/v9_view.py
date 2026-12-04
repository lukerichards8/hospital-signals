# Data for 9a/9b: % error (average miss / average actual) for our forecast vs. "same week last year"; replay with a last-year line.
import json, numpy as np, pandas as pd
exec(open("scripts/utah/model_hospital.py").read().split("def holiday_flags")[0])
pr = pd.read_csv("out/utah/model_hospital_preds.csv", parse_dates=["t"])
def wape(p, a): ok = ~np.isnan(p) & ~np.isnan(a); return float(np.abs(p[ok] - a[ok]).sum() / a[ok].sum() * 100)
pick = [("Utah statewide", "COVID admissions / wk", "Utah COVID admissions"), ("Utah statewide", "Flu admissions / wk", "Utah flu admissions"),
        ("Intermountain Medical Center", "COVID admissions / wk", "Intermountain COVID admissions"), ("Primary Children's", "ED visits / wk", "Primary Children's ER visits"),
        ("Utah statewide", "Beds in use", "Utah beds in use"), ("Intermountain Medical Center", "ED visits / wk", "Intermountain ER visits")]
rows = []
for w, t, nm in pick:
    y = TARGETS[(w, t)]; d = pr[pr.model == f"{w}|{t}|selected groups"].set_index("t"); tgt = d.index + pd.Timedelta(weeks=1)
    a = d.actual.values; ly = y.reindex(tgt - pd.Timedelta(weeks=52)).values
    me, la = wape(d.pred.values, a), wape(ly, a); mx = max(me, la)
    f = lambda x: f"{x:.0f}%" if x >= 10 else f"{x:.1f}%"
    rows.append({"name": nm, "me": f(me), "ly": f(la), "meW": f"{me / mx * 100:.1f}%", "lyW": f"{la / mx * 100:.1f}%",
                 "x": f"{la / me:.1f}× lower" if la / me >= 1.15 else "slightly lower"})
# replay with last year's same-week values
rp = {}
for key, name in [("imc", "Intermountain Medical Center"), ("pch", "Primary Children's")]:
    rp[key] = {}
    for m, lab in [("ed", "ED visits / wk"), ("beds", "Beds in use (avg)")]:
        y = TARGETS[(name, lab)]; d = pr[pr.model == f"{name}|{lab}|selected groups"].set_index("t").sort_index()
        d = d[(d.index >= "2023-09-30") & (d.index <= "2024-03-30")]; tgt = d.index + pd.Timedelta(weeks=1)
        ly = y.reindex(tgt - pd.Timedelta(weeks=52)).values; a, p = d.actual.values, d.pred.values
        allv = np.concatenate([a, p, ly[~np.isnan(ly)]]); lo, hi = allv.min(), allv.max(); pad = (hi - lo) * 0.1; lo -= pad; hi += pad; n = len(a)
        X = lambda i: i / (n - 1) * 358; Y = lambda v: 160 - (v - lo) / (hi - lo) * 160
        path = lambda vals: " ".join(("M" if i == 0 or np.isnan(vals[i - 1]) else "L") + f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(vals) if not np.isnan(v))
        me, la = wape(p, a), wape(ly, a)
        fm = lambda x: f"{x:.1f}%" if x < 10 else f"{x:.0f}%"
        rp[key][m] = {"actual": path(a), "pred": path(p), "ly": path(ly), "me": fm(me), "lyE": fm(la),
                      "sentence": f"Our forecast's average error: {fm(me)}. Planning from last year's numbers: {fm(la)}.",
                      "unit": "ER visits per week" if m == "ed" else "Inpatient beds in use (weekly average)",
                      "from": "Oct 1", "to": "Mar 31", "lo": f"{round(lo + pad):,}", "hi": f"{round(hi - pad):,}"}
json.dump({"err": rows, "rp": rp}, open("out/utah/app_view9.json", "w"), ensure_ascii=False, separators=(",", ":"))
for r in rows: print(r["name"], "ours", r["me"], "last year", r["ly"], r["x"])
for k, v in rp.items(): print(k, {m: (x["me"], x["lyE"]) for m, x in v.items()})
