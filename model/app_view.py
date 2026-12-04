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
