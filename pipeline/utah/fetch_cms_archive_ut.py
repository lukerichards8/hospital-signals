"""Download CMS Provider Data hospital archive zips (quarterly releases) and keep
only Utah rows of Timely_and_Effective_Care-Hospital and Hospital_General_Information.

Usage: .venv/bin/python -I scripts/utah/fetch_cms_archive_ut.py <raw_dir>
Zips are deleted after extraction; UT-filtered CSVs stay in <raw_dir>.
"""
import io
import json
import os
import sys
import time
import zipfile

import pandas as pd
import requests

UA = {}  # custom UA strings are blocked (403) by the CMS CDN
BASE = "https://data.cms.gov"
raw = sys.argv[1]
os.makedirs(raw, exist_ok=True)

lst = requests.get(f"{BASE}/provider-data/api/1/archive/aggregate/theme/hospitals/relative",
                   headers=UA, timeout=60).json()
lst = lst.get("data", lst)
json.dump(lst, open(os.path.join(raw, "archive_index.json"), "w"), indent=1)
items = [x for x in lst if "annual" not in x["url"]]


def norm(s):
    return s.lower().replace(" ", "_").replace("-", "_")


def read_member(z, want):
    ids = {"timely": "yv7e-xc69", "general": "xubh-q36u"}  # 2020 releases name members by dataset id
    for n in z.namelist():
        if os.path.basename(n).startswith(ids[want[0]]):
            with z.open(n) as f:
                return n, pd.read_csv(f, dtype=str, encoding="latin-1")
    for n in z.namelist():
        base = norm(os.path.basename(n))
        if base.endswith(".csv") and all(w in base for w in want) and "state" not in base \
                and "national" not in base:
            with z.open(n) as f:
                return n, pd.read_csv(f, dtype=str, encoding="latin-1")
    return None, None


for it in items:
    rel = it["date"]
    outs = [os.path.join(raw, f"te_ut_{rel}.csv"), os.path.join(raw, f"gi_ut_{rel}.csv")]
    if all(os.path.exists(o) for o in outs):
        continue
    url = BASE + it["url"]
    print("GET", url, flush=True)
    for attempt in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=600)
            r.raise_for_status()
            break
        except Exception as e:  # noqa
            print("  retry", e, flush=True)
            time.sleep(5)
    else:
        continue
    z = zipfile.ZipFile(io.BytesIO(r.content))
    for (want, out) in [(("timely", "effective", "hospital"), outs[0]),
                        (("general", "information"), outs[1])]:
        n, df = read_member(z, want)
        if df is None:
            print("  missing", want, flush=True)
            continue
        st = [c for c in df.columns if c.strip().lower() == "state"][0]
        df = df[df[st].str.strip() == "UT"]
        df.insert(0, "release_date", rel)
        df.insert(1, "source_member", n)
        df.to_csv(out, index=False)
        print("  ", n, len(df), flush=True)
    time.sleep(1)
