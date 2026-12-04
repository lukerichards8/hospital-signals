import pandas as pd, numpy as np, glob, json, warnings; warnings.filterwarnings("ignore")
HZ=[137,75,140,244,42,168,174,242,71,82,197,26,181,55]
fr=[]
for f in glob.glob("data/raw/tlc/*_20*.csv"):
    d=pd.read_csv(f, parse_dates=["d"]); d["kind"]=f.split("/")[-1].split("_")[0]; fr.append(d)
T=pd.concat(fr); T=T[(T.d>="2018-01-01")&(T.d<"2026-01-01")]
T["night"]=T.d.dt.hour<6; T["hz"]=T.DOLocationID.isin(HZ)
T["wk"]=T.d.dt.floor("D")+pd.to_timedelta((5-T.d.dt.day_of_week)%7,unit="D"); T["wk"]=T.wk.dt.floor("D")
W=T.groupby(["wk","kind","night","hz"]).n.sum().unstack(["night","hz"]).fillna(0)
W.columns=[f"{'night' if a else 'day'}_{'hosp' if b else 'other'}" for a,b in W.columns]
W["share_night"]=W.night_hosp/(W.night_hosp+W.night_other); W["share_day"]=W.day_hosp/(W.day_hosp+W.day_other)
W=W.reset_index()
nh=pd.DataFrame(json.load(open("data/raw/nhsn_state.json"))); nh=nh[nh.jurisdiction=="NY"]
nh["wk"]=pd.to_datetime(nh.weekendingdate).dt.tz_localize(None).dt.floor("D")
for c in ["totalconfflunewadm","totalconfc19newadm","totalconfrsvnewadm"]: nh[c]=pd.to_numeric(nh[c],errors="coerce")
nh["resp"]=nh[["totalconfflunewadm","totalconfc19newadm","totalconfrsvnewadm"]].sum(1,min_count=1); nh=nh[["wk","resp","totalconfflunewadm"]]
for k in ["fhvhv","yellow","green"]:
    x=W[W.kind==k].merge(nh,on="wk"); x=x[x.wk>="2022-10-01"].sort_values("wk")
    # remove slow trend: compare to 13-week centered rolling mean
    for s in ["share_night","share_day"]: x[s+"_dt"]=x[s]-x[s].rolling(13,center=True,min_periods=5).mean()
    x["lresp"]=np.log(x.resp); x["lresp_dt"]=x.lresp-x.lresp.rolling(13,center=True,min_periods=5).mean()
    out={L: round(x.share_night_dt.corr(x.lresp_dt.shift(-L)),2) for L in [-2,-1,0,1,2]}
    pl={L: round(x.share_day_dt.corr(x.lresp_dt.shift(-L)),2) for L in [-1,0,1]}
    print(k, "n weeks",len(x)," night share vs NY resp admissions (detrended), lead L:",out," | daytime placebo:",pl)
W.to_csv("out/taxi_hospital_weekly.csv",index=False)
