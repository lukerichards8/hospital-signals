"""Page through an aggregated Socrata query, year by year. usage: socrata_pull.py out.csv domain dataset datefield select group where_extra y0 y1"""
import sys, requests, pandas as pd, time, io
out, dom, ds, dfield, sel, grp, wx, y0, y1 = sys.argv[1:10]
frames=[]
for y in range(int(y0), int(y1)+1):
    off=0
    while True:
        where=f"{dfield} >= '{y}-01-01T00:00:00' AND {dfield} < '{y+1}-01-01T00:00:00'" + (f" AND {wx}" if wx else "")
        p={"$select":sel,"$group":grp,"$where":where,"$limit":50000,"$offset":off,"$order":grp}
        for a in range(5):
            try:
                r=requests.get(f"https://{dom}/resource/{ds}.csv", params=p, timeout=600)
                if r.ok: break
            except Exception as e: r=None
            time.sleep(10*(a+1))
        if r is None or not r.ok: print("FAIL", y, off, r.status_code if r is not None else "", r.text[:200] if r is not None else "", flush=True); break
        d=pd.read_csv(io.StringIO(r.text)); frames.append(d); print(y, off, len(d), flush=True)
        if len(d)<50000: break
        off+=50000
pd.concat(frames).to_csv(out, index=False); print("DONE", out, sum(len(f) for f in frames), flush=True)
