import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
RESP={"ASTHMB","DIFFBR","RESPIR","DIFFFC","CDBRFC"}
e=pd.read_csv("data/raw/nyc/ems_raw_2023-06-smoke.csv", dtype={"zipcode":str}, parse_dates=["incident_datetime"])
e["h"]=e.incident_datetime.dt.floor("h"); e["resp"]=e.initial_call_type.isin(RESP); e["asthma"]=e.initial_call_type.eq("ASTHMB")
H=e.groupby("h").agg(all=("resp","size"),resp=("resp","sum"),asthma=("asthma","sum"))
pm=pd.read_csv("data/raw/epa/nyc_hourly_pm25_2023.csv"); pm["h"]=pd.to_datetime(pm["Date Local"]+" "+pm["Time Local"])
H=H.join(pm.groupby("h")["Sample Measurement"].mean().rename("pm25"))
# baseline: same hour-of-day mean over clean days (May 31 - Jun 5 and Jun 10 - 14)
H["hod"]=H.index.hour; clean=(H.index<"2023-06-06")|(H.index>="2023-06-10")
for c in ["resp","asthma","all"]: H[c+"_base"]=H.hod.map(H[clean].groupby("hod")[c].mean())
D=H.resample("D").sum(numeric_only=True); D["pm25"]=H.pm25.resample("D").mean()
D["resp_excess_%"]=(D.resp/D.resp_base-1)*100; D["asthma_excess_%"]=(D.asthma/D.asthma_base-1)*100; D["all_excess_%"]=(D["all"]/D.all_base-1)*100
print(D[["pm25","resp","resp_base","resp_excess_%","asthma","asthma_base","asthma_excess_%","all_excess_%"]].round(1).to_string())
# timing: first hour PM2.5 > 35 (EPA 24h standard) vs first hour of sustained resp excess
sm=H["2023-06-05":"2023-06-09"]
t_pm=sm.index[sm.pm25>35][0]; r=(sm.resp.rolling(3).sum()/sm.resp_base.rolling(3).sum())
t_resp=r.index[(r>1.5)&(r.index>="2023-06-06")][0]
print("PM2.5 first >35:", t_pm, "| resp calls 3h-rolling >150% of normal:", t_resp, "| lag hours:", (t_resp-t_pm)/pd.Timedelta(hours=1))
print("peak PM hour:", sm.pm25.idxmax(), round(sm.pm25.max()), "| peak resp-hour:", sm.resp.idxmax(), sm.resp.max())
H.to_csv("out/smoke_hourly.csv")
# ZIP view: excess resp calls Jun 6-8 vs clean-day daily average
e["day"]=e.incident_datetime.dt.floor("D"); z=e[e.resp].groupby(["zipcode","day"]).size().unstack(fill_value=0)
cleand=[c for c in z.columns if c<pd.Timestamp("2023-06-06") or c>=pd.Timestamp("2023-06-10")]
smoke=[pd.Timestamp(x) for x in ["2023-06-06","2023-06-07","2023-06-08"]]
Z=pd.DataFrame({"base3":z[cleand].mean(1)*3,"smoke3":z[smoke].sum(1)}); Z["excess"]=Z.smoke3-Z.base3
Z=Z[Z.base3>=3]; Z["ratio"]=Z.smoke3/Z.base3
print("ZIPs:",len(Z)," total excess resp calls Jun6-8:", round(Z.excess.sum()))
print(Z.sort_values("excess",ascending=False).head(10).round(1).to_string())
Z.to_csv("out/smoke_zip.csv")
