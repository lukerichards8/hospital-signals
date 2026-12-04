# Utah: does weather help predict next week's total inpatient beds occupied (NHSN, weekly)?
import pandas as pd, numpy as np, json
from sklearn.linear_model import Ridge
b=pd.read_csv("data/raw/nhsn_ut.csv",parse_dates=["weekendingdate"]); b["wk"]=b.weekendingdate.dt.tz_localize(None).dt.floor("D"); b=b.set_index("wk").sort_index()
print("weeks:",len(b),b.index.min().date(),"→",b.index.max().date(),"| reported beds occupied, mean",round(b.numinptbedsocc.mean()))
print(b.numinptbedsocc.notna().groupby(b.index.year).mean().round(2).to_dict())
w=pd.DataFrame(json.load(open("data/raw/weather_slc.json"))["daily"]); w.index=pd.to_datetime(w.pop("time"))
W=w.resample("W-SAT").agg({"temperature_2m_max":"mean","temperature_2m_min":"mean","apparent_temperature_max":"max","precipitation_sum":"sum","snowfall_sum":"sum"})
W["cold_days"]=(w.temperature_2m_min<-10).resample("W-SAT").sum(); W["hot_days"]=(w.apparent_temperature_max>35).resample("W-SAT").sum()
d=b.join(W,how="left"); d=d[d.numinptbedsocc.notna()]
d=d[d.index>="2021-01-01"]
y=d.numinptbedsocc
# capacity (staffed beds) changes with reporting; model occupancy rate to avoid reporting-count artifacts
d["occ"]=d.numinptbedsocc/d.numinptbeds; y=d.occ*100
def run(extra,h=1):
    X=pd.DataFrame({f"y{L}":y.shift(L) for L in range(3)}); X["woy_s"]=np.sin(2*np.pi*d.index.isocalendar().week.astype(int)/52.18); X["woy_c"]=np.cos(2*np.pi*d.index.isocalendar().week.astype(int)/52.18)
    for c in extra: X[c]=d[c].shift(-h)   # weather of the target week (forecastable ~1 wk ahead)
    Y=y.shift(-h); ok=X.notna().all(axis=1)&Y.notna(); P=[]
    for t in d.index[d.index>="2023-07-01"]:
        if not ok[t]: continue
        tr=ok&(d.index<=t-pd.Timedelta(weeks=h)); r=Ridge(1.0).fit(X[tr],Y[tr]); P.append((r.predict(X.loc[[t]])[0],Y[t]))
    P=np.array(P); return np.abs(P[:,0]-P[:,1]).mean(), len(P)
base,n=run([]); print(f"\nUtah occupancy % next week: baseline MAE {base:.2f} pts over {n} weeks")
for name,c in {"+temperature":["temperature_2m_max","temperature_2m_min"],"+snow/precip":["snowfall_sum","precipitation_sum"],"+extreme days":["cold_days","hot_days"],
               "+all weather":["temperature_2m_max","temperature_2m_min","snowfall_sum","precipitation_sum","cold_days","hot_days"]}.items():
    e,_=run(c); print(f"{name:15s} MAE {e:.2f}  ({(e/base-1)*100:+.1f}%)")
