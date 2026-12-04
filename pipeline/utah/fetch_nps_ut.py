"""NPS monthly visitation for Utah's 5 national parks via public IRMA Stats REST API."""
import os, time, xml.etree.ElementTree as ET
import pandas as pd, requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data/raw/utah/calendar/nps"); os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(ROOT, "data/proc/utah/nps_visits_ut_monthly.csv")
H = {"User-Agent": "Mozilla/5.0 (research data pull)"}
URL = "https://irmaservices.nps.gov/v3/rest/stats/visitation?unitCodes={u}&startMonth=1&startYear=2016&endMonth=12&endYear=2026"
NS = "{http://schemas.datacontract.org/2004/07/NPS.IrmaServices.Rest.v3.Stats}"
COUNTY = {"ZION": "Washington", "ARCH": "Grand", "BRCA": "Garfield", "CANY": "San Juan", "CARE": "Wayne"}
rows = []
for u in COUNTY:
    url = URL.format(u=u)
    r = requests.get(url, headers=H, timeout=60); r.raise_for_status()
    open(os.path.join(RAW, f"nps_{u}.xml"), "w").write(r.text)
    for v in ET.fromstring(r.content).iter(NS + "VisitationData"):
        g = lambda k: v.findtext(NS + k)
        rows.append(dict(park_code=u, park=g("UnitName"), year=int(g("Year")), month=int(g("Month")),
                         recreation_visits=int(g("RecreationVisitors")),
                         nonrecreation_visits=int(g("NonRecreationVisitors")), county=COUNTY[u]))
    time.sleep(1.5)
df = pd.DataFrame(rows).sort_values(["park_code", "year", "month"])
df.insert(0, "month_start", pd.to_datetime(dict(year=df.year, month=df.month, day=1)).dt.strftime("%Y-%m-%d"))
df.to_csv(OUT, index=False)
print(df.groupby("park_code").month_start.agg(["min", "max", "count"]))
print(df.groupby("year").recreation_visits.sum())
