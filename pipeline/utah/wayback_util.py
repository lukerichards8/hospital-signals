"""Small polite helpers for the Internet Archive Wayback Machine (CDX search + raw snapshot fetch)."""
import os, time, hashlib, requests
H = {"User-Agent": "Mozilla/5.0 (research data pull; python-requests)"}
CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data/raw/utah/calendar/schools/wayback")
os.makedirs(CACHE, exist_ok=True)

def cdx(url, match="prefix", filters=(), collapse="urlkey", limit=2000, fl="timestamp,original,mimetype,statuscode", **kw):
    p = {"url": url, "matchType": match, "output": "json", "fl": fl, "limit": limit}
    if collapse: p["collapse"] = collapse
    p.update(kw)
    q = [("filter", f) for f in filters]
    for attempt in range(4):
        try:
            r = requests.get("https://web.archive.org/cdx/search/cdx", params=list(p.items()) + q, headers=H, timeout=120)
            if r.status_code == 200:
                j = r.json() if r.text.strip() else []
                time.sleep(1.5)
                return [dict(zip(j[0], row)) for row in j[1:]] if j else []
        except Exception as e:
            pass
        time.sleep(5 * (attempt + 1))
    return []

def get(ts, original, binary=False):
    """Fetch raw archived bytes (id_ flag = original content, no Wayback toolbar). Cached on disk."""
    key = hashlib.md5(f"{ts}|{original}".encode()).hexdigest()
    fn = os.path.join(CACHE, key + (".bin" if binary else ".html"))
    if os.path.exists(fn):
        return open(fn, "rb").read()
    url = f"https://web.archive.org/web/{ts}id_/{original}"
    for attempt in range(4):
        try:
            r = requests.get(url, headers=H, timeout=120)
            if r.status_code == 200:
                open(fn, "wb").write(r.content)
                with open(os.path.join(CACHE, "index.tsv"), "a") as f: f.write(f"{key}\t{ts}\t{original}\n")
                time.sleep(1.5)
                return r.content
            if r.status_code == 404: return None
        except Exception:
            pass
        time.sleep(5 * (attempt + 1))
    return None
