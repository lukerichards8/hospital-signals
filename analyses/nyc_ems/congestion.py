import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
import statsmodels.formula.api as smf
d=pd.read_csv("data/raw/nyc/ems_daily_zip_injury.csv", dtype={"zipcode":str}, parse_dates=["d"]).dropna(subset=["zipcode"]); d["zipcode"]=d.zipcode.str.replace(".0","",regex=False)
# Congestion Relief Zone (Manhattan south of 60th St) - ZIPs fully/mostly inside
CRZ={"10001","10002","10003","10004","10005","10006","10007","10009","10010","10011","10012","10013","10014","10016","10017","10018","10036","10038","10280","10282","10022","10019"}
MAN={z for z in d.zipcode.unique() if z.startswith("100") or z.startswith("101") or z.startswith("102")}
d["zone"]=np.where(d.zipcode.isin(CRZ),"CRZ",np.where(d.zipcode.isin(MAN),"Manhattan north","Outer boroughs"))
d["grp"]=d.initial_call_type.map({"MVAINJ":"traffic","PEDSTR":"traffic","MVA":"traffic","ASTHMB":"breathing","DIFFBR":"breathing"}).fillna("other injury")
d["post"]=(d.d>="2025-01-05").astype(int)
# compare same calendar window: Jan 5 - Sep 30, 2024 vs 2025 (and 2023 placebo)
d["doy"]=d.d.dt.dayofyear; w=d[(d.doy>=5)&(d.doy<=273)]
t=w.groupby([w.d.dt.year.rename("yr"),"zone","grp"]).n.sum().unstack("yr")
t["chg_24_to_25_%"]=(t[2025]/t[2024]-1)*100; t["chg_23_to_24_%"]=(t[2024]/t[2023]-1)*100
print(t.round(1).to_string())
# DiD on daily counts: CRZ vs outer boroughs, traffic calls, 2024 vs 2025 window
for g in ["traffic","breathing","other injury"]:
    x=w[w.grp==g].groupby(["d","zone"]).n.sum().reset_index(); x=x[x.zone!="Manhattan north"]; x=x[x.d.dt.year.isin([2024,2025])]
    x["crz"]=(x.zone=="CRZ").astype(int); x["post"]=(x.d.dt.year==2025).astype(int); x["dow"]=x.d.dt.dayofweek; x["m"]=x.d.dt.month
    m=smf.glm("n ~ crz*post + C(dow) + C(m)", data=x, family=__import__("statsmodels.api").api.families.Poisson()).fit(cov_type="HC1")
    b=m.params["crz:post"]; lo,hi=m.conf_int().loc["crz:post"]
    print(f"DiD {g}: CRZ relative change {np.expm1(b)*100:+.1f}% (95% CI {np.expm1(lo)*100:+.1f} to {np.expm1(hi)*100:+.1f})")
