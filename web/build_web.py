# Build the standalone demo (docs/index.html, served by GitHub Pages) from the current design (design/Hospital Signals.dc.html, version 9b).
# Usage: python3 web/build_web.py   (from the repo root)
import re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
src = (root / "design" / "Hospital Signals.dc.html").read_text()
a = src.index("<x-import"); a = src.index(">", a) + 1; b = src.index("</x-import>", a)
screen = src[a:b].strip()
logic = re.search(r'<script type="text/x-dc"[^>]*>(.*?)</script>', src, re.S).group(1)
runtime = (root / "web" / "runtime.js").read_text()
page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Hospital Signals">
<meta name="theme-color" content="#ffffff">
<title>Hospital Signals</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
  html, body {{ margin: 0; height: 100%; background: #f1f0f5; font-family: 'Manrope', system-ui, sans-serif; }}
  button {{ font-family: inherit; }}
  #app {{ min-height: 100%; display: flex; align-items: center; justify-content: center; }}
  .device {{ width: 402px; height: min(874px, calc(100vh - 48px)); border-radius: 48px; overflow: hidden; background: #fff; position: relative;
            box-shadow: 0 40px 80px rgba(0,0,0,.18), 0 0 0 1px rgba(0,0,0,.12); margin: 24px 0; }}
  .screen {{ height: 100%; overflow-y: auto; -webkit-overflow-scrolling: touch; }}
  @media (max-width: 500px) {{
    #app {{ display: block; }}
    .device {{ width: 100%; height: 100dvh; border-radius: 0; box-shadow: none; margin: 0; }}
    .screen > div {{ padding-top: max(24px, env(safe-area-inset-top)) !important; }}
  }}
</style>
</head>
<body>
<div id="app"></div>
<template id="screen"><x-import>{screen}</x-import></template>
<script>
{runtime}
</script>
<script>
{logic}
window.addEventListener('DOMContentLoaded', () => mountDC(document.getElementById('screen'), Component, document.getElementById('app')));
</script>
</body>
</html>
'''
out = root / "docs" / "index.html"; out.parent.mkdir(exist_ok=True); out.write_text(page)
print("wrote", out, len(page), "bytes")
