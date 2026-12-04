# Utah: which Google search terms improve next-week / 2-week forecasts of hospital load, by illness?
# Targets: NHSN weekly admissions (flu/covid/rsv), total inpatient beds occupied; Utah DHHS % ED visits (flu/covid/rsv).
# Walk-forward ridge on log target; baseline = target lags + season; add one search term (state or SLC metro) at a time.
import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import Ridge
P="data/proc/utah/"
n=pd.read_csv(P+"nhsn_hrd_ut_weekly.csv",parse_dates=["week_end"]).pivot_table(index="week_end",columns="target",values="value")
rep=n.get("numinptbedshosprep")
ok=rep>=0.8*rep.median() if rep is not None else pd.Series(True,index=n.index)
T={"flu_adm":n.totalconfflunewadm,"covid_adm":n.totalconfc19newadm,"rsv_adm":n.totalconfrsvnewadm,"beds_occ":n.numinptbedsocc,"icu_occ":n.numicubedsocc}
T={k:v.where(ok) for k,v in T.items()}
e=pd.read_csv(P+"utah_dhhs_ed_daily.csv",parse_dates=["week_end"]); e=e[(e.geo=="UT")&e.target.isin(["pct_ed_visits_covid_7dayavg","pct_ed_visits_influenza_7dayavg","pct_ed_visits_rsv_7dayavg"])]
e=e.pivot_table(index="week_end",columns="target",values="value").resample("W-SAT").mean()
T.update({"ed_flu_pct":e.pct_ed_visits_influenza_7dayavg,"ed_covid_pct":e.pct_ed_visits_covid_7dayavg,"ed_rsv_pct":e.pct_ed_visits_rsv_7dayavg})
g=pd.read_csv(P+"gtrends_ut.csv",parse_dates=["week_end"]); g=g[g.window.str.startswith("2021-11")]
G=g.pivot_table(index="week_end",columns=["geo","term"],values="value"); G.columns=[f"{a.replace('US-UT-770','slc').replace('US-UT','ut')}:{b}" for a,b in G.columns]
idx=pd.date_range("2021-11-06","2026-11-28",freq="W-SAT")
def run(y,feat,h):
    y=np.log1p(y.reindex(idx)); X=pd.DataFrame({f"y{L}":y.shift(L+1) for L in range(3)},index=idx)  # target known with 1-wk reporting lag
    w=idx.isocalendar().week.astype(int).values; X["s"]=np.sin(2*np.pi*w/52.18); X["c"]=np.cos(2*np.pi*w/52.18)
    if feat is not None:
        f=np.log1p(G[feat].reindex(idx)); X["f0"]=f; X["f1"]=f.shift(1)
    Y=y.shift(-h); good=X.notna().all(axis=1)&Y.notna(); P_=[]
    for t in idx[idx>="2023-10-07"]:
        if not good[t]: continue
        tr=good&(idx<=t-pd.Timedelta(weeks=h))
        if tr.sum()<40: continue
        r=Ridge(1.0).fit(X[tr],Y[tr]); P_.append((np.expm1(r.predict(X.loc[[t]])[0]),np.expm1(Y[t])))
    P_=np.array(P_); return np.abs(P_[:,0]-P_[:,1]).mean(),len(P_)
rows=[]
for tn,y in T.items():
    for h in [1,2]:
        b,nn=run(y,None,h)
        for f in G.columns:
            e_,_=run(y,f,h); rows.append((tn,h,f,round((e_/b-1)*100,1),nn))
R=pd.DataFrame(rows,columns=["target","h","term","vs_base_%","n_weeks"])
R.to_csv("out/utah/search_test.csv",index=False)
for tn in T:
    s=R[R.target==tn].pivot(index="term",columns="h",values="vs_base_%"); s["avg"]=s.mean(axis=1)
    print(f"\n== {tn} (n={R[R.target==tn].n_weeks.iloc[0]} test weeks) best 6 terms, % change in error vs baseline (h=1,2 weeks)"); print(s.sort_values("avg").head(6).to_string())
