"""Move this session's Google Trends downloads (G6-G10 + related queries) into raw and append to proc.

Usage: .venv/bin/python -I scripts/utah/ingest_gtrends_g6_g10.py <downloads_dir> <since HHMMSS> <until HHMMSS>
"""
import csv, datetime as dt, glob, os, re, shutil, sys

ROOT = "/Users/lukerichards/Documents/Daentra"
RAW = f"{ROOT}/data/raw/utah/gtrends"
PROC = f"{ROOT}/data/proc/utah/gtrends_ut.csv"
REL = f"{ROOT}/data/proc/utah/gtrends_related_ut.csv"

GROUPS = {
    "G6": ["norovirus", "food poisoning", "stomach flu", "vomiting", "diarrhea"],
    "G7": ["hand foot and mouth", "pink eye", "rsv symptoms", "fever in toddler", "bronchiolitis"],
    "G8": ["broken bone", "concussion", "sprained ankle", "stitches", "urgent care x ray"],
    "G9": ["covid symptoms", "flu test", "pneumonia", "walking pneumonia", "whooping cough"],
    "G10": ["tamiflu", "instacare", "covid test", "urgent care", "emergency room"],
}
GEO = {"Utah": "US-UT", "Salt Lake City UT": "US-UT-770"}
WIN = {"2015-12-27": ("2016-01-01_2020-12-31", "2016"),
       "2020-12-27": ("2021-01-01_2021-12-31", "2021bridge"),
       "2021-10-31": ("2021-11-01_2026-11-30", "2021")}

dl, since, until = sys.argv[1], sys.argv[2], sys.argv[3]
day = "2026-12-03"


def in_session(path):
    m = dt.datetime.fromtimestamp(os.path.getmtime(path))
    return m.strftime("%Y-%m-%d") == day and since <= m.strftime("%H%M%S") <= until


new_rows, moved = [], []
for f in sorted(glob.glob(os.path.join(dl, "multiTimeline - *.csv"))):
    if not in_session(f):
        continue
    with open(f, newline="") as fh:
        rows = list(csv.reader(fh))
    hdr = rows[2]
    terms, geos = [], set()
    for h in hdr[1:]:
        m = re.match(r"(.*): \((.*)\)$", h)
        terms.append(m.group(1)); geos.add(m.group(2))
    grp = next((g for g, t in GROUPS.items() if t == terms), None)
    if grp is None or len(geos) != 1:
        print("SKIP (not ours)", f, terms); continue
    geo = GEO[geos.pop()]
    window, suffix = WIN[rows[3][0]]
    dest = f"{RAW}/{geo}_{grp}_{suffix}.csv"
    if os.path.exists(dest):
        sys.exit(f"exists: {dest}")
    for r in rows[3:]:
        if not r:
            continue
        we = (dt.date.fromisoformat(r[0]) + dt.timedelta(days=6)).isoformat()
        for t, v in zip(terms, r[1:]):
            new_rows.append([we, geo, window, grp, t, 0.5 if v.strip() == "<1" else float(v)])
    shutil.move(f, dest); moved.append(dest)

# append, skipping any (week_end, geo, window, group, term) already present
with open(PROC, newline="") as fh:
    rd = csv.reader(fh); header = next(rd)
    existing = {tuple(r[:5]) for r in rd}
add = [r for r in new_rows if tuple(r[:5]) not in existing]
with open(PROC, "a", newline="") as fh:
    csv.writer(fh).writerows(add)
print(f"timeline files moved: {len(moved)}; rows appended: {len(add)}")

# related queries
rel_rows = []
for f in sorted(glob.glob(os.path.join(dl, "relatedQueries*.csv"))):
    if not in_session(f):
        continue
    with open(f, newline="") as fh:
        rows = list(csv.reader(fh))
    m = re.match(r"(.*): \((.*) - (.*), (.*)\)$", rows[1][0])
    term, start, end, geoname = m.groups()
    geo = GEO[geoname]
    s = dt.datetime.strptime(start, "%m/%d/%y").date().isoformat()
    e = dt.datetime.strptime(end, "%m/%d/%y").date().isoformat()
    section = None
    for r in rows[2:]:
        if not r or not r[0].strip():
            continue
        if r[0] in ("TOP", "RISING"):
            section = r[0].lower(); rank = 0; continue
        rank += 1
        rel_rows.append([geo, term, s, e, section, rank, r[0], r[1]])
    dest = f"{RAW}/{geo}_related_{term.replace(' ', '_')}.csv"
    if os.path.exists(dest):
        sys.exit(f"exists: {dest}")
    shutil.move(f, dest); moved.append(dest)
new_file = not os.path.exists(REL)
with open(REL, "a", newline="") as fh:
    w = csv.writer(fh)
    if new_file:
        w.writerow(["geo", "seed_term", "period_start", "period_end", "section", "rank", "query", "value"])
    w.writerows(rel_rows)
print(f"related rows: {len(rel_rows)}")
for m in moved:
    print(os.path.basename(m))
