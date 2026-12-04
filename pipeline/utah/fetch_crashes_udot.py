"""Fetch UDOT 'Utah Crash Locations' (public ArcGIS FeatureServer, 2019+), crash-level
attributes only (no geometry), save raw per-year CSV, aggregate to day x county x severity.
Also merges NHTSA FARS (fatal, 2016-2018 backfill) if data/raw/utah/injury/fars_ut_crashes.csv exists.
usage: python -I fetch_crashes_udot.py <repo_root>"""
import sys, time, os
import requests
import pandas as pd

ROOT = sys.argv[1]
RAW = os.path.join(ROOT, "data/raw/utah/injury")
PROC = os.path.join(ROOT, "data/proc/utah")
U = "https://services.arcgis.com/pA2nEVnB6tquxgOW/arcgis/rest/services/Utah_Crash_Locations/FeatureServer"
UA = {"User-Agent": "daentra-hackathon-utah/0.1"}
FIELDS = "OBJECTID,crash_id,crash_datetime,county_name,crash_severity_desc,number_fatalities,number_four_injuries,number_three_injuries,number_two_injuries,number_one_injuries,roadway_surf_condition_desc,weather_condition_desc,pedestrian_involved,bicyclist_involved,motorcycle_involved"
LAYERS = {0: 2026, 1: 2025, 2: 2024, 3: 2023, 4: 2022, 5: 2021, 6: 2020, 7: 2019}


def fetch_layer(lid, year, force=False):
    fn = os.path.join(RAW, f"udot_crashes_{year}.csv")
    if os.path.exists(fn) and not force and year < 2026:
        return pd.read_csv(fn)
    out, off = [], 0
    while True:
        p = {"where": "1=1", "outFields": FIELDS, "returnGeometry": "false", "orderByFields": "OBJECTID",
             "resultOffset": off, "resultRecordCount": 2000, "f": "json"}
        for attempt in range(4):
            try:
                r = requests.get(f"{U}/{lid}/query", params=p, headers=UA, timeout=120)
                r.raise_for_status(); d = r.json()
                if "error" in d: raise RuntimeError(d["error"])
                break
            except Exception as e:
                print("retry", year, off, e); time.sleep(5 * (attempt + 1))
        feats = [f["attributes"] for f in d.get("features", [])]
        out.extend(feats)
        if not feats or not d.get("exceededTransferLimit"):
            break
        off += len(feats)
        time.sleep(0.3)
    df = pd.DataFrame(out)
    df.to_csv(fn, index=False)
    print(year, len(df))
    return df


SEV = {"Fatal": "fatal", "Suspected Serious Injury": "serious_injury", "Suspected Minor Injury": "minor_injury",
       "Possible Injury": "possible_injury", "No Injury/PDO": "pdo"}

if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    df = pd.concat([fetch_layer(l, y) for l, y in LAYERS.items()], ignore_index=True)
    df = df.drop_duplicates("crash_id")
    # timestamps carry '+00:00' but hour-of-day distribution shows they are Utah local clock time
    df["date"] = pd.to_datetime(df["crash_datetime"].str[:10])
    df["county"] = df["county_name"].fillna("Unknown").str.title().str.strip()
    df["severity"] = df["crash_severity_desc"].map(SEV).fillna("unknown")
    agg = df.groupby(["date", "county", "severity"]).size().rename("n").reset_index()
    agg["source"] = "udot"
    fars_fn = os.path.join(RAW, "fars_ut_crashes.csv")
    if os.path.exists(fars_fn):
        f = pd.read_csv(fars_fn, parse_dates=["date"])
        f = f[f["date"] < "2019-01-01"]
        fa = f.groupby(["date", "county"]).size().rename("n").reset_index()
        fa["severity"] = "fatal"; fa["source"] = "fars"
        agg = pd.concat([fa, agg], ignore_index=True)
    agg = agg.sort_values(["date", "county", "severity"])
    agg["date"] = agg["date"].dt.strftime("%Y-%m-%d")
    agg.to_csv(os.path.join(PROC, "crashes_ut_daily.csv"), index=False)
    print(agg.shape, agg["date"].min(), agg["date"].max())
    print(agg.groupby("severity")["n"].sum())
