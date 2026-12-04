# View data for section 4 (1d-style hero versions). Reads the existing exports only; the model is not rerun.
import json, math, pandas as pd
D = json.load(open("out/utah/app_data.json")); S, BR = D["state"], D["bars"]
ORIGIN = pd.Timestamp(D["origin"])
def d(s): t = pd.Timestamp(s); return f"{t.strftime('%b')} {t.day}"
def rng(end):  # week label from week-ending Saturday
    e = pd.Timestamp(end); s = e - pd.Timedelta(days=6)
    return f"{s.strftime('%b')} {s.day}–{e.day}" if s.month == e.month else f"{s.strftime('%b')} {s.day}–{e.strftime('%b')} {e.day}"

def rows_for(raw):
    past = [r for r in raw if r["kind"] == "past"][-6:]
    fc = [r for r in raw if r["kind"] == "forecast"]
    pend = {"week_end": str((ORIGIN).date()), "value": None, "kind": "pending", "typical": None}
    return past + [pend] + fc

def hero(raw, noun, per_day):
    rows = rows_for(raw); nx = rows[-1]; last = [r for r in rows if r["kind"] == "past"][-1]
    vt = (nx["value"] / nx["typical"] - 1) * 100; vl = (nx["value"] / last["value"] - 1) * 100
    word = "busier" if vt > 5 else "lighter" if vt < -5 else "typical"
    vals = [r["value"] for r in rows if r["value"]] + [r.get("high") for r in rows if r.get("high")] + [nx["typical"]]
    top, lo = max(vals) * 1.03, min(vals) * 0.85
    H = lambda v: f"{max(1, (v - lo) / (top - lo) * 100):.1f}%"
    bars = []
    for i, r in enumerate(rows):
        k = r["kind"]
        bars.append({"h": H(r["value"]) if r["value"] else bars[-1]["h"], "c": {"past": "#d8d3ee", "pending": "transparent", "forecast": "#a89ddc"}[k] if i < len(rows) - 1 else "#5b4aa8",
                     "bd": "1.5px dashed #c9c2e6" if k == "pending" else "0", "label": d(pd.Timestamp(r["week_end"]) - pd.Timedelta(days=6)),
                     "fw": 700 if i == len(rows) - 1 else 500, "fc": "#2b2550" if i == len(rows) - 1 else "#8a85a3",
                     "tag": "Forecast" if i == len(rows) - 1 else ("Forecast" if k == "forecast" else ""), "tagD": "block" if k == "forecast" else "none", "tagC": "#5b4aa8" if i == len(rows) - 1 else "#a89ddc"})
    per = nx["value"] / 7 if per_day else nx["value"]
    return {"t1": {"busier": "A busier", "lighter": "A lighter", "typical": "A typical"}[word], "t2": "week ahead.",
            "stats": [{"v": f'{"+" if vt >= 0 else "−"}{abs(round(vt))}%', "l": "vs. typical", "c": "#5b4aa8"},
                      {"v": f"{round(per):,}", "l": noun, "c": "#2b2550"},
                      {"v": rng(nx["week_end"]), "l": "forecast week", "c": "#2b2550"}],
            "bars": bars, "typ": H(nx["typical"]), "typLabel": f'Typical for {rng(nx["week_end"])}: {round(nx["typical"] / 7 if per_day else nx["typical"]):,} {noun}',
            "vsLast": f'{"+" if vl >= 0 else "−"}{abs(round(vl))}% vs. latest reported week'}

out = {"imc": hero(BR["Intermountain Medical Center"], "ER visits / day", True),
       "pch": hero(BR["Primary Children's"], "ER visits / day", True),
       "ut": hero(BR["ut_beds"], "beds in use", False)}

# stacked ER visits by illness (hospital ER total x Salt Lake County share of ER visits for flu / COVID / RSV)
er = D["signals"]["er_visits_slco"]; W = pd.date_range(end=ORIGIN, periods=20, freq="W-SAT")
share = {k: dict(zip([str(t.date()) for t in W], er[k]["series"])) for k in ["influenza", "covid", "rsv"]}
adm = {"influenza": "Flu admissions / wk", "covid": "COVID admissions / wk", "rsv": "RSV admissions / wk"}
COL = {"influenza": "#5b4aa8", "covid": "#2f7d6d", "rsv": "#c0503a", "other": "#e6e2f3"}
def er_share(k, week, kind):
    if kind != "forecast": return (share[k].get(week) or 0) / 100
    st = S[adm[k]]; latest = st["last_actual"] or 0.5; f = [v for v in st["forecast"].values() if v["week_end"] == week][0]["pred"]
    return (share[k][str(ORIGIN.date())] or 0) / 100 * min(4, f / max(latest, 0.5))
for key, name in [("imc", "Intermountain Medical Center"), ("pch", "Primary Children's")]:
    rows = rows_for(BR[name]); top = max((r.get("high") or r["value"] or 0) for r in rows) * 1.05; segs = []
    for i, r in enumerate(rows):
        if r["kind"] == "pending": segs.append({"parts": [], "bd": "1.5px dashed #c9c2e6", "h": segs[-1]["h"], "op": "1"}); continue
        sh = {k: er_share(k, r["week_end"], r["kind"]) for k in ["influenza", "covid", "rsv"]}; tot = r["value"]
        parts = [{"h": f"{tot * sh[k] / top * 100:.2f}%", "c": COL[k]} for k in ["rsv", "covid", "influenza"]] + [{"h": f"{tot * (1 - sum(sh.values())) / top * 100:.2f}%", "c": COL["other"]}]
        segs.append({"parts": parts[::-1][::-1], "bd": "0", "h": f"{tot / top * 100:.1f}%", "op": "1" if i == len(rows) - 1 else "0.75"})
    nx = rows[-1]; fl = er_share("influenza", nx["week_end"], "forecast"); resp = sum(er_share(k, nx["week_end"], "forecast") for k in ["influenza", "covid", "rsv"])
    out[key]["stack"] = {"bars": segs, "labels": [b["label"] for b in out[key]["bars"]],
                         "stats": [out[key]["stats"][0], {"v": f"{round(nx['value'] * fl / 7):,}", "l": "flu ER visits / day", "c": COL["influenza"]}, {"v": f"{resp * 100:.0f}%", "l": "of ER visits respiratory", "c": "#2b2550"}],
                         "legend": [{"n": "Flu", "c": COL["influenza"]}, {"n": "COVID", "c": COL["covid"]}, {"n": "RSV", "c": COL["rsv"]}, {"n": "Everything else", "c": COL["other"]}]}

# stacked Utah respiratory admissions (flu / COVID / RSV), same weeks
def series_rows(lab):
    st = S[lab]; vals = dict(zip([str(t.date()) for t in W], st["series"]))
    return {**vals, **{v["week_end"]: v["pred"] for v in st["forecast"].values()}}
sr = {k: series_rows(adm[k]) for k in adm}
weeks = [r["week_end"] for r in rows_for(BR["ut_beds"])]
tots = [sum((sr[k].get(w) or 0) for k in adm) for w in weeks]; top = max(tots) * 1.08
rbars = []
for i, w in enumerate(weeks):
    if i == len(weeks) - 3: rbars.append({"parts": [], "bd": "1.5px dashed #c9c2e6", "h": rbars[-1]["h"], "op": "1"}); continue
    rbars.append({"parts": [{"h": f"{(sr[k].get(w) or 0) / top * 100:.2f}%", "c": COL[k]} for k in ["influenza", "covid", "rsv"]][::-1], "bd": "0",
                  "h": f"{tots[i] / top * 100:.1f}%", "op": "1" if i == len(weeks) - 1 else "0.75"})
nxw = weeks[-1]; flu_n = sr["influenza"][nxw]; tot_n = tots[-1]; tot_last = tots[-4]
fl_typ = S["Flu admissions / wk"]["forecast"]["next_week"]["typical"]
resp = {"t1": "Flu is pushing", "t2": "load up.", "bars": rbars, "labels": out["ut"]["bars"] and [b["label"] for b in out["ut"]["bars"]],
        "stats": [{"v": f"{round(flu_n):,}", "l": "flu admissions", "c": COL["influenza"]}, {"v": f"{flu_n / fl_typ:.1f}×", "l": "typical for flu", "c": "#c0503a"},
                  {"v": rng(nxw), "l": "forecast week", "c": "#2b2550"}],
        "legend": [{"n": "Flu", "c": COL["influenza"]}, {"n": "COVID", "c": COL["covid"]}, {"n": "RSV", "c": COL["rsv"]}],
        "note": f"Utah hospital admissions per week for flu, COVID and RSV: {round(tot_last):,} in the latest reported week → about {round(tot_n):,} forecast for {rng(nxw)}."}
json.dump({"heroes": out, "resp": resp}, open("out/utah/app_view4.json", "w"), separators=(",", ":"))
print({k: (v["t1"], [s["v"] for s in v["stats"]], v["typLabel"]) for k, v in out.items()})
print([b["label"] for b in out["imc"]["bars"]]); print(out["imc"]["stack"]["stats"]); print(resp["stats"], resp["note"])
