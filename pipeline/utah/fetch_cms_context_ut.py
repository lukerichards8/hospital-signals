"""Fetch current CMS Provider Data (Hospital General Information, Timely & Effective Care)
for Utah via the public datastore API, and HCRIS Hospital Provider Cost Report rows for UT
via the data.cms.gov data-api. No key required.

Usage: .venv/bin/python -I scripts/utah/fetch_cms_context_ut.py <raw_dir>
"""
import json
import os
import sys
import time

import pandas as pd
import requests

H = {}  # CMS CDN returns 403 for custom User-Agent strings; use library default
raw = sys.argv[1]
os.makedirs(raw, exist_ok=True)


def pdc_query(dsid, state="UT", page=500):
    url = f"https://data.cms.gov/provider-data/api/1/datastore/query/{dsid}/0"
    out, off = [], 0
    while True:
        p = {"conditions[0][property]": "state", "conditions[0][value]": state,
             "conditions[0][operator]": "=", "limit": page, "offset": off}
        r = requests.get(url, params=p, headers=H, timeout=120)
        r.raise_for_status()
        rows = r.json()["results"]
        out += rows
        if len(rows) < page:
            break
        off += page
        time.sleep(0.5)
    return pd.DataFrame(out)


for dsid, name in [("xubh-q36u", "gi_ut_current.csv"), ("yv7e-xc69", "te_ut_current.csv")]:
    meta = requests.get(f"https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{dsid}",
                        headers=H, timeout=60).json()
    df = pdc_query(dsid)
    df.insert(0, "release_date", meta.get("released") or meta.get("modified"))
    df.to_csv(os.path.join(raw, name), index=False)
    print(dsid, len(df), meta.get("released"))

# HCRIS: find all "Hospital Provider Cost Report" API distributions in the catalog
cat = requests.get("https://data.cms.gov/data.json", headers=H, timeout=120).json()
apis = []
for d in cat["dataset"]:
    if d["title"].startswith("Hospital Provider Cost Report"):
        for di in d["distribution"]:
            u = di.get("accessURL") or ""
            if "/data-api/v1/dataset/" in u:
                apis.append((di.get("title"), u))
json.dump(apis, open(os.path.join(raw, "hcris_api_index.json"), "w"), indent=1)
frames = []
for title, u in apis:
    year = title.split(":")[-1].strip()[:4]
    if int(year) < 2018:
        continue
    out, off = [], 0
    while True:
        r = requests.get(u, params={"filter[State Code]": "UT", "size": 1000, "offset": off},
                         headers=H, timeout=120)
        r.raise_for_status()
        rows = r.json()
        out += rows
        if len(rows) < 1000:
            break
        off += 1000
    df = pd.DataFrame(out)
    df.insert(0, "hcris_file", title)
    frames.append(df)
    print(title, u, len(df))
    time.sleep(0.5)
pd.concat(frames, ignore_index=True).to_csv(os.path.join(raw, "hcris_ut_2018plus.csv"), index=False)
