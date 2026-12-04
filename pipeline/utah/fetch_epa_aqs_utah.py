"""Download EPA AQS pre-generated daily files, filter to Utah, delete zip.
Usage: python -I fetch_epa_aqs_utah.py <outdir> <existing_zip_dir>
Existing 88101 zips in <existing_zip_dir> are reused (not deleted)."""
import requests, sys, os, time, zipfile, io
import pandas as pd
OUT, EXIST = sys.argv[1], sys.argv[2]
TMP = os.path.join(OUT, "_tmp_zip"); os.makedirs(TMP, exist_ok=True)
KEEP = ["State Name", "County Name", "Site Num", "County Code", "Local Site Name", "Latitude", "Longitude",
        "Parameter Code", "POC", "Sample Duration", "Pollutant Standard", "Date Local", "Units of Measure",
        "Event Type", "Observation Count", "Arithmetic Mean", "1st Max Value", "AQI", "Method Name"]
for param in ["88101", "88502", "44201"]:
    for yr in range(2016, 2027):
        outp = os.path.join(OUT, f"aqs_{param}_{yr}_utah.csv")
        if os.path.exists(outp): print("skip", outp); continue
        name = f"daily_{param}_{yr}.zip"
        ex = os.path.join(EXIST, name)
        if os.path.exists(ex):
            zp, tmp = ex, False
        else:
            zp, tmp = os.path.join(TMP, name), True
            r = requests.get(f"https://aqs.epa.gov/aqsweb/airdata/{name}", timeout=600, stream=True,
                             headers={"User-Agent": "hackathon-research-script"})
            if r.status_code != 200:
                print(name, "HTTP", r.status_code); time.sleep(2); continue
            with open(zp, "wb") as f:
                for ch in r.iter_content(1 << 20): f.write(ch)
        try:
            with zipfile.ZipFile(zp) as z:
                csvn = [n for n in z.namelist() if n.endswith(".csv")][0]
                parts = []
                for chunk in pd.read_csv(z.open(csvn), chunksize=200000, dtype=str, usecols=lambda c: c in KEEP):
                    parts.append(chunk[chunk["State Name"] == "Utah"])
            df = pd.concat(parts)
            df.to_csv(outp, index=False)
            print(name, "utah rows", len(df), flush=True)
        except zipfile.BadZipFile:
            print(name, "bad zip")
        finally:
            if tmp and os.path.exists(zp): os.remove(zp)
        time.sleep(2)
os.rmdir(TMP)
print("DONE")
