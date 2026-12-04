"""Page a Socrata dataset with server-side $where to part files.
usage: pull_socrata.py domain dataset "where" outdir [order]"""
import sys, os, time, io, requests, pandas as pd
dom, ds, where, outdir = sys.argv[1:5]
order = sys.argv[5] if len(sys.argv) > 5 else ":id"
os.makedirs(outdir, exist_ok=True)
L = 50000; off = 0; i = 0
while True:
    fn = os.path.join(outdir, f"part{i:03d}.csv")
    if os.path.exists(fn):
        n = len(pd.read_csv(fn, low_memory=False))
    else:
        p = {"$where": where, "$limit": L, "$offset": off, "$order": order}
        r = None
        for a in range(5):
            try:
                r = requests.get(f"https://{dom}/resource/{ds}.csv", params=p, timeout=300)
                if r.ok: break
            except Exception as e:
                print("err", e, flush=True)
            time.sleep(5 * (a + 1))
        if r is None or not r.ok:
            print("FAIL", off, getattr(r, "status_code", ""), getattr(r, "text", "")[:300]); sys.exit(1)
        n = len(pd.read_csv(io.StringIO(r.text), low_memory=False)) if r.text.strip() else 0
        if n == 0: break
        open(fn, "w").write(r.text)
    print(ds, i, off, n, flush=True)
    if n < L: break
    off += L; i += 1
print("DONE", ds)
