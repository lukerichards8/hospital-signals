"""SLC International Airport monthly passengers from slcairport.com yearly summary PDFs.
Page: https://slcairport.com/about-the-airport/airport-overview/air-traffic-statistics/"""
import os, re, sys, time
import pandas as pd, requests
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pdftext_min

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data/raw/utah/calendar/slc_airport"); os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(ROOT, "data/proc/utah/slc_airport_monthly.csv")
BASE = "https://slcairport.com/assets/pdfDocuments/Air-Traffic-Statistics/"
FILES = {2016: "2016CY-Summary", 2017: "December-2017", 2018: "2018-Summary", 2019: "2019-Summary",
         2020: "2020-CY-Summary-December", 2021: "2021CY-Summary", 2022: "2022-CY-Summary",
         2023: "2023-CY-Summary", 2024: "2024CY-Summary-final", 2025: "2025-Summary",
         2026: "2026-CY-Summary-through-October"}
H = {"User-Agent": "Mozilla/5.0 (research data pull)"}

# 2019 PDF uses CID fonts (no plain text layer for our minimal parser): values transcribed from its page 1.
Y2019 = {
 "enplaned": [1005577,954196,1206454,1075360,1131368,1190471,1239067,1220698,1098626,1177796,996598,1098032],
 "deplaned": [1001148,958929,1171095,1095298,1134051,1208831,1244438,1218656,1083909,1169902,996009,1131505],
 "total_passengers": [2006725,1913125,2377549,2170658,2265419,2399302,2483505,2439354,2182535,2347698,1992607,2229537],
}

def nums(line):
    return [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", line.split("|", 1)[1])] if "|" in line else []

rows = []
for yr, f in FILES.items():
    path = os.path.join(RAW, f + ".pdf")
    if not os.path.exists(path):
        r = requests.get(BASE + f + ".pdf", headers=H, timeout=60); r.raise_for_status()
        open(path, "wb").write(r.content); time.sleep(1)
    if yr == 2019:
        vals = Y2019
    else:
        L = [l.strip() for l in pdftext_min.lines(path)]
        L = L[:next(i for i, l in enumerate(L) if l.startswith("Landed Weight"))]  # page-1 passenger block only
        vals = {}
        for l in L:
            for lab, key in [("Total Enplaned", "enplaned"), ("Total Deplaned", "deplaned"), ("Total Passengers", "total_passengers")]:
                if l.startswith(lab) and key not in vals and len(nums(l)) >= 12:
                    vals[key] = nums(l)[:12]
    for m in range(12):
        row = {"month_start": f"{yr}-{m+1:02d}-01"}
        for k in ["enplaned", "deplaned", "total_passengers"]:
            row[k] = vals[k][m] if k in vals else None
        row["source_url"] = BASE + f + ".pdf"
        rows.append(row)
df = pd.DataFrame(rows)
# derive deplaned where the text layer split the row
miss = df.deplaned.isna() & df.enplaned.notna()
df.loc[miss, "deplaned"] = df.total_passengers - df.enplaned
df = df[df.total_passengers.fillna(0) > 0]
chk = (df.enplaned + df.deplaned - df.total_passengers).abs()
print("derived deplaned rows:", int(miss.sum()), "| rows failing enp+dep=total:", int((chk > 0).sum()))
for c in df.columns[1:-1]: df[c] = df[c].astype("Int64")
df.to_csv(OUT, index=False)
print(df.shape, df.month_start.min(), df.month_start.max()); print(df.isna().sum().to_dict())
print(df.groupby(df.month_start.str[:4]).total_passengers.sum())
