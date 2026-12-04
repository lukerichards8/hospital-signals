"""Download NYC TLC monthly parquet, aggregate trips by drop-off date x hour x zone, delete raw. usage: tlc_pull.py kind y0 y1"""
import sys, os, requests, pyarrow.parquet as pq, pandas as pd, time
kind, y0, y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
col={"yellow":"tpep_dropoff_datetime","green":"lpep_dropoff_datetime","fhvhv":"dropoff_datetime"}[kind]
os.makedirs("data/raw/tlc/tmp", exist_ok=True)
for y in range(y0, y1+1):
    for m in range(1,13):
        out=f"data/raw/tlc/{kind}_{y}-{m:02d}.csv"
        if os.path.exists(out): continue
        url=f"https://d37ci6vzurychx.cloudfront.net/trip-data/{kind}_tripdata_{y}-{m:02d}.parquet"; tmp=f"data/raw/tlc/tmp/{kind}_{y}{m:02d}.parquet"
        ok=False
        for k in range(6):
            try:
                r=requests.get(url, stream=True, timeout=120)
                if r.status_code!=200: print("skip", url, r.status_code, flush=True); break
                with open(tmp,"wb") as f:
                    for ch in r.iter_content(1<<20): f.write(ch)
                ok=True; break
            except Exception as e:
                print("retry", y, m, type(e).__name__, flush=True); time.sleep(30*(k+1))
        if not ok: continue
        t=pq.read_table(tmp, columns=[col,"DOLocationID"]).to_pandas()
        t["d"]=t[col].dt.floor("h")
        t.groupby(["d","DOLocationID"]).size().rename("n").reset_index().to_csv(out, index=False)
        os.remove(tmp); print(kind, y, m, len(t), flush=True)
