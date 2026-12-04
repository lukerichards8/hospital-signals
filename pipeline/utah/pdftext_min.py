"""Minimal PDF text extraction (Flate streams + TJ/Tj operators) — no third-party deps.
Works for simple WinAnsi-encoded PDFs (e.g. SLC airport statistics summaries)."""
import re, zlib

def _unescape(s: bytes) -> str:
    s = re.sub(rb"\\([nrtbf()\\])", lambda m: {b"n": b"\n", b"r": b"", b"t": b" ", b"b": b"", b"f": b""}.get(m.group(1), m.group(1)), s)
    s = re.sub(rb"\\(\d{1,3})", lambda m: bytes([int(m.group(1), 8) & 255]), s)
    return s.decode("latin-1")

def lines(path, gap=800):
    """Return list of text 'lines' (one per TJ/Tj op); kerning gaps > gap thousandths become ' | '."""
    d = open(path, "rb").read()
    out = []
    for m in re.finditer(rb"stream\r?\n", d):
        s = m.end(); e = d.find(b"endstream", s)
        try: c = zlib.decompress(d[s:e])
        except Exception: continue
        if b"TJ" not in c and b"Tj" not in c: continue
        for op in re.finditer(rb"\[((?:\\.|[^\]\\])*)\]\s*TJ|\(((?:\\.|[^)\\])*)\)\s*Tj", c, re.S):
            if op.group(2) is not None:
                out.append(_unescape(op.group(2))); continue
            buf = ""
            for t in re.finditer(rb"\(((?:\\.|[^)\\])*)\)|(-?\d*\.?\d+)", op.group(1)):
                if t.group(1) is not None: buf += _unescape(t.group(1))
                elif float(t.group(2)) < -gap: buf += " | "
            out.append(buf)
    return out
