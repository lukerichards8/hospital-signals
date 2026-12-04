"""Build cleaned Utah environmental tables from raw Open-Meteo + EPA AQS files.
Usage: python -I build_env_utah.py <repo_root>"""
import json, sys, os, glob
import numpy as np, pandas as pd
R = sys.argv[1]
RAW = os.path.join(R, "data/raw/utah/env"); PROC = os.path.join(R, "data/proc/utah")
LOCS = ["salt_lake_city", "provo", "ogden", "logan", "st_george"]
LOC_COUNTY = {"salt_lake_city": "Salt Lake", "provo": "Utah", "ogden": "Weber", "logan": "Cache", "st_george": "Washington"}

def week_end(d):  # week ending Saturday
    d = pd.to_datetime(d)
    return d + pd.to_timedelta((5 - d.dt.dayofweek) % 7, unit="D")

# ---------- 1. observed weather ----------
frames = []
slc = pd.DataFrame(json.load(open(os.path.join(R, "data/raw/weather_slc.json")))["daily"])
for loc in LOCS:
    p = os.path.join(RAW, f"archive_{loc}.json")
    if not os.path.exists(p): print("missing", p); continue
    d = pd.DataFrame(json.load(open(p))["daily"])
    if loc == "salt_lake_city":
        d = slc.merge(d, on="time", how="outer")
    d["location"] = loc; frames.append(d)
w = pd.concat(frames).rename(columns={"time": "date", "temperature_2m_max": "tmax_c", "temperature_2m_min": "tmin_c",
    "apparent_temperature_max": "feels_max_c", "apparent_temperature_min": "feels_min_c", "precipitation_sum": "precip_mm",
    "snowfall_sum": "snow_cm", "wind_speed_10m_max": "wind_max_ms", "relative_humidity_2m_mean": "rh_mean_pct"})
w["date"] = pd.to_datetime(w["date"])
w = w[(w.date >= "2016-01-01") & (w.date <= "2026-11-30")]
cols = ["date", "location", "tmax_c", "tmin_c", "feels_max_c", "feels_min_c", "precip_mm", "snow_cm", "wind_max_ms", "rh_mean_pct"]
w = w[cols].sort_values(["location", "date"])
w["county"] = w.location.map(LOC_COUNTY)
w["stagnation_flag"] = ((w.wind_max_ms < 3) & (w.tmax_c < 5)).astype("Int64").where(w.wind_max_ms.notna())
w.to_csv(os.path.join(PROC, "weather_daily.csv"), index=False, date_format="%Y-%m-%d")
print("weather_daily", w.shape, w.isna().sum().to_dict())

# ---------- 2. forecast (previous runs) ----------
ff = []
for loc in LOCS:
    for p in sorted(glob.glob(os.path.join(RAW, f"prevruns_{loc}_*.json"))):
        h = pd.DataFrame(json.load(open(p))["hourly"]); h["location"] = loc; ff.append(h)
if ff:
    h = pd.concat(ff); h["date"] = pd.to_datetime(h["time"]).dt.normalize()
    out = []
    for lead in (1, 3, 7):
        s = f"_previous_day{lead}"
        g = h.groupby(["date", "location"]).agg(
            fc_tmax_c=(f"temperature_2m{s}", "max"), fc_tmin_c=(f"temperature_2m{s}", "min"),
            fc_feels_max_c=(f"apparent_temperature{s}", "max"), fc_feels_min_c=(f"apparent_temperature{s}", "min"),
            fc_precip_mm=(f"precipitation{s}", lambda x: x.sum(min_count=1)), fc_snow_cm=(f"snowfall{s}", lambda x: x.sum(min_count=1)),
            n_hours=(f"temperature_2m{s}", "count")).reset_index()
        g["lead_days"] = lead; out.append(g)
    fc = pd.concat(out)
    fc = fc[fc.n_hours >= 20].drop(columns="n_hours")
    fc = fc[["date", "location", "lead_days", "fc_tmax_c", "fc_tmin_c", "fc_feels_max_c", "fc_feels_min_c", "fc_precip_mm", "fc_snow_cm"]].sort_values(["location", "lead_days", "date"])
    fc.to_csv(os.path.join(PROC, "weather_fcst_daily.csv"), index=False, date_format="%Y-%m-%d")
    print("weather_fcst_daily", fc.shape, fc.groupby(["location", "lead_days"]).date.agg(["min", "max", "count"]))

# ---------- 3. air quality ----------
aq = []
for p in glob.glob(os.path.join(RAW, "aqs/aqs_*_utah.csv")):
    aq.append(pd.read_csv(p, dtype=str))
a = pd.concat(aq)
a["date"] = pd.to_datetime(a["Date Local"]); a["mean"] = pd.to_numeric(a["Arithmetic Mean"], errors="coerce")
a["AQI"] = pd.to_numeric(a["AQI"], errors="coerce")
a["param"] = a["Parameter Code"].map({"88101": "pm25", "88502": "pm25", "44201": "ozone"})
# PM2.5: prefer 24-hour durations & the 2012/2024 24h standard rows; drop exceptional-event-excluded duplicates
pm = a[a.param == "pm25"]
pm = pm[pm["Event Type"].isin(["None", "Included"]) | pm["Event Type"].isna()]
pm = pm[pm["Sample Duration"].str.contains("24", na=False) | pm["Sample Duration"].str.contains("1 HOUR", na=False)]
# one value per site-day: average across POCs/methods/standards
site_pm = pm.groupby(["date", "County Name", "Site Num"]).agg(pm25=("mean", "mean"), pm25_aqi=("AQI", "max")).reset_index()
oz = a[(a.param == "ozone") & (a["Event Type"].isin(["None", "Included"]) | a["Event Type"].isna())]
site_oz = oz.groupby(["date", "County Name", "Site Num"]).agg(ozone_ppm=("mean", "mean"), ozone_max8h_ppm=("1st Max Value", lambda x: pd.to_numeric(x).max()), ozone_aqi=("AQI", "max")).reset_index()
cp = site_pm.groupby(["date", "County Name"]).agg(pm25=("pm25", "mean"), pm25_max_site=("pm25", "max"), pm25_aqi=("pm25_aqi", "max"), n_pm_sites=("Site Num", "nunique")).reset_index()
co = site_oz.groupby(["date", "County Name"]).agg(ozone_ppm=("ozone_ppm", "mean"), ozone_max8h_ppm=("ozone_max8h_ppm", "max"), ozone_aqi=("ozone_aqi", "max")).reset_index()
air = cp.merge(co, on=["date", "County Name"], how="outer").rename(columns={"County Name": "county"})
air["aqi"] = air[["pm25_aqi", "ozone_aqi"]].max(axis=1)
air["source"] = "epa_aqs"
# statewide row = mean of county means
st = air.groupby("date").agg(pm25=("pm25", "mean"), pm25_max_site=("pm25_max_site", "max"), pm25_aqi=("pm25_aqi", "max"),
    n_pm_sites=("n_pm_sites", "sum"), ozone_ppm=("ozone_ppm", "mean"), ozone_max8h_ppm=("ozone_max8h_ppm", "max"),
    ozone_aqi=("ozone_aqi", "max"), aqi=("aqi", "max")).reset_index()
st["county"] = "STATEWIDE"; st["source"] = "epa_aqs"
air = pd.concat([air, st])
last_aqs = air.date.max()
# Open-Meteo CAMS model PM2.5 for days after the last AQS date (and kept separately for overlap check)
om = []
for loc in LOCS:
    p = os.path.join(RAW, f"aq_{loc}.json")
    if not os.path.exists(p): continue
    h = pd.DataFrame(json.load(open(p))["hourly"]); h["date"] = pd.to_datetime(h["time"]).dt.normalize()
    g = h.groupby("date").agg(pm25=("pm2_5", "mean"), pm25_aqi=("us_aqi_pm2_5", "max"), n=("pm2_5", "count")).reset_index()
    g = g[g.n >= 20].drop(columns="n"); g["county"] = LOC_COUNTY[loc]; om.append(g)
if om:
    om = pd.concat(om); om["aqi"] = om["pm25_aqi"]; om["source"] = "open_meteo_cams_model"
    om.to_csv(os.path.join(PROC, "air_daily_openmeteo_model.csv"), index=False, date_format="%Y-%m-%d")
    # overlap calibration info
    ov = om.merge(air[air.source == "epa_aqs"][["date", "county", "pm25"]], on=["date", "county"], suffixes=("_om", "_aqs")).dropna()
    if len(ov): print("CAMS vs AQS overlap n=%d corr=%.2f mean_om=%.1f mean_aqs=%.1f" % (len(ov), ov.pm25_om.corr(ov.pm25_aqs), ov.pm25_om.mean(), ov.pm25_aqs.mean()))
    fill = om[om.date > last_aqs]
    air = pd.concat([air, fill])
air["pm25_gt35"] = (air.pm25 > 35).astype("Int64").where(air.pm25.notna())
air["pm25_maxsite_gt35"] = (air.pm25_max_site > 35).astype("Int64").where(air.pm25_max_site.notna())
air = air[["date", "county", "source", "pm25", "pm25_max_site", "n_pm_sites", "ozone_ppm", "ozone_max8h_ppm", "pm25_aqi", "ozone_aqi", "aqi", "pm25_gt35", "pm25_maxsite_gt35"]].sort_values(["county", "date"])
air.to_csv(os.path.join(PROC, "air_daily.csv"), index=False, date_format="%Y-%m-%d")
print("air_daily", air.shape, "last AQS date", last_aqs.date(), air.groupby("source").date.agg(["min", "max", "count"]))

# ---------- 4. Salt Lake County inversion indicators ----------
sl_air = air[air.county == "Salt Lake"][["date", "pm25", "pm25_max_site", "source"]]
sl_w = w[w.location == "salt_lake_city"][["date", "tmax_c", "tmin_c", "wind_max_ms", "stagnation_flag"]]
inv = sl_w.merge(sl_air, on="date", how="left")
inv["pm25_gt35"] = (inv.pm25 > 35).astype("Int64").where(inv.pm25.notna())
winter = inv.date.dt.month.isin([11, 12, 1, 2])
inv["inversion_flag"] = ((inv.stagnation_flag == 1) & winter & ((inv.pm25 > 25) | inv.pm25.isna())).astype(int)
inv.to_csv(os.path.join(PROC, "inversion_slco_daily.csv"), index=False, date_format="%Y-%m-%d")

# ---------- 5. weekly ----------
w["week_end"] = week_end(w.date)
ww = w.groupby(["week_end", "location"]).agg(
    n_days=("date", "count"), tmax_mean_c=("tmax_c", "mean"), tmax_max_c=("tmax_c", "max"), tmin_mean_c=("tmin_c", "mean"),
    tmin_min_c=("tmin_c", "min"), feels_max_mean_c=("feels_max_c", "mean"), feels_max_max_c=("feels_max_c", "max"),
    feels_min_min_c=("feels_min_c", "min"), hot_days_feels_gt35=("feels_max_c", lambda x: int((x > 35).sum())),
    cold_days_tmin_lt_m10=("tmin_c", lambda x: int((x < -10).sum())), precip_total_mm=("precip_mm", "sum"),
    snow_total_cm=("snow_cm", "sum"), wind_max_mean_ms=("wind_max_ms", "mean"), rh_mean_pct=("rh_mean_pct", "mean"),
    stagnation_days=("stagnation_flag", "sum")).reset_index()
ww.to_csv(os.path.join(PROC, "weather_weekly.csv"), index=False, date_format="%Y-%m-%d", float_format="%.2f")
print("weather_weekly", ww.shape)
air["week_end"] = week_end(air.date)
aw = air.groupby(["week_end", "county"]).agg(
    n_days=("date", "count"), pm25_mean=("pm25", "mean"), pm25_max=("pm25", "max"), pm25_max_site=("pm25_max_site", "max"),
    pm25_gt35_days=("pm25_gt35", "sum"), pm25_maxsite_gt35_days=("pm25_maxsite_gt35", "sum"),
    ozone_mean_ppm=("ozone_ppm", "mean"), ozone_max8h_ppm=("ozone_max8h_ppm", "max"),
    aqi_mean=("aqi", "mean"), aqi_max=("aqi", "max"), aqi_gt100_days=("aqi", lambda x: int((x > 100).sum())),
    source=("source", lambda x: "+".join(sorted(set(x))))).reset_index()
inv["week_end"] = week_end(inv.date)
iw = inv.groupby("week_end").agg(slco_inversion_days=("inversion_flag", "sum"), slco_stagnation_days=("stagnation_flag", "sum")).reset_index()
iw["county"] = "Salt Lake"
aw = aw.merge(iw, on=["week_end", "county"], how="left")
aw.to_csv(os.path.join(PROC, "air_weekly.csv"), index=False, date_format="%Y-%m-%d", float_format="%.4g")
print("air_weekly", aw.shape)
sl = aw[aw.county == "Salt Lake"].sort_values("pm25_mean", ascending=False)
print("Top SL county PM2.5 weeks:\n", sl.head(10)[["week_end", "pm25_mean", "pm25_max_site", "pm25_gt35_days", "slco_inversion_days", "source"]])
s = aw[aw.county == "STATEWIDE"].sort_values("pm25_max_site", ascending=False)
print("Top state max-site weeks:\n", s.head(8)[["week_end", "pm25_mean", "pm25_max_site", "ozone_max8h_ppm", "aqi_max"]])
print("Top ozone weeks:\n", s.sort_values("ozone_max8h_ppm", ascending=False).head(5)[["week_end", "ozone_max8h_ppm", "aqi_max"]])
