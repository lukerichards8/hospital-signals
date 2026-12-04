"""TSA national checkpoint throughput (daily), tsa.gov/travel/passenger-volumes[/YYYY]."""
import io, os, sys, time
import pandas as pd, requests

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data/raw/utah/calendar/tsa"); os.makedirs(RAW, exist_ok=True)
OUT = os.path.join(ROOT, "data/proc/utah/tsa_daily.csv")
H = {"User-Agent": "Mozilla/5.0 (research data pull)"}
BASE = "https://www.tsa.gov/travel/passenger-volumes"
frames = []
for suffix in [""] + [f"/{y}" for y in range(2019, 2026)]:
    url = BASE + suffix
    r = requests.get(url, headers=H, timeout=60); r.raise_for_status()
    fn = os.path.join(RAW, f"tsa{suffix.replace('/', '_') or '_current'}.html")
    open(fn, "w").write(r.text)
    t = pd.read_html(io.StringIO(r.text))[0]
    t.columns = ["date", "travelers"]; t["source_url"] = url
    frames.append(t); time.sleep(2)
df = pd.concat(frames)
df["date"] = pd.to_datetime(df["date"], format="%m/%d/%Y")
df["travelers"] = pd.to_numeric(df["travelers"].astype(str).str.replace(",", ""), errors="coerce")
df = df.sort_values("date").drop_duplicates("date", keep="last")
df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
print(df.shape, df.date.min(), df.date.max(), df.travelers.isna().sum())
full = pd.date_range(df.date.min(), df.date.max()); print("missing days", len(full.difference(df.date)))
