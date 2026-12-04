"""NOAA HMS smoke polygons (daily shapefile zips) -> daily smoke density at Utah county points.
Pure-python shapefile (.shp polygon + .dbf) reader and even-odd point-in-polygon; no geopandas.
usage: python -I fetch_hms_smoke_ut.py <repo_root> [start YYYY-MM-DD] [end]"""
import sys, os, io, struct, zipfile, time
from concurrent.futures import ThreadPoolExecutor
import requests
import pandas as pd

ROOT = sys.argv[1]
START = sys.argv[2] if len(sys.argv) > 2 else "2016-01-01"
END = sys.argv[3] if len(sys.argv) > 3 else (pd.Timestamp.today() - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
RAW = os.path.join(ROOT, "data/raw/utah/injury/hms"); os.makedirs(RAW, exist_ok=True)
PROC = os.path.join(ROOT, "data/proc/utah")
BASE = "https://satepsanone.nesdis.noaa.gov/pub/FIRE/web/HMS/Smoke_Polygons/Shapefile"
UA = {"User-Agent": "daentra-hackathon-utah/0.1"}
# Representative (populated-area) points inside each county, lat/lon
PTS = {"Salt Lake": (40.667, -111.924), "Utah": (40.234, -111.700), "Davis": (41.030, -111.940),
       "Weber": (41.230, -111.960), "Washington": (37.110, -113.560), "Cache": (41.735, -111.835),
       "Summit": (40.700, -111.500)}
RANK = {"none": 0, "light": 1, "medium": 2, "heavy": 3}


def read_dbf(b):
    n, hlen, rlen = struct.unpack("<IHH", b[4:12])
    fields, off = [], 32
    while b[off] != 0x0D:
        name = b[off:off + 11].split(b"\0")[0].decode("latin-1"); flen = b[off + 16]
        fields.append((name, flen)); off += 32
    recs = []
    for i in range(n):
        p = hlen + i * rlen + 1; r = {}
        for name, flen in fields:
            r[name] = b[p:p + flen].decode("latin-1").strip(); p += flen
        recs.append(r)
    return recs


def read_shp(b):
    polys, off = [], 100
    while off + 8 <= len(b):
        clen = struct.unpack(">i", b[off + 4:off + 8])[0] * 2
        rec = b[off + 8:off + 8 + clen]; off += 8 + clen
        st = struct.unpack("<i", rec[:4])[0]
        if st not in (5, 15, 25):
            polys.append(None); continue
        bbox = struct.unpack("<4d", rec[4:36])
        npart, npt = struct.unpack("<2i", rec[36:44])
        parts = list(struct.unpack(f"<{npart}i", rec[44:44 + 4 * npart])) + [npt]
        p0 = 44 + 4 * npart
        xy = struct.unpack(f"<{2 * npt}d", rec[p0:p0 + 16 * npt])
        rings = [[(xy[2 * k], xy[2 * k + 1]) for k in range(parts[j], parts[j + 1])] for j in range(npart)]
        polys.append((bbox, rings))
    return polys


def inside(x, y, poly):
    (x0, y0, x1, y1), rings = poly
    if not (x0 <= x <= x1 and y0 <= y <= y1):
        return False
    c = False
    for ring in rings:
        n = len(ring)
        for i in range(n):
            xa, ya = ring[i]; xb, yb = ring[i - 1]
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa:
                c = not c
    return c


def day(d):
    ds = d.strftime("%Y%m%d")
    fn = os.path.join(RAW, f"hms_smoke{ds}.zip")
    if not os.path.exists(fn):
        url = f"{BASE}/{d:%Y}/{d:%m}/hms_smoke{ds}.zip"
        for a in range(3):
            try:
                r = requests.get(url, headers=UA, timeout=60)
                if r.status_code == 404:
                    return [(d, c, None, 0, "missing") for c in PTS]
                r.raise_for_status(); open(fn, "wb").write(r.content); break
            except Exception as e:
                time.sleep(3 * (a + 1))
        else:
            return [(d, c, None, 0, "fetch_error") for c in PTS]
        time.sleep(0.25)
    try:
        z = zipfile.ZipFile(fn)
        shp = [n for n in z.namelist() if n.lower().endswith(".shp")][0]
        dbf = [n for n in z.namelist() if n.lower().endswith(".dbf")][0]
        polys = read_shp(z.read(shp)); recs = read_dbf(z.read(dbf))
    except Exception as e:
        return [(d, c, None, 0, "parse_error") for c in PTS]
    out = []
    for c, (lat, lon) in PTS.items():
        best, k = "none", 0
        for poly, rec in zip(polys, recs):
            if poly and inside(lon, lat, poly):
                k += 1
                den = (rec.get("Density") or "").strip().lower()
                den = den if den in RANK else "light"  # unknown density -> at least light
                if RANK[den] > RANK[best]: best = den
        out.append((d, c, best, k, "ok"))
    return out


if __name__ == "__main__":
    days = pd.date_range(START, END)
    res = []
    with ThreadPoolExecutor(3) as ex:
        for i, r in enumerate(ex.map(day, days)):
            res.extend(r)
            if i % 200 == 0: print(days[i].date(), flush=True)
    df = pd.DataFrame(res, columns=["date", "county", "density", "n_polygons", "status"])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df.to_csv(os.path.join(PROC, "smoke_hms_ut_daily.csv"), index=False)
    print(df.shape); print(df["status"].value_counts()); print(df.groupby(["county", "density"]).size().unstack())
