  v2path(vals, W, H, mn, mx) {
    let d = '', pen = false;
    vals.forEach((v, i) => {
      if (v === null || v === undefined) { pen = false; return; }
      const x = (vals.length > 1 ? i / (vals.length - 1) * W : 0).toFixed(1), y = (H - (v - mn) / ((mx - mn) || 1) * H).toFixed(1);
      d += (pen ? 'L' : 'M') + x + ' ' + y + ' '; pen = true;
    });
    return d.trim();
  }
  v2fmtDate(s) { const d = new Date(s + 'T12:00:00'); return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }); }
  v2vals() {
    const V = Component.V2, st = this.state, LV = Component.LV;
    const seg = on => ({ bg: on ? '#ffffff' : 'transparent', fg: on ? '#2b2550' : '#8a85a3', shadow: on ? '0 1px 2px rgba(43,37,80,.12), 0 0 0 1px rgba(43,37,80,.05)' : 'none' });
    const shorts = { imc: 'Intermountain', pch: "Primary Children's", ut: 'All of Utah' };
    const hosp = V.hospitals.find(h => h.id === st.v2h) || V.hospitals[0];
    const v2hosps = V.hospitals.map(h => ({ short: shorts[h.id], bg: h.id === st.v2h ? '#2b2550' : '#ffffff', fg: h.id === st.v2h ? '#ffffff' : '#4a4466', bd: h.id === st.v2h ? '#2b2550' : '#e0dcec',
      pick: () => this.setState({ v2h: h.id }) }));
    const v2modes = [['live', 'Next week'], ['replay', 'Replay winter 23–24']].map(([k, l]) => ({ label: l, pick: () => this.setState({ v2mode: k }), ...seg(st.v2mode === k) }));
    const v2illness = V.illness.map(i => ({ ...i, barC: i.hot ? '#5b4aa8' : '#9d94c9', vsColor: i.hot ? '#c0503a' : '#77718f' }));
    const role = s => ({ roleBg: s.drives ? '#ece9f8' : '#f1f0f4', roleFg: s.drives ? '#4a3a99' : '#77718f' });
    const sigs = V.signals.map((s, i) => {
      const l = LV[s.lv - 1], ser = (s.series || []).filter(v => v !== null);
      const mn = ser.length ? Math.min(...ser) : 0, mx = ser.length ? Math.max(...ser) : 1;
      return { ...s, i, ...role(s), lvName: s.drives ? l.name : 'Context', lvColor: s.drives ? l.c : '#8a85a3', meter: this.meter(s.drives ? l : { n: 0, c: '#e9e6f3' }),
        spark: ser.length ? this.v2path(s.series, 64, 30, mn, mx === mn ? mn + 1 : mx) : '',
        open: () => this.setState({ v2sel: s.id, v2scr: 'det' }, () => this.toTop(this.v2ref)) };
    }).sort((a, b) => (b.drives - a.drives) || (b.lv - a.lv) || (a.i - b.i));
    const s = sigs.find(x => x.id === st.v2sel) || sigs[0];
    const cur = s.series || [], ly = s.ly || [], all = cur.concat(ly).filter(v => v !== null);
    let mn = all.length ? Math.min(...all) : 0, mx = all.length ? Math.max(...all) : 1; const pad = (mx - mn) * 0.12 || 1; mn -= pad; mx += pad;
    const done = st.done;
    const v2sel = { ...s, line: this.v2path(cur, 358, 150, mn, mx), ly: ly.length ? this.v2path(ly, 358, 150, mn, mx) : '',
      hasChart: cur.length > 0, hasLy: ly.length > 0, hasDepts: (s.depts || []).length > 0, hasActions: (s.actions || []).length > 0,
      from: s.id === 'weather' ? 'Dec 4' : '20 weeks ago', to: s.id === 'weather' ? 'Dec 10' : 'This week', curLabel: s.id === 'weather' ? 'Forecast' : 'This season',
      readings: s.readings.map(r => ({ label: r[0], value: r[1], note: r[2] })),
      actions: (s.actions || []).map((t, k) => { const key = 'v2' + s.id + k, on = !!done[key];
        return { text: t, check: on ? '✓' : '', box: on ? '#5b4aa8' : 'transparent', fg: on ? '#9a95b0' : '#2b2550', deco: on ? 'line-through' : 'none',
          toggle: () => this.setState(z => ({ done: { ...z.done, [key]: !z.done[key] } })) }; }) };
    const R = V.replay[st.v2h];
    let v2rp = { mape: '', peak: '', peakF: '', unit: '', actual: '', pred: '', from: '', to: '', lo: '', hi: '' };
    if (R) {
      const r = R[st.v2m], vals = r.actual.concat(r.pred); let a = Math.min(...vals), b = Math.max(...vals); const p = (b - a) * 0.1; a -= p; b += p;
      const pk = r.actual.indexOf(Math.max(...r.actual)), f = n => Math.round(n).toLocaleString('en-US');
      v2rp = { mape: r.mape + '%', peak: f(r.actual[pk]), peakF: f(r.pred[pk]), unit: st.v2m === 'ed' ? 'ER visits per week' : 'Inpatient beds in use (weekly average)',
        actual: this.v2path(r.actual, 358, 170, a, b), pred: this.v2path(r.pred, 358, 170, a, b),
        from: this.v2fmtDate(r.weeks[0]), to: this.v2fmtDate(r.weeks[r.weeks.length - 1]), lo: f(a + p), hi: f(b - p) };
    }
    const v2metrics = [['ed', 'ER visits'], ['beds', 'Beds in use']].map(([k, l]) => ({ label: l, pick: () => this.setState({ v2m: k }), ...seg(st.v2m === k) }));
    return { v2ref: this.v2ref, v2hosp: hosp, v2hosps, v2modes, v2illness, v2signals: sigs, v2sel, v2rp, v2metrics,
      v2isOv: st.v2scr === 'ov', v2isDet: st.v2scr === 'det', v2isLive: st.v2mode === 'live', v2isReplay: st.v2mode === 'replay',
      v2hasReplay: !!R, v2noReplay: !R, v2week: V.weekLabel, v2asof: V.asof,
      v2back: () => this.setState({ v2scr: 'ov' }, () => this.toTop(this.v2ref)) };
  }
