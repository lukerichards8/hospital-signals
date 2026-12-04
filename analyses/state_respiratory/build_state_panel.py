import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
ABBR = {'Alabama':'AL','Alaska':'AK','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Hawaii':'HI','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}
# admissions
h=pd.DataFrame(json.load(open("data/raw/nhsn_state.json")))
h["wk"]=pd.to_datetime(h.weekendingdate).dt.tz_localize(None).dt.normalize()
h=h.rename(columns={"jurisdiction":"st","totalconfflunewadm":"flu","totalconfc19newadm":"covid","totalconfrsvnewadm":"rsv"})
for c in ["flu","covid","rsv"]: h[c]=pd.to_numeric(h[c], errors="coerce")
h=h[h.st.isin(ABBR.values())][["st","wk","flu","covid","rsv"]]
# wastewater WVAL (week_end is Saturday)
w=pd.read_csv("data/raw/ww_state.csv")
w["st"]=w.state_territory.map(ABBR); w["wk"]=pd.to_datetime(w.week_end)
w["p"]=w.pathogen_target.map({"Influenza A virus":"ww_flu","SARS-CoV-2":"ww_covid","RSV":"ww_rsv"})
w=w.dropna(subset=["st","p"]).pivot_table(index=["st","wk"], columns="p", values="wval").reset_index()
# wikipedia (national daily -> weekly sum ending Saturday)
wk=json.load(open("data/raw/wiki.json")); rows=[]
for a,d in wk.items():
    for k,v in d.items(): rows.append((a,pd.Timestamp(k),v))
wi=pd.DataFrame(rows, columns=["art","date","v"])
wi["wk"]=wi.date + pd.to_timedelta((5-wi.date.dt.day_of_week)%7, unit="D")
wi=wi.groupby(["wk","art"]).v.sum().unstack()
wi=np.log1p(wi[["Influenza","COVID-19","Respiratory_syncytial_virus","Fever","Cough","Oseltamivir","Common_cold","Pneumonia","Bronchiolitis","Croup"]]).add_prefix("wiki_").reset_index()
# weather daily -> weekly mean; absolute humidity g/m3
import os; we=json.load(open("data/raw/weather.json")) if os.path.exists("data/raw/weather.json") else {"NY":{"time":["2020-01-01"],"temperature_2m_mean":[None],"relative_humidity_2m_mean":[None],"precipitation_sum":[None]}}; rows=[]
for st,d in we.items():
    df=pd.DataFrame(d); df["st"]=st; rows.append(df)
we=pd.concat(rows); we["date"]=pd.to_datetime(we.time)
T=we.temperature_2m_mean.astype(float); RH=we.relative_humidity_2m_mean.astype(float)
we["ah"]=6.112*np.exp(17.67*T/(T+243.5))*RH*2.1674/(273.15+T)
we["wk"]=we.date + pd.to_timedelta((5-we.date.dt.day_of_week)%7, unit="D")
we=we.groupby(["st","wk"]).agg(temp=("temperature_2m_mean","mean"), ah=("ah","mean"), precip=("precipitation_sum","sum")).reset_index()
p=h.merge(w,on=["st","wk"],how="left").merge(wi,on="wk",how="left").merge(we,on=["st","wk"],how="left")
p=p.sort_values(["st","wk"]); p.to_csv("data/proc/state_panel.csv", index=False)
print(p.shape, p.wk.min(), p.wk.max()); print(p.notna().mean().round(2).to_string())
