import pandas as pd, numpy as np, glob, json, warnings; warnings.filterwarnings("ignore")
H=pd.concat([pd.read_csv(f, dtype={"zipcode":str}, parse_dates=["d"]) for f in sorted(glob.glob("data/raw/nyc/handover/*.csv"))])
H=H.reset_index(drop=True); H["tot"]=H["mean"]*H.n; H["o60n"]=H.over60*H.n
# citywide daily: n-weighted mean, and share >60 min
C=H.groupby("d").agg(n=("n","sum"),tot=("tot","sum"),o60n=("o60n","sum")); C["over60"]=C.o60n/C.n
C["mean_min"]=C.tot/C.n
C["wk"]=C.index+pd.to_timedelta((5-C.index.day_of_week)%7,unit="D")
Wk=C.groupby("wk").agg(n=("n","sum"),tot=("tot","sum"),over60=("over60","mean")); Wk["mean_min"]=Wk.tot/Wk.n
print("Yearly mean handover minutes:", C.groupby(C.index.year).apply(lambda g:g.tot.sum()/g.n.sum()).round(1).to_dict())
print("Share of transports >60 min by year:", C.groupby(C.index.year).over60.mean().round(3).to_dict())
# validate vs NY inpatient occupancy (NHSN)
b=pd.read_csv("data/raw/nhsn_ny_beds.csv", parse_dates=["weekendingdate"]); b["wk"]=b.weekendingdate.dt.tz_localize(None).dt.floor("D")
b["occ"]=b.numinptbedsocc/b.numinptbeds; b["icu"]=b.numicubedsocc/b.numicubeds
b["resp"]=b[["totalconfflunewadm","totalconfc19newadm","totalconfrsvnewadm"]].sum(1,min_count=1)
M=Wk.reset_index().merge(b[["wk","occ","icu","resp","numinptbedsocc"]],on="wk").dropna(subset=["occ"])
M=M[M.n>3000]
print("\nweeks matched:",len(M), M.wk.min().date(), M.wk.max().date())
print("corr(weekly handover mean, NY inpatient occupancy %):", round(M.mean_min.corr(M.occ),2), " Spearman:", round(M.mean_min.corr(M.occ,method='spearman'),2))
print("corr(handover, NY resp admissions):", round(M.mean_min.corr(np.log(M.resp)),2))
# detrended (13-wk) version to remove slow drift
for c in ["mean_min","occ"]: M[c+"_dt"]=M[c]-M[c].rolling(13,center=True,min_periods=5).mean()
print("detrended corr, lead L weeks (handover at t vs occupancy at t+L):", {L: round(M.mean_min_dt.corr(M.occ_dt.shift(-L)),2) for L in [-2,-1,0,1,2]})
# by borough, latest year vs 2016
B=H.groupby([H.d.dt.year.rename("yr"),"borough"]).apply(lambda g:g.tot.sum()/g.n.sum()).unstack(); print("\nby borough (mean min):\n", B.round(1).to_string())
# peaks: worst weeks
print("\nworst 8 weeks:\n", Wk[Wk.n>3000].sort_values("mean_min",ascending=False).head(8)[["mean_min","over60","n"]].round(2).to_string())
Wk.to_csv("out/handover_weekly.csv"); C.to_csv("out/handover_daily.csv")
