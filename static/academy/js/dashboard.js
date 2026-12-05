/* =========================================================
   Muzira Online Courses — shared dashboard behaviour
   Icons, theme, routing between views, dialogs, toasts, charts
   ========================================================= */
(function () {
  'use strict';

  /* ---------- Icons (24x24 line icons) ---------- */
  const ICONS = {
    grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
    book: '<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>',
    compass: '<circle cx="12" cy="12" r="10"/><path d="m16.2 7.8-2.1 6.3-6.3 2.1 2.1-6.3z"/>',
    play: '<circle cx="12" cy="12" r="10"/><path d="m10 8 6 4-6 4z"/>',
    playfill: '<path d="M7 4.5v15l12.5-7.5z" fill="currentColor"/>',
    clipboard: '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    award: '<circle cx="12" cy="8" r="6"/><path d="M15.5 13 17 22l-5-3-5 3 1.5-9"/>',
    message: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
    sliders: '<path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/>',
    back: '<path d="M19 12H5M12 19l-7-7 7-7"/>',
    bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
    search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    moon: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    close: '<path d="M6 6l12 12M18 6 6 18"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    checkc: '<circle cx="12" cy="12" r="10"/><path d="m8.5 12.5 2.5 2.5 4.5-5"/>',
    alert: '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h16.9a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    minusc: '<circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>',
    xc: '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M16 4.7a3.5 3.5 0 0 1 0 6.6M18.5 14.8c1.7.8 2.7 2.5 3 5.2"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
    star: '<path d="m12 2 3.1 6.3 6.9 1-5 4.9 1.2 6.8L12 17.8 5.8 21l1.2-6.8-5-4.9 6.9-1z" fill="currentColor" stroke="none"/>',
    chart: '<path d="M3 3v18h18"/><path d="M7 16v-4M12 16V8M17 16v-7"/>',
    trend: '<path d="m22 7-8.5 8.5-5-5L2 17"/><path d="M16 7h6v6"/>',
    trenddown: '<path d="m22 17-8.5-8.5-5 5L2 7"/><path d="M16 17h6v-6"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    trash: '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>',
    eye: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
    download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6M8 13h8M8 17h6"/>',
    video: '<rect x="2" y="6" width="14" height="12" rx="2"/><path d="m22 8-6 4 6 4z"/>',
    quiz: '<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>',
    lock: '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    flame: '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.4-.5-2-1-3-1.1-2.1-.2-4 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.2.4-2.3 1-3.3.3 1.6 1.4 2.8 2.5 2.8z"/>',
    share: '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>',
    send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
    megaphone: '<path d="m3 11 18-5v12L3 14z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/>',
    chevr: '<path d="m9 18 6-6-6-6"/>',
    chevd: '<path d="m6 9 6 6 6-6"/>',
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    wallet: '<path d="M20 7H5a2 2 0 0 1 0-4h13v4"/><path d="M3 5v14a2 2 0 0 0 2 2h15V7"/><circle cx="16" cy="14" r="1.2"/>',
    briefcase: '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2M2 13h20"/>',
    code: '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
    globe: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/>',
    layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    target: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    table: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16"/>',
    grip: '<circle cx="9" cy="6" r="1"/><circle cx="15" cy="6" r="1"/><circle cx="9" cy="12" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="9" cy="18" r="1"/><circle cx="15" cy="18" r="1"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    note: '<path d="M4 4h16v12l-4 4H4z"/><path d="M16 20v-4h4M8 9h8M8 13h5"/>',
    cap: '<path d="M22 10 12 5 2 10l10 5z"/><path d="M6 12v5c3 2 9 2 12 0v-5"/><path d="M22 10v6"/>',
    swap: '<path d="M7 7h13l-4-4M17 17H4l4 4"/>',
    home: '<path d="M3 11 12 3l9 8"/><path d="M5 10v10h14V10"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/>',
    reply: '<path d="M9 17 4 12l5-5"/><path d="M20 18v-2a4 4 0 0 0-4-4H4"/>',
    more: '<circle cx="5" cy="12" r="1.2"/><circle cx="12" cy="12" r="1.2"/><circle cx="19" cy="12" r="1.2"/>',
    up: '<path d="M12 19V5M5 12l7-7 7 7"/>',
    down: '<path d="M12 5v14M19 12l-7 7-7-7"/>',
    // Course icons added for the digital skills and programming catalogue
    terminal: '<path d="m4 17 6-6-6-6"/><path d="M12 19h8"/>',
    braces: '<path d="M8 3H7a2 2 0 0 0-2 2v5a2 2 0 0 1-2 2 2 2 0 0 1 2 2v5a2 2 0 0 0 2 2h1"/><path d="M16 21h1a2 2 0 0 0 2-2v-5a2 2 0 0 1 2-2 2 2 0 0 1-2-2V5a2 2 0 0 0-2-2h-1"/>',
    shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
    database: '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.7 4 3 9 3s9-1.3 9-3V5"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/>',
    pen: '<path d="m12 19 7-7 3 3-7 7-3-3z"/><path d="m18 13-1.5-7.5L2 2l3.5 14.5L13 18l5-5z"/><path d="m2 2 7.6 7.6"/><circle cx="11" cy="11" r="2"/>',
    git: '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M6 21V9a9 9 0 0 0 9 9"/>',
  };
  let sprite = '<svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>';
  for (const [k, v] of Object.entries(ICONS)) {
    sprite += `<symbol id="ic-${k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${v}</symbol>`;
  }
  sprite += '</defs></svg>';
  document.body.insertAdjacentHTML('afterbegin', sprite);

  const ic = (name, cls = '') => `<svg class="ic ${cls}" aria-hidden="true"><use href="#ic-${name}"/></svg>`;
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (n) => Number(n).toLocaleString('en-US');
  const rwf = (n) => (n === 0 ? 'Free' : 'RWF ' + fmt(n));
  const compact = (n) => (n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M' : n >= 1e4 ? Math.round(n / 1e3) + 'K' : fmt(n));
  const initials = (name) => name.split(/\s+/).map((p) => p[0]).slice(0, 2).join('').toUpperCase();
  const AV = ['#1747d6', '#0b7280', '#7c3aed', '#c4520a', '#0d7a44', '#b42358', '#4b5572', '#2563eb'];
  const avColor = (name) => AV[[...name].reduce((a, c) => a + c.charCodeAt(0), 0) % AV.length];
  const avatar = (name, cls = '') => `<span class="avatar ${cls}" style="--av:${avColor(name)}" aria-hidden="true">${esc(initials(name))}</span>`;

  /* ---------- Theme ---------- */
  const root = document.documentElement;
  document.addEventListener('click', (e) => {
    if (!e.target.closest('[data-theme-toggle]')) return;
    const next = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem('mz-theme', next); } catch (err) { /* ignore */ }
  });

  /* ---------- Sidebar (mobile) ---------- */
  const app = document.querySelector('.app');
  document.addEventListener('click', (e) => {
    if (e.target.closest('[data-sidebar-toggle]')) app.classList.toggle('side-open');
    else if (e.target.closest('.side-overlay')) app.classList.remove('side-open');
  });

  /* ---------- Dropdowns ---------- */
  document.addEventListener('click', (e) => {
    const trigger = e.target.closest('[data-dd]');
    const owner = trigger && trigger.closest('.dd');
    const menu = e.target.closest('.dd-menu');
    const keep = menu && !e.target.closest('a, button'); // clicks on plain text inside a menu keep it open
    document.querySelectorAll('.dd.open').forEach((d) => {
      if (d === owner) return;
      if (keep && d.contains(menu)) return;
      d.classList.remove('open');
    });
    if (owner) owner.classList.toggle('open');
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') document.querySelectorAll('.dd.open').forEach((d) => d.classList.remove('open')); });

  /* ---------- Router (hash based: #/view/param) ---------- */
  const views = {};
  document.querySelectorAll('.view').forEach((v) => { views[v.dataset.view] = v; });
  const routeListeners = [];
  let defaultView = 'overview';
  let baseTitle = document.title;
  function parse() {
    const h = location.hash.replace(/^#\/?/, '');
    const [name, ...params] = h.split('/').map(decodeURIComponent);
    return { name: views[name] ? name : defaultView, params };
  }
  function showRoute() {
    const { name, params } = parse();
    Object.values(views).forEach((v) => v.classList.toggle('active', v.dataset.view === name));
    const navName = views[name].dataset.parent || name;
    document.querySelectorAll('[data-nav-link]').forEach((a) => {
      const on = a.dataset.navLink === navName;
      a.classList.toggle('active', on);
      if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    document.title = (views[name].dataset.title || name) + ' · ' + baseTitle;
    app.classList.remove('side-open');
    window.scrollTo(0, 0);
    routeListeners.forEach((fn) => fn(name, params));
  }
  window.addEventListener('hashchange', showRoute);
  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-go]');
    if (!el) return;
    e.preventDefault();
    go(el.dataset.go);
  });
  function go(path) {
    const target = '#/' + path;
    if (location.hash === target) showRoute(); else location.hash = target;
  }

  /* ---------- Toast ---------- */
  const toastEl = document.createElement('div');
  toastEl.className = 'mz-toast';
  toastEl.setAttribute('role', 'status');
  toastEl.setAttribute('aria-live', 'polite');
  toastEl.innerHTML = ic('checkc') + '<span></span>';
  document.body.appendChild(toastEl);
  let toastTimer;
  function toast(msg) {
    toastEl.querySelector('span').textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 3200);
  }
  document.addEventListener('click', (e) => {
    const el = e.target.closest('[data-toast]');
    if (el) toast(el.dataset.toast);
  });

  /* ---------- Dialog (one shared <dialog>) ---------- */
  const dlg = document.createElement('dialog');
  dlg.className = 'mz-dialog';
  document.body.appendChild(dlg);
  dlg.addEventListener('click', (e) => {
    if (e.target === dlg || e.target.closest('[data-close]')) dlg.close();
  });
  function openDialog(html, opts = {}) {
    dlg.className = 'mz-dialog ' + (opts.cls || '');
    dlg.innerHTML = `<div class="dlg-body"><button class="dlg-close" data-close aria-label="Close">${ic('close')}</button>${html}</div>`;
    if (!dlg.open) dlg.showModal();
    const first = dlg.querySelector('input:not([type=hidden]), textarea, select');
    if (first && !opts.noFocus) first.focus(); else dlg.querySelector('.dlg-close').focus();
    return dlg;
  }
  const closeDialog = () => dlg.open && dlg.close();

  /* ---------- File drop on upload areas ---------- */
  // The file input inside a .dropzone is hidden, so dropped files are handed to it here.
  const hasFiles = (e) => e.dataTransfer && [...e.dataTransfer.types].includes('Files');
  document.addEventListener('dragover', (e) => {
    if (!hasFiles(e)) return;
    e.preventDefault(); // never let the browser open a dropped file and leave the page
    const zone = e.target.closest && e.target.closest('.dropzone');
    document.querySelectorAll('.dropzone.over').forEach((z) => { if (z !== zone) z.classList.remove('over'); });
    if (zone) { zone.classList.add('over'); e.dataTransfer.dropEffect = 'copy'; } else e.dataTransfer.dropEffect = 'none';
  });
  document.addEventListener('dragleave', (e) => {
    const zone = e.target.closest && e.target.closest('.dropzone');
    if (zone && !zone.contains(e.relatedTarget)) zone.classList.remove('over');
  });
  document.addEventListener('drop', (e) => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    const zone = e.target.closest && e.target.closest('.dropzone');
    document.querySelectorAll('.dropzone.over').forEach((z) => z.classList.remove('over'));
    const input = zone && zone.querySelector('input[type=file]');
    if (!input || !e.dataTransfer.files.length) return;
    input.files = e.dataTransfer.files;
    input.dispatchEvent(new Event('change', { bubbles: true }));
  });

  /* ---------- Chart table toggles ---------- */
  document.addEventListener('click', (e) => {
    const b = e.target.closest('[data-table-toggle]');
    if (!b) return;
    const chart = b.closest('.card').querySelector('.chart');
    const on = chart.classList.toggle('show-table');
    b.innerHTML = on ? ic('chart') + 'Chart' : ic('table') + 'Table';
    b.setAttribute('aria-pressed', on);
  });

  /* ---------- Charts ---------- */
  function niceScale(maxVal, ticks = 4) {
    if (!(maxVal > 0)) return { max: ticks, step: 1 };
    const raw = maxVal / ticks;
    const mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const n = raw / mag;
    const step = (n <= 1 ? 1 : n <= 2 ? 2 : n <= 2.5 ? 2.5 : n <= 5 ? 5 : 10) * mag;
    return { max: step * ticks, step };
  }
  // Column with 4px rounded data-end, square at the baseline
  function colPath(x, y, w, h) {
    const r = Math.min(4, h, w / 2);
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  }
  // Horizontal bar, rounded at the right (data) end
  function rowPath(x, y, w, h) {
    const r = Math.min(4, w, h / 2);
    return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`;
  }
  function tableHtml(st) {
    const vf = st.valueFmt || fmt;
    return `<table class="tbl compact"><thead><tr><th>${esc(st.xName || 'Item')}</th><th class="num">${esc(st.yName || 'Value')}</th></tr></thead><tbody>${
      st.data.map((d) => `<tr><td>${esc(d.full || d.label)}</td><td class="num">${esc(vf(d.value))}</td></tr>`).join('')}</tbody></table>`;
  }
  function makeChart(el, st, draw) {
    el.classList.add('chart');
    const plot = document.createElement('div');
    plot.className = 'chart-plot';
    const tip = document.createElement('div');
    tip.className = 'chart-tip';
    const tw = document.createElement('div');
    tw.className = 'chart-table-wrap';
    el.replaceChildren(plot, tip, tw);
    let lastW = 0;
    const api = {
      el, plot, tip, st,
      showTip(x, y, html) {
        tip.innerHTML = html;
        tip.classList.add('show');
        const W = plot.clientWidth, half = tip.offsetWidth / 2;
        tip.style.left = Math.max(half, Math.min(W - half, x)) + 'px';
        tip.style.top = y + 'px';
      },
      hideTip() { tip.classList.remove('show'); },
      render(force) {
        const W = plot.clientWidth;
        if (!W || (W === lastW && !force)) return;
        lastW = W;
        draw(api, W);
      },
      update(patch) {
        Object.assign(st, patch);
        tw.innerHTML = tableHtml(st);
        api.render(true);
      },
    };
    tw.innerHTML = tableHtml(st);
    new ResizeObserver(() => api.render()).observe(plot);
    return api;
  }

  /* Column chart — one series. opts: data[{label, value, full?}], height, valueFmt, tickFmt, xName, yName, label */
  function columnChart(el, opts) {
    return makeChart(el, { height: 230, ...opts }, (api, W) => {
      const st = api.st, H = st.height, vf = st.valueFmt || fmt, tf = st.tickFmt || vf;
      const m = { t: 14, r: 6, b: 30, l: 46 };
      const iw = W - m.l - m.r, ih = H - m.t - m.b;
      const { max, step } = niceScale(st.max || Math.max(...st.data.map((d) => d.value)));
      const band = iw / st.data.length, bw = Math.min(24, band * 0.55);
      let s = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(st.label || '')}">`;
      for (let v = 0; v <= max + 1e-9; v += step) {
        const yy = Math.round(m.t + ih - (v / max) * ih) + 0.5;
        s += `<line class="${v === 0 ? 'axis-line' : 'grid-line'}" x1="${m.l}" x2="${W - m.r}" y1="${yy}" y2="${yy}"/>`;
        s += `<text class="tick" x="${m.l - 8}" y="${yy + 4}" text-anchor="end">${esc(tf(v))}</text>`;
      }
      st.data.forEach((d, i) => {
        const cx = m.l + band * i + band / 2;
        const h = (d.value / max) * ih;
        s += `<rect class="band" data-i="${i}" x="${m.l + band * i + 2}" y="${m.t}" width="${band - 4}" height="${ih}" rx="6" fill="transparent"/>`;
        if (h > 0) s += `<path class="bar" data-i="${i}" d="${colPath(cx - bw / 2, m.t + ih - h, bw, h)}"/>`;
        s += `<text class="xlab" x="${cx}" y="${H - 9}" text-anchor="middle">${esc(d.label)}</text>`;
        s += `<rect class="hit" tabindex="0" role="img" aria-label="${esc((d.full || d.label) + ': ' + vf(d.value))}" data-i="${i}" x="${m.l + band * i}" y="${m.t}" width="${band}" height="${ih + 24}"/>`;
      });
      s += '</svg>';
      api.plot.innerHTML = s;
      api.plot.querySelectorAll('.hit').forEach((r) => {
        const i = +r.dataset.i, d = st.data[i];
        const on = () => {
          api.plot.querySelectorAll('.bar.on, .band.band-on').forEach((b) => b.classList.remove('on', 'band-on'));
          const bar = api.plot.querySelector(`.bar[data-i="${i}"]`);
          if (bar) bar.classList.add('on');
          api.plot.querySelector(`.band[data-i="${i}"]`).classList.add('band-on');
          const h = (d.value / max) * ih;
          api.showTip(m.l + band * i + band / 2, m.t + ih - h, `<b>${esc(d.full || d.label)}</b>${esc(vf(d.value))}`);
        };
        const off = () => {
          api.plot.querySelectorAll('.bar.on, .band.band-on').forEach((b) => b.classList.remove('on', 'band-on'));
          api.hideTip();
        };
        r.addEventListener('mouseenter', on); r.addEventListener('focus', on);
        r.addEventListener('mouseleave', off); r.addEventListener('blur', off);
      });
    });
  }

  /* Horizontal bar chart — label above each bar, value at the tip. opts: data, max, valueFmt */
  function barList(el, opts) {
    return makeChart(el, { rowH: 46, ...opts }, (api, W) => {
      const st = api.st, vf = st.valueFmt || fmt;
      const rowH = st.rowH, H = st.data.length * rowH, bh = 12, valW = st.track ? 52 : 56;
      const max = st.max || niceScale(Math.max(...st.data.map((d) => d.value))).max;
      const iw = W - valW;
      let s = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(st.label || '')}">`;
      st.data.forEach((d, i) => {
        const y0 = i * rowH, by = y0 + 22, w = Math.max(0, (d.value / max) * iw);
        s += `<text class="rowlab" x="0" y="${y0 + 14}">${esc(d.label)}</text>`;
        if (st.track) s += `<rect class="track" x="0" y="${by}" width="${iw}" height="${bh}" rx="6"/>`;
        if (w > 0) s += `<path class="bar" data-i="${i}" d="${rowPath(0, by, w, bh)}"/>`;
        s += `<text class="vlab" x="${st.track ? W : w + 8}" y="${by + bh - 1}" text-anchor="${st.track ? 'end' : 'start'}">${esc(vf(d.value))}</text>`;
        s += `<rect class="hit" tabindex="0" role="img" aria-label="${esc(d.label + ': ' + vf(d.value))}" data-i="${i}" x="0" y="${y0}" width="${W}" height="${rowH}"/>`;
      });
      s += '</svg>';
      api.plot.innerHTML = s;
      api.plot.querySelectorAll('.hit').forEach((r) => {
        const i = +r.dataset.i, d = st.data[i];
        const on = () => {
          api.plot.querySelectorAll('.bar.on').forEach((b) => b.classList.remove('on'));
          const bar = api.plot.querySelector(`.bar[data-i="${i}"]`);
          if (bar) bar.classList.add('on');
          const w = Math.max(0, (d.value / max) * iw);
          api.showTip(Math.max(40, w), i * rowH + 20, `<b>${esc(d.label)}</b>${esc(st.tipFmt ? st.tipFmt(d) : vf(d.value))}`);
        };
        const off = () => { api.plot.querySelectorAll('.bar.on').forEach((b) => b.classList.remove('on')); api.hideTip(); };
        r.addEventListener('mouseenter', on); r.addEventListener('focus', on);
        r.addEventListener('mouseleave', off); r.addEventListener('blur', off);
      });
    });
  }

  /* Line chart — one series, area wash, end dot + end label, crosshair tooltip */
  function lineChart(el, opts) {
    return makeChart(el, { height: 240, ...opts }, (api, W) => {
      const st = api.st, H = st.height, vf = st.valueFmt || fmt, tf = st.tickFmt || vf;
      const m = { t: 18, r: 34, b: 30, l: 46 };
      const iw = W - m.l - m.r, ih = H - m.t - m.b, n = st.data.length;
      const { max, step } = niceScale(st.max || Math.max(...st.data.map((d) => d.value)));
      const X = (i) => m.l + (n === 1 ? iw / 2 : (iw * i) / (n - 1));
      const Y = (v) => m.t + ih - (v / max) * ih;
      let s = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(st.label || '')}">`;
      for (let v = 0; v <= max + 1e-9; v += step) {
        const yy = Math.round(Y(v)) + 0.5;
        s += `<line class="${v === 0 ? 'axis-line' : 'grid-line'}" x1="${m.l}" x2="${W - m.r}" y1="${yy}" y2="${yy}"/>`;
        s += `<text class="tick" x="${m.l - 8}" y="${yy + 4}" text-anchor="end">${esc(tf(v))}</text>`;
      }
      const every = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(iw / 64))));
      st.data.forEach((d, i) => {
        if (i % every === 0 || i === n - 1) {
          if (i !== n - 1 && n - 1 - i < every) return; // avoid colliding with the last label
          s += `<text class="xlab" x="${X(i)}" y="${H - 9}" text-anchor="${i === 0 ? 'start' : i === n - 1 ? 'end' : 'middle'}">${esc(d.label)}</text>`;
        }
      });
      const pts = st.data.map((d, i) => `${X(i).toFixed(1)},${Y(d.value).toFixed(1)}`);
      s += `<path class="area" d="M${pts.join('L')}L${X(n - 1)},${m.t + ih}L${X(0)},${m.t + ih}Z"/>`;
      s += `<path class="line" d="M${pts.join('L')}"/>`;
      const last = st.data[n - 1];
      s += `<circle class="dot" cx="${X(n - 1)}" cy="${Y(last.value)}" r="4.5"/>`;
      s += `<text class="vlab" x="${X(n - 1) + 9}" y="${Y(last.value) + 4}">${esc(st.endFmt ? st.endFmt(last.value) : vf(last.value))}</text>`;
      s += `<line class="cross" x1="0" x2="0" y1="${m.t}" y2="${m.t + ih}" style="display:none"/>`;
      s += `<circle class="dot hover-dot" r="4.5" style="display:none"/>`;
      s += `<rect class="hit" tabindex="0" role="img" aria-label="${esc(st.label || 'Line chart')}" x="${m.l}" y="${m.t}" width="${iw}" height="${ih}"/>`;
      s += '</svg>';
      api.plot.innerHTML = s;
      const svg = api.plot.querySelector('svg');
      const cross = svg.querySelector('.cross'), hd = svg.querySelector('.hover-dot'), hit = svg.querySelector('.hit');
      let cur = n - 1;
      const showAt = (i) => {
        cur = i;
        const d = st.data[i], x = X(i), y = Y(d.value);
        cross.setAttribute('x1', x); cross.setAttribute('x2', x); cross.style.display = '';
        hd.setAttribute('cx', x); hd.setAttribute('cy', y); hd.style.display = '';
        api.showTip(x, y, `<b>${esc(d.full || d.label)}</b>${esc(vf(d.value))}`);
      };
      const hide = () => { cross.style.display = 'none'; hd.style.display = 'none'; api.hideTip(); };
      hit.addEventListener('mousemove', (e) => {
        const r = svg.getBoundingClientRect();
        const i = Math.round(((e.clientX - r.left - m.l) / iw) * (n - 1));
        showAt(Math.max(0, Math.min(n - 1, i)));
      });
      hit.addEventListener('mouseleave', hide);
      hit.addEventListener('blur', hide);
      hit.addEventListener('focus', () => showAt(cur));
      hit.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') { showAt(Math.max(0, cur - 1)); e.preventDefault(); }
        if (e.key === 'ArrowRight') { showAt(Math.min(n - 1, cur + 1)); e.preventDefault(); }
      });
    });
  }

  window.MZ = {
    ic, esc, fmt, rwf, compact, initials, avatar,
    toast, openDialog, closeDialog, dialog: dlg,
    go,
    onRoute(fn) { routeListeners.push(fn); },
    startRouter(def) { defaultView = def; baseTitle = document.title; showRoute(); },
    columnChart, barList, lineChart,
  };
})();
