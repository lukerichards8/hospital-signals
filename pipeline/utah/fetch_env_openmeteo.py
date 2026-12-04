"""Fetch Open-Meteo archive, previous-runs forecasts and air quality for 5 Utah locations.
Usage: python -I fetch_env_openmeteo.py <outdir>   (skips files that already exist)"""
import requests, json, sys, time, os
OUT = sys.argv[1]
LOC = {"salt_lake_city": (40.76, -111.89), "provo": (40.23, -111.66), "ogden": (41.22, -111.97),
       "logan": (41.74, -111.83), "st_george": (37.10, -113.58)}
H = {"User-Agent": "hackathon-research-script"}

def get(url, params, tries=6):
    wait = 30
    for a in range(tries):
        try:
            r = requests.get(url, params=params, headers=H, timeout=300)
        except requests.RequestException as e:
            print("  err", e, flush=True); time.sleep(wait); wait *= 2; continue
        if r.status_code == 429 or r.status_code >= 500:
            print("  ", r.status_code, r.text[:150], "sleep", wait, flush=True); time.sleep(wait); wait *= 2; continue
        if not r.ok:
            print("  FAIL", r.status_code, r.text[:300], flush=True); return None
        return r.json()
    return None

def save(name, url, params):
    p = os.path.join(OUT, name)
    if os.path.exists(p): print("skip", name); return
    print("fetch", name, flush=True)
    d = get(url, params)
    if d is not None:
        json.dump(d, open(p, "w")); print("  ok", flush=True)
    time.sleep(8)

ARCH_ALL = "temperature_2m_max,temperature_2m_min,apparent_temperature_max,apparent_temperature_min,precipitation_sum,snowfall_sum,wind_speed_10m_max,relative_humidity_2m_mean"
ARCH_SLC = "apparent_temperature_min,wind_speed_10m_max,relative_humidity_2m_mean"
for loc, (la, lo) in LOC.items():
    save(f"archive_{loc}.json", "https://archive-api.open-meteo.com/v1/archive",
         {"latitude": la, "longitude": lo, "start_date": "2016-01-01", "end_date": "2026-11-30",
          "daily": ARCH_SLC if loc == "salt_lake_city" else ARCH_ALL, "timezone": "America/Denver",
          "wind_speed_unit": "ms"})

PR_VARS = ",".join(f"{v}_previous_day{d}" for v in ["temperature_2m", "apparent_temperature", "precipitation", "snowfall"] for d in (1, 3, 7))
YEARS = [("2022-01-01", "2022-12-31"), ("2023-01-01", "2023-12-31"), ("2024-01-01", "2024-12-31"),
         ("2025-01-01", "2025-12-31"), ("2026-01-01", "2026-11-30")]
for loc, (la, lo) in LOC.items():
    for s, e in YEARS:
        save(f"prevruns_{loc}_{s[:4]}.json", "https://previous-runs-api.open-meteo.com/v1/forecast",
             {"latitude": la, "longitude": lo, "start_date": s, "end_date": e, "hourly": PR_VARS,
              "timezone": "America/Denver"})

for loc, (la, lo) in LOC.items():
    save(f"aq_{loc}.json", "https://air-quality-api.open-meteo.com/v1/air-quality",
         {"latitude": la, "longitude": lo, "start_date": "2025-01-01", "end_date": "2026-11-30",
          "hourly": "pm2_5,us_aqi_pm2_5", "timezone": "America/Denver"})
print("DONE")
