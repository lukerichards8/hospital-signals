import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.linear_model import Ridge
m=pd.read_csv("data/proc/nyc_school_ili.csv", parse_dates=["wk"])
ili=pd.DataFrame(json.load(open("data/raw/ilinet_nyc.json"))["epidata"])
wk=json.load(open("data/raw/wiki.json"))
def weekly(a):
    s=pd.Series({pd.Timestamp(k):v for k,v in wk[a].items()})
    return np.log(s.groupby(s.index + pd.to_timedelta((5-s.index.day_of_week)%7, unit="D")).sum())
m=m[(m.wk>="2015-10-01")].copy().set_index("wk")
for a in ["Influenza","Fever","Common_cold","Oseltamivir"]: m["w_"+a]=weekly(a)
m=m.reset_index(); m["lili"]=np.log(m.ili); m["season"]=np.where(m.wk.dt.month>=8,m.wk.dt.year,m.wk.dt.year-1)
m["absn"]=m.absn.fillna(0)
for L in range(-3,4):
    print("wiki Influenza leads ILI by",L,"wk: r=",round(np.corrcoef(m.w_Influenza.shift(L)[3:-3], m.lili[3:-3])[0,1],3))
base=lambda: pd.DataFrame({"l0":m.lili,"l1":m.lili.shift(1),"l2":m.lili.shift(2),"s":np.sin(2*np.pi*m.wk.dt.day_of_year/365),"c":np.cos(2*np.pi*m.wk.dt.day_of_year/365)})
for h in [1,2]:
    y=m.lili.shift(-h); res={}
    for name,X in {"base":base(),"+wiki":base().assign(w=m.w_Influenza,wd=m.w_Influenza.diff(),o=m.w_Oseltamivir),"+school":base().assign(a=m.absn*100),"+wiki+school":base().assign(w=m.w_Influenza,wd=m.w_Influenza.diff(),o=m.w_Oseltamivir,a=m.absn*100)}.items():
        err=[]
        for sea in [2017,2018,2019]:
            ok=X.notna().all(axis=1)&y.notna(); tr=ok&(m.season<sea); te=ok&(m.season==sea)&(m.wk<"2020-03-01")
            p=Ridge(1.0).fit(X[tr],y[tr]).predict(X[te]); err+=list(np.abs(np.exp(p)-np.exp(y[te])))
        res[name]=np.mean(err)
    print(h, {k:round(v,3) for k,v in res.items()}, {k:f"{(v/res['base']-1)*100:+.1f}%" for k,v in res.items()})
