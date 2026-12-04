// Minimal runtime for the Claude Design (.dc.html) template syntax used by the app:
// {{ path }} holes, <sc-for list as>, <sc-if value>, onClick handlers, ref, and the IOSDevice frame.
// Re-renders the whole screen on every setState (the app is small).
(function () {
  window.React = { createRef: () => ({ current: null }) };
  window.DCLogic = class {
    constructor() { this.props = {}; }
    setState(update, cb) {
      const next = typeof update === 'function' ? update(this.state) : update;
      this.state = { ...this.state, ...next };
      window.__dcRender();
      if (cb) cb();
    }
    forceUpdate() { window.__dcRender(); }
  };

  const HOLE = /\{\{\s*([^}]+?)\s*\}\}/g;
  function lookup(path, scope) {
    if (path === 'true') return true;
    if (path === 'false') return false;
    if (/^-?\d+(\.\d+)?$/.test(path)) return Number(path);
    let v = scope;
    for (const part of path.split('.')) { if (v == null) return undefined; v = v[part]; }
    return v;
  }
  function interp(str, scope) {
    return str.replace(HOLE, (_, p) => { const v = lookup(p, scope); return v == null ? '' : String(v); });
  }
  function whole(str) { const m = str.match(/^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/); return m ? m[1] : null; }

  function render(node, scope, out) {
    if (node.nodeType === 3) { out.appendChild(document.createTextNode(interp(node.nodeValue, scope))); return; }
    if (node.nodeType !== 1) return;
    const tag = node.tagName.toLowerCase();
    if (tag === 'sc-for') {
      const list = lookup(whole(node.getAttribute('list')), scope) || [];
      const as = node.getAttribute('as');
      list.forEach((item, i) => { const s = Object.create(scope); s[as] = item; s.$index = i; node.childNodes.forEach(c => render(c, s, out)); });
      return;
    }
    if (tag === 'sc-if') {
      if (lookup(whole(node.getAttribute('value')), scope)) node.childNodes.forEach(c => render(c, scope, out));
      return;
    }
    if (tag === 'x-import') {  // IOSDevice: a phone frame on desktop, full screen on a phone
      const frame = document.createElement('div'); frame.className = 'device';
      const screen = document.createElement('div'); screen.className = 'screen';
      frame.appendChild(screen); node.childNodes.forEach(c => render(c, scope, screen)); out.appendChild(frame);
      return;
    }
    const el = node.namespaceURI === 'http://www.w3.org/2000/svg' ? document.createElementNS(node.namespaceURI, node.tagName) : document.createElement(tag);
    for (const { name, value } of Array.from(node.attributes)) {
      if (name.startsWith('hint-') || name === 'style-hover') continue;
      if (name === 'onclick') { const fn = lookup(whole(value), scope); if (typeof fn === 'function') el.addEventListener('click', e => { e.preventDefault(); fn(e); }); continue; }
      if (name === 'ref') { const r = lookup(whole(value), scope); if (r) r.current = el; continue; }
      el.setAttribute(name, interp(value, scope));
    }
    node.childNodes.forEach(c => render(c, scope, el));
    out.appendChild(el);
  }

  window.mountDC = function (templateEl, Component, mountEl) {
    const comp = new Component();
    const tpl = templateEl.content;
    window.__dcRender = () => {
      const scroller = mountEl.querySelector('.screen'), top = scroller ? scroller.scrollTop : 0;
      const frag = document.createDocumentFragment();
      const vals = comp.renderVals();
      tpl.childNodes.forEach(c => render(c, vals, frag));
      mountEl.replaceChildren(frag);
      const s2 = mountEl.querySelector('.screen'); if (s2) s2.scrollTop = top;
    };
    // the logic scrolls to top by walking up to the first scrollable ancestor: make .screen that element
    window.__dcRender();
    return comp;
  };
})();
