"""Monthly, resumable: transported EMS calls -> minutes from hospital arrival to incident close (ambulance handover/turnaround proxy).
Saves per-day x zipcode aggregates. usage: ems_handover.py y0 y1"""
import sys, os, requests, pandas as pd, io, time
y0, y1 = int(sys.argv[1]), int(sys.argv[2]); os.makedirs("data/raw/nyc/handover", exist_ok=True)
for y in range(y0, y1+1):
    for m in range(1,13):
        out=f"data/raw/nyc/handover/{y}-{m:02d}.csv"
        if os.path.exists(out): continue
        a=f"{y}-{m:02d}-01T00:00:00"; b=f"{y+(m==12)}-{(m%12)+1:02d}-01T00:00:00"
        frames=[]; off=0
        while True:
            p={"$select":"incident_datetime,first_hosp_arrival_datetime,incident_close_datetime,zipcode,borough,initial_call_type,final_severity_level_code",
               "$where":f"incident_datetime >= '{a}' AND incident_datetime < '{b}' AND first_hosp_arrival_datetime IS NOT NULL","$limit":200000,"$offset":off,"$order":"incident_datetime"}
            for k in range(5):
                try:
                    r=requests.get("https://data.cityofnewyork.us/resource/76xm-jjuj.csv", params=p, timeout=900)
                    if r.ok: break
                except Exception as e: print("err", e, flush=True)
                time.sleep(20*(k+1))
            d=pd.read_csv(io.StringIO(r.text), dtype={"zipcode":str}); frames.append(d)
            if len(d)<200000: break
            off+=200000
        d=pd.concat(frames)
        if d.empty: print("empty", y, m, flush=True); continue
        for c in ["incident_datetime","first_hosp_arrival_datetime","incident_close_datetime"]: d[c]=pd.to_datetime(d[c])
        d["hand_min"]=(d.incident_close_datetime-d.first_hosp_arrival_datetime).dt.total_seconds()/60
        d=d[(d.hand_min>0)&(d.hand_min<480)]
        d["d"]=d.first_hosp_arrival_datetime.dt.floor("D"); d["hr"]=d.first_hosp_arrival_datetime.dt.hour
        g=d.groupby(["d","zipcode","borough"]).hand_min.agg(n="size",mean="mean",median="median",p90=lambda s:s.quantile(.9),over60=lambda s:(s>60).mean()).reset_index()
        g.to_csv(out, index=False); print(y, m, len(d), round(d.hand_min.median(),1), flush=True)
