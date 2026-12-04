# Same backtest as total_volume.py, but at prediction time weather comes from the forecast issued h days earlier
import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor
exec(open("scripts/total_volume.py").read().split("res=[]")[0])  # reuse data loading + calfeat
j=json.load(open("data/raw/weather_nyc_prevruns.json")); H=pd.DataFrame(j["hourly"]); H.index=pd.to_datetime(H.pop("time"))
FC={}
for L in [1,3,7]:
    g=H.resample("D"); FC[L]=pd.DataFrame({"tmax":g[f"temperature_2m_previous_day{L}"].max(),"tmin":g[f"temperature_2m_previous_day{L}"].min(),
        "feels":g[f"apparent_temperature_previous_day{L}"].max(),"snow":g[f"snowfall_previous_day{L}"].sum(min_count=1),"rain":g[f"precipitation_previous_day{L}"].sum(min_count=1)})
res=[]
for tgt in ["total","resp","inj"]:
    y=D[tgt]
    for h in [1,3,7]:
        idx=D.index; T=idx+pd.Timedelta(days=h)
        base=pd.DataFrame(index=idx)
        for L in range(7): base[f"l{L}"]=y.shift(L)
        base["l7"]=y.shift(7); base["ma28"]=y.rolling(28).mean()
        C=calfeat(pd.DatetimeIndex(T)); C.index=idx
        Wa=pd.DataFrame({"tmax":D.temperature_2m_max.shift(-h),"tmin":D.temperature_2m_min.shift(-h),"feels":D.apparent_temperature_max.shift(-h),
                         "snow":D.snowfall_sum.shift(-h),"rain":D.precipitation_sum.shift(-h)},index=idx)
        f=FC[h].reindex(T); f.index=idx; Wf=Wa.copy(); ok=f.tmax.notna(); Wf.loc[ok]=f.loc[ok,Wa.columns].values
        Y=y.shift(-h); covid=(idx>="2020-03-01")&(idx<"2021-07-01")
        sets={"history only":(base,base),"+calendar":(base.join(C),base.join(C)),
              "+weather (perfect)":(base.join(C).join(Wa),base.join(C).join(Wa)),"+weather (real forecast)":(base.join(C).join(Wa),base.join(C).join(Wf))}
        for name,(Xtr,Xte) in sets.items():
            P=[]
            for start in pd.date_range("2023-01-01","2026-09-01",freq="MS"):
                tr=(idx<=start-pd.Timedelta(days=h+1))&~covid&Y.notna(); te=(idx>=start)&(idx<start+pd.offsets.MonthBegin(1))&Y.notna()&Xte.l0.notna()
                if te.sum()==0: continue
                m=HistGradientBoostingRegressor(max_iter=400,learning_rate=0.05,max_leaf_nodes=31,random_state=0).fit(Xtr[tr],Y[tr])
                P.append(pd.Series(m.predict(Xte[te]),index=idx[te]))
            P=pd.concat(P); e=(P-Y[P.index]).abs(); res.append((tgt,h,name,e.mean(),(e/Y[P.index]).mean()*100))
        print(res[-4:],flush=True)
R=pd.DataFrame(res,columns=["target","h_days","model","MAE","MAPE%"])
R["vs_history_%"]=R.groupby(["target","h_days"]).MAE.transform(lambda s:(s/s.iloc[0]-1)*100)
print(R.round(1).to_string()); R.to_csv("out/total_volume_fcst_results.csv",index=False)
