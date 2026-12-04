import pandas as pd, numpy as np, glob, os, warnings; warnings.filterwarnings("ignore")
G="data/raw/gtrends"; TERMS=["pregnancy test","am i pregnant","early pregnancy symptoms","morning sickness","gender reveal"]
def read_ts(f):
    d=pd.read_csv(f, skiprows=2); d.columns=[d.columns[0]]+[c.split(":")[0] for c in d.columns[1:]]
    d=d.replace("<1",0.5); d[d.columns[0]]=pd.to_datetime(d[d.columns[0]])
    return d.set_index(d.columns[0]).astype(float)
# --- births by state (per day)
b=pd.read_csv("data/raw/births_monthly.csv"); b["m"]=pd.to_datetime(b.year.astype(str)+"-"+b.month, format="%Y-%B")
b["st"]=b.state.str.title().str.replace(" Of "," of "); b["bpd"]=b.data_value/b.m.dt.days_in_month
# --- state weekly trends -> monthly mean
rows=[]
for f in glob.glob(f"{G}/preg_*_weekly.csv"):
    st=os.path.basename(f)[5:-11].replace("-"," ")
    if st=="United States": continue
    d=read_ts(f).resample("MS").mean(); d["st"]=st; rows.append(d.reset_index().rename(columns={"Week":"m"}))
T=pd.concat(rows); print("trend states:", T.st.nunique(), "months:", T.m.min().date(), T.m.max().date())
B=b[b.st.isin(T.st.unique())][["st","m","bpd"]]; print("birth states matched:", B.st.nunique(), "months:", B.m.nunique())
def twfe(df, col):  # residualize on state FE + month FE (removes state level and national seasonality/shocks)
    x=df[col]; x=x-df.groupby("st")[col].transform("mean"); df2=df.assign(_x=x); return df2._x-df2.groupby("m")._x.transform("mean")
res={}; rng=np.random.default_rng(0)
for term in TERMS:
    r=[]
    for L in range(0,13):
        x=T[["st","m",term]].copy(); x["m"]=x.m+pd.DateOffset(months=L)  # search L months before birth month
        d=B.merge(x,on=["st","m"]).dropna()
        d["ly"]=np.log(d.bpd); d["lx"]=np.log1p(d[term])
        ry, rx = twfe(d,"ly"), twfe(d,"lx")
        w=d.groupby("st").bpd.transform("mean")  # weight by state size (Trends noisy in small states)
        C=np.cov(rx,ry,aweights=w); c=C[0,1]/np.sqrt(C[0,0]*C[1,1])
        r.append(c)
    res[term]=r
R=pd.DataFrame(res); R.index.name="lead_months"; print("\nTWO-WAY FE partial correlation (state & month fixed effects), weighted:\n", R.round(3).to_string())
# permutation test for pregnancy test at best lead: shuffle state labels of search series
for term in ["pregnancy test","am i pregnant","early pregnancy symptoms"]:
    L=int(np.argmax(R[term].values))
    x=T[["st","m",term]].copy(); x["m"]=x.m+pd.DateOffset(months=L)
    d=B.merge(x,on=["st","m"]).dropna(); d["ly"]=np.log(d.bpd); d["lx"]=np.log1p(d[term]); ry=twfe(d,"ly")
    obs=np.corrcoef(twfe(d,"lx"),ry)[0,1]; sts=d.st.unique(); null=[]
    for _ in range(500):
        mp=dict(zip(sts, rng.permutation(sts))); xs=x.assign(st=x.st.map(mp))
        d2=B.merge(xs,on=["st","m"]).dropna(); d2["ly"]=np.log(d2.bpd); d2["lx"]=np.log1p(d2[term])
        null.append(np.corrcoef(twfe(d2,"lx"),twfe(d2,"ly"))[0,1])
    print(f"{term}: best lead {L} mo, unweighted r={obs:.3f}, permutation p={np.mean(np.array(null)>=obs):.3f}")
# --- national: monthly 2004-present
U=read_ts(f"{G}/preg_United-States_monthly.csv"); nb=b[b.st=="United States"].set_index("m").bpd
print("\nNational (18 birth months) corr of log births/day with search L months earlier:")
print(pd.DataFrame({t:[np.corrcoef(np.log(nb), np.log1p(U[t].shift(L).reindex(nb.index)))[0,1] for L in range(13)] for t in TERMS}).round(2).to_string())
# --- seasonal phase: month-of-year profile of search vs births (long series 2010-2025)
s=U["pregnancy test"]["2010":"2025"]; prof=(s/s.rolling(12,center=True).mean()).groupby(s.index.month).mean()
print("\npregnancy test seasonal index by calendar month:", prof.round(3).to_dict())
# --- cross-section: state search intensity (geoMap) vs crude birth rate 2023
chr_=pd.read_csv("data/raw/chr_2025.csv", skiprows=[1], low_memory=False, dtype={"5-digit FIPS Code":str})
pop=chr_[chr_["5-digit FIPS Code"].str[2:]=="000"][["Name","Population raw value"]].rename(columns={"Name":"st","Population raw value":"pop"})
pop["pop"]=pd.to_numeric(pop["pop"],errors="coerce")
b23=b[b.year==2023].groupby("st").data_value.sum().rename("births").reset_index().merge(pop,on="st"); b23["cbr"]=b23.births/b23["pop"]*1000
print()
for t in TERMS:
    g=pd.read_csv(f"{G}/preg_geo_{t.replace(' ','-')}.csv", skiprows=2); g.columns=["st","idx"]; g["idx"]=pd.to_numeric(g.idx,errors="coerce")
    z=g.merge(b23,on="st").dropna(); print(f"cross-section {t}: n={len(z)} r(search index, crude birth rate)={np.corrcoef(z.idx,z.cbr)[0,1]:.3f}  spearman={z[['idx','cbr']].corr('spearman').iloc[0,1]:.3f}")
R.to_csv("out/trends_births_twfe.csv")
