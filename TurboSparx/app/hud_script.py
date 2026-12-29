"""In-page question HUD overlay script injected into the Sparx browser page."""

HUD_SCRIPT = r"""
(function() {
  const ASCII_D    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='88' height='52'%3E%3Ctext x='4' y='15' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.20'%3E. : + * # % @%3C/text%3E%3Ctext x='6' y='34' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.16'%3E/ - = : . + *%3C/text%3E%3C/svg%3E")`;

  const THEMES = {
    'bw-ascii-inverted': {
      isDark: true, pair: 'bw-ascii-inverted',
      bg: 'oklch(0.13 0 0 / 0.95)', bgImage: ASCII_D, bgSize: '88px 52px',
      border: 'oklch(0.96 0 0 / 0.15)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.9)', tileBorder: 'oklch(0.96 0 0 / 0.10)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.12 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.82 0 0)'
    }
  };

  const LAYOUT_ALIASES = {
    'top-wide': 'top-wide',
    'side-left': 'side-left',
    'side-right': 'side-right',
    'side': 'side-right',
    'corner': 'corner',
    'island': 'corner',
    'compact': 'compact',
    'bottom': 'compact',
    'bottom-compact': 'compact',
    'mobile': 'compact',
    'mini': 'compact'
  };

  function normalizeLayout(requested) {
    const key = String(requested == null ? 'corner' : requested).trim().toLowerCase();
    return LAYOUT_ALIASES[key] || 'corner';
  }

  function formatElapsed(totalSeconds) {
    const s = Math.max(0, Math.floor(Number(totalSeconds) || 0));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    const mm = String(m).padStart(2, '0');
    const ss = String(sec).padStart(2, '0');
    return h > 0 ? h + ':' + mm + ':' + ss : mm + ':' + ss;
  }

  function ensureStyles() {
    if (document.getElementById('ts-hud-styles')) return;
    const style = document.createElement('style');
    style.id = 'ts-hud-styles';
    style.textContent = `
      @keyframes ts-hud-shimmer {
        0% { background-position: 200% 0; }
        100% { background-position: -200% 0; }
      }
      @keyframes ts-hud-wave {
        0%, 100% { transform: scaleY(0.35); opacity: 0.45; }
        50% { transform: scaleY(1); opacity: 1; }
      }
      @keyframes ts-scan-sweep {
        0% { transform: translateY(0%); opacity: 0.25; }
        50% { transform: translateY(100%); opacity: 0.85; }
        100% { transform: translateY(0%); opacity: 0.25; }
      }
      @keyframes ts-orb-pulse {
        0%, 100% { transform: scale(0.95); opacity: 0.75; }
        50% { transform: scale(1.12); opacity: 1; }
      }
      .ts-wave-bars { display:none; align-items:center; gap:2.5px; height:12px; }
      .ts-wave-bars.active { display:inline-flex; }
      .ts-wave-bars span { width:2.5px; height:10px; border-radius:9px; background:currentColor; animation:ts-hud-wave 0.85s ease-in-out infinite; }
      .ts-wave-bars span:nth-child(2) { animation-delay:0.14s; }
      .ts-wave-bars span:nth-child(3) { animation-delay:0.28s; }
      .ts-skel-bar {
        height: 6px; border-radius: 99px;
        background: linear-gradient(90deg, rgba(128,128,128,0.16) 25%, rgba(128,128,128,0.38) 50%, rgba(128,128,128,0.16) 75%);
        background-size: 200% 100%;
        animation: ts-hud-shimmer 1.2s ease-in-out infinite;
      }
      #turbosparx-hud { box-sizing:border-box; display:flex; flex-direction:column; max-width:calc(100vw - 20px); max-height:calc(100vh - 20px); overflow:auto; border-radius:0 !important; }
      #turbosparx-hud * { box-sizing:border-box; }
      #turbosparx-hud[data-layout="top-wide"] {
        display:grid !important; grid-template-columns:minmax(112px,.72fr) minmax(130px,1fr) minmax(245px,1.45fr);
        align-items:center; column-gap:15px; row-gap:5px; padding:12px 16px !important; border-radius:0 !important;
      }
      #turbosparx-hud[data-layout="top-wide"] #ts-drag-header {
        grid-column:1; grid-row:1; margin:0 !important; padding:0 !important; border:0 !important;
      }
      #turbosparx-hud[data-layout="top-wide"] #ts-action { grid-column:2; grid-row:1; min-width:0; margin:0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-stat-grid { grid-column:3; grid-row:1; margin:0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-skel-wrap,
      #turbosparx-hud[data-layout="top-wide"] #ts-cap-row,
      #turbosparx-hud[data-layout="top-wide"] #ts-queue-card,
      #turbosparx-hud[data-layout="top-wide"] #ts-study-card { grid-column:2 / 4; margin:2px 0 0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-footer {
        grid-column:1 / -1; margin-top:5px; padding-top:9px; border-top:1px solid #2a2a2a;
      }
      #turbosparx-hud[data-layout="side-left"],
      #turbosparx-hud[data-layout="side-right"] {
        width:304px !important; max-width:304px !important; height:100vh !important; max-height:100vh !important;
        padding:16px 16px 14px !important; border-radius:0 !important; overflow-y:auto; overflow-x:hidden;
      }
      #turbosparx-hud[data-layout="side-left"] #ts-stat-grid,
      #turbosparx-hud[data-layout="side-right"] #ts-stat-grid { grid-template-columns:1fr 1fr !important; }
      #turbosparx-hud[data-layout="side-left"] #ts-tile-3,
      #turbosparx-hud[data-layout="side-right"] #ts-tile-3 { grid-column:1 / -1; }
      #turbosparx-hud[data-layout="side-left"] #ts-footer,
      #turbosparx-hud[data-layout="side-right"] #ts-footer {
        margin-top:auto !important; padding-top:12px; border-top:1px solid rgba(255,255,255,.10);
      }
      #turbosparx-hud[data-layout="side-left"] #ts-drag-header,
      #turbosparx-hud[data-layout="side-right"] #ts-drag-header { padding-bottom:11px !important; }
      #turbosparx-hud[data-layout="corner"] { width:306px !important; border-radius:0 !important; padding:14px 16px !important; }
      /* Compact bottom HUD for mobile and the mobile app: small, bottom centred and draggable. */
      #turbosparx-hud[data-layout="compact"] {
        width:min(320px, calc(100vw - 16px)) !important; max-width:calc(100vw - 16px) !important;
        padding:9px 11px !important; border-radius:0 !important; gap:2px;
      }
      #turbosparx-hud[data-layout="compact"] #ts-drag-header { margin-bottom:6px !important; padding-bottom:6px !important; touch-action:none; cursor:grab; }
      #turbosparx-hud[data-layout="compact"] #ts-drag-header > div:first-child { font-size:10px !important; gap:6px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-action { font-size:9.5px !important; margin-bottom:5px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-stat-grid { gap:4px !important; margin-bottom:5px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-tile-1,
      #turbosparx-hud[data-layout="compact"] #ts-tile-2,
      #turbosparx-hud[data-layout="compact"] #ts-tile-3 { padding:4px 6px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-lbl-1,
      #turbosparx-hud[data-layout="compact"] #ts-lbl-2,
      #turbosparx-hud[data-layout="compact"] #ts-lbl-3 { font-size:7.5px !important; margin-bottom:1px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-solved,
      #turbosparx-hud[data-layout="compact"] #ts-code,
      #turbosparx-hud[data-layout="compact"] #ts-credits { font-size:12px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-hint { font-size:8px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-btn-recapture,
      #turbosparx-hud[data-layout="compact"] #ts-btn-skip,
      #turbosparx-hud[data-layout="compact"] #ts-btn-pause,
      #turbosparx-hud[data-layout="compact"] #ts-btn-terminate { padding:4px 7px !important; min-height:24px !important; font-size:8.5px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-queue-card,
      #turbosparx-hud[data-layout="compact"] #ts-study-card { padding:6px 7px !important; margin-bottom:5px !important; }
      #turbosparx-hud[data-layout="compact"] #ts-footer { gap:5px !important; }
      #turbosparx-hud #ts-drag-header { touch-action:none; }

      /* Sidebar info cards (long sidebar layouts only) */
      #turbosparx-hud #ts-graph-card,
      #turbosparx-hud #ts-info-card { display:none; }
      #turbosparx-hud[data-layout="side-left"] #ts-graph-card,
      #turbosparx-hud[data-layout="side-right"] #ts-graph-card,
      #turbosparx-hud[data-layout="side-left"] #ts-info-card,
      #turbosparx-hud[data-layout="side-right"] #ts-info-card { display:block; }
      #turbosparx-hud #ts-graph-card { padding:10px 11px !important; margin-bottom:10px !important; }
      #turbosparx-hud #ts-info-card { padding:10px 11px !important; margin-bottom:12px !important; }
      #turbosparx-hud .ts-card-head { display:flex; justify-content:space-between; align-items:baseline; gap:8px; margin-bottom:7px; }
      #turbosparx-hud .ts-card-title {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:8.5px !important; font-weight:500 !important; letter-spacing:.12em !important; text-transform:uppercase;
      }
      #turbosparx-hud #ts-graph-total {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:10px !important; font-weight:500 !important; letter-spacing:-.01em; font-variant-numeric:tabular-nums;
      }
      #turbosparx-hud #ts-token-graph { display:block; width:100%; height:54px; }
      #turbosparx-hud .ts-info-row {
        display:flex; justify-content:space-between; align-items:baseline; gap:10px;
        padding:5px 0; border-bottom:1px solid rgba(255,255,255,.07);
      }
      #turbosparx-hud .ts-info-row:last-child { border-bottom:0; padding-bottom:0; }
      #turbosparx-hud .ts-info-k {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:8.5px !important; letter-spacing:.10em; text-transform:uppercase; flex:0 0 auto;
      }
      #turbosparx-hud .ts-info-v {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:10.5px !important; font-weight:500 !important; font-variant-numeric:tabular-nums;
        text-align:right; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; min-width:0;
      }

      /* X3 HUD styling — sharp corners, mono labels, hairline details */
      #turbosparx-hud { -webkit-backdrop-filter:blur(10px) !important; backdrop-filter:blur(10px) !important; }
      #turbosparx-hud #ts-drag-header > div:first-child {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:11px !important; font-weight:600 !important; letter-spacing:.1em !important;
        text-transform:uppercase; gap:9px !important;
      }
      #turbosparx-hud #ts-status-dot { width:7px !important; height:7px !important; border-radius:0 !important; }
      #turbosparx-hud #ts-btn-interrupt,
      #turbosparx-hud #ts-btn-recapture, #turbosparx-hud #ts-btn-skip,
      #turbosparx-hud #ts-btn-pause, #turbosparx-hud #ts-btn-terminate {
        border-radius:0 !important; font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:9.5px !important; font-weight:500 !important; letter-spacing:.08em !important; text-transform:uppercase !important;
        padding:5px 10px !important; min-height:26px; line-height:1 !important; display:inline-flex; align-items:center; justify-content:center;
        box-shadow:none !important; transition:filter .15s ease, background-color .15s ease;
      }
      #turbosparx-hud #ts-btn-interrupt { border:1px solid rgba(255,255,255,.34) !important; background:rgba(255,255,255,.08) !important; color:#f5f5f5 !important; }
      #turbosparx-hud #ts-action {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:10px !important; font-weight:400 !important; letter-spacing:.02em !important;
        transition:opacity .6s ease !important;
      }
      #turbosparx-hud #ts-action.ts-action-fading { opacity:0 !important; }
      #turbosparx-hud #ts-stat-grid { gap:6px !important; margin-bottom:10px; }
      #turbosparx-hud #ts-tile-1, #turbosparx-hud #ts-tile-2, #turbosparx-hud #ts-tile-3 { border-radius:0 !important; padding:8px 10px !important; }
      #turbosparx-hud #ts-lbl-1, #turbosparx-hud #ts-lbl-2, #turbosparx-hud #ts-lbl-3 {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:8.5px !important; font-weight:500 !important; letter-spacing:.12em !important; margin-bottom:4px !important;
      }
      #turbosparx-hud #ts-solved, #turbosparx-hud #ts-code, #turbosparx-hud #ts-credits {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:16px !important; font-weight:500 !important; letter-spacing:-.03em;
      }
      #turbosparx-hud #ts-credits { font-size:14px !important; }
      #turbosparx-hud #ts-footer { gap:8px !important; flex-wrap:wrap !important; }
      #turbosparx-hud #ts-queue-card .ts-info-row { padding:3px 0; border-bottom:0; }
      #turbosparx-hud #ts-retry-row { display:flex; flex:1 1 100%; gap:6px; align-items:center; margin-bottom:2px; }
      #turbosparx-hud #ts-retry-model {
        flex:1 1 auto; min-width:0; height:28px; padding:4px 6px; border-radius:0 !important;
        background:#1d1d1d; color:#f5f5f5; border:1px solid rgba(255,255,255,.22);
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; font-size:10px !important;
      }
      #turbosparx-hud #ts-btn-retry { border-radius:0 !important; border:1px solid rgba(255,255,255,.34); background:rgba(255,255,255,.08); color:#f5f5f5; font-size:10px !important; padding:6px 10px !important; min-height:28px; cursor:pointer; white-space:nowrap; }
      #turbosparx-hud #ts-study-card { border:1px solid rgba(255,255,255,.24); }
      #turbosparx-hud #ts-study-answer { font-size:14px !important; font-weight:600 !important; margin-top:5px; overflow-wrap:anywhere; font-variant-numeric:tabular-nums; }
      #turbosparx-hud #ts-study-hint { margin-top:4px; font-size:9px !important; opacity:.65; }
      #turbosparx-hud #ts-hint { flex:1 1 100%; font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; font-size:9px !important; letter-spacing:.02em; }
      #turbosparx-hud #ts-cap-row > div:first-child { font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; letter-spacing:.04em; }
      #turbosparx-hud #ts-cap-row > div:last-child { border-radius:0 !important; background:#2a2a2a !important; }
      #turbosparx-hud #ts-cap-fill { border-radius:0 !important; background:linear-gradient(90deg,#d0d0d0,#ffffff) !important; }
      #turbosparx-hud .ts-skel-bar { border-radius:0 !important; }
      #turbosparx-hud .ts-wave-bars span { border-radius:0 !important; }
      @media (max-width:680px) {
        #turbosparx-hud[data-layout="top-wide"] { grid-template-columns:1fr; row-gap:8px; }
        #turbosparx-hud[data-layout="top-wide"] #ts-drag-header,
        #turbosparx-hud[data-layout="top-wide"] #ts-action,
        #turbosparx-hud[data-layout="top-wide"] #ts-stat-grid,
        #turbosparx-hud[data-layout="top-wide"] #ts-skel-wrap,
        #turbosparx-hud[data-layout="top-wide"] #ts-cap-row,
        #turbosparx-hud[data-layout="top-wide"] #ts-queue-card,
        #turbosparx-hud[data-layout="top-wide"] #ts-study-card,
        #turbosparx-hud[data-layout="top-wide"] #ts-footer { grid-column:1; grid-row:auto; }
      }
    `;
    (document.head || document.documentElement).appendChild(style);
  }

  function getSavedTheme() {
    return 'bw-ascii-inverted';
  }

  function currentLayout() {
    const hud = document.getElementById('turbosparx-hud');
    return normalizeLayout((hud && hud.dataset.layout) || window.__turbosparx_layout || 'corner');
  }

  function applyTheme() {
    const hud = document.getElementById('turbosparx-hud');
    if (!hud) return;
    const key = 'bw-ascii-inverted';
    const t = THEMES[key];
    const layout = currentLayout();
    window.__turbosparx_theme = key;
    try { localStorage.setItem('turbosparx_theme', key); } catch (e) {}

    hud.style.backgroundColor = t.bg;
    hud.style.backgroundImage = t.bgImage || 'none';
    hud.style.backgroundSize = t.bgSize || 'auto';
    hud.style.color = t.text;
    if (layout === 'side-right') {
      hud.style.border = 'none';
      hud.style.borderLeft = '1px solid ' + t.border;
      hud.style.borderRadius = '0';
      hud.style.boxShadow = 'none';
    } else if (layout === 'side-left') {
      hud.style.border = 'none';
      hud.style.borderRight = '1px solid ' + t.border;
      hud.style.borderRadius = '0';
      hud.style.boxShadow = 'none';
    } else {
      hud.style.border = '1px solid ' + t.border;
      hud.style.borderRadius = '0';
      hud.style.boxShadow = t.shadow;
    }

    const header = document.getElementById('ts-drag-header');
    if (header) header.style.borderBottom = '1px solid ' + t.divider;

    const dot = document.getElementById('ts-status-dot');
    if (dot && !window.__turbosparx_paused) dot.style.background = t.dot;

    const action = document.getElementById('ts-action');
    if (action) action.style.color = t.muted;

    ['ts-tile-1', 'ts-tile-2', 'ts-tile-3', 'ts-graph-card', 'ts-info-card'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.style.background = t.tileBg;
        el.style.border = '1px solid ' + t.tileBorder;
        el.style.borderRadius = '0';
      }
    });

    ['ts-lbl-1', 'ts-lbl-2', 'ts-lbl-3', 'ts-hint', 'ts-graph-total'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.style.color = t.subtle;
    });

    document.querySelectorAll('#turbosparx-hud .ts-card-title, #turbosparx-hud .ts-info-k').forEach(el => {
      el.style.color = t.subtle;
    });

    const graphTotal = document.getElementById('ts-graph-total');
    if (graphTotal) graphTotal.style.color = t.muted;

    const pauseBtn = document.getElementById('ts-btn-pause');
    if (pauseBtn) {
      pauseBtn.style.background = t.pauseBg;
      pauseBtn.style.border = '1px solid ' + t.pauseBorder;
      pauseBtn.style.color = t.pauseText;
    }

    const stopBtn = document.getElementById('ts-btn-terminate');
    if (stopBtn) {
      stopBtn.style.background = t.stopBg;
      stopBtn.style.border = '1px solid ' + t.stopBorder;
      stopBtn.style.color = t.stopText;
    }
  }

  function drawTokenGraph() {
    const canvas = document.getElementById('ts-token-graph');
    if (!canvas) return;
    const cssW = canvas.clientWidth || 260;
    const cssH = canvas.clientHeight || 54;
    const dpr = window.devicePixelRatio || 1;
    const pxW = Math.max(1, Math.round(cssW * dpr));
    const pxH = Math.max(1, Math.round(cssH * dpr));
    if (canvas.width !== pxW || canvas.height !== pxH) {
      canvas.width = pxW;
      canvas.height = pxH;
    }
    const c2d = canvas.getContext('2d');
    if (!c2d) return;
    c2d.setTransform(dpr, 0, 0, dpr, 0, 0);
    c2d.clearRect(0, 0, cssW, cssH);

    const hist = Array.isArray(window.__tsTokenHistory) ? window.__tsTokenHistory : [];
    const slots = 24;
    const gap = 3;
    const barW = Math.max(2, (cssW - gap * (slots - 1)) / slots);
    const maxVal = Math.max(1, ...hist.map(v => Number(v) || 0));
    const start = slots - Math.min(slots, hist.length);

    c2d.fillStyle = 'rgba(232,232,232,0.14)';
    c2d.fillRect(0, cssH - 1, cssW, 1);

    c2d.fillStyle = '#e8e8e8';
    hist.slice(-slots).forEach((raw, i) => {
      const v = Math.max(0, Number(raw) || 0);
      const h = v > 0 ? Math.max(3, (v / maxVal) * (cssH - 5)) : 1;
      const x = (start + i) * (barW + gap);
      c2d.globalAlpha = v > 0 ? 0.92 : 0.26;
      c2d.fillRect(x, cssH - 1 - h, barW, h);
    });
    c2d.globalAlpha = 1;
  }

  function updateHud(payload) {
    if (!payload || typeof payload !== 'object') return;
    const cur = Math.max(0, Number(payload.session_tokens) || 0);
    const prev = Math.max(0, Number(window.__ts_last_session_tokens) || 0);
    const delta = cur >= prev ? cur - prev : cur;
    window.__ts_last_session_tokens = cur;
    if (!Array.isArray(window.__tsTokenHistory)) window.__tsTokenHistory = [];
    window.__tsTokenHistory.push(delta);
    while (window.__tsTokenHistory.length > 24) window.__tsTokenHistory.shift();
    drawTokenGraph();

    const setText = (id, text, title) => {
      const el = document.getElementById(id);
      if (!el) return;
      el.textContent = text;
      if (title !== undefined) el.title = title;
    };
    setText('ts-graph-total', cur.toLocaleString() + ' tok');
    setText('ts-info-profile', payload.profile || 'Default profile', payload.profile || 'Default profile');
    setText('ts-info-model', payload.model || '—', payload.model || '');
    setText('ts-info-elapsed', formatElapsed(payload.elapsed_sec));
    setText('ts-info-solved', String(Math.max(0, Number(payload.session_solved) || 0)) + ' / ' + String(Math.max(0, Number(payload.total_solved) || 0)));
    setText('ts-info-daily', Math.max(0, Number(payload.daily_tokens) || 0).toLocaleString() + ' tok');
    const currencySymbol = payload.currency_symbol || '$';
    const currencyRate = Math.max(0, Number(payload.currency_rate) || 1);
    const costText = currencySymbol + (Math.max(0, Number(payload.session_cost) || 0) * currencyRate).toFixed(4);
    setText('ts-info-cost', costText);

    const queueCard = document.getElementById('ts-queue-card');
    if (queueCard) {
      const showQueue = Boolean(payload.queue_mode) && Number(payload.queue_total || 0) > 0;
      queueCard.style.display = showQueue ? 'block' : 'none';
      if (showQueue) {
        const qIndex = Math.max(0, Number(payload.queue_index) || 0);
        const qTotal = Math.max(1, Number(payload.queue_total) || 1);
        const qLabel = payload.queue_label || ('Profile ' + (qIndex + 1) + ' of ' + qTotal);
        setText('ts-queue-profile', qLabel);
        const qQuestion = payload.question_label || ('Question ' + (Math.max(0, Number(payload.question_number) || 1)));
        const qCode = payload.current_code ? (' \u00b7 ' + payload.current_code) : '';
        setText('ts-queue-question', qQuestion + qCode);
        setText('ts-queue-eta', payload.eta_label || '~1m left');
      }
    }

    const retrySelect = document.getElementById('ts-retry-model');
    if (retrySelect && Array.isArray(payload.models)) {
      const models = payload.models.map(m => String(m || '')).filter(Boolean);
      const signature = models.join('|');
      if (retrySelect.dataset.sig !== signature) {
        const previous = window.__tsRetrySelected || retrySelect.value || 'auto';
        retrySelect.innerHTML = '';
        const autoOpt = document.createElement('option');
        autoOpt.value = 'auto';
        autoOpt.textContent = 'Pick another model...';
        retrySelect.appendChild(autoOpt);
        models.forEach(modelId => {
          const opt = document.createElement('option');
          opt.value = modelId;
          opt.textContent = modelId === payload.model ? (modelId + ' (current)') : modelId;
          retrySelect.appendChild(opt);
        });
        retrySelect.dataset.sig = signature;
        if (Array.from(retrySelect.options).some(o => o.value === previous)) retrySelect.value = previous;
        else if (Array.from(retrySelect.options).some(o => o.value === payload.model)) retrySelect.value = payload.model;
        else retrySelect.value = 'auto';
      }
    }

    const studyCard = document.getElementById('ts-study-card');
    if (studyCard && payload.current_code && window.__tsStudyCode && payload.current_code !== window.__tsStudyCode) {
      studyCard.style.display = 'none';
      window.__tsStudyCode = '';
    }
  }

  window.__turbosparx_show_study_answer = function(code, answer, unit) {
    const card = document.getElementById('ts-study-card');
    if (!card) return;
    const codeEl = document.getElementById('ts-study-code');
    const answerEl = document.getElementById('ts-study-answer');
    if (codeEl) codeEl.textContent = code ? (' \u00b7 ' + code) : '';
    if (answerEl) answerEl.textContent = String(answer || '') + (unit ? (' ' + unit) : '');
    card.style.display = answer ? 'block' : 'none';
    window.__tsStudyCode = answer ? String(code || '') : '';
  };

  function clearScanOverlay() {
    const ov = document.getElementById('ts-ai-scan-overlay');
    if (ov) ov.remove();
  }

  const TS_ACTION_HOLD_MS = 5200;
  const TS_ACTION_FADE_MS = 650;
  let tsNormalAction = 'Ready';
  let tsActionHoldTimer = 0;
  let tsActionFadeTimer = 0;

  function clearActionTimers() {
    if (tsActionHoldTimer) { clearTimeout(tsActionHoldTimer); tsActionHoldTimer = 0; }
    if (tsActionFadeTimer) { clearTimeout(tsActionFadeTimer); tsActionFadeTimer = 0; }
  }

  function normalActionLabel() {
    if (window.__turbosparx_terminated || tsNormalAction === 'Stopped') return 'Stopped';
    if (window.__turbosparx_paused) return 'Paused (' + ((window.__turbosparx_hotkeys && window.__turbosparx_hotkeys.pause) || 'Alt+H') + ' to resume)';
    return tsNormalAction || 'Ready';
  }

  function resetActionText(normal) {
    if (typeof normal === 'string' && normal) tsNormalAction = normal;
    clearActionTimers();
    const el = document.getElementById('ts-action');
    if (!el) return;
    el.classList.remove('ts-action-fading');
    el.textContent = normalActionLabel();
  }

  function setActionText(text, opts) {
    const el = document.getElementById('ts-action');
    const msg = String(text == null ? '' : text);
    const o = opts || {};
    if (typeof o.normal === 'string' && o.normal) tsNormalAction = o.normal;
    if (!el) return;
    if (o.persistent) { tsNormalAction = msg || tsNormalAction; resetActionText(tsNormalAction); return; }
    clearActionTimers();
    el.classList.remove('ts-action-fading');
    if (!msg) { el.textContent = normalActionLabel(); return; }
    el.textContent = msg;
    tsActionHoldTimer = setTimeout(() => {
      tsActionHoldTimer = 0;
      const cur = document.getElementById('ts-action');
      if (!cur) return;
      cur.classList.add('ts-action-fading');
      tsActionFadeTimer = setTimeout(() => {
        tsActionFadeTimer = 0;
        const finalEl = document.getElementById('ts-action');
        if (!finalEl) return;
        finalEl.textContent = normalActionLabel();
        finalEl.classList.remove('ts-action-fading');
      }, TS_ACTION_FADE_MS);
    }, TS_ACTION_HOLD_MS);
  }

  function setAiState(stateName, labelText, cropBox) {
    const wave = document.getElementById('ts-ai-wave');
    const skel = document.getElementById('ts-skel-wrap');
    const intBtn = document.getElementById('ts-btn-interrupt');
    const dot = document.getElementById('ts-status-dot');
    const pauseBtn = document.getElementById('ts-btn-pause');
    const curTheme = THEMES['bw-ascii-inverted'];

    window.__turbosparx_ai_state = stateName;
    if (labelText) {
      if (stateName === 'paused') {
        tsNormalAction = labelText;
        resetActionText(labelText);
      } else if (stateName === 'idle' && labelText === 'Stopped') {
        resetActionText('Stopped');
      } else if (stateName === 'thinking') {
        setActionText(labelText, { normal: 'Working...' });
      } else if (stateName === 'skeleton') {
        setActionText(labelText, { normal: 'Reading question...' });
      } else {
        setActionText(labelText, { normal: 'Ready' });
      }
    } else if (stateName === 'thinking') {
      resetActionText('Working...');
    } else if (stateName === 'skeleton') {
      resetActionText('Reading question...');
    } else if (stateName === 'idle') {
      resetActionText('Ready');
    }

    if (stateName === 'thinking') {
      window.__turbosparx_ai_anim_active = true;
      if (wave) wave.classList.add('active');
      if (skel) skel.style.display = 'flex';
      if (intBtn) intBtn.style.display = 'inline-flex';
      if (dot) {
        dot.style.background = curTheme.accent;
        dot.style.animation = 'ts-orb-pulse 0.9s ease-in-out infinite';
      }
      clearScanOverlay();
      if (cropBox && cropBox.width > 40 && cropBox.height > 40) {
        const ov = document.createElement('div');
        ov.id = 'ts-ai-scan-overlay';
        ov.style.cssText = `position:fixed;left:${cropBox.x}px;top:${cropBox.y}px;width:${cropBox.width}px;height:${cropBox.height}px;border-radius:0;pointer-events:none;z-index:2147483645;color:#f5f5f5;border:1px solid #f2f2f2;box-shadow:0 0 0 1px rgba(255,255,255,0.22), 0 18px 50px rgba(0,0,0,0.45);overflow:hidden;transition:opacity 0.2s ease;`;
        const beam = document.createElement('div');
        beam.style.cssText = 'position:absolute;left:0;right:0;top:0;height:28%;background:linear-gradient(180deg, transparent, rgba(255,255,255,0.16), transparent);animation:ts-scan-sweep 1.8s ease-in-out infinite;';
        const tag = document.createElement('div');
        tag.style.cssText = 'position:absolute;top:8px;left:8px;padding:4px 8px;border-radius:0;background:rgba(11,11,11,0.94);color:#f5f5f5;border:1px solid #3a3a3a;font-size:9px;font-weight:500;font-family:"Cascadia Mono","SF Mono",Consolas,ui-monospace,monospace;letter-spacing:0.08em;text-transform:uppercase;';
        tag.innerText = 'AI Targeted Crop';
        ov.appendChild(beam);
        ov.appendChild(tag);
        document.body.appendChild(ov);
      }
    } else if (stateName === 'skeleton') {
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'flex';
      if (intBtn) intBtn.style.display = 'none';
      clearScanOverlay();
    } else if (stateName === 'paused') {
      window.__turbosparx_ai_anim_active = false;
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'none';
      if (intBtn) intBtn.style.display = 'none';
      if (dot) {
        dot.style.background = 'oklch(0.80 0 0)';
        dot.style.animation = 'ts-orb-pulse 1.3s ease-in-out infinite';
      }
      if (pauseBtn) pauseBtn.innerText = 'Resume';
      clearScanOverlay();
    } else {
      window.__turbosparx_ai_anim_active = false;
      if (wave) wave.classList.remove('active');
      if (skel) skel.style.display = 'none';
      if (intBtn) intBtn.style.display = 'none';
      if (dot) {
        dot.style.background = curTheme.dot;
        dot.style.animation = 'none';
      }
      if (pauseBtn) pauseBtn.innerText = window.__turbosparx_paused ? 'Resume' : 'Pause';
      clearScanOverlay();
    }
  }

  function cancelAiAnimation() {
    window.__turbosparx_ai_interrupted = true;
    setAiState('idle', 'AI interrupted');
  }

  window.__turbosparx_apply_theme = applyTheme;
  window.__turbosparx_set_ai_state = setAiState;
  window.__turbosparx_cancel_ai_anim = cancelAiAnimation;
  window.__turbosparx_update_hud = updateHud;
  window.__turbosparx_retry_with_model = function(model) {
    const sel = document.getElementById('ts-retry-model');
    if (sel && model) sel.value = model;
    const btn = document.getElementById('ts-btn-retry');
    if (btn) btn.click();
  };
  window.__turbosparx_set_action = setActionText;
  window.__turbosparx_reset_action = resetActionText;
  window.__turbosparx_normal_action = normalActionLabel;

  function mountHud() {
    if (!document.body || document.getElementById('turbosparx-hud')) return;
    ensureStyles();

    const hud = document.createElement('div');
    hud.id = 'turbosparx-hud';
    hud.style.position = 'fixed';
    hud.style.bottom = '20px';
    hud.style.right = '20px';
    hud.style.width = '306px';
    hud.style.backdropFilter = 'blur(14px)';
    hud.style.WebkitBackdropFilter = 'blur(14px)';
    hud.style.borderRadius = '0';
    hud.style.fontFamily = '-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, system-ui, sans-serif';
    hud.style.fontSize = '12px';
    hud.style.zIndex = '2147483647';
    hud.style.padding = '14px 16px';
    hud.style.userSelect = 'none';
    hud.style.transition = 'background 0.2s ease, border-color 0.2s ease, color 0.2s ease';

    hud.innerHTML = `
      <div id="ts-drag-header" style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; padding-bottom:9px; cursor:move;">
        <div style="display:flex; align-items:center; gap:8px; font-weight:700; font-size:13px; letter-spacing:-0.2px;">
          <span id="ts-status-dot" style="width:8px; height:8px; border-radius:50%; display:inline-block;"></span>
          <span>TurboSparx</span>
          <span id="ts-ai-wave" class="ts-wave-bars"><span></span><span></span><span></span></span>
        </div>
        <div style="display:flex; align-items:center; gap:6px;">
          <button id="ts-btn-interrupt" style="display:none; border:none; padding:4px 8px; border-radius:999px; font-size:10px; font-weight:700; cursor:pointer; background:rgba(255,255,255,0.10); color:#f5f5f5;">
            Interrupt
          </button>
        </div>
      </div>

      <div id="ts-action" style="font-size:11.5px; font-weight:500; margin-bottom:8px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
        Ready
      </div>

      <div id="ts-skel-wrap" style="display:none; flex-direction:column; gap:5px; margin-bottom:9px;">
        <div class="ts-skel-bar" style="width:86%;"></div>
        <div class="ts-skel-bar" style="width:58%; height:5px;"></div>
      </div>

      <div id="ts-stat-grid" style="display:grid; grid-template-columns:1fr 1fr 1.25fr; gap:7px; margin-bottom:10px;">
        <div id="ts-tile-1" style="padding:7px 9px; border-radius:0;">
          <div id="ts-lbl-1" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Solved</div>
          <div id="ts-solved" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">0</div>
        </div>
        <div id="ts-tile-2" style="padding:7px 9px; border-radius:0;">
          <div id="ts-lbl-2" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Code</div>
          <div id="ts-code" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">--</div>
        </div>
        <div id="ts-tile-3" style="padding:7px 9px; border-radius:0;">
          <div id="ts-lbl-3" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Credits</div>
          <div id="ts-credits" style="font-size:13.5px; font-weight:700; font-variant-numeric:tabular-nums;">0.0 cr</div>
        </div>
      </div>

      <div id="ts-cap-row" style="display:none; margin-bottom:9px;">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; opacity:0.75; margin-bottom:3px;">
          <span id="ts-tokens-lbl">0 tok</span>
          <span id="ts-cap-lbl">Cap 0%</span>
        </div>
        <div style="height:4px; border-radius:0; background:rgba(128,128,128,0.18); overflow:hidden;">
          <div id="ts-cap-fill" style="height:100%; width:0%; border-radius:0; background:linear-gradient(90deg,#d0d0d0,#ffffff); transition:width 0.3s ease;"></div>
        </div>
      </div>

      <div id="ts-queue-card" style="display:none; padding:8px 10px; border-radius:0; margin-bottom:9px; border:1px solid rgba(255,255,255,.11);">
        <div class="ts-info-row"><span class="ts-info-k">Queue</span><span class="ts-info-v" id="ts-queue-profile">Profile 1 of 1</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Question</span><span class="ts-info-v" id="ts-queue-question">Question 1</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Time left</span><span class="ts-info-v" id="ts-queue-eta">~1m left</span></div>
      </div>

      <div id="ts-study-card" style="display:none; padding:9px 10px; border-radius:0; margin-bottom:9px;">
        <div class="ts-card-title">Study mode answer<span id="ts-study-code"></span></div>
        <div id="ts-study-answer">--</div>
        <div id="ts-study-hint">Enter it yourself, then press Resume.</div>
      </div>

      <div id="ts-graph-card" style="padding:10px 11px; border-radius:0; margin-bottom:10px;">
        <div class="ts-card-head">
          <span class="ts-card-title">Token activity</span>
          <span id="ts-graph-total">0 tok</span>
        </div>
        <canvas id="ts-token-graph" width="260" height="54"></canvas>
      </div>

      <div id="ts-info-card" style="padding:10px 11px; border-radius:0; margin-bottom:12px;">
        <div class="ts-info-row"><span class="ts-info-k">Profile</span><span class="ts-info-v" id="ts-info-profile">Default profile</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Model</span><span class="ts-info-v" id="ts-info-model">—</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Elapsed</span><span class="ts-info-v" id="ts-info-elapsed">00:00</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Solved</span><span class="ts-info-v" id="ts-info-solved">0 / 0</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Daily tokens</span><span class="ts-info-v" id="ts-info-daily">0 tok</span></div>
        <div class="ts-info-row"><span class="ts-info-k">Session cost</span><span class="ts-info-v" id="ts-info-cost">$0.0000</span></div>
      </div>

      <div id="ts-footer" style="display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:8px;">
        <span id="ts-hint" style="font-size:10px; flex:1 1 100%;">Alt+H pause &bull; Alt+S skip &bull; Ctrl+O stop</span>
        <div id="ts-retry-row">
          <select id="ts-retry-model" aria-label="Retry with another model">
            <option value="auto">Pick another model...</option>
          </select>
          <button id="ts-btn-retry" type="button" title="Try this question again with the chosen model (one question only)">Retry with&hellip;</button>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
          <button id="ts-btn-recapture" title="Recapture the question screenshot" style="padding:5px 10px; border-radius:0; font-size:10.5px; font-weight:600; cursor:pointer;">
            Recapture Screenshot
          </button>
          <button id="ts-btn-skip" title="Skip this question permanently" style="padding:5px 10px; border-radius:0; font-size:10.5px; font-weight:600; cursor:pointer;">
            Skip Question
          </button>
          <button id="ts-btn-pause" style="padding:5px 10px; border-radius:0; font-size:10.5px; font-weight:600; cursor:pointer;">
            Pause
          </button>
          <button id="ts-btn-terminate" style="padding:5px 11px; border-radius:0; font-size:10.5px; font-weight:600; cursor:pointer;">
            Stop after current
          </button>
        </div>
      </div>
    `;

    function applyLayout(requested) {
      const layout = normalizeLayout(requested);
      window.__turbosparx_layout = layout;
      hud.dataset.layout = layout;
      hud.dataset.layoutApplied = '1';
      hud.style.position = 'fixed';
      hud.style.left = 'auto'; hud.style.right = 'auto'; hud.style.top = 'auto'; hud.style.bottom = 'auto';
      hud.style.transform = 'none';
      hud.style.width = '306px';
      hud.style.maxWidth = 'calc(100vw - 20px)';
      hud.style.height = 'auto';
      hud.style.maxHeight = 'calc(100vh - 20px)';
      if (layout === 'top-wide') {
        hud.style.top='12px'; hud.style.left='50%'; hud.style.right='auto'; hud.style.bottom='auto';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(920px, calc(100vw - 28px))'; hud.style.maxHeight='calc(100vh - 24px)';
      } else if (layout === 'side-left') {
        hud.style.top='0'; hud.style.left='0'; hud.style.right='auto'; hud.style.bottom='0';
        hud.style.width='304px'; hud.style.maxWidth='304px'; hud.style.height='100vh'; hud.style.maxHeight='100vh';
      } else if (layout === 'side-right') {
        hud.style.top='0'; hud.style.right='0'; hud.style.left='auto'; hud.style.bottom='0';
        hud.style.width='304px'; hud.style.maxWidth='304px'; hud.style.height='100vh'; hud.style.maxHeight='100vh';
      } else if (layout === 'compact') {
        hud.style.top='auto'; hud.style.left='50%'; hud.style.right='auto'; hud.style.bottom='12px';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(320px, calc(100vw - 16px))'; hud.style.maxWidth='calc(100vw - 16px)';
      } else {
        hud.style.bottom='20px'; hud.style.right='20px'; hud.style.left='auto'; hud.style.top='auto'; hud.style.width='306px';
      }
      hud.style.display = layout === 'top-wide' ? 'grid' : 'flex';
      applyTheme();
      window.requestAnimationFrame(() => drawTokenGraph());
      return layout;
    }
    window.__turbosparx_apply_layout = applyLayout;
    document.body.appendChild(hud);
    applyLayout(window.__turbosparx_layout || 'corner');
    window.addEventListener('resize', () => { drawTokenGraph(); });
    const consolePanel = document.createElement('div');
    consolePanel.id = 'ts-live-console';
    consolePanel.style.cssText = 'display:none;position:fixed;right:18px;top:18px;bottom:18px;width:min(520px,calc(100vw - 36px));z-index:2147483647;background:rgba(10,10,10,.94);color:#f0f0f0;border:1px solid rgba(255,255,255,.16);border-radius:16px;box-shadow:0 20px 70px rgba(0,0,0,.45);backdrop-filter:blur(22px);font:11px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace;overflow:hidden;';
    consolePanel.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;padding:13px 15px;border-bottom:1px solid rgba(255,255,255,.12);font:600 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"><span>Live Console <small style="opacity:.55;font-weight:400;">Ctrl+Y</small></span><button id="ts-console-close" style="border:0;background:transparent;color:#fff;font-size:20px;cursor:pointer;">&times;</button></div><div id="ts-console-entries" style="height:calc(100% - 48px);overflow:auto;padding:12px 14px;"><div style="color:#9a9a9a;">Waiting for session events…</div></div>';
    document.body.appendChild(consolePanel);
    const consoleEntries = consolePanel.querySelector('#ts-console-entries');
    window.__tsPushLiveLog = function(entry) {
      if (!entry || !consoleEntries) return;
      if (consoleEntries.children.length === 1 && consoleEntries.textContent.includes('Waiting for session events')) consoleEntries.innerHTML = '';
      const row = document.createElement('div'); row.style.cssText = 'display:grid;grid-template-columns:76px minmax(0,1fr) auto;gap:9px;padding:5px 0;border-bottom:1px solid rgba(255,255,255,.055);';
      const time = document.createElement('span'); time.style.color='#8f8f8f'; time.textContent=entry.time || '';
      const msg = document.createElement('span'); msg.style.overflowWrap='anywhere'; msg.textContent=entry.message || '';
      if (entry.level === 'error') { msg.style.color='#ffffff'; msg.style.fontWeight='600'; } else if (entry.level === 'warning') msg.style.color='#c8c8c8'; else if (entry.level === 'success') msg.style.color='#e8e8e8';
      const latency = document.createElement('span'); latency.style.color='#9a9a9a'; latency.textContent=entry.latency_ms != null ? Math.round(entry.latency_ms)+' ms' : '';
      row.append(time,msg,latency); consoleEntries.appendChild(row); consoleEntries.scrollTop=consoleEntries.scrollHeight;
      while(consoleEntries.children.length>240) consoleEntries.firstChild.remove();
    };
    function toggleConsole(force) { consolePanel.style.display = force === undefined ? (consolePanel.style.display==='none'?'block':'none') : (force?'block':'none'); }
    window.__tsToggleLiveConsole = toggleConsole;
    consolePanel.querySelector('#ts-console-close').addEventListener('click',()=>toggleConsole(false));
    applyTheme();
    drawTokenGraph();

    function triggerTerminate() {
      window.__turbosparx_terminated = true;
      cancelAiAnimation();
      hud.style.opacity = '0.55';
      setActionText('Stopping...', { normal: 'Stopped' });
    }

    function hotkeyLabel(name, fallback) {
      const hk = window.__turbosparx_hotkeys || {};
      return hk[name] || fallback;
    }
    function comboMatches(e, combo) {
      const parts = String(combo || '').toLowerCase().split('+').map(p => p.trim()).filter(Boolean);
      if (!parts.length) return false;
      const key = parts[parts.length - 1];
      const mods = parts.slice(0, -1);
      if (mods.includes('ctrl') !== Boolean(e.ctrlKey)) return false;
      if (mods.includes('alt') !== Boolean(e.altKey)) return false;
      if (mods.includes('shift') !== Boolean(e.shiftKey)) return false;
      if (mods.includes('windows') !== Boolean(e.metaKey)) return false;
      return String(e.key || '').toLowerCase() === key;
    }
    function triggerSkipQuestion() {
      window.__turbosparx_skip_question_req = (window.__turbosparx_skip_question_req || 0) + 1;
      cancelAiAnimation();
      setActionText('Skipping question...', { normal: 'Ready' });
    }
    function triggerRecapture() {
      window.__turbosparx_recapture_req = (window.__turbosparx_recapture_req || 0) + 1;
      cancelAiAnimation();
      setActionText('Recapturing screenshot...', { normal: 'Ready' });
    }
    function triggerRetryWithModel() {
      const sel = document.getElementById('ts-retry-model');
      const model = (sel && sel.value) ? sel.value : 'auto';
      window.__tsRetrySelected = model;
      window.__turbosparx_retry_model = model;
      window.__turbosparx_retry_model_req = (window.__turbosparx_retry_model_req || 0) + 1;
      cancelAiAnimation();
      setActionText('Retrying with ' + (model === 'auto' ? 'next best model' : model) + '...', { normal: 'Ready' });
    }

    function togglePauseFromUi(source) {
      if (source === 'key' && (Date.now() - (window.__ts_last_py_pause_ts || 0) < 450)) {
        return;
      }
      window.__turbosparx_pause_toggle_req = (window.__turbosparx_pause_toggle_req || 0) + 1;
      window.__turbosparx_paused = !window.__turbosparx_paused;
      if (window.__turbosparx_paused) {
        setAiState('paused', 'Paused (' + hotkeyLabel('pause', 'Alt+H') + ' to resume)');
      } else {
        setAiState('idle', 'Resuming...');
      }
    }

    document.getElementById('ts-btn-interrupt').addEventListener('click', (e) => {
      e.stopPropagation();
      cancelAiAnimation();
    });

    document.getElementById('ts-btn-pause').addEventListener('click', (e) => {
      e.stopPropagation();
      togglePauseFromUi('btn');
    });

    document.getElementById('ts-btn-skip').addEventListener('click', (e) => {
      e.stopPropagation();
      triggerSkipQuestion();
    });

    document.getElementById('ts-btn-recapture').addEventListener('click', (e) => {
      e.stopPropagation();
      triggerRecapture();
    });

    const retryButton = document.getElementById('ts-btn-retry');
    if (retryButton) retryButton.addEventListener('click', (e) => {
      e.stopPropagation();
      triggerRetryWithModel();
    });
    const retrySelect = document.getElementById('ts-retry-model');
    if (retrySelect) retrySelect.addEventListener('change', () => {
      window.__tsRetrySelected = retrySelect.value;
    });

    document.getElementById('ts-btn-terminate').addEventListener('click', (e) => {
      e.stopPropagation();
      triggerTerminate();
    });

    if (!window.__turbosparx_key_bound) {
      window.__turbosparx_key_bound = true;
      window.addEventListener('keydown', function(e) {
        const hk = window.__turbosparx_hotkeys || {};
        if (comboMatches(e, hk.stop || 'ctrl+o')) {
          e.preventDefault();
          triggerTerminate();
        } else if (comboMatches(e, hk.pause || 'alt+h')) {
          e.preventDefault();
          togglePauseFromUi('key');
        } else if (comboMatches(e, hk.skip || 'alt+s')) {
          e.preventDefault();
          triggerSkipQuestion();
        } else if (comboMatches(e, hk.screenshot || 'alt+r')) {
          e.preventDefault();
          triggerRecapture();
        } else if (e.ctrlKey && (e.key === 'y' || e.key === 'Y')) {
          e.preventDefault(); if (window.__tsToggleLiveConsole) window.__tsToggleLiveConsole();
        } else if (e.key === 'Escape' && window.__turbosparx_ai_anim_active) {
          cancelAiAnimation();
        }
      });
    }

    const header = document.getElementById('ts-drag-header');
    let isDown = false, offset = [0, 0], dragPointerId = null;
    function dragStart(clientX, clientY) {
      const rect = hud.getBoundingClientRect();
      isDown = true;
      offset = [rect.left - clientX, rect.top - clientY];
      hud.style.transition = 'none';
      hud.style.transform = 'none';
      hud.style.left = rect.left + 'px';
      hud.style.top = rect.top + 'px';
      hud.style.right = 'auto';
      hud.style.bottom = 'auto';
    }
    function dragMove(clientX, clientY) {
      if (!isDown) return;
      const maxLeft = Math.max(0, (window.innerWidth || 0) - hud.offsetWidth - 4);
      const maxTop = Math.max(0, (window.innerHeight || 0) - hud.offsetHeight - 4);
      const nextLeft = Math.min(maxLeft, Math.max(4, clientX + offset[0]));
      const nextTop = Math.min(maxTop, Math.max(4, clientY + offset[1]));
      hud.style.left = nextLeft + 'px';
      hud.style.top = nextTop + 'px';
      hud.style.right = 'auto';
      hud.style.bottom = 'auto';
    }
    function dragEnd() {
      isDown = false;
      dragPointerId = null;
      hud.style.transition = '';
    }
    header.addEventListener('pointerdown', function(e) {
      if (e.target && e.target.closest && e.target.closest('button')) return;
      if (e.button !== undefined && e.button !== 0) return;
      dragPointerId = e.pointerId;
      try { header.setPointerCapture(e.pointerId); } catch (err) {}
      dragStart(e.clientX, e.clientY);
      e.preventDefault();
    });
    header.addEventListener('pointermove', function(e) {
      if (!isDown || (dragPointerId !== null && e.pointerId !== dragPointerId)) return;
      dragMove(e.clientX, e.clientY);
      e.preventDefault();
    });
    header.addEventListener('pointerup', dragEnd);
    header.addEventListener('pointercancel', dragEnd);
    // Touch fallback for older mobile WebViews without Pointer Events.
    header.addEventListener('touchstart', function(e) {
      if (e.target && e.target.closest && e.target.closest('button')) return;
      if (window.PointerEvent || !e.touches || !e.touches.length) return;
      dragStart(e.touches[0].clientX, e.touches[0].clientY);
      e.preventDefault();
    }, { passive: false });
    document.addEventListener('touchmove', function(e) {
      if (window.PointerEvent || !isDown || !e.touches || !e.touches.length) return;
      dragMove(e.touches[0].clientX, e.touches[0].clientY);
      e.preventDefault();
    }, { passive: false });
    document.addEventListener('touchend', function() { if (!window.PointerEvent) dragEnd(); });
    document.addEventListener('mouseup', function() { if (!window.PointerEvent) dragEnd(); });
    document.addEventListener('mousemove', function(e) {
      if (!window.PointerEvent && isDown) dragMove(e.clientX, e.clientY);
    });
  }

  if (document.body) mountHud();
  else document.addEventListener('DOMContentLoaded', mountHud);
})();
"""
