# Build section 3 (phones 3a and 3b) for the design page: HTML from templates + logic JS. Prints nothing; writes v3_section.html and v3_logic.js
P_ROOT = '<div ref="{{ P.ref }}" style="min-height:100%;background:#ffffff;padding:60px 22px 44px;box-sizing:border-box;font-family:\'Manrope\',system-ui,sans-serif;color:#2b2550;-webkit-font-smoothing:antialiased">'

TOP = '''  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:12px">
    <div style="display:flex;flex-direction:column;gap:2px;min-width:0">
      <div style="font-size:17px;font-weight:700;letter-spacing:-0.01em">{{ P.hosp.name }}</div>
      <div style="font-size:13px;color:#77718f">{{ P.hosp.place }}</div>
    </div>
    <button onClick="{{ P.openInfo }}" aria-label="About the data and model" style="flex:none;display:flex;align-items:center;gap:5px;border:1px solid #e6e3ef;background:#faf9fc;border-radius:999px;padding:5px 11px 5px 8px;font:600 12px 'Manrope',sans-serif;color:#5b4aa8;cursor:pointer"><span style="width:15px;height:15px;border-radius:50%;border:1.5px solid #7464c4;display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:700;box-sizing:border-box">i</span>Info</button>
  </div>
'''

HEAD = '''  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;align-items:center;gap:8px;font-size:12px;font-weight:600;color:#77718f"><span>Next week</span><span style="width:3px;height:3px;background:#b6aee0"></span><span>{{ P.week }}</span></div>
    <div style="font-size:40px;line-height:1.04;font-weight:500;letter-spacing:-0.035em;text-wrap:balance">Flu is arriving <span style="background:linear-gradient(90deg,#3d3275,#7464c4);-webkit-background-clip:text;background-clip:text;color:transparent">early.</span></div>
  </div>
'''

BARS = '''  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;align-items:baseline;justify-content:space-between;gap:8px"><div style="font-size:15px;font-weight:600">{{ P.load.title }}</div><div style="font-size:11px;color:#8a85a3">weeks starting</div></div>
    <div style="position:relative;height:120px;display:flex;align-items:flex-end;gap:5px;padding-top:16px">
      <sc-for list="{{ P.load.bars }}" as="b" hint-placeholder-count="10">
        <div style="flex:1;min-width:0;height:100%;position:relative">
          <div style="position:absolute;left:0;right:0;bottom:0;height:{{ b.h }};background:{{ b.c }};border-radius:3px 3px 0 0"></div>
          <div style="display:{{ b.wh }};position:absolute;left:50%;width:1.5px;margin-left:-0.75px;bottom:{{ b.lo }};top:calc(100% - {{ b.hi }});background:#2b2550;opacity:.55"></div>
          <div style="position:absolute;left:-2px;right:-2px;bottom:{{ b.typ }};border-top:1.5px dashed #2b2550;opacity:.45"></div>
        </div>
      </sc-for>
    </div>
    <div style="display:flex;gap:5px">
      <sc-for list="{{ P.load.bars }}" as="b" hint-placeholder-count="10"><div style="flex:1;min-width:0;text-align:center;font-size:9.5px;color:#8a85a3;font-weight:{{ b.fw }};white-space:nowrap;overflow:hidden">{{ b.short }}</div></sc-for>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:6px 14px;font-size:11px;color:#77718f">
      <div style="display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;background:#d8d3ee;border-radius:2px"></span>Reported</div>
      <div style="display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;background:#5b4aa8;border-radius:2px"></span>Forecast + likely range</div>
      <div style="display:flex;align-items:center;gap:5px"><span style="width:12px;border-top:1.5px dashed #2b2550;opacity:.6"></span>Typical for that week</div>
    </div>
    <div style="font-size:14.5px;line-height:1.5;color:#3a3360;text-wrap:pretty">{{ P.load.sentence }}</div>
    <sc-if value="{{ P.hosp.est }}" hint-placeholder-val="{{ true }}"><div style="font-size:11.5px;line-height:1.5;color:#77718f;text-wrap:pretty">Estimated from the Utah forecast and this hospital's past share. Details in Info.</div></sc-if>
  </div>
'''

ILL = '''  <div style="display:flex;flex-direction:column;gap:12px">
    <div style="display:flex;align-items:baseline;justify-content:space-between"><div style="font-size:15px;font-weight:600">Utah illness mix, next week</div><div style="font-size:11px;color:#8a85a3">admissions</div></div>
    <sc-for list="{{ P.illness }}" as="il" hint-placeholder-count="3">
      <div style="display:flex;flex-direction:column;gap:6px">
        <div style="display:flex;align-items:baseline;gap:8px"><div style="font-size:14px;font-weight:600;width:56px">{{ il.name }}</div><div style="font-size:18px;font-weight:600;letter-spacing:-0.02em">{{ il.pred }}</div><div style="font-size:12px;color:#8a85a3;flex:1">likely {{ il.range }}</div><div style="font-size:12px;font-weight:700;color:{{ il.vsColor }}">{{ il.vs }}</div></div>
        <div style="position:relative;height:10px;border-radius:3px;background:#f1eff7">
          <div style="position:absolute;top:0;bottom:0;left:{{ il.lowL }};width:{{ il.rangeW }};background:#ddd8ef;border-radius:3px"></div>
          <div style="position:absolute;top:2px;bottom:2px;left:0;width:{{ il.barW }};background:{{ il.barC }};border-radius:2px"></div>
          <div style="position:absolute;top:-3px;bottom:-3px;left:{{ il.typL }};width:2px;background:#2b2550"></div>
        </div>
      </div>
    </sc-for>
    <div style="font-size:11px;color:#77718f">Dark bar: forecast · light band: likely range · tick: typical for this week</div>
  </div>
'''

DIVIDER = '''  <div style="display:flex;align-items:center;margin:2px 0"><div style="width:6px;height:6px;border:1px solid #b6aee0;flex:none"></div><div style="flex:1;border-top:1px solid #d9d4ef"></div><div style="width:6px;height:6px;border:1px solid #b6aee0;flex:none"></div></div>
'''

EFF_ROW = '''<sc-if value="{{ s.hasEff }}" hint-placeholder-val="{{ true }}">
              <div style="display:flex;flex-direction:column;gap:6px;width:100%">
                <sc-for list="{{ s.effects }}" as="e" hint-placeholder-count="1">
                  <div style="display:flex;align-items:center;gap:8px;width:100%"><span style="font-size:12px;color:#5d5779;width:104px;flex:none">{{ e.t }}</span><span style="flex:1;height:6px;border-radius:3px;background:#f1eff7;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:{{ e.w }};background:{{ e.c }};border-radius:3px"></span></span><span style="font-size:12.5px;font-weight:700;color:{{ e.c }};width:46px;text-align:right">{{ e.v }}</span></div>
                </sc-for>
              </div>
            </sc-if>
            <sc-if value="{{ s.noEff }}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#8a85a3">Not used by the forecast · context only</div></sc-if>'''

CARDS_A = '''  <div style="display:flex;flex-direction:column;gap:12px">
    <div style="display:flex;flex-direction:column;gap:3px"><div style="font-size:22px;font-weight:500;letter-spacing:-0.02em">Signals</div><div style="font-size:12px;color:#8a85a3;line-height:1.4">Bars show how much each signal moves next week's forecast, compared with leaving it out.</div></div>
    <sc-for list="{{ P.signals }}" as="s" hint-placeholder-count="7">
      <button onClick="{{ s.open }}" style="text-align:left;font-family:inherit;color:inherit;border:1px solid #e8e6ef;border-radius:14px;background:#fbfbfc;padding:15px 15px 13px;display:flex;flex-direction:column;gap:11px;cursor:pointer;width:100%">
        <div style="display:flex;gap:12px;align-items:flex-start;width:100%">
          <div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:4px">
            <div style="font-size:12px;font-weight:600;color:#77718f">{{ s.name }}</div>
            <div style="font-size:15px;font-weight:600;line-height:1.3;letter-spacing:-0.01em;text-wrap:pretty">{{ s.headline }}</div>
          </div>
          <svg width="56" height="28" viewBox="0 0 56 28" style="flex:none;margin-top:4px;overflow:visible" aria-hidden="true"><path d="{{ s.spark }}" style="fill:none;stroke:#6656ab;stroke-width:1.6;stroke-linejoin:round;stroke-linecap:round"></path></svg>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;padding-top:10px;border-top:1px solid #eeecf3;width:100%">
          <div style="font-size:10.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#8a85a3">Effect on next week's forecast</div>
            ''' + EFF_ROW + '''
        </div>
      </button>
    </sc-for>
  </div>
'''

DRIVERS = '''  <div style="display:flex;flex-direction:column;gap:14px">
    <div style="display:flex;flex-wrap:wrap;gap:6px">
      <sc-for list="{{ P.dtabs }}" as="d" hint-placeholder-count="3"><button onClick="{{ d.pick }}" style="border:1px solid {{ d.bd }};border-radius:999px;padding:6px 12px;font:600 12px 'Manrope',sans-serif;cursor:pointer;background:{{ d.bg }};color:{{ d.fg }}">{{ d.label }}</button></sc-for>
    </div>
    <div style="display:flex;align-items:baseline;gap:10px"><div style="font-size:44px;font-weight:500;letter-spacing:-0.04em;color:#a39dbd">{{ P.drv.from }}</div><div style="font-size:26px;color:#b6aee0">→</div><div style="font-size:44px;font-weight:600;letter-spacing:-0.04em">{{ P.drv.to }}</div></div>
    <div style="font-size:13px;color:#6e6888;line-height:1.45;margin-top:-8px">{{ P.drv.sentence }}</div>
    <div style="display:flex;flex-direction:column;gap:4px">
      <div style="display:flex;justify-content:space-between;font-size:10.5px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#8a85a3"><span>Pulls down</span><span>What's moving it</span><span>Pushes up</span></div>
      <sc-for list="{{ P.drv.rows }}" as="r" hint-placeholder-count="4">
        <div style="display:flex;flex-direction:column;gap:5px;padding:10px 0;border-bottom:1px solid #eeecf3">
          <div style="display:flex;align-items:baseline;justify-content:space-between;gap:8px"><span style="font-size:14px;font-weight:600">{{ r.name }}</span><span style="font-size:13px;font-weight:700;color:{{ r.c }}">{{ r.eff }}</span></div>
          <div style="position:relative;height:8px;background:#f4f3f8;border-radius:2px"><div style="position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:#b6aee0"></div><div style="position:absolute;top:0;bottom:0;left:{{ r.left }};width:{{ r.w }};background:{{ r.c }};border-radius:2px"></div></div>
          <div style="font-size:12px;color:#8a85a3;line-height:1.4">{{ r.why }}</div>
        </div>
      </sc-for>
    </div>
  </div>
'''

CARDS_B = '''  <div style="display:flex;flex-direction:column;gap:6px">
    <div style="font-size:20px;font-weight:500;letter-spacing:-0.02em;padding-bottom:4px">Signals</div>
    <sc-for list="{{ P.signals }}" as="s" hint-placeholder-count="7">
      <button onClick="{{ s.open }}" style="text-align:left;font-family:inherit;color:inherit;border:0;border-bottom:1px solid #eeecf3;background:transparent;padding:12px 2px;display:flex;align-items:center;gap:12px;cursor:pointer;width:100%">
        <div style="flex:1;min-width:0;display:flex;flex-direction:column;gap:3px"><div style="font-size:14.5px;font-weight:600">{{ s.name }}</div><div style="font-size:12.5px;color:#77718f;line-height:1.35;text-wrap:pretty">{{ s.short }}</div></div>
        <div style="flex:none;display:flex;flex-direction:column;align-items:flex-end;gap:2px"><span style="font-size:13px;font-weight:700;color:{{ s.pillC }}">{{ s.pill }}</span><span style="font-size:10.5px;color:#8a85a3">{{ s.pillSub }}</span></div>
        <span style="font-size:18px;color:#b6aee0;line-height:1">›</span>
      </button>
    </sc-for>
  </div>
'''

DETAIL = '''<sc-if value="{{ P.isDet }}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:22px">
  <button onClick="{{ P.back }}" style="align-self:flex-start;display:flex;align-items:center;gap:6px;border:1px solid #e6e3ef;background:#faf9fc;border-radius:999px;padding:7px 14px 7px 11px;font:600 13px 'Manrope',sans-serif;color:#5b4aa8;cursor:pointer">‹ Overview</button>
  <div style="display:flex;flex-direction:column;gap:8px">
    <div style="font-size:34px;line-height:1.05;font-weight:500;letter-spacing:-0.035em">{{ P.sel.name }}</div>
    <div style="font-size:16px;line-height:1.45;color:#6e6888;text-wrap:pretty">{{ P.sel.headline }}</div>
  </div>
  <div style="padding:16px;background:#f7f6fc;border-radius:12px;display:flex;flex-direction:column;gap:10px">
    <div style="font-size:12px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#6656ab">In the forecast</div>
    <sc-if value="{{ P.sel.hasEff }}" hint-placeholder-val="{{ true }}">
      <sc-for list="{{ P.sel.effects }}" as="e" hint-placeholder-count="1">
        <div style="display:flex;align-items:center;gap:8px"><span style="font-size:13px;color:#3a3360;width:112px;flex:none">{{ e.t }}</span><span style="flex:1;height:8px;border-radius:3px;background:#e9e6f3;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:{{ e.w }};background:{{ e.c }};border-radius:3px"></span></span><span style="font-size:14px;font-weight:700;color:{{ e.c }};width:48px;text-align:right">{{ e.v }}</span></div>
      </sc-for>
    </sc-if>
    <div style="font-size:13px;line-height:1.5;color:#5d5779;text-wrap:pretty">{{ P.sel.effNote }}</div>
  </div>
  <sc-if value="{{ P.sel.hasChart }}" hint-placeholder-val="{{ true }}">
  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:12px;color:#8a85a3">{{ P.sel.unit }}</div>
    <svg viewBox="0 0 358 150" width="100%" style="display:block;overflow:visible" role="img" aria-label="This season compared with last season">
      <line x1="0" y1="150" x2="358" y2="150" style="stroke:#e6e3ef;stroke-width:1"></line>
      <path d="{{ P.sel.ly }}" style="fill:none;stroke:#b6aee0;stroke-width:1.5;stroke-dasharray:4 4"></path>
      <path d="{{ P.sel.line }}" style="fill:none;stroke:#5b4aa8;stroke-width:2;stroke-linejoin:round;stroke-linecap:round"></path>
    </svg>
    <div style="display:flex;justify-content:space-between;font-size:11px;color:#8a85a3"><span>{{ P.sel.from }}</span><span>{{ P.sel.to }}</span></div>
    <div style="display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:#6e6888">
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;border-top:2px solid #5b4aa8"></span>{{ P.sel.curLabel }}</div>
      <sc-if value="{{ P.sel.hasLy }}" hint-placeholder-val="{{ true }}"><div style="display:flex;align-items:center;gap:6px"><span style="width:14px;border-top:2px dashed #b6aee0"></span>Same weeks last year</div></sc-if>
    </div>
  </div>
  </sc-if>
  <div style="display:flex;flex-direction:column">
    <div style="font-size:18px;font-weight:600;letter-spacing:-0.01em;padding-bottom:6px">Current readings</div>
    <sc-for list="{{ P.sel.readings }}" as="rd" hint-placeholder-count="3">
      <div style="display:flex;align-items:baseline;gap:12px;padding:12px 0;border-bottom:1px solid #eeecf3">
        <div style="flex:1;min-width:0;font-size:14px;color:#3a3360">{{ rd.label }}</div>
        <div style="display:flex;flex-direction:column;align-items:flex-end;gap:1px"><div style="font-size:14px;font-weight:700">{{ rd.value }}</div><div style="font-size:11.5px;color:#8a85a3;text-align:right">{{ rd.note }}</div></div>
      </div>
    </sc-for>
  </div>
  <div style="font-size:14px;line-height:1.55;color:#5d5779;text-wrap:pretty">{{ P.sel.why }}</div>
  <sc-if value="{{ P.sel.hasActions }}" hint-placeholder-val="{{ true }}">
  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:18px;font-weight:600;letter-spacing:-0.01em">Suggested actions</div>
    <sc-for list="{{ P.sel.actions }}" as="a" hint-placeholder-count="2">
      <button onClick="{{ a.toggle }}" style="text-align:left;font-family:inherit;display:flex;align-items:flex-start;gap:12px;padding:13px 14px;border:1px solid #e8e6ef;border-radius:12px;background:#fbfbfc;cursor:pointer;width:100%">
        <span style="flex:none;width:16px;height:16px;margin-top:1px;border:1.5px solid #9d94c9;border-radius:4px;background:{{ a.box }};color:#fff;font-size:11px;font-weight:700;display:flex;align-items:center;justify-content:center;box-sizing:border-box">{{ a.check }}</span>
        <span style="font-size:14px;line-height:1.45;color:{{ a.fg }};text-decoration:{{ a.deco }};text-wrap:pretty">{{ a.text }}</span>
      </button>
    </sc-for>
  </div>
  </sc-if>
  <div style="font:11px/1.5 ui-monospace,Menlo,monospace;color:#8a85a3;padding-top:4px;border-top:1px solid #eeecf3">Source · {{ P.sel.source }}</div>
</div>
</sc-if>
'''

INFO = '''<sc-if value="{{ P.isInfo }}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:26px">
  <button onClick="{{ P.back }}" style="align-self:flex-start;display:flex;align-items:center;gap:6px;border:1px solid #e6e3ef;background:#faf9fc;border-radius:999px;padding:7px 14px 7px 11px;font:600 13px 'Manrope',sans-serif;color:#5b4aa8;cursor:pointer">‹ Back</button>
  <div style="font-size:34px;line-height:1.05;font-weight:500;letter-spacing:-0.035em">How this works</div>

  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:12px;font-weight:700;letter-spacing:.04em;text-transform:uppercase;color:#8a85a3">Settings · hospital</div>
    <div style="display:flex;flex-wrap:wrap;gap:6px">
      <sc-for list="{{ P.hosps }}" as="h" hint-placeholder-count="3"><button onClick="{{ h.pick }}" style="border:1px solid {{ h.bd }};border-radius:999px;padding:7px 12px;font:600 12.5px 'Manrope',sans-serif;cursor:pointer;background:{{ h.bg }};color:{{ h.fg }}">{{ h.short }}</button></sc-for>
    </div>
  </div>

  <div style="display:flex;flex-direction:column;gap:12px">
    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Where the data comes from</div>
    <div style="font-size:13.5px;line-height:1.5;color:#6e6888;text-wrap:pretty">14 public sources, refreshed daily or weekly. Solid lines feed the forecast; dashed lines are shown for context.</div>
    <div style="position:relative;height:500px">
      <svg viewBox="0 0 358 500" width="358" height="500" style="position:absolute;left:0;top:0;overflow:visible" aria-hidden="true">
        <sc-for list="{{ P.sources }}" as="src" hint-placeholder-count="14"><path d="{{ src.path }}" style="fill:none;stroke:{{ src.c }};stroke-width:1.6;stroke-dasharray:{{ src.dash }};opacity:{{ src.op }}"></path></sc-for>
      </svg>
      <sc-for list="{{ P.sources }}" as="src" hint-placeholder-count="14">
        <div style="position:absolute;left:0;top:{{ src.top }};width:116px;display:flex;flex-direction:column;gap:0">
          <div style="display:flex;align-items:center;gap:5px;font-size:11.5px;font-weight:700;color:#2b2550;white-space:nowrap"><span style="width:7px;height:7px;border-radius:50%;background:{{ src.c }};flex:none"></span>{{ src.name }}</div>
          <div style="font-size:9.5px;color:#8a85a3;padding-left:12px;white-space:nowrap">{{ src.what }}</div>
        </div>
      </sc-for>
      <div style="position:absolute;left:262px;top:205px;width:96px;height:90px;border-radius:14px;background:linear-gradient(160deg,#3d3275,#7464c4);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;box-shadow:0 8px 24px rgba(61,50,117,.3)">
        <div style="font-size:12px;font-weight:700">Forecast</div><div style="font-size:10px;opacity:.85">model</div><div style="font-size:10px;opacity:.85">→ this app</div>
      </div>
    </div>
    <div style="display:flex;flex-wrap:wrap;gap:6px 14px;font-size:11px;color:#77718f">
      <sc-for list="{{ P.legend }}" as="lg" hint-placeholder-count="5"><div style="display:flex;align-items:center;gap:5px"><span style="width:8px;height:8px;border-radius:50%;background:{{ lg.c }}"></span>{{ lg.name }}</div></sc-for>
    </div>
  </div>

  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">The model</div>
    <div style="font-size:14px;line-height:1.55;color:#5d5779;text-wrap:pretty">Each Saturday, a separate model for each measure predicts next week from everything known that day: the last three weeks, the same weeks in past years, holidays, and the outside signals that proved useful for that measure. It is a ridge regression, a linear model kept deliberately simple so a few years of weekly data can't fool it. It is retrained every week, and the likely range comes from its own past misses.</div>
    <div style="font-size:14px;line-height:1.55;color:#5d5779;text-wrap:pretty">Public per-hospital reporting stopped in April 2024, so hospital numbers today are the Utah forecast times that hospital's past share. Connecting a hospital's own census replaces the estimate with a true forecast.</div>
  </div>

  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Predictive power</div>
    <div style="font-size:13px;line-height:1.5;color:#6e6888">How much smaller its misses were than “next week = this week”, tested on weeks it had never seen.</div>
    <sc-for list="{{ P.acc }}" as="a" hint-placeholder-count="6">
      <div style="display:flex;flex-direction:column;gap:5px;padding:8px 0;border-bottom:1px solid #eeecf3">
        <div style="display:flex;justify-content:space-between;gap:8px;font-size:13.5px"><span style="font-weight:600">{{ a.name }}</span><span style="color:#8a85a3">typical miss {{ a.miss }}</span></div>
        <div style="display:flex;align-items:center;gap:8px"><span style="flex:1;height:8px;border-radius:3px;background:#f1eff7;position:relative"><span style="position:absolute;left:0;top:0;bottom:0;width:{{ a.w }};background:#5b4aa8;border-radius:3px"></span></span><span style="font-size:13px;font-weight:700;color:#5b4aa8;width:78px;text-align:right">{{ a.better }} better</span></div>
      </div>
    </sc-for>
  </div>

  <div style="display:flex;flex-direction:column;gap:14px">
    <div style="font-size:20px;font-weight:600;letter-spacing:-0.01em">Replay · winter 2023–24</div>
    <div style="font-size:13px;line-height:1.5;color:#6e6888;text-wrap:pretty">{{ P.rp.who }}: each week's forecast, made the week before, against what actually happened. Real per-hospital reports.</div>
    <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));padding:3px;border:1px solid #e6e3ef;border-radius:10px;background:#faf9fc">
      <sc-for list="{{ P.metrics }}" as="m" hint-placeholder-count="2"><button onClick="{{ m.pick }}" style="border:0;border-radius:7px;padding:7px 0;font:600 12.5px 'Manrope',sans-serif;cursor:pointer;background:{{ m.bg }};color:{{ m.fg }};box-shadow:{{ m.shadow }}">{{ m.label }}</button></sc-for>
    </div>
    <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">
      <div style="display:flex;flex-direction:column;gap:3px"><div style="font-size:22px;font-weight:600;color:#5b4aa8">{{ P.rp.mape }}</div><div style="font-size:12px;color:#77718f">typical miss</div></div>
      <div style="display:flex;flex-direction:column;gap:3px"><div style="font-size:22px;font-weight:600">{{ P.rp.peak }}</div><div style="font-size:12px;color:#77718f">actual peak</div></div>
      <div style="display:flex;flex-direction:column;gap:3px"><div style="font-size:22px;font-weight:600">{{ P.rp.peakF }}</div><div style="font-size:12px;color:#77718f">forecast that week</div></div>
    </div>
    <div style="font-size:12px;color:#8a85a3">{{ P.rp.unit }}</div>
    <svg viewBox="0 0 358 160" width="100%" style="display:block;overflow:visible" role="img" aria-label="Weekly forecast compared with actual load, winter 2023 to 2024">
      <line x1="0" y1="160" x2="358" y2="160" style="stroke:#e6e3ef;stroke-width:1"></line>
      <path d="{{ P.rp.actual }}" style="fill:none;stroke:#2b2550;stroke-width:2;stroke-linejoin:round;stroke-linecap:round"></path>
      <path d="{{ P.rp.pred }}" style="fill:none;stroke:#7464c4;stroke-width:2;stroke-dasharray:5 4;stroke-linejoin:round"></path>
    </svg>
    <div style="display:flex;justify-content:space-between;font-size:11px;color:#8a85a3"><span>{{ P.rp.from }}</span><span>{{ P.rp.lo }} – {{ P.rp.hi }}</span><span>{{ P.rp.to }}</span></div>
    <div style="display:flex;flex-wrap:wrap;gap:6px 16px;font-size:12px;color:#6e6888">
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;border-top:2px solid #2b2550"></span>Actual</div>
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;border-top:2px dashed #7464c4"></span>Forecast made the week before</div>
    </div>
  </div>
  <div style="font-size:11.5px;line-height:1.5;color:#8a85a3">{{ P.asof }}</div>
</div>
</sc-if>
'''

def phone(px, label, desc, overview):
    body = P_ROOT + '\n<sc-if value="{{ P.isOv }}" hint-placeholder-val="{{ true }}">\n<div style="display:flex;flex-direction:column;gap:22px">\n' + overview + '</div>\n</sc-if>\n' + DETAIL + INFO + '</div>'
    return (f'<div class="dv-opt" id="{px}">\n<div class="dv-olabel"><a class="dv-oid" href="#{px}">{px}</a>{desc}</div>\n'
            f'<x-import component-from-global-scope="IOSDevice" from="./ios-frame.jsx" hint-size="402px,874px">\n{body}\n</x-import>\n</div>\n').replace("P.", "p" + px + ".")

ov_a = TOP + HEAD + BARS + ILL + DIVIDER + CARDS_A
ov_b = TOP + '''  <div style="display:flex;flex-direction:column;gap:6px">
    <div style="display:flex;align-items:center;gap:8px;font-size:12px;font-weight:600;color:#77718f"><span>Next week</span><span style="width:3px;height:3px;background:#b6aee0"></span><span>{{ P.week }}</span></div>
    <div style="font-size:30px;line-height:1.1;font-weight:500;letter-spacing:-0.03em;text-wrap:balance">What's driving next week</div>
  </div>
''' + DRIVERS + DIVIDER + BARS + DIVIDER + CARDS_B

section = ('<section class="dv-turn" id="t3">\n<div class="dv-thd"><a class="dv-tid" href="#t3">3</a><span class="dv-tname">Info screen, load bars, and what the model predicts</span></div>\n'
           '<p class="dv-sub">Two takes on your notes, both from <a class="dv-oid" href="#2a">2a</a>. A small Info button (top right) opens one screen with the data-flow diagram, how the model works, its predictive power, the winter 2023–24 replay, and the hospital setting. '
           '<a class="dv-oid" href="#3a">3a</a> brings back load bars (weekly: the forecast is weekly) with a plain-English sentence, and each signal card shows how much it moves next week\'s forecast. '
           '<a class="dv-oid" href="#3b">3b</a> leads with what is driving the forecast: last week → next week, broken into the push and pull of each input.</p>\n<div class="dv-opts">\n'
           + phone("3a", "3a", "Load bars + each signal's effect on the forecast", ov_a)
           + phone("3b", "3b", "What's driving next week (push and pull)", ov_b)
           + '</div>\n</section>\n')
open("scripts/utah/v3_section.html", "w").write(section)

logic = r'''  v3vals(px) {
    const V = Component.V2, st = this.state, k = n => px + n, LV = Component.LV;
    const scr = st[k('scr')] || 'ov', hid = st[k('h')] || 'imc', met = st[k('m')] || 'ed', dt = st[k('t')] || 'flu', selId = st[k('sel')] || 'er';
    const ref = this['ref' + px] || (this['ref' + px] = React.createRef());
    const set = o => { const z = {}; Object.keys(o).forEach(n => z[k(n)] = o[n]); return z; };
    const seg = on => ({ bg: on ? '#ffffff' : 'transparent', fg: on ? '#2b2550' : '#8a85a3', shadow: on ? '0 1px 2px rgba(43,37,80,.12), 0 0 0 1px rgba(43,37,80,.05)' : 'none' });
    const chip = on => ({ bg: on ? '#2b2550' : '#ffffff', fg: on ? '#ffffff' : '#4a4466', bd: on ? '#2b2550' : '#e0dcec' });
    const shorts = { imc: 'Intermountain', pch: "Primary Children's", ut: 'All of Utah' };
    const hosp = V.hospitals.find(h => h.id === hid) || V.hospitals[0];
    const load = V.loads[hid]; const nb = load.bars.length;
    const lbars = load.bars.map((b, i) => ({ ...b, short: i >= nb - 2 ? (i === nb - 1 ? 'Next' : 'This') : (i % 2 ? '' : b.label) }));
    const go = (o, cb) => this.setState(set(o), () => this.toTop(ref));
    const sigs = V.signals.map((s, i) => {
      const ser = (s.series || []).filter(v => v !== null), mn = ser.length ? Math.min(...ser) : 0, mx = ser.length ? Math.max(...ser) : 1;
      const e0 = (s.effects || [])[0];
      return { ...s, i, noEff: !s.hasEff, spark: ser.length ? this.v2path(s.series, 56, 28, mn, mx === mn ? mn + 1 : mx) : '',
        pill: e0 ? e0.v : '—', pillC: e0 ? e0.c : '#a39dbd', pillSub: e0 ? e0.t.toLowerCase() : 'context only',
        open: () => go({ sel: s.id, scr: 'det' }) };
    }).sort((a, b) => (b.hasEff - a.hasEff) || (Math.abs(parseFloat((b.effects[0] || {}).v || '0').valueOf ? 0 : 0)) || (a.i - b.i));
    const s = sigs.find(x => x.id === selId) || sigs[0];
    const cur = s.series || [], ly = s.ly || [], all = cur.concat(ly).filter(v => v !== null);
    let mn = all.length ? Math.min(...all) : 0, mx = all.length ? Math.max(...all) : 1; const pad = (mx - mn) * 0.12 || 1; mn -= pad; mx += pad;
    const done = st.done;
    const sel = { ...s, line: this.v2path(cur, 358, 150, mn, mx), ly: ly.length ? this.v2path(ly, 358, 150, mn, mx) : '',
      hasChart: cur.length > 0, hasLy: ly.length > 0, hasActions: (s.actions || []).length > 0,
      from: s.id === 'weather' ? 'Dec 4' : '20 weeks ago', to: s.id === 'weather' ? 'Dec 10' : 'This week', curLabel: s.id === 'weather' ? 'Forecast' : 'This season',
      readings: s.readings.map(r => ({ label: r[0], value: r[1], note: r[2] })),
      actions: (s.actions || []).map((t, j) => { const key = px + s.id + j, on = !!done[key];
        return { text: t, check: on ? '✓' : '', box: on ? '#5b4aa8' : 'transparent', fg: on ? '#9a95b0' : '#2b2550', deco: on ? 'line-through' : 'none',
          toggle: () => this.setState(z => ({ done: { ...z.done, [key]: !z.done[key] } })) }; }) };
    const rk = hid === 'pch' ? 'pch' : 'imc', R = V.replay[rk][met];
    const vals = R.actual.concat(R.pred); let a = Math.min(...vals), b = Math.max(...vals); const p = (b - a) * 0.1; a -= p; b += p;
    const pk = R.actual.indexOf(Math.max(...R.actual)), f = n => Math.round(n).toLocaleString('en-US');
    const rp = { who: rk === 'pch' ? "Primary Children's" : 'Intermountain Medical Center', mape: R.mape + '%', peak: f(R.actual[pk]), peakF: f(R.pred[pk]),
      unit: met === 'ed' ? 'ER visits per week' : 'Inpatient beds in use (weekly average)', actual: this.v2path(R.actual, 358, 160, a, b), pred: this.v2path(R.pred, 358, 160, a, b),
      from: this.v2fmtDate(R.weeks[0]), to: this.v2fmtDate(R.weeks[R.weeks.length - 1]), lo: f(a + p), hi: f(b - p) };
    return { ref, hosp, load: { ...load, bars: lbars }, week: V.weekLabel, asof: V.asof,
      illness: V.illness.map(i => ({ ...i, barC: i.hot ? '#5b4aa8' : '#9d94c9', vsColor: i.hot ? '#c0503a' : '#77718f' })),
      signals: sigs, sel, rp, acc: V.accuracy, sources: V.sources, legend: V.legend,
      drv: V.drivers[dt],
      dtabs: ['flu', 'covid', 'beds'].map(t => ({ label: V.drivers[t].label, pick: () => this.setState(set({ t })), ...chip(t === dt) })),
      hosps: V.hospitals.map(h => ({ short: shorts[h.id], pick: () => this.setState(set({ h: h.id })), ...chip(h.id === hid) })),
      metrics: [['ed', 'ER visits'], ['beds', 'Beds in use']].map(([m, l]) => ({ label: l, pick: () => this.setState(set({ m })), ...seg(m === met) })),
      isOv: scr === 'ov', isDet: scr === 'det', isInfo: scr === 'info',
      openInfo: () => go({ scr: 'info' }), back: () => go({ scr: 'ov' }) };
  }
'''
open("scripts/utah/v3_logic.js", "w").write(logic)
