# Section 5: same as 4a, with the Info screen's predictive-power block comparing against "same week last year" and "next week = this week".
import json, pandas as pd
g = {}; exec(open("scripts/utah/v4_build.py").read(), g)
INFO, TOP, SIMPLE, REST, DETAIL, P_ROOT = (g[k] for k in ["INFO", "TOP", "SIMPLE", "REST", "DETAIL", "P_ROOT"])
R = pd.read_csv("out/utah/baseline_comparison.csv")
pick = [("Utah statewide", "Flu admissions / wk", "Utah flu admissions", "/wk"), ("Utah statewide", "COVID admissions / wk", "Utah COVID admissions", "/wk"),
        ("Utah statewide", "Beds in use", "Utah beds in use", " beds"), ("Intermountain Medical Center", "ED visits / wk", "Intermountain ER visits", " visits/wk"),
        ("Intermountain Medical Center", "COVID admissions / wk", "Intermountain COVID admissions", "/wk"), ("Primary Children's", "ED visits / wk", "Primary Children's ER visits", " visits/wk")]
acc = []
for w, t, nm, u in pick:
    r = R[(R["where"] == w) & (R.target == t)].iloc[0]
    acc.append({"name": nm, "miss": f"±{r.model:,.0f}{u}", "ly": f"{r.vs_same_week_last_year:.0f}%", "lyW": f"{max(2, r.vs_same_week_last_year):.0f}%",
                "lw": f"{r.vs_last_week:.0f}%", "lwW": f"{max(2, r.vs_last_week):.0f}%", "lyMiss": f"±{r.same_week_last_year:,.0f}", "lwMiss": f"±{r.last_week:,.0f}"})
imc = R[(R["where"] == "Intermountain Medical Center") & (R.target == "ED visits / wk")].iloc[0]
json.dump({"acc2": acc, "example": f"Example: for Intermountain's weekly ER visits, “same week last year” missed by {imc.same_week_last_year:.0f} visits on average, “same as last week” by {imc.last_week:.0f}, and our forecast by {imc.model:.0f}."},
          open("out/utah/app_view5.json", "w"), separators=(",", ":"))

ACC2 = '''  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Predictive power</div>
    <div style="font-size:13px;line-height:1.5;color:#6e6888;text-wrap:pretty">How much smaller our misses were than two simple planning rules, on weeks the model had never seen.</div>
    <div style="display:flex;flex-wrap:wrap;gap:6px 14px;font-size:11.5px;color:#5d5779">
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:8px;border-radius:2px;background:#3d3275"></span>vs. “same week last year”</div>
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;height:8px;border-radius:2px;background:#b6aee0"></span>vs. “same as last week”</div>
    </div>
    <sc-for list="{{ P.acc2 }}" as="a" hint-placeholder-count="6">
      <div style="display:flex;flex-direction:column;gap:6px;padding:10px 0;border-bottom:1px solid #eeecf3">
        <div style="display:flex;justify-content:space-between;gap:8px;font-size:13.5px"><span style="font-weight:600">{{ a.name }}</span><span style="color:#8a85a3;white-space:nowrap">our miss {{ a.miss }}</span></div>
        <div style="display:flex;align-items:center;gap:8px"><span style="flex:1;height:8px;border-radius:3px;background:#f1eff7;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:{{ a.lyW }};background:#3d3275;border-radius:3px"></span></span><span style="font-size:12.5px;font-weight:700;color:#3d3275;width:84px;text-align:right">{{ a.ly }} better</span></div>
        <div style="display:flex;align-items:center;gap:8px"><span style="flex:1;height:8px;border-radius:3px;background:#f1eff7;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:{{ a.lwW }};background:#b6aee0;border-radius:3px"></span></span><span style="font-size:12.5px;font-weight:700;color:#7464c4;width:84px;text-align:right">{{ a.lw }} better</span></div>
      </div>
    </sc-for>
    <div style="font-size:13px;line-height:1.5;color:#5d5779;background:#f7f6fc;border-radius:10px;padding:11px 13px;text-wrap:pretty">{{ P.example }}</div>
    <div style="font-size:12px;line-height:1.5;color:#8a85a3;text-wrap:pretty">Last year is a poor guide because flu and COVID waves arrive at different times and sizes each season. “Same as last week” is the hardest rule to beat, because load moves slowly.</div>
  </div>
'''
a = INFO.index('  <div style="display:flex;flex-direction:column;gap:10px">\n    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Predictive power</div>')
b = INFO.index('  <div style="display:flex;flex-direction:column;gap:14px">\n    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Replay')
INFO2 = INFO[:a] + ACC2 + INFO[b:]
body = P_ROOT + '\n<sc-if value="{{ P.isOv }}" hint-placeholder-val="{{ false }}">\n<div style="display:flex;flex-direction:column;gap:22px">\n' + TOP + SIMPLE + REST + '</div>\n</sc-if>\n' + DETAIL + INFO2 + '</div>'
section = ('<section class="dv-turn" id="t5">\n<div class="dv-thd"><a class="dv-tid" href="#t5">5</a><span class="dv-tname">Predictive power vs. last year and last week</span></div>\n'
  '<p class="dv-sub">Same as <a class="dv-oid" href="#4a">4a</a>, opened on its Info screen. Predictive power now compares our forecast with two rules planners actually use: “same week last year” and “same as last week”, on the same held-out weeks. Tap Back for the overview.</p>\n<div class="dv-opts">\n'
  '<div class="dv-opt" id="5a">\n<div class="dv-olabel"><a class="dv-oid" href="#5a">5a</a>Info: model vs. last year and last week</div>\n'
  '<x-import component-from-global-scope="IOSDevice" from="./ios-frame.jsx" hint-size="402px,874px">\n' + body + '\n</x-import>\n</div>\n</div>\n</section>\n').replace("P.", "p5a.")
open("scripts/utah/v5_section.html", "w").write(section)
print(json.load(open("out/utah/app_view5.json")))
