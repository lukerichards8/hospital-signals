# Data for 8a (iteration on 7a): per-day ER bars with per-week typical lines, true accuracy, effects as numbers, outcome charts with our forecast.
import json, pandas as pd
D = json.load(open("out/utah/app_data.json")); E = json.load(open("out/utah/explain_vs_typical.json")); A = pd.read_csv("out/utah/accuracy_share.csv")
S, BR = D["state"], D["bars"]; ORIGIN = pd.Timestamp(D["origin"])
def lab(t): s = pd.Timestamp(t) - pd.Timedelta(days=6); return f"{s.strftime('%b')} {s.day}"
def hero(raw, per_day, title):
    past = [r for r in raw if r["kind"] == "past"][-6:]; fc = [r for r in raw if r["kind"] == "forecast"]
    k = 7 if per_day else 1
    rows = [(r["value"] / k, r["typical"] / k, "past", lab(r["week_end"])) for r in past] + [(None, None, "gap", lab(str(ORIGIN.date())))] + \
           [(r["value"] / k, r["typical"] / k, "fc", lab(r["week_end"])) for r in fc]
    vals = [v for v, t, *_ in rows if v] + [t for v, t, *_ in rows if t]
    top, lo = max(vals) * 1.04, min(vals) * 0.82
    H = lambda v: f"{(v - lo) / (top - lo) * 100:.1f}%"
    bars = [{"h": H(v) if v else "0%", "typ": H(t) if t else "0%", "typD": "block" if t else "none", "c": "#5b4aa8" if kind == "fc" else "#d8d3ee",
             "label": l, "fw": 700 if i == len(rows) - 1 else 500, "fc": "#2b2550" if i == len(rows) - 1 else "#8a85a3"} for i, (v, t, kind, l) in enumerate(rows)]
    nx = fc[-1]; vt = (nx["value"] / nx["typical"] - 1) * 100
    word = "A busier" if vt > 5 else "A lighter" if vt < -5 else "A typical"
    stats = [{"v": f'{"+" if vt >= 0 else "−"}{abs(round(vt))}%', "l": "vs. typical", "c": "#5b4aa8"},
             {"v": f"{round(nx['value'] / k):,}", "l": "ER visits / day" if per_day else "beds in use", "c": "#2b2550"},
             {"v": "Dec 6–12", "l": "forecast week", "c": "#2b2550"}]
    return {"t1": word, "t2": "week ahead.", "stats": stats, "bars": bars, "title": title, "gapNote": f"No report yet for the week of {lab(str(ORIGIN.date()))}."}
heroes = {"imc": hero(BR["Intermountain Medical Center"], True, "ER visits per day, Intermountain (weekly average)"),
          "pch": hero(BR["Primary Children's"], True, "ER visits per day, Primary Children's (weekly average)"),
          "ut": hero(BR["ut_beds"], False, "Beds in use, all Utah hospitals (weekly average)")}
places = {"imc": "Murray, UT", "pch": "Salt Lake City, UT", "ut": "CDC NHSN weekly reports"}

# outcome charts: reported weeks + our forecast for the next two weeks (with likely range)
W20 = pd.date_range(end=ORIGIN, periods=20, freq="W-SAT")
def outcome(key):
    st = S[key]; ser = st["series"]; f1, f2 = st["forecast"]["this_week"], st["forecast"]["next_week"]
    pts = [v for v in ser if v is not None] + [f1["high"], f2["high"], f1["low"], f2["low"]]
    mn, mx = 0, max(pts) * 1.08; Wd, Hh = 358, 150; n = len(ser) + 2
    X = lambda i: i / (n - 1) * Wd; Y = lambda v: Hh - (v - mn) / (mx - mn) * Hh
    line = " ".join(("M" if i == 0 or ser[i - 1] is None else "L") + f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(ser) if v is not None)
    li = max(i for i, v in enumerate(ser) if v is not None)
    dash = f"M{X(li):.1f} {Y(ser[li]):.1f} L{X(n - 2):.1f} {Y(f1['pred']):.1f} L{X(n - 1):.1f} {Y(f2['pred']):.1f}"
    whisk = f"M{X(n - 1):.1f} {Y(f2['low']):.1f} L{X(n - 1):.1f} {Y(f2['high']):.1f} M{X(n - 2):.1f} {Y(f1['low']):.1f} L{X(n - 2):.1f} {Y(f1['high']):.1f}"
    name = {"Flu admissions / wk": "flu", "COVID admissions / wk": "COVID"}[key]
    return {"title": f"Utah {name} admissions per week, with our forecast", "line": line, "dash": dash, "whisk": whisk,
            "dotX": f"{X(n - 1):.1f}", "dotY": f"{Y(f2['pred']):.1f}", "from": lab(str(W20[0].date())), "to": "Dec 6–12",
            "fc": f"Forecast for Dec 6–12: {round(f2['pred'])} (likely {round(f2['low'])}–{round(f2['high'])})"}
OUT = {"flu": outcome("Flu admissions / wk"), "covid": outcome("COVID admissions / wk")}

g = E["Flu admissions / wk"]["by_group"]; c = E["COVID admissions / wk"]["by_group"]
def n(x): return f'{"+" if round(x) >= 0 else "−"}{abs(round(x))}'
EFF = {"season": ([("Flu admissions next week", n(g["Recent level"])), ("COVID admissions next week", n(c["Recent level"]))], "flu",
                  "Flu is already running at about 4× a typical late November, and the model carries that forward: it adds about 118 flu admissions to next week's forecast compared with a typical year. COVID is running low, which takes about 25 off."),
       "search": ([("Flu admissions next week", n(g["Searches"])), ("COVID admissions next week", n(c["Searches"]))], "flu",
                  f'Searches for "tamiflu", "urgent care" and "instacare" are higher than in a typical early December. That adds about {round(g["Searches"])} flu admissions to next week\'s forecast. Searches barely move the COVID forecast.'),
       "er": ([("COVID admissions next week", n(c["ER visits + wastewater"]))], "covid",
              "COVID's share of ER visits is 43% below a typical year, which lowers the COVID forecast. Together with wastewater (the model treats them as one group) this takes about 10 admissions off next week's COVID forecast. The flu ER numbers are shown for context; the flu model doesn't use them."),
       "ww": ([("COVID admissions next week", n(c["ER visits + wastewater"]))], "covid",
              "COVID in wastewater is about 2× a typical year, yet it lowers the forecast: in past seasons, high wastewater readings came when admissions were near their peak and about to level off. Together with ER visits this takes about 10 admissions off next week's COVID forecast. This is learned from only a few COVID waves, so treat it with caution."),
       "injury": ([("COVID admissions next week", n(c["Crashes + snow"]))], "covid", "In the COVID model with almost no effect (about 2 admissions). Shown mainly for context.")}

name = {("Utah statewide", "Flu admissions / wk"): "Utah flu admissions", ("Utah statewide", "COVID admissions / wk"): "Utah COVID admissions",
        ("Utah statewide", "Beds in use"): "Utah beds in use", ("Intermountain Medical Center", "ED visits / wk"): "Intermountain ER visits",
        ("Intermountain Medical Center", "COVID admissions / wk"): "Intermountain COVID admissions", ("Primary Children's", "ED visits / wk"): "Primary Children's ER visits"}
acc = []
for (w, t), nm in name.items():
    r = A[(A["where"] == w) & (A.target == t)].iloc[0]
    def cell(x, me): return {"v": f"{x:.0f}%" if x >= 0 else "below 0%", "w": f"{max(0, x):.0f}%", "c": "#5b4aa8" if me else "#b6aee0", "fw": 800 if me else 600}
    acc.append({"name": nm, "ly": cell(r.acc_last_year, False), "me": cell(r.acc_model, True)})
json.dump({"heroes": heroes, "places": places, "outcome": OUT, "eff": {k: {"rows": [{"t": a, "v": b} for a, b in v[0]], "out": v[1], "note": v[2]} for k, v in EFF.items()},
           "acc": acc, "typ": {"flu": round(E["Flu admissions / wk"]["typical_forecast"]), "covid": round(E["COVID admissions / wk"]["typical_forecast"])}},
          open("out/utah/app_view8.json", "w"), ensure_ascii=False, separators=(",", ":"))
print([b["label"] + ":" + b["h"] + "/" + b["typ"] for b in heroes["imc"]["bars"]]); print(heroes["imc"]["stats"]); print(acc[0], acc[3]); print(OUT["flu"]["fc"])

# ---- 8a revision: 7 bars like 7a (only next week dark; Nov 22 = demo placeholder; Nov 29 forecast drawn as reported),
#      and the signal's own chart extended with our forecast (no ranges) where the signal is the forecast outcome.
V8 = json.load(open("out/utah/app_view8.json"))
def hero7(raw, per_day, title):
    k = 7 if per_day else 1
    past = [r for r in raw if r["kind"] == "past"][-4:]; fc = [r for r in raw if r["kind"] == "forecast"]
    dummy = {"value": (past[-1]["value"] + fc[0]["value"]) / 2, "typical": (past[-1]["typical"] + fc[0]["typical"]) / 2, "week_end": str(ORIGIN.date())}
    rows = past + [dummy] + fc
    vals = [r["value"] / k for r in rows] + [r["typical"] / k for r in rows]
    top, lo = max(vals) * 1.04, min(vals) * 0.82
    H = lambda v: f"{(v / k - lo) / (top - lo) * 100:.1f}%"
    bars = [{"h": H(r["value"]), "typ": H(r["typical"]), "typD": "block", "c": "#5b4aa8" if i == len(rows) - 1 else "#d8d3ee",
             "label": lab(r["week_end"]), "fw": 700 if i == len(rows) - 1 else 500, "fc": "#2b2550" if i == len(rows) - 1 else "#8a85a3"} for i, r in enumerate(rows)]
    return bars
for key, raw, pd_ in [("imc", BR["Intermountain Medical Center"], True), ("pch", BR["Primary Children's"], True), ("ut", BR["ut_beds"], False)]:
    V8["heroes"][key]["bars"] = hero7(raw, pd_, V8["heroes"][key]["title"]); V8["heroes"][key].pop("gapNote", None)
# Hospital reports card: this season (flu admissions) + Nov 22 placeholder + our forecast for the next 2 weeks; last season alongside
st = S["Flu admissions / wk"]; cur = list(st["series"]); f1, f2 = st["forecast"]["this_week"]["pred"], st["forecast"]["next_week"]["pred"]
if cur[-1] is None: cur[-1] = (cur[-2] + f1) / 2          # demo placeholder for the unreported week
ly = st["series_ly"][:22]
allv = [v for v in cur + ly + [f1, f2] if v is not None]; mx = max(allv) * 1.1; n = 22
X = lambda i: i / (n - 1) * 358; Y = lambda v: 150 - v / mx * 150
line = " ".join(("M" if i == 0 else "L") + f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(cur))
lyp = " ".join(("M" if i == 0 or ly[i - 1] is None else "L") + f"{X(i):.1f} {Y(v):.1f}" for i, v in enumerate(ly) if v is not None)
dash = f"M{X(19):.1f} {Y(cur[19]):.1f} L{X(20):.1f} {Y(f1):.1f} L{X(21):.1f} {Y(f2):.1f}"
V8["fcChart"] = {"season": {"line": line, "ly": lyp, "dash": dash, "dotX": f"{X(21):.1f}", "dotY": f"{Y(f2):.1f}", "from": "Jul 12", "to": "Dec 6–12",
                            "fc": f"Our forecast for Dec 6–12: {round(f2)} flu admissions"}}
json.dump(V8, open("out/utah/app_view8.json", "w"), ensure_ascii=False, separators=(",", ":"))
print([b["label"] + ":" + b["h"] for b in V8["heroes"]["imc"]["bars"]], V8["fcChart"]["season"]["fc"])

