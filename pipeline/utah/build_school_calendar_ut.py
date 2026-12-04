"""Build Utah school calendars (10 largest K-12 districts + 4 universities) and a daily K-12 in-session share.

Outputs:
  data/proc/utah/school_calendar_ut.csv  (district, school_year, event, start_date, end_date, source_url, note)
  data/proc/utah/school_in_session_ut_daily.csv
Sources (raw copies in data/raw/utah/calendar/{schools,univ,usbe}/):
  - District public calendar feeds (Google Calendar / Office365 public ICS) - full history where the district kept one.
  - District calendar pages / PDFs (live or via Wayback Machine) - transcribed into MANUAL rows below with their URL.
  - USBE Fall Enrollment by LEA (Oct 1 counts) for enrollment weights.
No dates are invented: years not found are emitted as event='not_found'.
"""
import os, re, sys, datetime as dt
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ics_util, xlsx_min, school_cal_lib as L
from school_cal_manual import MANUAL, UNIV_MANUAL, MANUAL_DAYS

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "data/raw/utah/calendar")
OUT_CAL = os.path.join(ROOT, "data/proc/utah/school_calendar_ut.csv")
OUT_DAY = os.path.join(ROOT, "data/proc/utah/school_in_session_ut_daily.csv")
YEARS = [f"{y}-{str(y + 1)[2:]}" for y in range(2016, 2027)]
DISTRICTS = ["Alpine", "Davis", "Granite", "Jordan", "Canyons", "Salt Lake City", "Washington County", "Weber", "Cache", "Nebo"]
AB = re.compile(r"^(A|B|A/B)( DAY| Day| day)?\b")
GC = "https://calendar.google.com/calendar/ical/{}%40group.calendar.google.com/public/basic.ics"

# district -> list of (feed files, mode, source_url, school-year filter)
FEEDS = {
    "Washington County": [(["washington_feed.ics"], "named", GC.format("washk12.org_c2009456de8onq75mignsafip8"), None)],
    "Alpine": [(["alpine_feed.ics"], "ab", GC.format("alpinedistrict.org_dnhp9n83hds0kmv8er3ipv1ptg") + " (Alpine A/B day calendar, secondary)", None)],
    "Nebo": [(["nebo_feed_abdays.ics", "nebo_feed_district.ics"], "ab",
              GC.format("nebo.edu_6t9q91pcf2jk9he74d02b0u28o") + " + " + GC.format("nebo.edu_s7lmikuagi5isu00a7290e96bs"), None)],
    "Granite": [(["granite_feed.ics"], "named", "https://outlook.office365.com/owa/calendar/8352a94023174db8b12536073f4a7438@graniteschools.org/fc01bddf35c8418b9b851b3b4f8d09f310552000257692703753/calendar.ics", None)],
    "Jordan": [(["jordan_feed_high.ics", "jordan_feed_elementary.ics"], "named",
                GC.format("c_9ee044fd8f67186ffba7745de081ba4ac9d79825c547eecff0b4057041d334e3") + " (JSD High School; + Elementary calendar)", None)],
}

def feed_rows(district, files, mode, url):
    ev = []
    for f in files: ev += ics_util.events(open(os.path.join(RAW, "schools", f)).read())
    by = L.from_ics(ev, school_day_re=AB if mode == "ab" else None)
    rows = []
    for sy in YEARS:
        if sy not in by: continue
        r = by[sy]; sd = r["school_days"] if mode == "ab" and len(r["school_days"]) >= 100 else None
        first, last = r["first"], r["last"]
        if sd is None and (first is None and last is None): continue
        if sd is None and not r["closures"]: continue
        # a feed that only starts mid-year cannot give a first day: only keep first_day if feed covers July/Aug
        for e, a, b, note in L.key_events(school_days=sd, closures=dict(r["closures"]), first=first, last=last):
            rows.append(dict(district=district, school_year=sy, event=e, start_date=a, end_date=b, source_url=url, note=note))
    return rows

# Salt Lake City SD calendar pages (Wayback snapshots of slcschools.org/calendars/<year>/): structured "Label Date:/Starts: Ends:" lists
WBDIR = os.path.join(RAW, "schools", "wayback")
SLC_PAGES = [
    ("2019-20", "http_www_slcschools_org_calendars__20200325165329.html", "https://web.archive.org/web/20200325165329/https://www.slcschools.org/calendars/", ""),
    ("2020-21", "https_www_slcschools_org_calendars_2020_21__20210122104431.html", "https://web.archive.org/web/20210122104431/https://www.slcschools.org/calendars/2020-21/",
     "SLCSD began 2020-21 fully online; in-person return phased in Jan-Feb 2021 (not reflected in share_in_person)"),
    ("2021-22", "https_www_slcschools_org_calendars_2021_22__20210225154855.html", "https://web.archive.org/web/20210225154855/https://www.slcschools.org/calendars/2021-22/", "as published Feb 2021"),
    ("2022-23", "https_www_slcschools_org_calendars_2022_23__20210225161632.html", "https://web.archive.org/web/20210225161632/https://www.slcschools.org/calendars/2022-23/", "as published Feb 2021 (may have been revised later)"),
]
SLC_CLOSED = re.compile(r"(?i)(recess|labor day|king|presidents|memorial|non[- ]student day$|emergency make-?up)")

def parse_slc(html):
    txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<script.*?</script>|<style.*?</style>", "", html))).replace("&#39;", "'").replace("&amp;", "&")
    i = txt.find("Filter by school year"); body = txt[i:txt.find("Resources", i)]
    D = r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), (\w+ \d{1,2}, \d{4})"
    f = lambda x: dt.datetime.strptime(x, "%B %d, %Y").date()
    out = []
    for m in re.finditer(r"([A-Z][^:]*?) (?:Date: " + D + "|Starts: " + D + " Ends: " + D + ")", body):
        lab = re.sub(r"^.*?(\d{4}-\d{2} )+", "", m.group(1).strip())
        a = f(m.group(2) or m.group(3)); out.append((lab, a, f(m.group(4)) if m.group(4) else a))
    return out

def build_calendar():
    rows = []
    for sy, fn, url, note in SLC_PAGES:
        ev = parse_slc(open(os.path.join(WBDIR, fn), encoding="utf-8", errors="replace").read())
        first = next((a for l, a, b in ev if l.lower().startswith("first day of classes")), None)
        last = next((a for l, a, b in ev if l.lower().startswith("last day of classes")), None)
        cl = {}
        for l, a, b in ev:
            if SLC_CLOSED.search(l):
                for x in L.daterange(a, b): cl.setdefault(x, []).append(l)
        for e, a, b, n in L.key_events(closures=cl, first=first, last=last):
            rows.append(dict(district="Salt Lake City", school_year=sy, event=e, start_date=a, end_date=b, source_url=url,
                             note="; ".join(x for x in (n, note if e in ("first_day", "last_day") else "") if x)))
    for d, specs in FEEDS.items():
        for files, mode, url, _ in specs: rows += feed_rows(d, files, mode, url)
    for d, sy, url, first, last, closures in MANUAL_DAYS:
        cl = {}
        for a, b, lab in closures:
            for x in L.daterange(dt.date.fromisoformat(a), dt.date.fromisoformat(b or a)): cl.setdefault(x, []).append(lab)
        for e, a, b, note in L.key_events(closures=cl, first=dt.date.fromisoformat(first), last=dt.date.fromisoformat(last)):
            rows.append(dict(district=d, school_year=sy, event=e, start_date=a, end_date=b, source_url=url, note=note))
    cal = pd.DataFrame(rows)
    man = pd.DataFrame(MANUAL + UNIV_MANUAL, columns=["district", "school_year", "event", "start_date", "end_date", "source_url", "note"])
    for c in ("start_date", "end_date"): man[c] = pd.to_datetime(man[c]).dt.date
    # manual (transcribed) rows win over feed rows: first/last day by (district, year); breaks by (district, year, event)
    cal = pd.concat([cal, man], ignore_index=True)
    one = cal.event.isin(["first_day", "last_day", "fall_break", "thanksgiving_break", "winter_break", "spring_break"]) & ~cal.district.isin(["University of Utah", "BYU", "Utah State University", "Utah Valley University"])
    cal = pd.concat([cal[one].drop_duplicates(["district", "school_year", "event"], keep="last"),
                     cal[~one].drop_duplicates(["district", "school_year", "event", "start_date"], keep="last")], ignore_index=True)
    # not_found markers for K-12 district-years lacking first or last day
    nf = []
    for d in DISTRICTS:
        for sy in YEARS:
            sub = cal[(cal.district == d) & (cal.school_year == sy)]
            missing = [e for e in ("first_day", "last_day") if e not in set(sub.event)]
            if missing:
                nf.append(dict(district=d, school_year=sy, event="not_found", start_date=None, end_date=None, source_url="",
                               note="not located: " + ", ".join(missing) + ("" if len(sub) else " (no calendar found for this year)")))
    cal = pd.concat([cal, pd.DataFrame(nf)], ignore_index=True)
    order = {e: i for i, e in enumerate(["first_day", "fall_break", "thanksgiving_break", "winter_break", "spring_break",
                                          "other_closure", "single_day_closure", "last_day", "semester_fall", "semester_spring", "not_found"])}
    cal["_o"] = cal.event.map(order).fillna(99)
    cal = cal.sort_values(["district", "school_year", "_o", "start_date"], na_position="last").drop(columns="_o")
    cal.to_csv(OUT_CAL, index=False)
    return cal

# ---------------- enrollment ----------------
LEA = {"Alpine": "Alpine District", "Davis": "Davis District", "Granite": "Granite District", "Jordan": "Jordan District",
       "Canyons": "Canyons District", "Salt Lake City": "Salt Lake District", "Washington County": "Washington District",
       "Weber": "Weber District", "Cache": "Cache District", "Nebo": "Nebo District"}

def enrollment():
    rows = []
    d = os.path.join(RAW, "usbe")
    for f in sorted(os.listdir(d)):
        m = re.match(r"(\d{4})FallEnrollment", f)
        if not m: continue
        wb = xlsx_min.read(os.path.join(d, f))
        sheet = next((k for k in wb if "LEA" in k and "School" not in k), None)
        hdr = wb[sheet][0]; i_name = hdr.index("LEA Name"); i_tot = hdr.index("Total K-12"); i_sy = hdr.index("School Year")
        for r in wb[sheet][1:]:
            if len(r) > i_tot and r[i_name] in LEA.values():
                sy_end = int(r[i_sy]); rows.append(dict(school_year=f"{sy_end - 1}-{str(sy_end)[2:]}",
                    district=[k for k, v in LEA.items() if v == r[i_name]][0], enrollment=int(r[i_tot]), enroll_source=f))
    e = pd.DataFrame(rows).drop_duplicates(["school_year", "district"], keep="last")
    # years before the earliest file: carry the earliest available count back (flagged)
    have = set(e.school_year); first = min(have)
    for sy in YEARS:
        if sy not in have:
            src = e[e.school_year == (first if sy < first else max(have))].copy()
            src["school_year"] = sy; src["enroll_source"] = "approx: carried from " + src.enroll_source
            e = pd.concat([e, src])
    return e.sort_values(["school_year", "district"])

# ---------------- daily share ----------------
COVID_START = dt.date(2020, 3, 16)  # statewide K-12 "soft closure" (in-person dismissal) through end of 2019-20 school year

def std_holidays(y0):
    """Days Utah districts are uniformly closed even if a source omits them: Labor Day, Thanksgiving Thu/Fri,
    Dec 25, Jan 1, MLK Day, Presidents Day."""
    from pandas.tseries.holiday import USLaborDay, USMartinLutherKingJr, USPresidentsDay
    out = set()
    out |= {x.date() for x in USLaborDay.dates(f"{y0}-09-01", f"{y0}-09-30")}
    tg = L.thanksgiving(y0); out |= {tg, tg + dt.timedelta(days=1)}
    out |= {dt.date(y0, 12, 25), dt.date(y0 + 1, 1, 1)}
    out |= {x.date() for x in USMartinLutherKingJr.dates(f"{y0+1}-01-01", f"{y0+1}-01-31")}
    out |= {x.date() for x in USPresidentsDay.dates(f"{y0+1}-02-01", f"{y0+1}-02-28")}
    return out

def build_daily(cal, enr):
    k12 = cal[cal.district.isin(DISTRICTS) & cal.start_date.notna()].copy()
    status = {}  # (district, sy) -> (first, last, closed set)
    for (d, sy), g in k12.groupby(["district", "school_year"]):
        f = g[g.event == "first_day"].start_date; l = g[g.event == "last_day"].start_date
        if f.empty or l.empty: continue
        closed = std_holidays(int(sy[:4]))
        for _, r in g[~g.event.isin(["first_day", "last_day"])].iterrows():
            closed |= set(L.daterange(r.start_date, r.end_date))
        status[(d, sy)] = (f.iloc[0], l.iloc[0], closed)
    ew = {(r.district, r.school_year): r.enrollment for r in enr.itertuples()}
    out = []
    for day in pd.date_range("2016-07-01", "2027-06-30"):
        day = day.date(); sy = L.sy_of(day)
        tot = sum(ew.get((d, sy), 0) for d in DISTRICTS)
        known = ins = inp = 0; nk = 0
        for d in DISTRICTS:
            w = ew.get((d, sy), 0); st = status.get((d, sy))
            if st is None: continue
            f, l, closed = st; nk += 1; known += w
            on = day.weekday() < 5 and f <= day <= l and day not in closed
            ins += w * on; inp += w * (on and not (sy == "2019-20" and day >= COVID_START))
        out.append(dict(date=day, school_year=sy,
                        share_in_session=round(ins / known, 4) if known else None,
                        share_in_person=round(inp / known, 4) if known else None,
                        coverage_enrollment_share=round(known / tot, 4) if tot else None,
                        n_districts_known=nk))
    df = pd.DataFrame(out)
    df.to_csv(OUT_DAY, index=False)
    return df

if __name__ == "__main__":
    cal = build_calendar()
    enr = enrollment(); enr.to_csv(os.path.join(RAW, "usbe", "district_enrollment_used.csv"), index=False)
    day = build_daily(cal, enr)
    k = cal[cal.district.isin(DISTRICTS)]
    cov = k[k.event.isin(["first_day", "last_day"])].groupby(["district", "school_year"]).event.nunique().unstack()
    print(cov.fillna(0).astype(int).to_string())
    print(cal.event.value_counts().to_string())
    print(day.describe().to_string())
