import pandas as pd, numpy as np, warnings, json, sys; warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor
p=pd.read_csv("data/proc/state_panel.csv", parse_dates=["wk"])
p=p[p.wk>="2022-10-01"].copy()
TARGETS={"flu":("ww_flu","wiki_Influenza"),"covid":("ww_covid","wiki_COVID-19"),"rsv":("ww_rsv","wiki_Respiratory_syncytial_virus")}
results=[]; preds_all=[]
for tgt,(wwc,wkc) in TARGETS.items():
    d=p.copy(); d["y"]=np.log1p(d[tgt])
    g=d.groupby("st")
    F=pd.DataFrame(index=d.index)
    for L in range(3): F[f"y_l{L}"]=g.y.shift(L)
    F["doy_s"]=np.sin(2*np.pi*d.wk.dt.day_of_year/365); F["doy_c"]=np.cos(2*np.pi*d.wk.dt.day_of_year/365)
    F["st_code"]=d.st.astype("category").cat.codes
    WW=pd.DataFrame({"ww":np.log1p(d[wwc]), "ww_l1":np.log1p(g[wwc].shift(1)), "ww_d":np.log1p(d[wwc])-np.log1p(g[wwc].shift(1))}, index=d.index)
    WK=pd.DataFrame({"wk0":d[wkc], "wk_d":d[wkc]-g[wkc].shift(1), "fever":d.wiki_Fever, "cough_d":d.wiki_Cough-g.wiki_Cough.shift(1)}, index=d.index)
    WE=pd.DataFrame({"temp":d.temp, "ah":d.ah, "ah_l1":g.ah.shift(1)}, index=d.index)
    WE=WE.loc[:, WE.notna().any()]
    sets={"baseline":F, "+wastewater":F.join(WW), "+wikipedia":F.join(WK), "+all":F.join(WW).join(WK).join(WE)}
    if WE.shape[1]: sets["+weather"]=F.join(WE)
    for h in [1,2]:
        y=g.y.shift(-h)
        test_wks=sorted(d.wk[(d.wk>="2023-10-01")].unique())
        for name,X in sets.items():
            errs=[]; 
            for i in range(0,len(test_wks),4):  # refit every 4 weeks, expanding window
                t0=test_wks[i]; blk=test_wks[i:i+4]
                tr=(d.wk<=t0-pd.Timedelta(weeks=h))&y.notna()&X.y_l0.notna()  # only targets known at t0
                te=d.wk.isin(blk)&y.notna()&X.y_l0.notna()
                if te.sum()==0 or tr.sum()<500: continue
                m=HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, l2_regularization=1.0, random_state=0, categorical_features=[X.columns.get_loc("st_code")])
                m.fit(X[tr], y[tr]); pr=m.predict(X[te])
                e=pd.DataFrame({"st":d.st[te],"wk":d.wk[te],"y":np.expm1(y[te]),"p":np.expm1(pr)})
                errs.append(e)
            E=pd.concat(errs); E["model"]=name; E["tgt"]=tgt; E["h"]=h; preds_all.append(E)
            mae=(E.y-E.p).abs().mean(); results.append((tgt,h,name,mae,len(E)))
    # persistence (naive) baseline
R=pd.DataFrame(results, columns=["target","h","model","MAE","n"])
R["vs_baseline_%"]=R.groupby(["target","h"]).MAE.transform(lambda s: (s/s[R.loc[s.index,"model"]=="baseline"].values[0]-1)*100).round(1)
print(R.round(2).to_string())
pd.concat(preds_all).to_csv("out/state_forecast_preds.csv", index=False); R.to_csv("out/state_forecast_results.csv", index=False)
