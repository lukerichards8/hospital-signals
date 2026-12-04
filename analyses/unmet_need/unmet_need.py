import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.inspection import permutation_importance
pl=pd.read_csv("data/raw/places_county.csv", dtype={"countyfips":str})
pl["fips"]=pl.countyfips.str.zfill(5)
c=pd.read_csv("data/raw/chr_2025.csv", skiprows=[1], dtype={"5-digit FIPS Code":str}, low_memory=False)
c["fips"]=c["5-digit FIPS Code"].str.zfill(5)
cols={"Preventable Hospital Stays raw value":"prev_stays","Primary Care Physicians raw value":"pcp","Mental Health Providers raw value":"mhp","Dentists raw value":"dent","Broadband Access raw value":"broadband","Long Commute - Driving Alone raw value":"long_commute","% Rural raw value":"rural","% 65 and Older raw value":"age65","Median Household Income raw value":"income","Unemployment raw value":"unemp","Flu Vaccinations raw value":"fluvax","Other Primary Care Providers raw value":"other_pcp"}
c=c[["fips","State Abbreviation","Name"]+list(cols)].rename(columns=cols)
for k in cols.values(): c[k]=pd.to_numeric(c[k], errors="coerce")
d=pl.merge(c, on="fips")
d=d[d.fips.str[2:]!="000"]
need=["diabetes_crudeprev","chd_crudeprev","copd_crudeprev","obesity_crudeprev","depression_crudeprev","stroke_crudeprev","bphigh_crudeprev","age65"]
odd=["lacktrpt_crudeprev","shututility_crudeprev","loneliness_crudeprev","foodinsecu_crudeprev","housinsecu_crudeprev","access2_crudeprev","broadband","long_commute","rural","income","unemp"]
supply=["pcp","other_pcp","mhp","dent"]
use=["checkup_crudeprev","dental_crudeprev","fluvax"]
d=d.dropna(subset=["prev_stays"]).copy(); y=np.log(d.prev_stays)
print("counties:", len(d))
kf=KFold(5, shuffle=True, random_state=0); out={}
sets={"A: disease burden only":need, "B: + provider supply":need+supply, "C: + social/odd signals":need+supply+odd, "D: + care use (checkups, flu shots)":need+supply+odd+use}
for k,f in sets.items():
    m=HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=15, random_state=0)
    p=cross_val_predict(m, d[f], y, cv=kf); r2=1-((y-p)**2).sum()/((y-y.mean())**2).sum()
    out[k]=r2; print(f"{k}: CV R2={r2:.3f}")
# permutation importance on full model C
f=need+supply+odd
m=HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=15, random_state=0)
from sklearn.model_selection import train_test_split
Xtr,Xte,ytr,yte=train_test_split(d[f],y,test_size=0.3,random_state=1); m.fit(Xtr,ytr)
pi=permutation_importance(m,Xte,yte,n_repeats=10,random_state=0)
imp=pd.Series(pi.importances_mean,index=f).sort_values(ascending=False); print(imp.round(4).head(12).to_string())
# overlooked counties: actual prev stays >> predicted from disease burden; and low supply
mA=HistGradientBoostingRegressor(max_iter=400, learning_rate=0.05, max_leaf_nodes=15, random_state=0)
d["pred_need"]=np.exp(cross_val_predict(mA, d[need], y, cv=kf)); d["excess"]=d.prev_stays/d.pred_need
d["pop"]=d.totalpopulation
big=d[d["pop"]>=50000].sort_values("excess", ascending=False)
print(big[["Name","State Abbreviation","pop","prev_stays","pred_need","excess","pcp","lacktrpt_crudeprev","shututility_crudeprev","checkup_crudeprev"]].head(12).round(2).to_string())
d[["fips","Name","State Abbreviation","pop","prev_stays","pred_need","excess"]+supply+odd].to_csv("data/proc/county_unmet.csv", index=False)
