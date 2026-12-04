# Care-avoidance index: share of EMS calls with a patient found where the patient refused aid (code 93)
import pandas as pd, numpy as np
d=pd.read_csv("data/raw/nyc/ems_disposition_zip.csv",dtype={"zipcode":str,"incident_disposition_code":str},parse_dates=["d"])
d["zipcode"]=d.zipcode.str.replace(".0","",regex=False)
FOUND=["82","92","93","94","95"]  # transported, treated-not-transported, refused, treated & transported, triaged no transport
d=d[d.incident_disposition_code.isin(FOUND+["96"])]
d["ref"]=np.where(d.incident_disposition_code=="93",d.n,0); d["goa"]=np.where(d.incident_disposition_code=="96",d.n,0)
d["found"]=np.where(d.incident_disposition_code.isin(FOUND),d.n,0)
m=d.groupby(d.d.dt.to_period("M"))[["ref","goa","found"]].sum(); m["refusal_share"]=m.ref/m.found
print("citywide refusal share by year:"); print(m.groupby(m.index.year)[["ref","found"]].sum().eval("ref/found").round(3).to_string())
m.to_csv("out/care_avoid_monthly.csv")
z=d[d.d>="2024-01-01"].groupby("zipcode")[["ref","goa","found"]].sum(); z=z[z.found>=2000]; z["refusal_share"]=z.ref/z.found
p=pd.read_csv("data/raw/places_zcta_ny.csv",dtype={"zcta5":str}).set_index("zcta5")
cols={"access2_crudeprev":"uninsured","checkup_crudeprev":"checkup","depression_crudeprev":"depression","csmoking_crudeprev":"smoking",
      "lacktrpt_crudeprev":"no_transport","foodinsecu_crudeprev":"food_insecure","isolation_crudeprev":"lonely","housinsecu_crudeprev":"housing_insecure",
      "casthma_crudeprev":"asthma","diabetes_crudeprev":"diabetes"}
p=p[[c for c in cols if c in p.columns]].rename(columns=cols)
Z=z.join(p,how="inner"); print("\nZIPs:",len(Z),"  refusal share range",Z.refusal_share.quantile([.05,.5,.95]).round(3).tolist())
print("\ncorrelation of ZIP refusal share with:"); print(Z.drop(columns=["ref","goa","found"]).corr()["refusal_share"].drop("refusal_share").sort_values().round(2).to_string())
print("\nhighest refusal ZIPs:"); print(Z.sort_values("refusal_share",ascending=False).head(10)[["found","refusal_share","uninsured"]].round(3).to_string())
print("\nlowest:"); print(Z.sort_values("refusal_share").head(5)[["found","refusal_share","uninsured"]].round(3).to_string())
Z.to_csv("out/care_avoid_zip.csv")
