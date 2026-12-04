"""Helpers to turn district calendar feeds (ICS) / school-day lists into key school-calendar events.

Event vocabulary (school_calendar_ut.csv `event`):
  first_day, last_day, fall_break, thanksgiving_break, winter_break, spring_break,
  other_closure (multi-weekday no-school run not in the above), single_day_closure,
  semester_fall / semester_spring (universities), not_found (year not located; no dates invented).
Spans are reported as the no-school WEEKDAYS (start = first weekday off, end = last weekday off).
"""
import re, datetime as dt
from collections import defaultdict

FIRST = re.compile(r"(?i)(first day of school|school begins|first day for students|students'? first day|^first day$)")
FIRST_EXCL = re.compile(r"(?i)(kindergarten|second|third|fourth|2nd|3rd|4th|term|semester|quarter|teacher|preschool|year[- ]round|track)")
LAST = re.compile(r"(?i)(last day of school|last day for students|students'? last day)")
LAST_EXCL = re.compile(r"(?i)(kindergarten|term|semester|quarter|teacher|preschool|seniors?)")
NOSCHOOL = re.compile(r"(?i)(no school|no classes|break|vacation|recess|holiday|closed for holiday|comp day|"
                      r"teacher prep|teacher (work|development) day$|professional dev|records day|dismissal|snow day|uea)")
PARTIAL = re.compile(r"(?i)(kindergarten|elementary only|for elementary|secondary only|secondary$|\(secondary|minimum|half day|"
                     r"early out|afternoon|online learning|distance learning|employee|office closed|teachers? back|"
                     r"holiday decor|holiday concert|holiday program|day of service)")

def sy_of(d):
    return f"{d.year}-{str(d.year + 1)[2:]}" if d.month >= 7 else f"{d.year - 1}-{str(d.year)[2:]}"

def daterange(a, b):
    d = a
    while d <= b:
        yield d; d += dt.timedelta(days=1)

def runs(days):
    """Group sorted weekdays into runs allowing weekend gaps."""
    days = sorted(set(d for d in days if d.weekday() < 5)); out = []
    for d in days:
        if out:
            prev = out[-1][-1]; gap = [x for x in daterange(prev + dt.timedelta(days=1), d - dt.timedelta(days=1)) if x.weekday() < 5]
            if not gap: out[-1].append(d); continue
        out.append([d])
    return out

def thanksgiving(y):
    d = dt.date(y, 11, 1); d += dt.timedelta(days=(3 - d.weekday()) % 7); return d + dt.timedelta(days=21)

def classify(run, names):
    a, b = run[0], run[-1]; nm = " ".join(names).lower(); n = len(run)
    if any(x == thanksgiving(x.year) for x in run): return "thanksgiving_break"
    if any((x.month, x.day) in {(12, 25), (1, 1)} for x in run) or (("christmas" in nm or "winter" in nm) and a.month in (12, 1)):
        return "winter_break"
    if n == 1: return "single_day_closure"
    if a.month in (3, 4) and ("spring" in nm or n >= 4): return "spring_break"
    if a.month in (10, 11) and a < thanksgiving(a.year) - dt.timedelta(days=3) and ("fall" in nm or "uea" in nm or "autumn" in nm or a.month == 10):
        return "fall_break"
    return "other_closure"

def key_events(school_days=None, closures=None, first=None, last=None):
    """school_days: set of in-session dates (optional). closures: {date: [names]} of no-school days.
    first/last: dates. Returns list of (event, start, end, note)."""
    closures = closures or {}
    if school_days:
        first = first or min(school_days); last = last or max(school_days)
        for d in daterange(first, last):
            if d.weekday() < 5 and d not in school_days: closures.setdefault(d, [])
    out = []
    if first: out.append(("first_day", first, first, ""))
    if last: out.append(("last_day", last, last, ""))
    days = [d for d in closures if (first is None or d > first) and (last is None or d < last)]
    labelled = []
    for r in runs(days):
        names = sorted(set(n for d in r for n in closures.get(d, []) if n))
        labelled.append([classify(r, names), r, names])
    # at most one spring/fall break per year: keep the longest, demote others
    for ev in ("spring_break", "fall_break"):
        cands = [x for x in labelled if x[0] == ev]
        if len(cands) > 1:
            keep = max(cands, key=lambda x: len(x[1]))
            for x in cands:
                if x is not keep: x[0] = "other_closure" if len(x[1]) > 1 else "single_day_closure"
    for ev, r, names in labelled:
        out.append((ev, r[0], r[-1], "; ".join(names)[:200]))
    return out

def from_ics(events, first_re=FIRST, last_re=LAST, school_day_re=None):
    """Return {school_year: dict(first, last, closures, school_days)} from parsed ICS events."""
    by = defaultdict(lambda: {"first": None, "last": None, "closures": defaultdict(list), "school_days": set()})
    for e in events:
        s = (e.get("summary") or "").strip(); a, b = e["start"], e["end"]
        if e.get("status", "").upper() == "CANCELLED": continue
        sy = sy_of(a); rec = by[sy]
        if school_day_re and school_day_re.search(s):
            rec["school_days"].add(a)
        core = re.split(r"[(\[]", s)[0]  # ignore parenthetical qualifiers, e.g. "(Kindergarten begins Aug 19)"
        if first_re.search(s) and not FIRST_EXCL.search(core) and a.month in (7, 8, 9):
            rec["first"] = a if rec["first"] is None else min(rec["first"], a)
        q4 = re.search(r"(?i)last day of (quarter 4|fourth (term|quarter)|4th (term|quarter))", s)
        if ((last_re.search(s) and not LAST_EXCL.search(core)) or q4) and a.month in (5, 6):
            rec["last"] = a if rec["last"] is None else max(rec["last"], a)
        if NOSCHOOL.search(s) and not PARTIAL.search(s) and (b - a).days < 25:
            for d in daterange(a, b):
                by[sy_of(d)]["closures"][d].append(re.sub(r"\s+", " ", s)[:60])
    return by
