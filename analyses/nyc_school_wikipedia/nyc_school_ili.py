import pandas as pd, numpy as np, json, glob, sys
from sklearn.linear_model import Ridge
# --- school absence, citywide daily
fr=[]
for f in glob.glob("data/raw/nycatt_*.csv"):
    d=pd.read_csv(f, dtype=str)
    d["date"]=pd.to_datetime(d["date"], format="mixed")
    d["enr"]=d.enr.astype(float); d["abs"]=d["abs"].astype(float); fr.append(d)
a=pd.concat(fr).groupby("date")[["enr","abs"]].max().reset_index()
a=a[(a.enr>800000)&(a.date<"2020-03-14")]
a["rate"]=a["abs"]/a.enr
a["sy"]=np.where(a.date.dt.month>=8, a.date.dt.year, a.date.dt.year-1)
a["dow"]=a.date.dt.dayofweek
# remove school-year level + day-of-week effect
a["resid"]=a.rate - a.groupby("sy").rate.transform("median")
a["resid"]=a.resid - a.groupby("dow").resid.transform("median")
# epiweek: week ending Saturday
a["wk"]=a.date + pd.to_timedelta((5-a.date.dt.dayofweek)%7, unit="D")
w=a.groupby("wk").agg(absn=("resid","median"), ndays=("resid","size")).reset_index()
# --- ILINet NYC
ili=pd.DataFrame(json.load(open("data/raw/ilinet_nyc.json"))["epidata"])
ili["wk"]=ili.epiweek.astype(str).apply(lambda s: pd.Timestamp.fromisocalendar(int(s[:4]), int(s[4:]), 1) if False else None)
# convert MMWR epiweek -> week ending Saturday via Delphi convention
def ew_end(ew):
    y,wk=divmod(int(ew),100)
    jan4=pd.Timestamp(y,1,4); start=jan4 - pd.Timedelta(days=(jan4.dayofweek+1)%7)  # Sunday of week containing Jan4
    return start + pd.Timedelta(weeks=wk-1, days=6)
ili["wk"]=ili.epiweek.apply(ew_end)
ili=ili[["wk","ili"]].sort_values("wk")
m=ili.merge(w, on="wk", how="left")
m=m[(m.wk>="2010-10-01")&(m.wk<"2020-03-14")].reset_index(drop=True)
m.to_csv("data/proc/nyc_school_ili.csv", index=False)
# --- lead/lag correlation on school weeks with >=3 days, using week-over-week changes to kill trend
s=m.dropna(subset=["absn"]).copy()
print("school weeks:", len(s), s.wk.min().date(), s.wk.max().date())
res=[]
for L in range(-4,5):
    x=m.absn; y=m.ili.shift(-L)  # absence at t vs ILI at t+L
    ok=x.notna()&y.notna()&(m.ndays>=3)
    res.append((L, np.corrcoef(x[ok], y[ok])[0,1], np.corrcoef(x[ok].values, np.log(y[ok]).values)[0,1]))
print("lag(weeks absence leads ILI)  corr  corr_logILI"); [print(r) for r in res]
# --- forecasting: predict log ILI at t+h from info at t. Leave-one-season-out rolling origin.
m["lili"]=np.log(m.ili)
m["season"]=np.where(m.wk.dt.month>=8, m.wk.dt.year, m.wk.dt.year-1)
m["absn_f"]=m.absn.fillna(0); m["inschool"]=m.absn.notna().astype(int)
for h in [1,2,3]:
    X=pd.DataFrame({"l0":m.lili,"l1":m.lili.shift(1),"l2":m.lili.shift(2),"wk_sin":np.sin(2*np.pi*m.wk.dt.dayofyear/365),"wk_cos":np.cos(2*np.pi*m.wk.dt.dayofyear/365)})
    Xs=X.assign(ab=m.absn_f*100, ab1=m.absn_f.shift(1)*100, ins=m.inschool)
    y=m.lili.shift(-h)
    out={"base":[],"school":[]}
    for sea in range(2013,2019):  # test seasons
        tr=(m.season<sea); te=(m.season==sea)
        for name,XX in [("base",X),("school",Xs)]:
            ok=XX.notna().all(1)&y.notna()
            mdl=Ridge(alpha=1.0).fit(XX[tr&ok], y[tr&ok])
            p=mdl.predict(XX[te&ok]); out[name]+=list(np.abs(np.exp(p)-np.exp(y[te&ok])))
    b,s_=np.mean(out["base"]),np.mean(out["school"])
    print(f"h={h}: MAE ILI%% baseline={b:.3f} +school={s_:.3f}  change={(s_-b)/b*100:+.1f}%")
