import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
b=pd.read_csv("data/raw/births_monthly.csv")
b=b[b.state=="UNITED STATES"].copy()
b["m"]=pd.to_datetime(b.year.astype(str)+"-"+b.month, format="%Y-%B")
b=b.set_index("m").data_value.astype(float).sort_index()
b=b/ b.index.days_in_month  # births per day
print("births/day by month:\n", b.round(0).to_string())
wk=json.load(open("data/raw/wiki.json"))
res={}
for a in ["Pregnancy_test","Morning_sickness","Ovulation","Gender_reveal_party","Baby_shower","Prenatal_care"]:
    s=pd.Series({pd.Timestamp(k):v for k,v in wk[a].items()}).resample("MS").mean()
    r=[]
    for L in range(0,13):
        x=s.shift(L).reindex(b.index)  # views L months before birth month
        r.append(np.corrcoef(np.log(x), np.log(b))[0,1])
    res[a]=r
R=pd.DataFrame(res, index=range(13)); R.index.name="lead_months"; print(R.round(2).to_string())
# seasonal profile of Pregnancy_test views 2016-2025 (month-of-year index)
s=pd.Series({pd.Timestamp(k):v for k,v in wk["Pregnancy_test"].items()}).resample("MS").mean()
s=s["2016":"2025"]; prof=(s/s.rolling(12,center=True).mean()).groupby(s.index.month).mean()
print("Pregnancy_test seasonal index by month:\n", prof.round(3).to_string())
