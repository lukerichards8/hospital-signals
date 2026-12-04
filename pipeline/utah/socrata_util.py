"""Small Socrata SoQL paging helper (anonymous, no app token)."""
import time
import requests
import pandas as pd

UA = {"User-Agent": "daentra-hackathon-utah-surv/0.1"}


def soql(domain, dsid, where=None, select=None, order=None, group=None, page=50000, sleep=0.5):
    url = f"https://{domain}/resource/{dsid}.json"
    out, off = [], 0
    while True:
        p = {"$limit": page, "$offset": off}
        if where: p["$where"] = where
        if select: p["$select"] = select
        if order: p["$order"] = order
        if group: p["$group"] = group
        r = requests.get(url, params=p, headers=UA, timeout=120)
        r.raise_for_status()
        rows = r.json()
        out.extend(rows)
        if len(rows) < page:
            break
        off += page
        time.sleep(sleep)
    return pd.DataFrame(out)


def to_saturday(s):
    """Map dates to the week-ending Saturday (MMWR week: Sun-Sat)."""
    d = pd.to_datetime(s).dt.normalize()
    return d + pd.to_timedelta((5 - d.dt.weekday) % 7, unit="D")
