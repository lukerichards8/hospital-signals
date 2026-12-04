import pandas as pd, numpy as np, glob, os, warnings, runpy; warnings.filterwarnings("ignore")
from sklearn.linear_model import Ridge
ns=runpy.run_path("scripts/trends_resp.py", run_name="lib") if False else None
G="data/raw/gtrends"; TERMS=["flu symptoms","fever","cough","urgent care","tamiflu"]
def read_ts(f):
    d=pd.read_csv(f, skiprows=2); d.columns=["wk"]+[c.split(":")[0] for c in d.columns[1:]]
    d=d.replace("<1",0.5); d["wk"]=pd.to_datetime(d.wk)+pd.Timedelta(days=6); return d.set_index("wk").astype(float)
p=pd.read_csv("data/proc/state_panel.csv", parse_dates=["wk"])
exec(open("scripts/build_state_panel.py").read().split("\n")[1]); ABB=ABBR
panels=[]
for f in glob.glob(f"{G}/resp_*_weekly.csv"):
    st=ABB.get(os.path.basename(f)[5:-11].replace("-"," "))
    if not st: continue
    t=np.log1p(read_ts(f)).add_prefix("gt_").reset_index(); t["st"]=st
    panels.append(p[p.st==st][["st","wk","flu","covid","rsv","ww_flu","ww_covid","ww_rsv"]].merge(t,on=["st","wk"]))
D=pd.concat(panels).sort_values(["st","wk"]).reset_index(drop=True); D=D[D.wk>="2022-10-01"].reset_index(drop=True)
g=D.groupby("st")
rows=[]
for tgt,ww in [("flu","ww_flu"),("covid","ww_covid"),("rsv","ww_rsv")]:
    y=np.log1p(D[tgt]); D["_y"]=y
    base=pd.DataFrame({"l0":y,"l1":g._y.shift(1),"l2":g._y.shift(2),"s":np.sin(2*np.pi*D.wk.dt.day_of_year/365),"c":np.cos(2*np.pi*D.wk.dt.day_of_year/365)})
    base=base.join(pd.get_dummies(D.st,prefix="st",dtype=float))
    variants={"baseline":base,"+wastewater":base.assign(ww=np.log1p(D[ww]),wwd=np.log1p(D[ww])-np.log1p(g[ww].shift(1)))}
    for t in TERMS:
        c="gt_"+t; variants["+"+t]=base.assign(x=D[c],xd=D[c]-g[c].shift(1))
    gtx=lambda X,ts: X.assign(**{f"x_{i}":D["gt_"+t] for i,t in enumerate(ts)}, **{f"xd_{i}":D["gt_"+t]-g["gt_"+t].shift(1) for i,t in enumerate(ts)})
    variants["+tamiflu+urgent care"]=gtx(base,["tamiflu","urgent care"])
    variants["+all 5 searches"]=gtx(base,TERMS)
    variants["+wastewater+tamiflu+urgent care"]=gtx(variants["+wastewater"],["tamiflu","urgent care"])
    for h in [1,2]:
        Y=g._y.shift(-h); wks=sorted(D.wk[D.wk>="2023-10-01"].unique()); base_mae=None
        for name,X in variants.items():
            errs=[]
            for i in range(0,len(wks),4):
                ok=X.notna().all(axis=1)&Y.notna()
                tr=ok&(D.wk<=wks[i]-pd.Timedelta(weeks=h)); te=ok&D.wk.isin(wks[i:i+4])
                if tr.sum()<100 or te.sum()==0: continue
                mu,sd=X[tr].mean(),X[tr].std().replace(0,1)
                pr=Ridge(alpha=3.0).fit((X[tr]-mu)/sd,Y[tr]).predict((X[te]-mu)/sd)
                errs.append(pd.DataFrame({"e":np.abs(np.expm1(pr)-np.expm1(Y[te])),"y":np.expm1(Y[te]),"st":D.st[te],"wk":D.wk[te]}))
            E=pd.concat(errs); mae=E.e.mean()
            thr=E.groupby("st").y.transform(lambda v:v.quantile(0.75)); pk=E[E.y>=thr].e.mean()
            if name=="baseline": base_mae,base_pk=mae,pk
            rows.append((tgt,h,name,round(mae,1),round((mae/base_mae-1)*100,1),round((pk/base_pk-1)*100,1),E.st.nunique(),len(E)))
            if tgt=="flu" and h==1: E.assign(model=name).to_csv(f"out/flu_h1_{name.replace(' ','_').replace('+','p')}.csv",index=False)
R=pd.DataFrame(rows,columns=["target","h","model","MAE","vs_base%","peak_vs_base%","states","n"]); print(R.to_string()); R.to_csv("out/trends_resp_pooled.csv",index=False)
