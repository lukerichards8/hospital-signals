import pandas as pd, numpy as np, glob, os, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import Ridge
G="data/raw/gtrends"; TERMS=["flu symptoms","fever","cough","urgent care","tamiflu"]
def read_ts(f):
    d=pd.read_csv(f, skiprows=2); d.columns=["wk"]+[c.split(":")[0] for c in d.columns[1:]]
    d=d.replace("<1",0.5); d["wk"]=pd.to_datetime(d.wk)+pd.Timedelta(days=6)  # Trends week starts Sunday -> week ending Saturday
    return d.set_index("wk").astype(float)
p=pd.read_csv("data/proc/state_panel.csv", parse_dates=["wk"])
ABB={"Alabama":"AL","Alaska":"AK","Arizona":"AZ","Arkansas":"AR","California":"CA","Colorado":"CO","United States":"US"}
nat=p.groupby("wk")[["flu","covid","rsv","ww_flu","ww_covid","ww_rsv"]].agg({"flu":"sum","covid":"sum","rsv":"sum","ww_flu":"mean","ww_covid":"mean","ww_rsv":"mean"}).reset_index(); nat["st"]="US"
panels=[]
for f in glob.glob(f"{G}/resp_*_weekly.csv"):
    name=os.path.basename(f)[5:-11].replace("-"," "); st=ABB.get(name)
    t=np.log1p(read_ts(f)).add_prefix("gt_").reset_index(); t["st"]=st
    base=nat if st=="US" else p[p.st==st][["st","wk","flu","covid","rsv","ww_flu","ww_covid","ww_rsv"]]
    panels.append(base.merge(t,on=["st","wk"]))
D=pd.concat(panels).sort_values(["st","wk"]); D=D[D.wk>="2022-10-01"]
print("units:", D.st.unique().tolist(), "weeks:", D.wk.min().date(), D.wk.max().date())
GT=["gt_"+t for t in TERMS]
# lead/lag: correlation of week-over-week change in log searches vs change in log admissions L weeks later (national)
U=D[D.st=="US"].set_index("wk")
print("\nNational: corr( Δlog search at t , Δlog flu admissions at t+L )")
for t in ["gt_flu symptoms","gt_fever","gt_tamiflu","gt_cough","gt_urgent care"]:
    dy=np.log1p(U.flu).diff(); dx=U[t].diff()
    print(f"{t:18s}", " ".join(f"L{L}:{dx.corr(dy.shift(-L)):+.2f}" for L in range(-2,4)))
# forecast backtest: per target, h=1,2 ; Ridge on lags (+ww) (+trends); expanding window from Oct 2023, refit every 4 wks, each unit separately pooled
res=[]
for tgt,ww in [("flu","ww_flu"),("covid","ww_covid"),("rsv","ww_rsv")]:
    for h in [1,2]:
        out={}
        for name in ["baseline","+wastewater","+google","+wastewater+google"]:
            errs=[]
            for st,g in D.groupby("st"):
                g=g.reset_index(drop=True); y=np.log1p(g[tgt])
                X=pd.DataFrame({"l0":y,"l1":y.shift(1),"l2":y.shift(2),"s":np.sin(2*np.pi*g.wk.dt.day_of_year/365),"c":np.cos(2*np.pi*g.wk.dt.day_of_year/365)})
                if "waste" in name: X["ww"]=np.log1p(g[ww]); X["wwd"]=X.ww.diff()
                if "google" in name:
                    for c in GT: X[c]=g[c]; X[c+"_d"]=g[c].diff()
                Y=y.shift(-h); wks=g.wk
                for i in range(len(g)):
                    if wks[i]<pd.Timestamp("2023-10-01") or (i%4): continue
                    tr=(wks<=wks[i]-pd.Timedelta(weeks=h))&X.notna().all(axis=1)&Y.notna()
                    te=(wks>=wks[i])&(wks<wks[i]+pd.Timedelta(weeks=4))&X.notna().all(axis=1)&Y.notna()
                    if tr.sum()<40 or te.sum()==0: continue
                    mu,sd=X[tr].mean(),X[tr].std().replace(0,1)
                    m=Ridge(alpha=3.0).fit((X[tr]-mu)/sd,Y[tr]); pr=m.predict((X[te]-mu)/sd)
                    errs.append(pd.DataFrame({"st":st,"wk":wks[te],"y":np.expm1(Y[te]),"p":np.expm1(pr)}))
            E=pd.concat(errs); E["ape"]=(E.y-E.p).abs()/E.y.clip(lower=1)
            out[name]=E
        b=out["baseline"]
        for name,E in out.items():
            us=E[E.st=="US"]; sts=E[E.st!="US"]
            res.append((tgt,h,name, (us.y-us.p).abs().mean(), (sts.y-sts.p).abs().mean()))
R=pd.DataFrame(res,columns=["target","h","model","MAE_national","MAE_6states"])
for c in ["MAE_national","MAE_6states"]:
    R[c+"_vs_base%"]=R.groupby(["target","h"])[c].transform(lambda s:(s/s.iloc[0]-1)*100).round(1)
print(R.round(1).to_string()); R.to_csv("out/trends_resp_results.csv",index=False)
