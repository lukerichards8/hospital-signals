"""NRCS AWDB REST (public, no key): daily SNOTEL for Wasatch ski-area stations, 2016-now.
Outputs long-form data/proc/utah/snow_wasatch_daily.csv plus a WASATCH_MEAN pseudo-station.
usage: python -I fetch_snotel_wasatch.py <repo_root>"""
import sys, os, json, time
import requests
import pandas as pd

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, "data/raw/utah/injury/snotel"); os.makedirs(RAW, exist_ok=True)
PROC = os.path.join(ROOT, "data/proc/utah")
API = "https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data"
STATIONS = {  # triplet: (name, nearby resorts)
    "766:UT:SNTL": ("Snowbird", "Snowbird/Alta (LCC)"),
    "628:UT:SNTL": ("Mill-D North", "Solitude/Alta area (BCC)"),
    "366:UT:SNTL": ("Brighton", "Brighton/Solitude (BCC)"),
    "814:UT:SNTL": ("Thaynes Canyon", "Park City/Deer Valley"),
    "684:UT:SNTL": ("Parleys Summit", "I-80 Parleys corridor"),
    "332:UT:SNTL": ("Ben Lomond Peak", "Powder Mtn/Snowbasin (Weber)"),
    "820:UT:SNTL": ("Timpanogos Divide", "Sundance (Utah Co.)"),
}
ELEM = "SNWD,WTEQ,PREC,TOBS,TMAX,TMIN"
END = pd.Timestamp.today().strftime("%Y-%m-%d")
rows = []
for trip, (name, area) in STATIONS.items():
    r = requests.get(API, params={"stationTriplets": trip, "elements": ELEM, "duration": "DAILY",
                                  "beginDate": "2015-10-01", "endDate": END}, timeout=180,
                     headers={"User-Agent": "daentra-hackathon-utah/0.1"})
    r.raise_for_status()
    d = r.json()
    with open(os.path.join(RAW, f"awdb_{trip.split(':')[0]}.json"), "w") as f:
        json.dump(d, f)
    for blk in d[0]["data"]:
        el = blk["stationElement"]["elementCode"]
        for v in blk.get("values", []):
            rows.append((v["date"], trip, name, area, el, v.get("value")))
    print(trip, name, "ok")
    time.sleep(1)

df = pd.DataFrame(rows, columns=["date", "triplet", "station", "area", "el", "value"])
w = df.pivot_table(index=["date", "triplet", "station", "area"], columns="el", values="value", aggfunc="first").reset_index()
w["date"] = pd.to_datetime(w["date"])
w = w.sort_values(["triplet", "date"])
ren = {"SNWD": "snow_depth_in", "WTEQ": "swe_in", "PREC": "precip_accum_in", "TOBS": "tobs_f", "TMAX": "tmax_f", "TMIN": "tmin_f"}
w = w.rename(columns=ren)
# QC: snow depth sensor spikes; drop negative / >250 in; new snow = positive 1-day depth change, capped at 40 in
w.loc[(w["snow_depth_in"] < 0) | (w["snow_depth_in"] > 250), "snow_depth_in"] = pd.NA
g = w.groupby("triplet")
w["new_snow_in"] = g["snow_depth_in"].diff().clip(lower=0)
w.loc[w["new_snow_in"] > 40, "new_snow_in"] = pd.NA
w["swe_gain_in"] = g["swe_in"].diff().clip(lower=0)
w.loc[w["swe_gain_in"] > 5, "swe_gain_in"] = pd.NA
w["precip_in"] = g["precip_accum_in"].diff()  # water-year accumulation resets Oct 1
w.loc[(w["precip_in"] < 0) | (w["precip_in"] > 6), "precip_in"] = pd.NA
w = w[w["date"] >= "2016-01-01"]
cols = ["snow_depth_in", "new_snow_in", "swe_in", "swe_gain_in", "precip_in", "tobs_f", "tmax_f", "tmin_f"]
m = w.groupby("date")[cols].mean().reset_index()
m["triplet"] = "MEAN"; m["station"] = "WASATCH_MEAN"; m["area"] = "mean of 7 stations"
out = pd.concat([w[["date", "triplet", "station", "area"] + cols], m], ignore_index=True)
out[cols] = out[cols].astype(float).round(2)
out["date"] = out["date"].dt.strftime("%Y-%m-%d")
out.to_csv(os.path.join(PROC, "snow_wasatch_daily.csv"), index=False)
print(out.shape, out["date"].min(), out["date"].max())
print(out.groupby("station")[cols].count())
