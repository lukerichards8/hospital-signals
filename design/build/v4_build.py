# Section 4: three 1d-style hero versions above the fold (4a simple weekly bars, 4b ER visits stacked by illness, 4c Utah admissions stacked by illness).
import json
g = {}; exec(open("scripts/utah/v3_build.py").read(), g)   # reuse 3a templates (TOP, ILL, CARDS_A, DETAIL, INFO, DIVIDER, P_ROOT)
TOP, ILL, CARDS_A, DETAIL, INFO, DIVIDER, P_ROOT = (g[k] for k in ["TOP", "ILL", "CARDS_A", "DETAIL", "INFO", "DIVIDER", "P_ROOT"])

TITLE = '''  <div style="display:flex;flex-direction:column;gap:10px">
    <div style="display:flex;align-items:center;gap:8px;font-size:12px;font-weight:600;color:#77718f"><span>{{ P.kicker }}</span><span style="width:3px;height:3px;background:#b6aee0"></span><span>{{ P.week }}</span></div>
    <div style="font-size:40px;line-height:1.04;font-weight:500;letter-spacing:-0.035em;text-wrap:balance">{{ P.hero.t1 }} <span style="background:linear-gradient(90deg,#3d3275,#7464c4);-webkit-background-clip:text;background-clip:text;color:transparent">{{ P.hero.t2 }}</span></div>
  </div>
  <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px">
    <sc-for list="{{ P.hero.stats }}" as="st" hint-placeholder-count="3"><div style="display:flex;flex-direction:column;gap:3px"><div style="font-size:24px;font-weight:600;letter-spacing:-0.02em;color:{{ st.c }};white-space:nowrap">{{ st.v }}</div><div style="font-size:12px;color:#77718f">{{ st.l }}</div></div></sc-for>
  </div>
'''
LABELS = '''    <div style="display:flex;gap:6px">
      <sc-for list="{{ P.hero.bars }}" as="b" hint-placeholder-count="9"><div style="flex:1;min-width:0;text-align:center;font-size:10px;color:{{ b.fc }};font-weight:{{ b.fw }};white-space:nowrap">{{ b.label }}</div></sc-for>
    </div>
'''
SIMPLE = TITLE + '''  <div style="display:flex;flex-direction:column;gap:6px">
    <div style="position:relative;height:118px;display:flex;align-items:flex-end;gap:6px;padding-top:18px">
      <div style="position:absolute;left:0;right:0;bottom:{{ P.hero.typ }};border-top:1px dashed #a9a2cf;z-index:1"></div>
      <sc-for list="{{ P.hero.bars }}" as="b" hint-placeholder-count="9">
        <div style="flex:1;min-width:0;height:100%;position:relative">
          <div style="position:absolute;left:0;right:0;bottom:0;height:{{ b.h }};background:{{ b.c }};border:{{ b.bd }};box-sizing:border-box;border-radius:3px 3px 0 0"></div>
          <div style="display:{{ b.tagD }};position:absolute;left:-6px;right:-6px;bottom:calc({{ b.h }} + 4px);text-align:center;font-size:9px;font-weight:700;letter-spacing:.03em;text-transform:uppercase;color:{{ b.tagC }}">{{ b.tag }}</div>
        </div>
      </sc-for>
    </div>
''' + LABELS + '''    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;font-size:11px;color:#8a85a3">
      <div style="display:flex;align-items:center;gap:6px"><span style="width:14px;border-top:1px dashed #a9a2cf"></span>{{ P.hero.typLabel }}</div>
      <div style="display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;border:1.5px dashed #c9c2e6;box-sizing:border-box;border-radius:2px"></span>Not reported yet</div>
    </div>
  </div>
'''
def stacked(src):
    return TITLE + '''  <div style="display:flex;flex-direction:column;gap:6px">
    <div style="position:relative;height:130px;display:flex;align-items:flex-end;gap:6px;padding-top:18px">
      <sc-for list="{{ ''' + src + '''.bars }}" as="b" hint-placeholder-count="9">
        <div style="flex:1;min-width:0;height:100%;position:relative">
          <div style="position:absolute;left:0;right:0;bottom:0;height:{{ b.h }};border:{{ b.bd }};box-sizing:border-box;border-radius:3px 3px 0 0;overflow:hidden;display:flex;flex-direction:column;justify-content:flex-end;opacity:{{ b.op }}">
            <sc-for list="{{ b.parts }}" as="pt" hint-placeholder-count="3"><div style="flex:none;height:{{ pt.hh }};background:{{ pt.c }}"></div></sc-for>
          </div>
          <div style="display:{{ b.tagD }};position:absolute;left:-6px;right:-6px;bottom:calc({{ b.h }} + 4px);text-align:center;font-size:9px;font-weight:700;letter-spacing:.03em;text-transform:uppercase;color:{{ b.tagC }}">Forecast</div>
        </div>
      </sc-for>
    </div>
''' + LABELS + '''    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:6px 14px;font-size:11px;color:#77718f">
      <sc-for list="{{ ''' + src + '''.legend }}" as="lg" hint-placeholder-count="4"><div style="display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;border-radius:2px;background:{{ lg.c }}"></span>{{ lg.n }}</div></sc-for>
      <div style="display:flex;align-items:center;gap:5px"><span style="width:10px;height:10px;border:1.5px dashed #c9c2e6;box-sizing:border-box;border-radius:2px"></span>Not reported yet</div>
    </div>
  </div>
'''
REST = DIVIDER + ILL + DIVIDER + CARDS_A
def phone(px, desc, overview):
    body = P_ROOT + '\n<sc-if value="{{ P.isOv }}" hint-placeholder-val="{{ true }}">\n<div style="display:flex;flex-direction:column;gap:22px">\n' + overview + '</div>\n</sc-if>\n' + DETAIL + INFO + '</div>'
    return (f'<div class="dv-opt" id="{px}">\n<div class="dv-olabel"><a class="dv-oid" href="#{px}">{px}</a>{desc}</div>\n'
            f'<x-import component-from-global-scope="IOSDevice" from="./ios-frame.jsx" hint-size="402px,874px">\n{body}\n</x-import>\n</div>\n').replace("P.", "p" + px + ".")
section = ('<section class="dv-turn" id="t4">\n<div class="dv-thd"><a class="dv-tid" href="#t4">4</a><span class="dv-tname">Above the fold, back to 1d\'s simplicity</span></div>\n'
  '<p class="dv-sub">Three versions of the top of the screen in the style of <a class="dv-oid" href="#1d">1d</a>: a title that says whether next week is busier, lighter or typical, three numbers, and bars. Bars are weeks (the forecast is weekly), labeled by the date each week starts; the forecast week is the dark bar marked “Forecast”, and the dashed box is the week whose report has not come in yet. '
  'Everything below the fold is the same as <a class="dv-oid" href="#3a">3a</a>; Info works the same way.</p>\n<div class="dv-opts">\n'
  + phone("4a", "Simple: total load, forecast week highlighted", TOP + SIMPLE + REST)
  + phone("4b", "ER visits stacked by illness", TOP + stacked("P.stk") + REST)
  + phone("4c", "Utah admissions stacked by illness", TOP + stacked("P.stk") + REST)
  + '</div>\n</section>\n')
open("scripts/utah/v4_section.html", "w").write(section)
open("scripts/utah/v4_logic.js", "w").write(r'''  v4vals(px, mode) {
    const base = this.v3vals(px), V4 = Component.V4, st = this.state, hid = st[px + 'h'] || 'imc';
    const h = V4.heroes[hid], weeks = h.bars;
    const tag = (b, i, n) => ({ tagD: i >= n - 2 ? 'block' : 'none', tagC: i === n - 1 ? '#5b4aa8' : '#a89ddc' });
    const mk = (src, lab) => ({ ...src, bars: src.bars.map((b, i) => ({ ...b, ...tag(b, i, src.bars.length),
      parts: (b.parts || []).map(p => ({ c: p.c, hh: (parseFloat(p.h) / (parseFloat(b.h) || 1) * 100).toFixed(2) + '%' })) })) });
    let hero = h, stk = null, kicker = hid === 'ut' ? 'Beds in use, all of Utah' : 'Expected ER load';
    if (mode === 'er') {
      if (hid === 'ut') { stk = mk(V4.resp); hero = { ...V4.resp, bars: weeks }; kicker = 'Utah admissions by illness'; }
      else { stk = mk(h.stack); hero = { ...h, stats: h.stack.stats }; kicker = 'ER visits by illness'; }
    }
    if (mode === 'resp') { stk = mk(V4.resp); hero = { ...V4.resp, bars: weeks }; kicker = 'Utah admissions by illness'; }
    return { ...base, hero, stk, kicker };
  }
''')
