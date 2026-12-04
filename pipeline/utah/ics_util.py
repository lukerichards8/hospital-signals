"""Tiny iCalendar (RFC 5545) VEVENT reader: returns list of dicts with summary, start, end (all-day aware)."""
import re, datetime as dt

def _unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text)

def _date(v):
    v = v.strip()
    d = dt.datetime.strptime(v[:8], "%Y%m%d").date()
    return d, len(v) == 8

def events(text):
    out = []
    for blk in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", _unfold(text), re.S):
        e = {}
        for line in blk.strip().splitlines():
            if ":" not in line: continue
            k, v = line.split(":", 1); name = k.split(";")[0].upper()
            if name == "SUMMARY": e["summary"] = v.replace("\\,", ",").replace("\\;", ";").replace("\\n", " ").strip()
            elif name == "DTSTART": e["start"], e["allday"] = _date(v)
            elif name == "DTEND": e["end_raw"], _ = _date(v)
            elif name == "RRULE": e["rrule"] = v
            elif name == "STATUS": e["status"] = v
        if "start" not in e: continue
        end = e.pop("end_raw", e["start"])
        # all-day DTEND is exclusive
        e["end"] = end - dt.timedelta(days=1) if e.get("allday") and end > e["start"] else end
        out.extend(_expand(e))
    return out

def _expand(e):
    """Expand simple RRULEs (FREQ=DAILY/WEEKLY with COUNT or UNTIL) into separate occurrences."""
    rr = e.get("rrule")
    if not rr: return [e]
    p = dict(kv.split("=", 1) for kv in rr.split(";") if "=" in kv)
    step = {"DAILY": 1, "WEEKLY": 7}.get(p.get("FREQ"))
    if not step or "BYDAY" in p and p.get("FREQ") == "WEEKLY" and "," in p["BYDAY"]:
        return [e]
    step *= int(p.get("INTERVAL", 1))
    n = int(p["COUNT"]) if "COUNT" in p else 10**4
    until = _date(p["UNTIL"])[0] if "UNTIL" in p else dt.date(2100, 1, 1)
    occ, d, dur = [], e["start"], e["end"] - e["start"]
    while len(occ) < n and d <= until and len(occ) < 400:
        x = dict(e); x["start"], x["end"] = d, d + dur; occ.append(x); d += dt.timedelta(days=step)
    return occ
