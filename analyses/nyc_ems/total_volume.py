import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor
from pandas.tseries.holiday import USFederalHolidayCalendar
t=pd.read_csv("data/raw/nyc/ems_daily_type.csv", parse_dates=["d"])
RESP=["ASTHMB","DIFFBR","RESPIR","DIFFFC","CDBRFC"]; HEAT=["HEAT"]
D=t.groupby("d").n.sum().rename("total").to_frame()
D["resp"]=t[t.initial_call_type.isin(RESP)].groupby("d").n.sum()
D["inj"]=t[t.initial_call_type.isin(["INJURY","INJMAJ","INJMIN","MVAINJ","PEDSTR"])].groupby("d").n.sum()
D=D["2016-01-01":"2026-09-30"].asfreq("D").fillna(0)
w=pd.DataFrame(json.load(open("data/raw/weather_nyc.json"))["daily"]); w.index=pd.to_datetime(w.pop("time")); D=D.join(w)
pm=pd.read_csv("data/raw/epa/nyc_daily_pm25.csv", parse_dates=["Date Local"]).groupby("Date Local")["Arithmetic Mean"].mean().rename("pm25"); D=D.join(pm)
# weekly respiratory signals (known with 1-week reporting delay): NY admissions, NY tamiflu searches
b=pd.read_csv("data/raw/nhsn_ny_beds.csv", parse_dates=["weekendingdate"]); b["wk"]=b.weekendingdate.dt.tz_localize(None).dt.floor("D")
b["adm"]=b[["totalconfflunewadm","totalconfc19newadm","totalconfrsvnewadm"]].sum(1,min_count=1)
g=pd.read_csv("data/raw/gtrends/resp_New-York_weekly.csv", skiprows=2); g.columns=["wk"]+[c.split(":")[0] for c in g.columns[1:]]
g=g.replace("<1",0.5); g["wk"]=pd.to_datetime(g.wk)+pd.Timedelta(days=6)
R=b[["wk","adm"]].merge(g[["wk","tamiflu","urgent care","flu symptoms"]],on="wk",how="outer").set_index("wk").sort_index().astype(float)
R=R.shift(1)  # use last week's values only (reporting delay)
R=R.reindex(D.index, method="ffill"); D=D.join(R)
cal=USFederalHolidayCalendar().holidays("2015-01-01","2027-12-31")
def calfeat(idx):
    s=pd.Series(idx, index=idx); f=pd.DataFrame(index=idx)
    f["dow"]=idx.dayofweek; f["doy"]=idx.dayofyear; f["hol"]=idx.isin(cal).astype(int)
    f["jul4"]=((idx.month==7)&(idx.day.isin([4,5]))).astype(int); f["nye"]=(((idx.month==12)&(idx.day==31))|((idx.month==1)&(idx.day==1))).astype(int)
    f["xmas"]=((idx.month==12)&(idx.day.isin([24,25,26]))).astype(int); f["halloween"]=((idx.month==10)&(idx.day==31)).astype(int)
    dst=[d for d in pd.date_range("2015-03-01","2027-03-31") if d.month==3 and d.dayofweek==6 and 8<=d.day<=14]
    f["dst_mon"]=idx.isin([d+pd.Timedelta(days=1) for d in dst]).astype(int)
    return f
res=[]; preds={}
for tgt in ["total","resp","inj"]:
    y=D[tgt]
    for h in [1,3,7]:
        idx=D.index; T=idx+pd.Timedelta(days=h)  # target date
        base=pd.DataFrame(index=idx)
        for L in range(7): base[f"l{L}"]=y.shift(L)
        base["l13"]=y.shift(13-h+h) if False else y.shift(7)  # same weekday last week (relative to t)
        base["ma28"]=y.rolling(28).mean()
        C=calfeat(pd.DatetimeIndex(T)); C.index=idx
        W=pd.DataFrame({"tmax":D.temperature_2m_max.shift(-h),"tmin":D.temperature_2m_min.shift(-h),"feels":D.apparent_temperature_max.shift(-h),
                        "snow":D.snowfall_sum.shift(-h),"rain":D.precipitation_sum.shift(-h),"snow_prev":D.snowfall_sum.shift(-h+1)},index=idx)
        A=pd.DataFrame({"pm":D.pm25.shift(-h),"pm_now":D.pm25},index=idx)
        S=pd.DataFrame({"adm":np.log1p(D.adm),"tamiflu":D.tamiflu,"urgent":D["urgent care"]},index=idx)
        sets={"history only":base,"+calendar":base.join(C),"+calendar+weather":base.join(C).join(W),"+calendar+weather+air":base.join(C).join(W).join(A),
              "+all (incl. resp. signals)":base.join(C).join(W).join(A).join(S)}
        Y=y.shift(-h); covid=(idx>="2020-03-01")&(idx<"2021-07-01")
        for name,X in sets.items():
            P=[]
            for start in pd.date_range("2023-01-01","2026-09-01",freq="MS"):
                tr=(idx<=start-pd.Timedelta(days=h+1))&~covid&Y.notna(); te=(idx>=start)&(idx<start+pd.offsets.MonthBegin(1))&Y.notna()&X.l0.notna()
                if te.sum()==0: continue
                m=HistGradientBoostingRegressor(max_iter=400,learning_rate=0.05,max_leaf_nodes=31,random_state=0).fit(X[tr],Y[tr])
                P.append(pd.Series(m.predict(X[te]),index=idx[te]))
            P=pd.concat(P); e=(P-Y[P.index]).abs()
            res.append((tgt,h,name,e.mean(),(e/Y[P.index]).mean()*100)); preds[(tgt,h,name)]=P
R=pd.DataFrame(res,columns=["target","h_days","model","MAE","MAPE%"])
R["vs_history_%"]=R.groupby(["target","h_days"]).MAE.transform(lambda s:(s/s.iloc[0]-1)*100)
print(R.round(1).to_string()); R.to_csv("out/total_volume_results.csv",index=False)
pd.DataFrame({f"{k[0]}|{k[1]}|{k[2]}":v for k,v in preds.items()}).to_csv("out/total_volume_preds.csv")
print("\nmean daily volumes 2023-2026:", D["2023":][["total","resp","inj"]].mean().round(0).to_dict())
