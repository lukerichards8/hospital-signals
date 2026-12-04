import pandas as pd, numpy as np, warnings; warnings.filterwarnings("ignore")
import statsmodels.api as sm
t=pd.read_csv("data/raw/nyc/ems_daily_type.csv", parse_dates=["d"])
RESP=["ASTHMB","DIFFBR","RESPIR","DIFFFC","CDBRFC"]
y=t[t.initial_call_type.isin(RESP)].groupby("d").n.sum().rename("resp").to_frame()
y["asthma"]=t[t.initial_call_type=="ASTHMB"].groupby("d").n.sum(); y["all"]=t.groupby("d").n.sum()
pm=pd.read_csv("data/raw/epa/nyc_daily_pm25.csv", parse_dates=["Date Local"]).groupby("Date Local")["Arithmetic Mean"].mean().rename("pm")
D=y.join(pm, how="inner"); D=D["2016":"2025"]; D=D[(D.index<"2020-03-01")|(D.index>="2021-07-01")]
for L in [1,2]: D[f"pm_l{L}"]=D.pm.shift(L)
D["dow"]=D.index.dayofweek; D["ym"]=D.index.to_period("M").astype(str)
X=pd.get_dummies(D[["dow","ym"]].astype(str), drop_first=True, dtype=float)
for lab in ["asthma","resp","all"]:
    for name,cols in [("pm same day",["pm"]),("pm + 2 lag days",["pm","pm_l1","pm_l2"])]:
        XX=sm.add_constant(pd.concat([D[cols]/10,X],axis=1)).dropna(); m=sm.GLM(D.loc[XX.index,lab],XX,family=sm.families.NegativeBinomial(alpha=0.02)).fit()
        rr={c:(np.exp(m.params[c])-1)*100 for c in cols}; ci={c:[(np.exp(m.conf_int().loc[c,i])-1)*100 for i in (0,1)] for c in cols}
        print(lab, name, {c:f"{rr[c]:+.1f}% per +10ug ({ci[c][0]:+.1f},{ci[c][1]:+.1f})" for c in cols})
# bins
D["bin"]=pd.cut(D.pm,[0,10,20,35,55,100,300]); r=(D.asthma/D.groupby("ym").asthma.transform("mean")).groupby(D.bin).agg(["mean","size"])
print("\nasthma calls vs month average, by PM2.5 bin:\n", r.round(2).to_string())
