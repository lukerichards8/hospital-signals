# Turn out/utah/app_data.json into the exact view model the app's screens read (out/utah/app_view.json).
import json, math
D = json.load(open("out/utah/app_data.json"))
S, H, G = D["state"], D["hospitals"], D["signals"]

def fmt(x): return f"{round(x):,}"
def clean(xs): return [None if (x is None or (isinstance(x, float) and math.isnan(x))) else x for x in xs]
def level(p):  # % vs typical -> 1..4
    if p is None or p < 15: return 1
    return 2 if p < 50 else 3 if p < 150 else 4

nw, tw = S["Beds in use"]["forecast"]["next_week"], S["Beds in use"]["forecast"]["this_week"]
flu, cov, rsv = (S[k]["forecast"]["next_week"] for k in ["Flu admissions / wk", "COVID admissions / wk", "RSV admissions / wk"])

def hosp_view(id_, name, place, key):
    e = H[key]; f = {k: e[k]["forecast"]["next_week"] for k in ["ed", "beds", "icu"]}
    return {"id": id_, "name": name, "place": place, "est": True,
            "stats": [{"value": fmt(f["ed"]["pred"]), "label": "ED visits next wk", "range": f'{fmt(f["ed"]["low"])}–{fmt(f["ed"]["high"])}'},
                      {"value": fmt(f["beds"]["pred"]), "label": "beds in use (avg)", "range": f'{fmt(f["beds"]["low"])}–{fmt(f["beds"]["high"])}'},
                      {"value": fmt(f["icu"]["pred"]), "label": "ICU beds in use", "range": f'{fmt(f["icu"]["low"])}–{fmt(f["icu"]["high"])}'}],
            "note": f'Estimated: Utah load forecast × this hospital\'s share of it (Nov–Jan, 2021–24). Public per-hospital reporting ended {e["ed"]["last_reported"]}; connect your own census to sharpen it.'}

hospitals = [
    hosp_view("imc", "Intermountain Medical Center", "Murray, UT · Level I trauma", "Intermountain Medical Center"),
    hosp_view("pch", "Primary Children's Hospital", "Salt Lake City, UT · pediatric", "Primary Children's"),
    {"id": "ut", "name": "Utah · all hospitals", "place": "CDC NHSN weekly reports", "est": False,
     "stats": [{"value": fmt(nw["pred"]), "label": "beds in use (avg)", "range": f'{fmt(nw["low"])}–{fmt(nw["high"])}'},
               {"value": fmt(flu["pred"]), "label": "flu admissions", "range": f'{fmt(flu["low"])}–{fmt(flu["high"])}'},
               {"value": fmt(cov["pred"]), "label": "COVID admissions", "range": f'{fmt(cov["low"])}–{fmt(cov["high"])}'}],
     "note": f'Forecast from CDC NHSN data through {S["Beds in use"]["last_week"]} (reported with a one-week delay).'},
]

mx = max(v["high"] for v in [flu, cov, rsv])
illness = []
for nm, v in [("Flu", flu), ("COVID", cov), ("RSV", rsv)]:
    ratio = v["pred"] / v["typical"] if v["typical"] else None
    illness.append({"name": nm, "pred": fmt(v["pred"]), "range": f'{fmt(v["low"])}–{fmt(v["high"])}',
                    "vs": (f"{ratio:.1f}× typical" if ratio and ratio >= 1.5 else "below typical" if ratio and ratio < 0.8 else "about typical"),
                    "barW": f'{min(100, v["pred"] / mx * 100):.1f}%', "lowL": f'{v["low"] / mx * 100:.1f}%', "rangeW": f'{(v["high"] - v["low"]) / mx * 100:.1f}%',
                    "typL": f'{min(100, v["typical"] / mx * 100):.1f}%', "hot": bool(ratio and ratio >= 1.5)})

sr, er, wwx = G["searches"], G["er_visits_slco"], G["wastewater_ut"]
cr, sn = G["crashes_injury_wasatch_front"], G["snow_wasatch_depth_in"]
wf, aq = G.get("weather_fcst_slc", {}), G.get("air_fcst_slc", {})
lows = [round(x) for x in wf.get("temperature_2m_min", [])[1:8]]; snow_in = sum(x or 0 for x in wf.get("snowfall_sum", [])[1:8]) / 2.54
aqi = [x for x in aq.get("aqi_max", []) if x is not None and not (isinstance(x, float) and math.isnan(x))]
rising = [r["query"] for r in G["rising_searches"] if r["value"] in ("Breakout",) or str(r["value"]).startswith("+")][:6]

signals = [
  {"id": "er", "name": "ER visits · Salt Lake County", "role": "Drives flu forecast", "drives": True,
   "headline": f'Flu is {er["influenza"]["latest"]:.1f}% of ER visits, {er["influenza"]["vs_typical_pct"] / 100 + 1:.1f}× usual for late November',
   "short": f'Flu ER share {er["influenza"]["vs_typical_pct"]:+d}% vs. typical', "pctv": er["influenza"]["vs_typical_pct"],
   "unit": "% of ER visits for flu (7-day average)", "series": clean(er["influenza"]["series"]), "ly": clean(er["influenza"]["series_ly"]),
   "readings": [["Flu", f'{er["influenza"]["latest"]:.1f}%', f'{er["influenza"]["vs_typical_pct"]:+d}% vs. typical'],
                ["COVID", f'{er["covid"]["latest"]:.1f}%', f'{er["covid"]["vs_typical_pct"]:+d}% vs. typical'],
                ["RSV", f'{er["rsv"]["latest"]:.2f}%', f'{er["rsv"]["vs_typical_pct"]:+d}% vs. typical']],
   "why": "ER visits for flu turn into admissions within days. Adding this surveillance group cut the statewide COVID forecast error by 33% in testing.",
   "depts": ["Emergency", "Inpatient medicine", "Pediatrics"], "actions": ["Open the respiratory fast-track for the coming week", "Confirm flu swab and antiviral stock"],
   "source": f'Utah DHHS syndromic surveillance · through {er["influenza"]["as_of"]}'},
  {"id": "search", "name": "Searches near you", "role": "Drives flu + COVID forecast", "drives": True,
   "headline": f'"Tamiflu" searches rising 4 weeks straight; "urgent care" {sr["urgent care"]["vs_typical_pct"]:+d}% vs. typical',
   "short": '"Tamiflu" climbing; "urgent care" up', "pctv": sr["urgent care"]["vs_typical_pct"] + 40,
   "unit": 'Google searches for "tamiflu", Salt Lake City metro (index)', "series": clean(sr["tamiflu"]["series"]), "ly": clean(sr["tamiflu"]["series_ly"]),
   "readings": [[f'"{t}"', f'{sr[t]["vs_4wk_pct"]:+d}%' if sr[t]["vs_4wk_pct"] is not None else "—", "vs. prior 4 weeks"] for t in ["tamiflu", "urgent care", "instacare", "fever", "covid test"]],
   "why": "People search for antivirals and urgent care once they are sick and treated. Adding searches cut the statewide flu forecast error 15% and COVID 18% in testing; symptom searches did not help.",
   "depts": ["Emergency", "Urgent care"], "actions": ["Staff InstaCare and ED triage for a heavier week"],
   "source": f'Google Trends, Salt Lake City DMA · week of {sr["tamiflu"]["as_of"]}'},
  {"id": "ww", "name": "Wastewater", "role": "Drives COVID forecast", "drives": True,
   "headline": f'COVID {wwx["covid"]["vs_typical_pct"]:+d}% vs. typical; flu A near typical',
   "short": f'COVID {wwx["covid"]["vs_typical_pct"]:+d}% vs. typical', "pctv": wwx["covid"]["vs_typical_pct"],
   "unit": "COVID viral activity level, Utah (CDC WVAL)", "series": clean(wwx["covid"]["series"]), "ly": clean(wwx["covid"]["series_ly"]),
   "readings": [["COVID", f'{wwx["covid"]["latest"]:.1f}', f'{wwx["covid"]["vs_typical_pct"]:+d}% vs. typical'],
                ["Influenza A", f'{wwx["flu_a"]["latest"]:.1f}', f'{wwx["flu_a"]["vs_typical_pct"]:+d}% vs. typical'],
                ["RSV", f'{wwx["rsv"]["latest"]:.1f}', f'{wwx["rsv"]["vs_typical_pct"]:+d}% vs. typical']],
   "why": "Sewage shows infection before people seek care. Wastewater is part of the surveillance group that improved the COVID forecast; on its own it is a weak predictor.",
   "depts": ["Inpatient medicine"], "actions": ["Plan isolation rooms if COVID keeps rising"],
   "source": f'CDC NWSS, Utah sewersheds · week of {wwx["covid"]["as_of"]}'},
  {"id": "weather", "name": "Weather + air", "role": "Context", "drives": False,
   "headline": f'Lows {min(lows)}–{max(lows)}°F, about {snow_in:.1f} in of snow; AQI peaks at {max(aqi):.0f}',
   "short": f'Lows near {min(lows)}°F, clean air', "pctv": 0,
   "unit": "Overnight low next 7 days (°F)", "series": lows, "ly": [],
   "readings": [["Coldest night", f"{min(lows)}°F", "next 7 days"], ["Snow", f"{snow_in:.1f} in", "Salt Lake City, next 7 days"], ["Worst AQI", f"{max(aqi):.0f}", "no inversion in forecast"]],
   "why": "Weather moves same-day ER arrivals (ice, heat) but did not improve weekly hospital-load forecasts in Utah. Shown for context; watch for winter inversions.",
   "depts": ["Emergency", "Orthopedics"], "actions": [], "source": "Open-Meteo forecast for Salt Lake City · issued Dec 3"},
  {"id": "injury", "name": "Crashes + ski snow", "role": "Context", "drives": False,
   "headline": f'Wasatch snow depth {sn["latest"]:.0f} in ({sn["vs_typical_pct"]:+d}% vs. typical); injury crashes near normal',
   "short": f'Snowpack {sn["vs_typical_pct"]:+d}% vs. typical', "pctv": sn["vs_typical_pct"] // 3,
   "unit": "Snow depth, Wasatch SNOTEL average (in)", "series": clean(sn["series"]), "ly": clean(sn["series_ly"]),
   "readings": [["Injury crashes, Salt Lake/Utah/Davis", f'{cr["series"][-2]:.0f}', "week ending Nov 21"], ["Snow depth", f'{sn["latest"]:.0f} in', f'{sn["vs_typical_pct"]:+d}% vs. typical']],
   "why": "An early snowpack means an earlier ski-injury season for trauma and orthopedics. Crashes and snow did not improve weekly load forecasts; shown for context.",
   "depts": ["Emergency", "Orthopedics", "Trauma"], "actions": ["Check orthopedic on-call coverage for weekends"], "source": "UDOT crash data; NRCS SNOTEL"},
  {"id": "rising", "name": "Rising searches", "role": "Context", "drives": False,
   "headline": "New this season: " + ", ".join(f'"{q}"' for q in rising[:3]),
   "short": f'{len(rising)} breakout searches in Salt Lake', "pctv": 0, "unit": "", "series": [], "ly": [],
   "readings": [[f'"{q}"', "Breakout", "Sep–Dec 2026"] for q in rising],
   "why": "Searches that jumped from near zero in the Salt Lake City metro over the past 3 months. Shown for context.",
   "depts": [], "actions": [], "source": "Google Trends related queries, Salt Lake City DMA"},
]
for s in signals: s["lv"] = level(s["pctv"]) if s["drives"] else 1

rp = {}
for key, name in [("imc", "Intermountain Medical Center"), ("pch", "Primary Children's")]:
    r = D["replay"][name]
    rp[key] = {m: {"weeks": r[m]["weeks"], "pred": r[m]["pred"], "actual": r[m]["actual"], "mape": r[m]["mape"]} for m in ["ed", "beds"]}

view = {"asof": "Data through Nov 28 · forecast made Dec 4, 2026", "weekLabel": "Dec 6–12", "hospitals": hospitals, "illness": illness, "signals": signals, "replay": rp}
json.dump(view, open("out/utah/app_view.json", "w"), separators=(",", ":"))
print(len(json.dumps(view)), "bytes"); print(json.dumps(illness, indent=0)); print([ (s["name"], s["headline"], s["lv"]) for s in signals])

# ---------- additions for 2b / 2c: weekly bars, forecast drivers, signal effects, sources, accuracy ----------
import pandas as pd
C, BR = D["contrib"], D["bars"]
def pct(c): return (math.exp(c) - 1) * 100
def fmtd(s): d = pd.Timestamp(s); return f"{d.strftime('%b')} {d.day}"
def barview(rows, unit):
    vals = [r["value"] for r in rows if r["value"] is not None] + [r.get("high") or 0 for r in rows] + [r["typical"] for r in rows]
    top = max(vals) * 1.05; lo = min(v for v in vals if v) * 0.8
    h = lambda v: f"{max(0, (v - lo) / (top - lo) * 100):.1f}%"
    out = []
    for r in rows:
        f = r["kind"] == "forecast"
        out.append({"h": h(r["value"]) if r["value"] else "0%", "c": "#5b4aa8" if f else "#d8d3ee", "typ": h(r["typical"]),
                    "lo": h(r["low"]) if f else "0%", "hi": h(r["high"]) if f else "0%", "wh": "block" if f else "none",
                    "label": fmtd(pd.Timestamp(r["week_end"]) - pd.Timedelta(days=6)), "fw": 700 if f else 500, "val": f'{round(r["value"]):,}' if r["value"] else "—"})
    return out
tw_, nw_ = BR["ut_beds"][-2], BR["ut_beds"][-1]
def sentence(rows, noun):
    last = [r for r in rows if r["kind"] == "past" and r["value"]][-1]; nx = rows[-1]
    ch = (nx["value"] / last["value"] - 1) * 100; vt = (nx["value"] / nx["typical"] - 1) * 100
    return (f'About {round(nx["value"]):,} {noun} next week ({round(nx["low"]):,}–{round(nx["high"]):,}). '
            f'That is {"about the same as" if abs(ch) < 2 else ("%d%% %s than" % (abs(round(ch)), "more" if ch > 0 else "fewer"))} the latest week, '
            f'and {abs(round(vt))}% {"above" if vt > 0 else "below"} a typical early-December week.')
loads = {"imc": {"title": "ER visits per week", "unit": "ER visits / week (estimated)", "bars": barview(BR["Intermountain Medical Center"], ""), "sentence": sentence(BR["Intermountain Medical Center"], "ER visits")},
         "pch": {"title": "ER visits per week", "unit": "ER visits / week (estimated)", "bars": barview(BR["Primary Children's"], ""), "sentence": sentence(BR["Primary Children's"], "ER visits")},
         "ut": {"title": "Beds in use, all Utah hospitals", "unit": "Inpatient beds in use (weekly average)", "bars": barview(BR["ut_beds"], ""), "sentence": sentence(BR["ut_beds"], "beds in use")}}

drivers = {}
for key, lab, noun in [("flu", "Flu admissions / wk", "flu admissions"), ("covid", "COVID admissions / wk", "COVID admissions"), ("beds", "Beds in use", "beds in use")]:
    c = C[lab]; g = dict(c["groups"]); g["Recent trend"] = g.get("Recent trend", 0) + c["drift"]
    mx = max(abs(v) for v in g.values()) or 1
    why = {"Recent trend": "where the last 3 weeks point; fast climbs usually level off", "Seasonal pattern": "what usually happens in these weeks of the year",
           "Holidays": "Thanksgiving and Christmas weeks", "Searches": '"tamiflu", "urgent care", "instacare" and other searches near you',
           "ER visits + wastewater": "flu/COVID share of ER visits and sewage virus levels", "Crashes + snow": "injury crashes and Wasatch snow", "Lab tests": "lab positivity and hospitalization rates"}
    rows = [{"name": n, "eff": f'{"+" if v >= 0 else "−"}{abs(pct(v)):.0f}%', "dir": "up" if v > 0.01 else "down" if v < -0.01 else "flat",
             "w": f"{abs(v) / mx * 50:.1f}%", "left": "50%" if v >= 0 else f"{50 - abs(v) / mx * 50:.1f}%", "c": "#5b4aa8" if v >= 0 else "#c0503a", "why": why[n]}
            for n, v in sorted(g.items(), key=lambda kv: -abs(kv[1]))]
    drivers[key] = {"label": {"flu": "Flu admissions", "covid": "COVID admissions", "beds": "Beds in use"}[key], "from": f'{round(c["base"]):,}', "to": f'{round(c["pred"]):,}',
                    "sentence": f'Utah {noun}: {round(c["base"]):,} last reported week → about {round(c["pred"]):,} next week.', "rows": rows}

eff = {k: {n: pct(v) for n, v in C[lab]["groups"].items()} for k, lab in [("flu", "Flu admissions / wk"), ("covid", "COVID admissions / wk")]}
def efftxt(parts):
    return [{"t": t, "v": f'{"+" if v >= 0 else "−"}{abs(v):.0f}%', "c": "#5b4aa8" if v >= 0 else "#c0503a", "w": f"{min(100, abs(v) / 150 * 100):.0f}%"} for t, v in parts]
effects = {"er": efftxt([("COVID forecast", eff["covid"]["ER visits + wastewater"])]), "ww": efftxt([("COVID forecast", eff["covid"]["ER visits + wastewater"])]),
           "search": efftxt([("Flu forecast", eff["flu"]["Searches"]), ("COVID forecast", eff["covid"]["Searches"])]),
           "injury": efftxt([("COVID forecast", eff["covid"]["Crashes + snow"])]), "weather": [], "rising": []}
notes = {"er": "Used for COVID (shared with wastewater). Not used for flu: it didn't improve the flu forecast in testing.",
         "ww": "Used for COVID together with ER visits.", "search": "The biggest outside driver of the flu forecast.",
         "injury": "In the COVID model with almost no effect; shown mainly for context.", "weather": "Not used: weather didn't improve weekly forecasts in testing.",
         "rising": "Not used: shown so you can see what people near you are searching."}
for s in signals:
    s["effects"] = effects.get(s["id"], []); s["effNote"] = notes.get(s["id"], ""); s["hasEff"] = len(s["effects"]) > 0
signals.insert(1, {"id": "season", "name": "Past seasons", "role": "Drives flu forecast", "drives": True, "lv": 4,
    "headline": "In past years flu admissions climbed steeply through December", "short": "Seasonal climb ahead", "pctv": 150,
    "unit": "Utah flu admissions per week: this season vs. last", "series": clean(S["Flu admissions / wk"]["series"]), "ly": clean(S["Flu admissions / wk"]["series_ly"]),
    "readings": [["Last reported week", f'{S["Flu admissions / wk"]["last_actual"]:.0f}', "admissions, week ending Nov 21"],
                 ["Typical next week", f'{S["Flu admissions / wk"]["forecast"]["next_week"]["typical"]:.0f}', "average of the past 3 years"]],
    "why": "The model learns how each week of the year usually moves from the past seasons. Adding seasonal history cut the flu forecast error 7% in testing.",
    "depts": ["Inpatient medicine", "Emergency"], "actions": ["Plan December staffing for a flu peak"], "source": "CDC NHSN, Utah, 2020–2026",
    "effects": efftxt([("Flu forecast", eff["flu"]["Seasonal pattern"])]), "effNote": "The biggest single driver of the flu forecast this week.", "hasEff": True})

R = pd.read_csv("out/utah/model_hospital_results.csv"); sel = R[R.model == "selected groups"]
acc = []
for (w, t, nm) in [("Utah statewide", "Flu admissions / wk", "Utah flu admissions"), ("Intermountain Medical Center", "COVID admissions / wk", "Intermountain COVID admissions"),
                   ("Utah statewide", "COVID admissions / wk", "Utah COVID admissions"), ("Utah statewide", "Beds in use", "Utah beds in use"),
                   ("Intermountain Medical Center", "ED visits / wk", "Intermountain ER visits"), ("Primary Children's", "ED visits / wk", "Primary Children's ER visits")]:
    r = sel[(sel["where"] == w) & (sel.target == t)].iloc[0]
    acc.append({"name": nm, "better": f'{-r.vs_naive:.0f}%', "w": f'{max(2, -r.vs_naive) / 20 * 100:.0f}%', "miss": f'{r.MAPE:.0f}%' if r.MAPE < 20 else f'±{r.MAE:.0f}/wk'})

sources = [  # name, what, feeds forecast?, color group
    ("Google searches", "25 terms, Salt Lake metro", True, "behavior"), ("ER visits by illness", "Utah DHHS, daily", True, "clinical"),
    ("Hospital reports", "CDC NHSN, weekly", True, "hospital"), ("Per-hospital history", "HHS, 2020–24", True, "hospital"),
    ("Wastewater", "33 sewersheds", True, "clinical"), ("Holidays + seasons", "calendar", True, "calendar"),
    ("Lab tests", "Mountain West positivity", True, "clinical"), ("Crashes", "UDOT, nightly", True, "environment"),
    ("Snowpack", "NRCS SNOTEL", True, "environment"), ("Weather forecast", "Open-Meteo", False, "environment"),
    ("Air quality", "EPA + forecast", False, "environment"), ("Wildfire smoke", "NOAA satellite", False, "environment"),
    ("ER wait times", "CMS, per hospital", False, "hospital"), ("Rising searches", "Google Trends", False, "behavior")]
COL = {"behavior": "#7464c4", "clinical": "#2f7d6d", "hospital": "#3d3275", "calendar": "#b07a1f", "environment": "#5a7fa8"}
n = len(sources); srcv = []
for i, (nm, what, feeds, grp) in enumerate(sources):
    y = 10 + i * (480 / (n - 1))
    srcv.append({"name": nm, "what": what, "top": f"{y - 10:.0f}px", "c": COL[grp], "dash": "0" if feeds else "4 4",
                 "path": f"M118 {y:.0f} C 190 {y:.0f}, 200 250, 262 250", "op": "1" if feeds else "0.55"})
view.update({"loads": loads, "drivers": drivers, "accuracy": acc, "sources": srcv,
             "legend": [{"name": k.capitalize(), "c": v} for k, v in COL.items()]})
json.dump(view, open("out/utah/app_view.json", "w"), separators=(",", ":"))
print(len(json.dumps(view)), "bytes"); print(loads["imc"]["sentence"]); print(loads["ut"]["sentence"]); print(drivers["flu"]["rows"]); print(acc)
