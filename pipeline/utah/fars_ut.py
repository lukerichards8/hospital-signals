"""Extract Utah (STATE=49) fatal crashes from FARS national CSV zips -> one row per crash.
usage: python -I fars_ut.py <fars_zip_dir> <out_csv>"""
import sys, glob, zipfile, io, os
import pandas as pd

UT = {1: "Beaver", 3: "Box Elder", 5: "Cache", 7: "Carbon", 9: "Daggett", 11: "Davis", 13: "Duchesne", 15: "Emery",
      17: "Garfield", 19: "Grand", 21: "Iron", 23: "Juab", 25: "Kane", 27: "Millard", 29: "Morgan", 31: "Piute",
      33: "Rich", 35: "Salt Lake", 37: "San Juan", 39: "Sanpete", 41: "Sevier", 43: "Summit", 45: "Tooele",
      47: "Uintah", 49: "Utah", 51: "Wasatch", 53: "Washington", 55: "Wayne", 57: "Weber"}
rows = []
for z in sorted(glob.glob(os.path.join(sys.argv[1], "FARS*.zip"))):
    with zipfile.ZipFile(z) as zf:
        name = [n for n in zf.namelist() if n.lower().endswith("accident.csv")][0]
        df = pd.read_csv(io.BytesIO(zf.read(name)), encoding="latin-1", low_memory=False)
    df = df[df["STATE"] == 49]
    d = pd.DataFrame({"st_case": df["ST_CASE"], "date": pd.to_datetime(dict(year=df["YEAR"], month=df["MONTH"], day=df["DAY"]), errors="coerce"),
                      "hour": df["HOUR"], "county": df["COUNTY"].map(UT).fillna("Unknown"), "fatals": df["FATALS"]})
    rows.append(d)
    print(z, len(d))
out = pd.concat(rows)
out.to_csv(sys.argv[2], index=False)
print(out.shape)
