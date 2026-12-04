# NYC weekly ILI forecast: baseline (ILI lags) vs + school absence, + Wikipedia, + both (+ Google NYC searches if downloaded)
import pandas as pd, numpy as np, json, os
from sklearn.linear_model import Ridge
m=pd.read_csv("data/proc/nyc_school_ili.csv",parse_dates=["wk"]).set_index("wk")
wk=json.load(open("data/raw/wiki.json"))
def wiki(a):
    s=pd.Series(wk[a]); s.index=pd.to_datetime(s.index); return s.resample("W-SAT").sum()
m["wiki"]=np.log1p(wiki("Influenza").reindex(m.index))
m["absn"]=m.absn.where(m.ndays>=3)  # school closed weeks -> missing
G=[]
for f in ["data/raw/gtrends/py/nyc501_flu_2010.csv","data/raw/gtrends/py/nyc501_flu_2015.csv"]:
    if os.path.exists(f): g=pd.read_csv(f,parse_dates=["date"]).set_index("date"); G.append(g)
if G:
    g=pd.concat(G); g.index=g.index+pd.Timedelta(days=6)
    # 2 windows scaled separately: rescale second window to first using its own mean in overlap-free way (z-score within window)
    g=pd.concat([x.drop(columns="isPartial").pipe(lambda x:(x-x.mean())/x.std()) for x in G]); g.index=g.index+pd.Timedelta(days=6)
    m["tamiflu"]=g["tamiflu"].reindex(m.index); m["flusym"]=g["flu symptoms"].reindex(m.index)
y=np.log(m.ili)
def run(cols,h,start="2016-10-01"):
    X=pd.DataFrame({f"y{L}":y.shift(L) for L in range(3)})
    for c in cols: X[c]=m[c].fillna(0); X[c+"_1"]=m[c].shift(1).fillna(0)
    Y=y.shift(-h); P=[]
    for i,t in enumerate(m.index):
        if t<pd.Timestamp(start) or pd.isna(Y[t]) or X.loc[t].isna().any(): continue
        tr=(m.index<=t-pd.Timedelta(weeks=h))&X.notna().all(axis=1)&Y.notna()
        if cols: tr&=m[cols[0]].notna() | True
        r=Ridge(alpha=1.0).fit(X[tr],Y[tr]); P.append((t,np.exp(r.predict(X.loc[[t]])[0]),np.exp(Y[t])))
    P=pd.DataFrame(P,columns=["t","p","y"]).set_index("t"); return (P.p-P.y).abs().mean()
sets={"baseline":[],"+school":["absn"],"+wikipedia":["wiki"],"+school+wikipedia":["absn","wiki"]}
if "tamiflu" in m: sets.update({"+google tamiflu":["tamiflu"],"+school+google":["absn","tamiflu"],"+school+wiki+google":["absn","wiki","tamiflu"]})
out=[]
for h in [1,2]:
    b=None
    for n,c in sets.items():
        e=run(c,h); b=b or e; out.append((h,n,round(e,3),round((e/b-1)*100,1)))
print(pd.DataFrame(out,columns=["h_weeks","model","MAE (ILI %)","vs_baseline_%"]).to_string(index=False))
