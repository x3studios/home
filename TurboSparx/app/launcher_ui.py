"""Launcher workspace HTML served by the local dashboard HTTP server.

The page is a self-contained single-file UI (markup, theme CSS and vanilla JS).
``__APP_TOKEN__`` is replaced per launch with a random per-session token that the
front-end attaches as ``X-App-Token`` to every ``/api/*`` request.
"""

LAUNCHER_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="bw-ascii-inverted">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="dark" />
<meta name="app-token" content="__APP_TOKEN__" />
<meta name="app-version" content="__APP_VERSION__" />
<script>
(function () {
  var meta = document.querySelector('meta[name="app-token"]');
  var token = meta ? meta.getAttribute('content') : '';
  var rawFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    try {
      var url = typeof input === 'string' ? input : (input && input.url) || '';
      if (url.indexOf('/api/') === 0 || url.indexOf(location.origin + '/api/') === 0) {
        init = init ? Object.assign({}, init) : {};
        var headers = new Headers(init.headers || (typeof input !== 'string' && input.headers) || undefined);
        headers.set('X-App-Token', token);
        init.headers = headers;
      }
    } catch (err) {}
    return rawFetch(input, init);
  };
  // Overlap desktop state loading with parsing the rest of the document.
  if (location.hostname === '127.0.0.1' && !window.__TS_MOBILE_STANDALONE__) {
    window.__initialState = fetch('/api/state').then(r => r.ok ? r.json() : null).catch(() => null);
  }
})();
</script>
<title>__APP_NAME__</title>
<link id="app-favicon" rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='8.5' fill='%230b0b0d'/%3E%3Cpath d='M35.8 9 19 34.1h10.2L26 55.7l19.7-28.2H34.3z' fill='%23ffffff' stroke='%23ffffff' stroke-width='1.2' stroke-linejoin='round'/%3E%3C/svg%3E" />
<style>
  /* ── B&W DYNAMIC ASCII INVERTED (ONLY THEME) ── */
  :root, [data-theme="bw-ascii-inverted"] {
    --bg: oklch(0.11 0 0);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.09 0 0), oklch(0.15 0 0));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.16 0 0 / 0.88); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.60); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.45);
    --text: oklch(0.965 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.22 0 0); --surface-hover: oklch(0.27 0 0);
    --pill-bg: oklch(0.965 0 0); --pill-text: oklch(0.12 0 0);
    --pill-soft-bg: oklch(0.23 0 0); --pill-soft-text: oklch(0.965 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.75 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.65 0 0), oklch(0.90 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.12); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.22 0 0); --skel-hi: oklch(0.31 0 0);
  }

  @keyframes ts-bg-drift {
    0% { background-position: 0 0, 0 0; }
    100% { background-position: 180px 180px, 0 0; }
  }
  @keyframes ts-shimmer {
    0% { background-position: 200% 0; }
    100% { background-position: -200% 0; }
  }
  @keyframes ts-spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
  @keyframes ts-pulse-bar {
    0%, 100% { transform: scaleY(0.35); opacity: 0.55; }
    50% { transform: scaleY(1); opacity: 1; }
  }

  * { box-sizing:border-box; margin:0; padding:0; }
  body {
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;
    background-color: var(--bg);
    background-image: var(--bg-pattern), var(--bg-grad);
    background-size: var(--bg-size), 100% 100%;
    background-attachment: fixed;
    animation: var(--bg-anim);
    color:var(--text); min-height:100vh;
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    padding:28px; transition:background-color .25s,color .25s;
    position:relative; overflow-x:hidden;
  }
  #bg-ascii-canvas {
    position:fixed; inset:0; width:100vw; height:100vh;
    pointer-events:none; z-index:0; opacity:0; transition:opacity .3s ease;
  }
  #bg-ascii-canvas.active { opacity:1; }

  .shell { width:100%; max-width:1100px; display:flex; flex-direction:column; gap:20px; position:relative; z-index:1; }
  .topbar { background:var(--card); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border:1px solid var(--card-border); border-radius:22px; box-shadow:var(--shadow-sm); padding:14px 22px; display:flex; align-items:center; justify-content:space-between; gap:16px; }
  .brand { display:flex; align-items:center; gap:12px; }
  .brand-icon { width:38px; height:38px; border-radius:10px; object-fit:contain; background:transparent; box-shadow:none; flex-shrink:0; }
  .brand-title { font-size:17px; font-weight:700; letter-spacing:-.3px; }
  .brand-sub { font-size:12px; color:var(--muted); margin-top:1px; }
  .topbar-right { display:flex; align-items:center; gap:10px; flex-wrap:wrap; }
  .dot-cluster { display:flex; align-items:center; gap:6px; padding:6px 12px; border-radius:999px; background:var(--surface); font-size:11.5px; font-weight:600; color:var(--muted); }
  .dot { width:9px; height:9px; border-radius:50%; display:inline-block; flex-shrink:0; }
  .grid { display:grid; grid-template-columns:330px 1fr; gap:22px; align-items:stretch; }
  .card { background:var(--card); backdrop-filter:blur(16px); -webkit-backdrop-filter:blur(16px); border:1px solid var(--card-border); border-radius:26px; box-shadow:var(--shadow); padding:24px; display:flex; flex-direction:column; }
  .card-head { display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; }
  .card-title { font-size:16px; font-weight:700; letter-spacing:-.2px; }
  .btn-pill { border:none; border-radius:999px; padding:8px 15px; font-size:12px; font-weight:600; cursor:pointer; transition:transform .12s,opacity .15s,background .15s; }
  .btn-pill:hover { transform:translateY(-1px); }
  .btn-dark { background:var(--pill-bg); color:var(--pill-text); }
  .btn-soft { background:var(--pill-soft-bg); color:var(--pill-soft-text); }
  .btn-danger { background:var(--danger-bg); color:var(--danger-text); }
  .search-wrap { position:relative; margin-bottom:14px; }
  .search-input { width:100%; background:var(--surface); border:1px solid transparent; border-radius:14px; padding:11px 14px; color:var(--text); font-size:13px; outline:none; transition:border-color .15s; }
  .search-input:focus { border-color:var(--indigo); }
  .profile-list { display:flex; flex-direction:column; gap:8px; flex:1; overflow-y:auto; max-height:420px; padding-right:2px; }
  .profile-item { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:11px 13px; border-radius:16px; background:var(--surface); border:1.5px solid transparent; cursor:pointer; transition:background .15s,border-color .15s,transform .12s; }
  .profile-item:hover { background:var(--surface-hover); }
  .profile-item.active { border-color:var(--indigo); background:var(--card); box-shadow:var(--shadow-sm); }
  .profile-left { display:flex; align-items:center; gap:11px; min-width:0; }
  .avatar { width:34px; height:34px; border-radius:50%; background:var(--pill-bg); color:var(--pill-text); font-size:13px; font-weight:700; display:flex; align-items:center; justify-content:center; flex-shrink:0; }
  .profile-meta { min-width:0; }
  .profile-name { font-size:13.5px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-sub { font-size:11.5px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; margin-top:2px; }
  .del-mini { border:none; background:transparent; color:var(--muted); width:28px; height:28px; border-radius:999px; font-size:14px; cursor:pointer; display:flex; align-items:center; justify-content:center; flex-shrink:0; transition:background .15s,color .15s; }
  .del-mini:hover { background:var(--danger-bg); color:var(--danger-text); }
  .empty-profiles { text-align:center; color:var(--muted); font-size:12.5px; padding:40px 14px; line-height:1.5; }
  .form-grid { display:grid; grid-template-columns:1fr 1fr; gap:14px 16px; }
  .field { display:flex; flex-direction:column; gap:6px; }
  .label { font-size:12px; font-weight:600; color:var(--muted); }
  .input-wrap { position:relative; display:flex; align-items:center; }
  .input { width:100%; background:var(--surface); border:1.5px solid transparent; border-radius:14px; padding:11px 14px; color:var(--text); font-size:13.5px; outline:none; transition:border-color .15s,background .15s; }
  .input:focus { border-color:var(--indigo); background:var(--card); }
  .eye-btn { position:absolute; right:10px; border:none; background:transparent; color:var(--muted); font-size:11.5px; font-weight:600; cursor:pointer; padding:4px 8px; border-radius:8px; }
  .eye-btn:hover { background:var(--surface-hover); color:var(--text); }
  .key-status-box { width:100%; background:var(--surface); border:1.5px solid transparent; border-radius:14px; padding:10px 14px; display:flex; align-items:center; justify-content:space-between; gap:10px; cursor:pointer; transition:border-color .15s,background .15s; }
  .key-status-box:hover { border-color:var(--indigo); background:var(--surface-hover); }
  .key-status-left { display:flex; align-items:center; gap:8px; font-size:13px; font-weight:600; color:var(--text); min-width:0; }
  .key-status-action { font-size:11.5px; font-weight:600; color:var(--indigo); flex-shrink:0; }
  .sub-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-top:16px; }
  .styles-box { background:var(--surface); border-radius:20px; padding:15px 16px; }
  .styles-head { font-size:13px; font-weight:700; margin-bottom:10px; }
  .model-list { display:flex; flex-direction:column; gap:8px; max-height:260px; overflow-y:auto; padding:2px 5px 2px 0; scrollbar-width:thin; }
  .model-filter-row { display:flex; gap:5px; margin:0 0 9px; }
  .model-filter { border:1px solid var(--card-border); background:transparent; color:var(--muted); padding:5px 10px; border-radius:999px; font-size:10px; font-weight:650; cursor:pointer; }
  .model-filter.active { background:var(--surface-hover); color:var(--text); border-color:var(--muted); }
  .model-tier { display:block; margin-top:2px; color:var(--muted); opacity:.78; font-size:9px; font-weight:550; letter-spacing:.15px; }
  .model-opt { cursor:grab; }
  .model-opt.dragging { opacity:.45; }
  .model-opt.drag-over { outline:2px dashed var(--indigo); }
  .model-order-num { font-size:10px; color:var(--muted); font-weight:700; min-width:18px; }
  .info-tip { position:relative; display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px; border:1px solid var(--muted); border-radius:50%; padding:0; margin-left:5px; background:transparent; color:var(--muted); font:700 10px/1 Arial,sans-serif; cursor:help; vertical-align:middle; }
  .info-tip::after { content:attr(data-tip); position:absolute; left:50%; bottom:calc(100% + 8px); transform:translateX(-50%); width:max-content; max-width:260px; white-space:normal; padding:8px 10px; border-radius:9px; background:var(--text); color:var(--bg); font:500 11px/1.4 system-ui,sans-serif; box-shadow:var(--shadow-sm); opacity:0; visibility:hidden; pointer-events:none; z-index:1300; }
  .info-tip:hover::after,.info-tip:focus-visible::after { opacity:1; visibility:visible; }
  .provider-row { display:grid; grid-template-columns:1fr 1.2fr auto; gap:8px; align-items:end; }
  .provider-grid { display:grid; grid-template-columns:minmax(180px,.85fr) minmax(220px,1fr); gap:13px; align-items:start; }
  .provider-grid .field > .label { display:flex; align-items:center; min-height:24px; margin:0; }
  .provider-grid .provider-select-trigger,
  .provider-grid .input-wrap.has-actions .input { height:44px; min-height:44px; box-sizing:border-box; }
  .gemini-plan-row { display:flex; align-items:flex-end; gap:12px; flex-wrap:wrap; }
  .gemini-plan-row .field { min-width:180px; }
  .gemini-plan-row .hint-small { flex:1 1 260px; padding-bottom:11px; }
  .gemini-plan-row[hidden] { display:none !important; }
  .model-note { font-size:11px; line-height:1.45; color:var(--muted); }
  .toggle-input-row { display:flex; align-items:center; justify-content:space-between; gap:12px; border:1px solid var(--card-border); border-radius:13px; background:var(--surface); padding:10px 12px; }
  .toggle-input-row input { accent-color:var(--indigo); width:16px; height:16px; }
  .usage-page { display:none; flex-direction:column; gap:16px; }
  .usage-page.active { display:flex; }
  .usage-chart { display:flex; align-items:flex-end; gap:9px; height:170px; padding:15px 8px 0; border-bottom:1px solid var(--card-border); }
  .usage-chart-col { flex:1; min-width:0; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; height:100%; gap:6px; }
  .usage-chart-bar { width:min(34px,70%); min-height:2px; border-radius:8px 8px 2px 2px; background:linear-gradient(180deg,var(--indigo),var(--mint)); }
  .usage-chart-label { font-size:9px; color:var(--muted); white-space:nowrap; }
  .nav-btn { border:1px solid var(--card-border); background:var(--surface); color:var(--text); padding:8px 12px; border-radius:999px; font-size:11px; font-weight:650; cursor:pointer; }
  .nav-btn.active { background:var(--pill-bg); color:var(--pill-text); }
  .model-opt { display:flex; align-items:center; justify-content:space-between; padding:8px 10px; border-radius:12px; cursor:pointer; border:1.5px solid transparent; transition:background .15s,border-color .15s; }
  .model-opt:hover { background:var(--surface-hover); }
  .model-opt.selected { background:var(--card); border-color:var(--indigo); box-shadow:var(--shadow-sm); }
  .model-left { display:flex; align-items:center; gap:10px; }
  .ring { width:18px; height:18px; border-radius:50%; border:2.5px solid var(--text); display:flex; align-items:center; justify-content:center; }
  .ring-dot { width:9px; height:9px; border-radius:50%; }
  .model-name { font-size:12.5px; font-weight:600; }
  .model-tag { font-size:10.5px; color:var(--muted); }
  .session-box { background:var(--surface); border-radius:20px; padding:15px 16px; display:flex; flex-direction:column; justify-content:space-between; gap:12px; }
  .toggle-row { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:10px 12px; border-radius:14px; background:var(--card); cursor:pointer; }
  .toggle-row.is-busy { cursor:default; }
  .switch { width:44px; height:24px; padding:0; border:1px solid var(--card-border); border-radius:999px; background:var(--surface-hover); position:relative; flex-shrink:0; cursor:pointer; appearance:none; -webkit-appearance:none; transition:background-color .18s ease, border-color .18s ease, opacity .18s ease; }
  .switch.on { background:var(--mint); }
  .switch::after { content:""; position:absolute; width:16px; height:16px; border-radius:50%; background:#fff; top:50%; left:3px; transform:translateY(-50%); transition:left .18s ease; box-shadow:0 2px 5px rgba(0,0,0,.2); }
  .switch.on::after { left:calc(100% - 19px); }
  .switch:focus-visible { outline:2px solid var(--text); outline-offset:3px; }
  .switch:disabled { cursor:default; opacity:.55; }
  .dashboard-launch-row { position:relative; z-index:1; display:flex; flex-direction:column; align-items:stretch; gap:9px; margin-top:auto; padding-top:16px; }
  .dashboard-launch-row .toast:empty, .dashboard-launch-row .validation-hint:empty { display:none; }
  .btn-launch { border:none; border-radius:999px; padding:12px 26px; background:var(--pill-bg); color:var(--pill-text); font-size:13.5px; font-weight:700; cursor:pointer; box-shadow:var(--shadow-sm); transition:transform .15s,opacity .15s; }
  .btn-launch:hover { transform:translateY(-1px); opacity:.93; }
  .toast { font-size:12px; font-weight:600; color:var(--indigo); min-height:18px; }
  .toast.err { color:var(--danger-text); }
  .toast.ok { color:#2e9e4f; }
  .toast, .validation-hint, .update-message, .setup-status { transition: opacity .7s ease; }
  .ts-feedback-fading { opacity: 0 !important; }
  @media (prefers-reduced-motion:reduce) {
    .toast, .validation-hint, .update-message, .setup-status,
    .icon-mask,.nav-btn,.profile-item,.model-opt,.btn-pill,.btn-launch,
    .provider-select-trigger,.provider-option { transition:none !important; }
    .nav-btn:hover .icon-mask,.nav-btn.active .icon-mask,
    .btn-pill:hover .icon-mask,.btn-launch:hover .icon-mask { transform:none; }
  }

  /* ── SKELETON LOADERS ── */
  .skel {
    background: linear-gradient(90deg in oklch, var(--skel-base) 25%, var(--skel-hi) 50%, var(--skel-base) 75%);
    background-size: 200% 100%;
    animation: ts-shimmer 1.35s ease-in-out infinite;
    border-radius: 10px;
  }
  .skel-profile { height:56px; border-radius:16px; padding:11px 13px; display:flex; align-items:center; gap:11px; background:var(--surface); }
  .skel-avatar { width:34px; height:34px; border-radius:50%; flex-shrink:0; }
  .skel-col { flex:1; display:flex; flex-direction:column; gap:6px; }
  .skel-line { height:11px; border-radius:6px; }

  /* ── SETTINGS PAGE + TABS ── */
  .settings-page { display:none; width:100%; max-width:none; flex-direction:column; gap:16px; }
  .settings-page.active { display:flex; }
  .settings-card { width:100%; max-width:100%; max-height:none; overflow:visible; padding:24px; display:flex; flex-direction:column; gap:16px; }
  .modal-head { display:flex; align-items:center; justify-content:space-between; gap:12px; }
  .close-btn { border:none; background:var(--surface); color:var(--muted); width:32px; height:32px; border-radius:999px; font-size:18px; line-height:1; cursor:pointer; display:flex; align-items:center; justify-content:center; transition:background .15s,color .15s; }
  .close-btn:hover { background:var(--surface-hover); color:var(--text); }

  .tab-bar { display:inline-flex; gap:6px; padding:4px; border-radius:999px; background:var(--surface); align-self:flex-start; }
  .tab-btn { border:none; background:transparent; color:var(--muted); padding:7px 15px; border-radius:999px; font-size:12px; font-weight:600; cursor:pointer; transition:background .15s,color .15s,box-shadow .15s; }
  .tab-btn.active { background:var(--pill-bg); color:var(--pill-text); box-shadow:var(--shadow-sm); }
  .tab-pane { display:none; flex-direction:column; gap:15px; }
  .tab-pane.active { display:flex; }

  .sec-badge { display:inline-flex; align-items:center; gap:6px; font-size:11px; font-weight:600; padding:4px 10px; border-radius:999px; background:var(--surface); color:var(--text); }
  .sec-badge.is-encrypted { background:#e6f6ec; color:#166534; }
  .cap-presets { display:flex; flex-wrap:wrap; gap:6px; margin-top:4px; }
  .chip-btn { border:none; background:var(--surface); color:var(--muted); padding:4px 10px; border-radius:999px; font-size:11px; font-weight:600; cursor:pointer; transition:background .15s,color .15s; }
  .chip-btn:hover { background:var(--surface-hover); color:var(--text); }

  .usage-panel { background:var(--surface); border-radius:18px; padding:14px 16px; display:flex; flex-direction:column; gap:12px; }
  .usage-grid { display:grid; grid-template-columns:repeat(4, 1fr); gap:8px; }
  .usage-stat { background:var(--card); border:1px solid var(--card-border); border-radius:13px; padding:10px 11px; }
  .usage-lbl { font-size:10px; font-weight:600; color:var(--muted); text-transform:uppercase; letter-spacing:.5px; }
  .usage-val { font-size:15px; font-weight:700; margin-top:3px; font-variant-numeric:tabular-nums; }
  .usage-sub { font-size:10.5px; color:var(--muted); margin-top:2px; }
  .cap-bar-track { width:100%; height:8px; border-radius:999px; background:var(--card); overflow:hidden; border:1px solid var(--card-border); }
  .cap-bar-fill { height:100%; width:0%; border-radius:999px; background:linear-gradient(90deg in oklch, var(--mint), var(--indigo), var(--coral)); transition:width .35s ease; }

  .modal-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; padding-top:10px; border-top:0; }
  .hint-small { font-size:11.5px; color:var(--muted); line-height:1.45; }

  /* ── INTERRUPTIBLE AI LAUNCH ANIMATION OVERLAY ── */
  .ai-launch-backdrop {
    position:fixed; inset:0; background:oklch(0.12 0.02 268 / 0.56);
    backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
    display:none; align-items:center; justify-content:center; padding:24px; z-index:1200;
  }
  .ai-launch-backdrop.open { display:flex; }
  .ai-launch-card {
    width:100%; max-width:380px; background:var(--card); border:1px solid var(--card-border);
    border-radius:26px; box-shadow:var(--shadow); padding:28px 24px;
    display:flex; flex-direction:column; align-items:center; gap:16px; text-align:center;
  }
  .ai-orb-wrap { position:relative; width:64px; height:64px; display:flex; align-items:center; justify-content:center; }
  .ai-orb-ring {
    position:absolute; inset:0; border-radius:50%;
    background:conic-gradient(from 0deg in oklch, var(--coral), var(--indigo), var(--mint), var(--coral));
    -webkit-mask:radial-gradient(farthest-side, transparent calc(100% - 5px), #000 calc(100% - 4px));
    mask:radial-gradient(farthest-side, transparent calc(100% - 5px), #000 calc(100% - 4px));
    animation:ts-spin 1.1s linear infinite;
  }
  .ai-wave { display:flex; align-items:center; gap:4px; height:24px; }
  .ai-wave span { width:4px; height:20px; border-radius:99px; background:var(--text); animation:ts-pulse-bar 0.9s ease-in-out infinite; }
  .ai-wave span:nth-child(2) { animation-delay:0.15s; }
  .ai-wave span:nth-child(3) { animation-delay:0.30s; }
  .ai-wave span:nth-child(4) { animation-delay:0.45s; }

  @media (max-width:860px) {
    .grid,.sub-grid,.form-grid { grid-template-columns:1fr; }
    .usage-grid { grid-template-columns:1fr 1fr; }
  }


  /* ── TURBOSPARX WORKSPACE REDESIGN ──────────────────────────────── */
  /* Theme bridge: redesigned workspace uses the active preset tokens. */
  :root, [data-theme] {
    --ui-bg: var(--bg); --ui-panel: var(--card); --ui-panel-soft: var(--surface);
    --ui-border: var(--card-border); --ui-border-strong: var(--muted);
    --ui-text: var(--text); --ui-muted: var(--muted); --ui-accent: var(--indigo);
    --ui-accent-hover: color-mix(in oklch, var(--indigo) 82%, var(--text));
    --ui-accent-soft: var(--pill-soft-bg); --ui-danger: var(--danger-text);
    --ui-danger-soft: var(--danger-bg); --ui-success: var(--mint); --ui-shadow: var(--shadow-sm);
  }

  html, body { width:100%; min-width:0; min-height:100%; }
  body {
    display:block;
    padding:0;
    margin:0;
    overflow:hidden;
    color:var(--text);
    background:var(--bg-grad, var(--bg)) !important;
    background-image:var(--bg-pattern, none), var(--bg-grad, var(--bg)) !important;
    background-size:var(--bg-size, auto);
    animation:var(--bg-anim, none);
    font-family:Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    -webkit-font-smoothing:antialiased;
    text-rendering:optimizeLegibility;
  }
  #bg-ascii-canvas { display:block; }
  .app-shell {
    width:100%;
    max-width:1600px;
    min-height:100vh;
    height:100vh;
    margin:0 auto;
    display:grid;
    grid-template-columns:236px minmax(0, 1fr);
    background:var(--ui-bg);
    position:relative;
    z-index:1;
    overflow:hidden;
  }
  .sidebar {
    min-width:0;
    height:100vh;
    padding:25px 15px 17px;
    display:flex;
    flex-direction:column;
    gap:0;
    background:#fff;
    border-right:1px solid var(--ui-border);
  }
  .sidebar-brand {
    display:flex;
    align-items:center;
    gap:11px;
    padding:2px 10px 30px;
    color:inherit;
    text-decoration:none;
    cursor:pointer;
  }
  .sidebar-brand:focus-visible { outline:2px solid var(--text); outline-offset:2px; }
  .brand-icon {
    width:34px;
    height:34px;
    border-radius:9px;
    object-fit:contain;
    flex:none;
  }
  .sidebar-brand-copy { min-width:0; }
  .brand-title { color:#20252c; font-size:15px; font-weight:730; letter-spacing:-.45px; line-height:1.2; }
  .brand-sub { margin-top:4px; color:#8a929d; font-size:9px; font-weight:700; letter-spacing:1.15px; }
  .sidebar-section-label {
    padding:0 12px 9px;
    color:#9aa1aa;
    font-size:9.5px;
    font-weight:700;
    letter-spacing:1.05px;
    text-transform:uppercase;
  }
  .sidebar-nav { display:flex; flex-direction:column; gap:4px; }
  .nav-btn {
    width:100%;
    min-height:41px;
    display:flex;
    align-items:center;
    gap:11px;
    padding:0 12px;
    border:1px solid transparent;
    border-radius:8px;
    background:transparent;
    color:#626c78;
    font-size:12.5px;
    font-weight:570;
    text-align:left;
    cursor:pointer;
    transition:background .14s ease, color .14s ease, border-color .14s ease;
  }
  .nav-btn svg {
    width:16px;
    height:16px;
    flex:none;
    fill:none;
    stroke:currentColor;
    stroke-width:1.7;
    stroke-linecap:round;
    stroke-linejoin:round;
  }
  .nav-btn:hover { background:#f6f7f9; color:#29323d; }
  .nav-btn.active {
    color:#334e66;
    background:#edf2f6;
    border-color:#e7edf2;
    font-weight:650;
  }
  .sidebar-spacer { flex:1; }
  .sidebar-settings { margin-top:2px; }
  .sidebar-foot { margin:14px 11px 0; color:#a1a8b1; font-size:9.5px; letter-spacing:.15px; }
  .sidebar-foot span { padding:0 4px; color:#c0c5cc; }

  .main-content {
    min-width:0;
    height:100vh;
    overflow:auto;
    padding:34px clamp(24px, 4vw, 56px) 46px;
    scrollbar-width:thin;
    scrollbar-color:#cdd3db transparent;
  }
  .page-header {
    max-width:none;
    margin:0 0 29px;
    min-height:68px;
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:22px;
  }
  .page-heading-group { min-width:0; }
  .page-eyebrow { margin-bottom:5px; color:#8a939e; font-size:9px; font-weight:700; letter-spacing:1.45px; }
  #page-heading { color:#20252c; font-size:26px; font-weight:690; line-height:1.14; letter-spacing:-.95px; }
  #page-description { margin-top:7px; color:#77818d; font-size:12px; line-height:1.5; }
  .page-content { width:100%; max-width:none; margin:0; }
  .dashboard-page { display:none; }
  .dashboard-page.active { display:block; }

  .grid {
    display:grid;
    grid-template-columns:minmax(220px, .72fr) minmax(0, 1.9fr);
    align-items:start;
    gap:17px;
  }
  .card {
    min-width:0;
    padding:21px;
    display:flex;
    flex-direction:column;
    background:#fff;
    border:1px solid var(--ui-border);
    border-radius:11px;
    box-shadow:none;
    backdrop-filter:none;
    -webkit-backdrop-filter:none;
  }
  .card-head { margin-bottom:19px; gap:12px; }
  .card-title { color:#252b33; font-size:14px; font-weight:680; letter-spacing:-.25px; }
  .btn-pill {
    min-height:32px;
    padding:7px 12px;
    border-radius:7px;
    font-size:11.5px;
    font-weight:630;
    box-shadow:none;
    transition:background .14s ease, color .14s ease, border-color .14s ease;
  }
  .btn-pill:hover { transform:none; }
  .btn-dark { background:#354f66; color:#fff; }
  .btn-dark:hover { background:#2a4156; }
  .btn-soft { background:#f0f3f6; color:#43596d; border:1px solid #e7ebef; }
  .btn-soft:hover { background:#e8edf1; }
  .btn-danger { background:#fbf0f0; color:#a04d4d; border:1px solid #f5e5e5; }
  .search-wrap { margin-bottom:12px; }
  .search-input, .input {
    min-height:39px;
    padding:9px 11px;
    border:1px solid #e3e7ec;
    border-radius:7px;
    background:#fff;
    color:#252b33;
    font-size:12px;
    box-shadow:none;
  }
  .search-input:focus, .input:focus { background:#fff; border-color:#8ca0b2; outline:3px solid rgba(69,98,124,.08); }
  .profile-list { gap:5px; max-height:475px; }
  .profile-item {
    padding:10px 10px;
    border:1px solid transparent;
    border-radius:7px;
    background:transparent;
    transition:background .12s ease, border-color .12s ease;
  }
  .profile-item:hover { background:#f7f8fa; }
  .profile-item.active { background:#f1f4f7; border-color:#e3e9ee; box-shadow:none; }
  .avatar { width:31px; height:31px; border-radius:7px; background:#eaf0f4; color:#4b6479; font-size:11px; }
  .profile-name { font-size:12px; font-weight:650; color:#303740; }
  .profile-sub { font-size:10.5px; color:#929aa4; }
  .empty-profiles { padding:30px 10px; font-size:11.5px; }
  .form-grid { gap:15px 14px; }
  .field { gap:7px; }
  .label { color:#68727e; font-size:10.5px; font-weight:650; }
  .input-wrap { width:100%; }
  .eye-btn { right:8px; color:#6f7985; font-size:10.5px; }
  .key-status-box { padding:10px 11px; border:1px solid #e5e9ee; border-radius:7px; background:#f8f9fb; }
  .key-status-box:hover { border-color:#b9c5cf; background:#f3f6f8; }
  .key-status-left { font-size:11.5px; }
  .key-status-action { color:#4f687d; font-size:10.5px; }
  .sub-grid { grid-template-columns:minmax(0,1.12fr) minmax(0,.88fr); gap:12px; margin-top:16px; }
  .styles-box, .session-box {
    min-width:0;
    padding:14px;
    border:1px solid #e7eaee;
    border-radius:8px;
    background:#fafbfc;
  }
  .session-box { display:flex; flex-direction:column; justify-content:space-between; gap:13px; }
  .styles-head { color:#414b56; font-size:11.5px; font-weight:680; }
  .model-list { gap:4px; max-height:230px; }
  .model-filter { padding:4px 9px; font-size:9px; }
  .model-tier { font-size:8.5px; }
  .model-opt { padding:8px 9px; border:1px solid transparent; border-radius:6px; }
  .model-opt:hover { background:#f0f3f6; }
  .model-opt.selected { background:#edf2f6; border-color:#e1e8ee; box-shadow:none; }
  .model-name { color:#333b44; font-size:11px; font-weight:630; }
  .model-tag { color:#8a949f; font-size:9px; }
  .model-note { color:#838d98; font-size:10.5px; line-height:1.55; }
  .toggle-row { padding:10px 9px; border:1px solid #e7eaee; border-radius:7px; background:#fff; }
  .toggle-row.is-busy { opacity:.7; }
  .switch { background:#d6dbe1; border-color:#c6ced7; box-shadow:none; }
  .switch::after { background:#fff; box-shadow:0 1px 3px rgba(0,0,0,.18); }
  .switch.on { background:#557b69; border-color:#557b69; }
  .btn-launch {
    min-height:38px;
    padding:9px 17px;
    border:0;
    border-radius:7px;
    background:#354f66;
    color:#fff;
    font-size:11.5px;
    font-weight:670;
    box-shadow:none;
  }
  .btn-launch:hover { background:#2a4156; transform:none; box-shadow:none; }
  .toast { font-size:10.5px; }

  .usage-page { display:none; flex-direction:column; gap:15px; }
  .usage-page.active { display:flex; }
  .usage-page > .card { padding:20px 21px; }
  .usage-page .card-head { margin-bottom:15px; }
  .usage-grid { grid-template-columns:repeat(4, minmax(0,1fr)); gap:10px; }
  .usage-stat { min-width:0; padding:13px 14px; border:1px solid #e8ebef; border-radius:8px; background:#fafbfc; }
  .usage-lbl { color:#818b96; font-size:9px; letter-spacing:.8px; }
  .usage-val { color:#252c34; font-size:20px; font-weight:680; letter-spacing:-.5px; }
  .usage-sub { color:#8b949e; font-size:10px; }
  .usage-chart { height:205px; padding:15px 12px 0; border-bottom:1px solid #e9edf0; }
  .usage-chart-bar { width:min(38px,70%); border-radius:4px 4px 1px 1px; background:#68859c; }
  .usage-chart-label { color:#87919d; font-size:9px; }

  .settings-page { display:none; width:100%; max-width:none; flex-direction:column; gap:15px; }
  .settings-page.active { display:flex; }
  .settings-card { max-width:none; padding:22px; gap:17px; }
  .modal-head { padding-bottom:5px; }
  .close-btn { width:30px; height:30px; border-radius:7px; background:#f1f3f5; color:#717b86; font-size:17px; }
  .tab-bar { gap:3px; padding:3px; border-radius:7px; background:#f2f4f6; }
  .tab-btn { padding:8px 13px; border-radius:5px; font-size:11px; }
  .tab-btn.active { background:#fff; color:#364f64; box-shadow:0 1px 2px rgba(20,30,40,.08); }
  .provider-row { grid-template-columns:minmax(0,1fr) minmax(0,1.25fr) auto; gap:12px; }
  .toggle-input-row { padding:12px 13px; border:1px solid #e7eaee; border-radius:8px; background:#fafbfc; }
  .usage-panel { padding:15px; border:1px solid #e8ebef; border-radius:8px; background:#f8f9fb; }
  .usage-panel .usage-stat { background:#fff; }
  .sec-badge { border-radius:5px; background:#eef3f0; color:#557b69; }
  .cap-presets { gap:5px; }
  .chip-btn { border:1px solid #e5e9ed; border-radius:5px; background:#f8f9fb; color:#687483; }
  .chip-btn:hover { background:#edf1f4; color:#394e61; }
  .modal-footer { padding-top:13px; border-top:0; }
  .info-tip { width:14px; height:14px; margin-left:4px; border-color:#a4adb7; color:#7f8994; font-size:9px; }
  .info-tip::after { border:1px solid rgba(0,0,0,.07); border-radius:6px; background:#26323d; color:#fff; box-shadow:0 6px 18px rgba(25,36,48,.14); }

  .ai-launch-card { max-width:340px; padding:25px; border:1px solid var(--ui-border); border-radius:12px; box-shadow:0 14px 44px rgba(20,28,38,.16); }
  .ai-orb-ring { background:conic-gradient(from 0deg, #55738c, #91a4b1, #55738c); }
  .ai-wave span { background:#58758c; }

  @media (max-width:1050px) {
    .app-shell { grid-template-columns:210px minmax(0,1fr); }
    .main-content { padding:27px 24px 36px; }
    .grid { grid-template-columns:minmax(190px,.68fr) minmax(0,1.7fr); gap:13px; }
    .card { padding:17px; }
  }
  @media (max-width:820px) {
    body { overflow:auto; }
    .app-shell { height:auto; min-height:100vh; display:block; overflow:visible; }
    .sidebar { position:sticky; top:0; z-index:30; width:100%; height:auto; min-height:0; padding:10px 13px; display:flex; flex-direction:row; align-items:center; gap:10px; border-right:0; border-bottom:1px solid var(--ui-border); }
    .sidebar-brand { padding:0 6px 0 0; gap:8px; }
    .brand-icon { width:30px; height:30px; }
    .brand-sub, .sidebar-section-label, .sidebar-foot, .sidebar-spacer { display:none; }
    .sidebar-nav { flex-direction:row; flex:1; justify-content:flex-start; }
    .nav-btn { width:auto; min-height:34px; padding:0 10px; font-size:11px; }
    .sidebar-settings { margin:0 0 0 auto; }
    .main-content { height:auto; min-height:calc(100vh - 54px); overflow:visible; padding:24px 16px 32px; }
    .page-header { margin-bottom:20px; align-items:flex-start; }
    .grid { grid-template-columns:1fr; }
    .profile-list { max-height:230px; }
  }
  @media (max-width:560px) {
    .main-content { padding:20px 12px 28px; }
    .page-header { flex-direction:column; gap:13px; }
    #page-heading { font-size:23px; }
    .grid, .sub-grid, .form-grid { grid-template-columns:1fr; }
    .provider-row { grid-template-columns:1fr; }
    .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .btn-launch { width:100%; }
    .sidebar { gap:7px; }
    .brand-title { font-size:13px; }
    .nav-btn { gap:6px; padding:0 8px; }
    .nav-btn svg { width:14px; height:14px; }
  }


  /* Full theme coverage for the flat workspace (light, dark and textured presets). */
  .app-shell { background:var(--bg-grad, var(--bg)) !important; background-image:var(--bg-pattern, none), var(--bg-grad, var(--bg)) !important; background-size:var(--bg-size, auto); }
  .sidebar, .card, .toggle-row, .usage-panel .usage-stat {
    background:var(--card) !important; color:var(--text) !important; border-color:var(--card-border) !important;
  }
  .main-content { color:var(--text); scrollbar-color:var(--muted) transparent; }
  .brand-title, #page-heading, .card-title, .profile-name, .model-name, .usage-val, .styles-head { color:var(--text) !important; }
  .brand-sub, .sidebar-section-label, .sidebar-foot, .page-eyebrow, #page-description,
  .profile-sub, .label, .model-tag, .model-note,
  .usage-lbl, .usage-sub, .usage-chart-label { color:var(--muted) !important; }
  .nav-btn { color:var(--muted); }
  .nav-btn:hover, .profile-item:hover, .model-opt:hover { background:var(--surface-hover) !important; color:var(--text) !important; }
  .nav-btn.active, .profile-item.active, .model-opt.selected, .tab-btn.active {
    background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; border-color:var(--card-border) !important;
  }
  .styles-box, .session-box, .usage-stat, .usage-panel, .key-status-box, .toggle-input-row,
  .chip-btn, .tab-bar, .close-btn { background:var(--surface) !important; color:var(--text); border-color:var(--card-border) !important; }
  .input, .search-input, select, textarea, .provider-row input {
    background:var(--card) !important; color:var(--text) !important; border-color:var(--card-border) !important;
  }
  .input::placeholder, .search-input::placeholder, textarea::placeholder { color:var(--muted) !important; opacity:.8; }
  .btn-dark, .btn-launch { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .btn-dark:hover, .btn-launch:hover { filter:brightness(.94); }
  .btn-soft, .chip-btn { background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; }
  .btn-danger { background:var(--danger-bg) !important; color:var(--danger-text) !important; }
  .modal-footer, .usage-chart { border-color:var(--card-border) !important; }
  .usage-chart-bar { background:var(--indigo) !important; }
  .avatar { background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; }
  .switch.on { background:var(--mint) !important; }
  .info-tip::after { background:var(--text); color:var(--bg); }
  .page-content, .page-header { color:var(--text); }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; animation-iteration-count:1 !important; scroll-behavior:auto !important; } }


  /* Workspace layout: fill the browser work area (not F11 fullscreen) and let the theme show through. */
  html, body { width:100%; min-width:0; height:100%; min-height:100%; margin:0; }
  body { overflow:hidden; }
  .app-shell { width:100vw !important; max-width:none !important; height:100vh !important; min-height:100vh !important;
    grid-template-columns:clamp(205px,17vw,250px) minmax(0,1fr) !important; gap:0 !important;
    background:var(--bg-grad,var(--bg)) !important; background-image:var(--bg-pattern,none),var(--bg-grad,var(--bg)) !important; }
  .sidebar { background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    backdrop-filter:blur(26px) saturate(140%) !important; -webkit-backdrop-filter:blur(26px) saturate(140%) !important;
    border-right:1px solid color-mix(in srgb,var(--card-border) 72%,transparent) !important; }
  .main-content { width:100%; min-width:0; max-width:none !important; padding:clamp(22px,3vw,42px) clamp(20px,3.2vw,52px) 36px !important;
    background:transparent !important; }
  .page-content,.page-header,.dashboard-page,.usage-page,.settings-page,.profiles-page,.history-page { width:100% !important; max-width:none !important; }
  .card,.settings-card,.styles-box,.session-box,.usage-panel,.usage-stat,.toggle-row,.toggle-input-row,.key-status-box {
    background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    backdrop-filter:blur(24px) saturate(142%) !important; -webkit-backdrop-filter:blur(24px) saturate(142%) !important;
    border-color:color-mix(in srgb,var(--card-border) 76%,transparent) !important;
    box-shadow:0 14px 42px rgba(0,0,0,.09) !important; }
  .input,.search-input,select,textarea,.provider-row input { background:color-mix(in srgb,var(--surface) 72%,transparent) !important;
    backdrop-filter:blur(12px) !important; -webkit-backdrop-filter:blur(12px) !important; }
  .grid { grid-template-columns:minmax(0,1fr) !important; }
  .sub-grid { grid-template-columns:minmax(0,1.4fr) minmax(240px,.8fr) !important; gap:14px !important; }
  .styles-box { padding:16px !important; border-radius:16px !important; }
  .styles-head { font-size:13px !important; font-weight:700 !important; }
  .model-filter-row { display:flex !important; width:max-content; gap:3px !important; padding:4px !important; margin:8px 0 12px !important;
    border-radius:999px !important; background:color-mix(in srgb,var(--surface) 75%,transparent) !important; }
  .model-filter { min-width:58px; padding:7px 13px !important; border:0 !important; border-radius:999px !important;
    font-size:10px !important; font-weight:700 !important; background:transparent !important; }
  .model-filter.active { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .model-list { display:grid !important; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:8px !important;
    max-height:320px !important; padding:2px 4px 4px 0 !important; }
  .model-opt { min-height:58px; padding:10px 12px !important; border-radius:13px !important;
    border:1px solid color-mix(in srgb,var(--card-border) 80%,transparent) !important;
    background:color-mix(in srgb,var(--card) 65%,transparent) !important; cursor:grab; }
  .model-opt:hover { background:var(--surface-hover) !important; transform:translateY(-1px); }
  .model-opt.selected { border-color:var(--indigo) !important; background:var(--pill-soft-bg) !important;
    box-shadow:none !important; }
  .model-left { gap:10px !important; }
  .model-order-num { min-width:16px; font-size:10px !important; opacity:.7; }
  .model-name { font-size:12px !important; font-weight:700 !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; padding:2px 7px; margin-top:4px; border-radius:999px;
    background:color-mix(in srgb,var(--surface-hover) 82%,transparent); font-size:9px !important; }
  .profiles-page { display:none; flex-direction:column; gap:15px; }
  .profiles-page.active { display:flex; }
  .history-page { display:none; flex-direction:column; gap:15px; }
  .history-page.active { display:flex; }
  #recent-activity-wrap { margin:0 0 14px; min-width:0; }
  .activity-row { display:flex; gap:8px; overflow-x:auto; padding:2px 1px 8px; scrollbar-width:thin; align-items:flex-start; }
  .activity-card { flex:0 0 auto; min-width:max-content; max-width:none; text-align:left; padding:9px 12px; border-radius:11px;
    border:1px solid var(--card-border); background:color-mix(in srgb,var(--card) 54%,transparent); color:var(--text);
    backdrop-filter:blur(18px); transition:transform .16s,border-color .16s; white-space:nowrap;
    display:flex; flex-direction:column; gap:7px; }
  .activity-card:hover { transform:translateY(-2px); border-color:var(--indigo); }
  .activity-card-open { display:block; width:100%; margin:0; padding:0; border:0; background:transparent; color:inherit; font:inherit; text-align:left; cursor:pointer; white-space:inherit; }
  .activity-card-open span { display:block; color:var(--text); font-size:10.5px; white-space:nowrap; }
  .activity-card-open .activity-bookwork-preview { font-size:10px; color:var(--muted); overflow:hidden; text-overflow:ellipsis; max-width:360px; }
  .activity-queue-card { flex:1 1 380px; min-width:min(380px,100%); max-width:640px; cursor:default; white-space:normal; }
  .activity-queue-card:hover { transform:none; }
  .activity-queue-title { font-size:11.5px; font-weight:600; color:var(--text); }
  .activity-queue-sub { font-size:10.5px; color:var(--muted); }
  .activity-queue-profiles { display:flex; flex-direction:column; gap:6px; }
  .activity-profile-row { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:7px 9px; border:1px solid var(--card-border); }
  .activity-profile-copy { min-width:0; display:flex; flex-direction:column; gap:2px; }
  .activity-profile-open { display:block; margin:0; padding:0; border:0; background:transparent; color:inherit; font:inherit; font-weight:600; font-size:11px; text-align:left; cursor:pointer; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .activity-profile-open:hover { text-decoration:underline; }
  .activity-profile-meta, .activity-profile-bookwork { font-size:10px; color:var(--muted); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .activity-downloads { display:flex; align-items:center; gap:5px; flex:0 0 auto; }
  .activity-download-btn { border:1px solid var(--card-border); background:transparent; color:var(--text); font:inherit; font-size:10px; font-weight:600; padding:5px 7px; border-radius:0; cursor:pointer; white-space:nowrap; }
  .activity-download-btn:hover { border-color:var(--indigo); background:var(--surface-hover); }
  .activity-empty { color:var(--muted); font-size:11px; padding:9px 2px; }
  .activity-modal { display:none; position:fixed; inset:0; z-index:9999; align-items:center; justify-content:center; padding:20px;
    background:rgba(0,0,0,.42); backdrop-filter:blur(12px); }
  .activity-modal.open { display:flex; }
  .activity-dialog { width:min(680px,94vw); max-height:80vh; overflow:auto; padding:22px; border-radius:18px;
    background:var(--card); color:var(--text); border:1px solid var(--card-border); box-shadow:0 24px 90px rgba(0,0,0,.25); }
  .activity-detail-list { font:11px/1.6 ui-monospace,Consolas,monospace; color:var(--muted); white-space:pre-wrap; }
  .activity-modal-section { display:flex; flex-direction:column; gap:7px; padding:0 0 14px; margin:0 0 14px; border-bottom:1px solid var(--card-border); }
  .activity-modal-section:last-child { border-bottom:0; margin-bottom:0; padding-bottom:0; }
  .activity-modal-section-head { display:flex; align-items:flex-start; justify-content:space-between; gap:10px; flex-wrap:wrap; }
  .activity-modal-profile { font-size:12.5px; font-weight:600; color:var(--text); }
  .activity-modal-meta { font-size:11px; color:var(--muted); line-height:1.45; }
  .activity-modal-label { font-size:10px; font-weight:600; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); margin-top:3px; }
  .activity-modal-code-row { display:flex; gap:10px; font-family:ui-monospace,Consolas,monospace; font-size:11px; line-height:1.6; }
  .activity-modal-code { flex:0 0 auto; font-weight:700; color:var(--text); white-space:nowrap; }
  .activity-modal-answer { color:var(--muted); word-break:break-word; }
  .activity-modal-logs { margin:0; font:11px/1.6 ui-monospace,Consolas,monospace; color:var(--muted); white-space:pre-wrap; }
  .activity-modal-time { margin-top:2px; }
  @media (max-width:820px) { body{overflow:auto;} .app-shell{display:block;height:auto;min-height:100vh;} .sidebar{position:sticky;top:0;z-index:30;}
    .main-content{height:auto;min-height:calc(100vh - 55px);overflow:visible;} .sub-grid{grid-template-columns:1fr !important;} }
  @media (max-width:560px) { .main-content{padding:18px 12px 28px !important;} .activity-card{min-width:max-content;} .model-list{grid-template-columns:1fr;} }



  /* TurboSparx Studio redesign — calmer hierarchy, less card clutter, one clear action. */
  :root {
    --ts-radius-xl:22px;
    --ts-radius-lg:16px;
    --ts-radius-md:12px;
    --ts-line:color-mix(in srgb,var(--card-border) 78%,transparent);
    --ts-panel:color-mix(in srgb,var(--card) 76%,transparent);
    --ts-panel-strong:color-mix(in srgb,var(--card) 92%,transparent);
    --ts-shadow:0 18px 55px rgba(0,0,0,.10);
  }
  html,body { height:100%; }
  body { background:var(--bg-grad,var(--bg)) !important; }
  .app-shell {
    grid-template-columns:238px minmax(0,1fr) !important;
    background:transparent !important;
  }
  .sidebar {
    padding:26px 17px 19px !important;
    background:color-mix(in srgb,var(--card) 58%,transparent) !important;
    border-right:1px solid var(--ts-line) !important;
    backdrop-filter:blur(30px) saturate(150%) !important;
    -webkit-backdrop-filter:blur(30px) saturate(150%) !important;
  }
  .sidebar-brand { padding:3px 10px 34px !important; gap:12px !important; }
  .brand-icon { width:39px !important; height:39px !important; border-radius:12px !important; }
  .brand-title { font-size:16px !important; letter-spacing:-.55px !important; }
  .brand-sub { font-size:9px !important; letter-spacing:1.35px !important; }
  .sidebar-section-label { padding:0 12px 11px !important; font-size:9px !important; letter-spacing:1.2px !important; }
  .sidebar-nav { gap:6px !important; }
  .nav-btn {
    min-height:44px !important; padding:0 13px !important; gap:12px !important;
    border-radius:11px !important; font-size:12.5px !important; font-weight:600 !important;
    transition:background .16s ease,color .16s ease,transform .16s ease !important;
  }
  .nav-btn svg { width:17px !important; height:17px !important; }
  .nav-btn:hover { transform:translateX(2px); }
  .nav-btn.active { background:color-mix(in srgb,var(--surface-hover) 88%,var(--indigo)); box-shadow:none !important; }
  .sidebar-foot { margin:15px 10px 0 !important; }
  .main-content {
    padding:34px clamp(22px,3.6vw,58px) 44px !important;
    scrollbar-width:thin;
  }
  .page-header {
    max-width:none !important; min-height:76px !important; margin:0 0 27px !important;
    padding:0 0 21px !important; border-bottom:1px solid var(--ts-line);
  }
  .page-eyebrow { font-size:9px !important; letter-spacing:1.55px !important; margin-bottom:8px !important; }
  #page-heading { font-size:29px !important; line-height:1.08 !important; letter-spacing:-1.1px !important; }
  #page-description { font-size:12.5px !important; margin-top:8px !important; }
  .page-content,.page-header { max-width:none !important; width:100% !important; }
  #recent-activity-wrap { margin-bottom:22px !important; }
  #recent-activity-wrap .card-head { margin:0 0 10px !important; padding:0 2px !important; }
  .activity-row { gap:9px !important; padding:1px 1px 9px !important; }
  .activity-card { min-height:55px; padding:10px 14px !important; border-radius:13px !important; box-shadow:none !important; }
  .activity-card span { font-size:11px !important; }
  .grid { grid-template-columns:minmax(0,1fr) !important; gap:16px !important; }
  .grid > .card {
    padding:25px clamp(18px,2.3vw,30px) 20px !important;
    border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important;
    background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important;
  }
  .card-head { margin-bottom:21px !important; }
  .card-title { font-size:15px !important; letter-spacing:-.35px !important; }
  .form-grid { grid-template-columns:repeat(3,minmax(0,1fr)) !important; gap:17px 16px !important; }
  .field { gap:8px !important; min-width:0; }
  .label { font-size:10.5px !important; letter-spacing:.1px; }
  .input,.search-input,select,textarea,.provider-row input {
    min-height:42px !important; border-radius:11px !important; padding:10px 12px !important;
    border:1px solid var(--ts-line) !important; box-shadow:none !important;
    transition:border-color .15s ease,background .15s ease,box-shadow .15s ease !important;
  }
  .input:focus,.search-input:focus,select:focus,textarea:focus {
    border-color:var(--indigo) !important; outline:none !important;
    box-shadow:0 0 0 3px color-mix(in srgb,var(--indigo) 16%,transparent) !important;
  }
  .key-status-box { min-height:42px; padding:10px 12px !important; border-radius:11px !important; box-shadow:none !important; }
  .sub-grid {
    grid-template-columns:minmax(0,1.2fr) minmax(260px,.8fr) !important;
    gap:13px !important; margin-top:19px !important;
  }
  .styles-box,.session-box {
    min-width:0; padding:17px !important; border:1px solid var(--ts-line) !important;
    border-radius:var(--ts-radius-lg) !important; background:color-mix(in srgb,var(--surface) 60%,transparent) !important;
    box-shadow:none !important;
  }
  .styles-head { font-size:13px !important; font-weight:720 !important; }
  .dashboard-ai-top { display:flex; align-items:flex-start; justify-content:space-between; gap:12px; }
  .dashboard-ai-provider { margin-top:5px; font-size:12px; color:var(--muted); display:flex; align-items:center; gap:6px; }
  #dashboard-ai-provider::before {
    content:""; display:inline-block; flex:0 0 14px; width:14px; height:14px;
    background-image:var(--provider-image,url('/icons/provider-gemini.svg?v=3'));
    background-repeat:no-repeat; background-position:center; background-size:contain;
  }
  .status-chip { display:inline-flex; flex:none; padding:5px 9px; border-radius:999px; font-size:9px; font-weight:700; letter-spacing:.2px; }
  .status-chip.status-on { background:color-mix(in srgb,var(--mint) 18%,transparent); color:var(--mint); }
  .status-chip.status-off { background:color-mix(in srgb,var(--muted) 13%,transparent); color:var(--muted); }
  .dashboard-ai-model-label { margin-top:20px; font-size:9px; font-weight:750; letter-spacing:1px; color:var(--muted); }
  .dashboard-ai-model { margin-top:5px; min-height:22px; font-size:13px; font-weight:650; color:var(--text); overflow-wrap:anywhere; }
  .dashboard-ai-models { display:flex; flex-wrap:wrap; gap:6px; margin-top:11px; min-height:24px; }
  .dashboard-ai-chip { display:inline-flex; align-items:center; max-width:100%; padding:4px 9px; border:1px solid var(--ts-line); border-radius:8px; background:color-mix(in srgb,var(--surface) 55%,transparent); color:var(--muted); font-size:10px; font-weight:600; line-height:1.3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .dashboard-ai-chip.is-first { color:var(--text); border-color:color-mix(in srgb,var(--indigo) 45%,var(--ts-line)); background:color-mix(in srgb,var(--indigo) 10%,var(--surface)); }
  .dashboard-ai-chip.is-more { background:transparent; border-style:dashed; }
  .dashboard-ai-manage { align-self:flex-start; margin-top:15px; padding:0; border:0; background:transparent; color:var(--indigo); font-size:11px; font-weight:700; cursor:pointer; }
  .dashboard-ai-manage span { margin-left:6px; transition:transform .15s; display:inline-block; }
  .dashboard-ai-manage:hover span { transform:translateX(3px); }
  .toggle-row { padding:12px 11px !important; border-radius:11px !important; }
  .btn-pill,.btn-launch { min-height:40px !important; border-radius:11px !important; padding:10px 15px !important; font-size:11.5px !important; }
  .btn-launch { min-width:178px; box-shadow:0 7px 18px color-mix(in srgb,var(--indigo) 22%,transparent) !important; }
  .btn-launch:hover { transform:translateY(-1px) !important; }


  /* Studio polish: clearer hierarchy, fewer nested boxes, restrained model controls. */
  .page-content { width:100%; }
  .dashboard-page #recent-activity-wrap { padding:0 1px; }
  .dashboard-page .card-head { align-items:center; }
  .dashboard-page .grid > .card { overflow:hidden; }
  .dashboard-page .grid > .card > .card-head { padding-bottom:15px; border-bottom:1px solid var(--ts-line); }
  .dashboard-page .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:18px 20px !important; }
  .dashboard-page .form-grid .field:nth-child(5) { grid-column:1 / 2; }
  .dashboard-page .form-grid .field:nth-child(6) { grid-column:2 / 3; }
  .dashboard-ai-card { position:relative; overflow:hidden; display:flex; flex-direction:column; }
  .dashboard-ai-card:after { content:""; position:absolute; width:150px; height:150px; right:-72px; bottom:-90px; border-radius:50%; background:color-mix(in srgb,var(--indigo) 13%,transparent); pointer-events:none; }
  .session-box { gap:12px !important; }
  .field .label { margin-bottom:1px; }
  .info-tip { width:15px !important; height:15px !important; margin-left:3px !important; font-size:9px !important; }
  .settings-card .field { max-width:100%; }
  .settings-card .provider-row { padding:15px; border:1px solid var(--ts-line); border-radius:15px; background:color-mix(in srgb,var(--surface) 50%,transparent); }
  .settings-card .provider-row .field { margin:0; }
  .model-manager-panel { border-radius:15px !important; }
  .model-manager-panel .styles-head { font-size:13px !important; }
  .model-manager-panel .model-note { line-height:1.45; }
  .model-opt { cursor:pointer !important; }
  .model-opt:focus-visible { outline:2px solid var(--indigo); outline-offset:2px; }
  .model-opt .model-order-num:last-child { opacity:.35; }
  .model-list:empty:after { content:"No supported chat models loaded."; padding:14px 4px; color:var(--muted); font-size:11px; }
  .toast { min-width:0; }
  .settings-card .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  .settings-card .model-manager-foot { line-height:1.45; }
  @media (max-width:900px) {
    .dashboard-page .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:620px) {
    .dashboard-page .form-grid,.settings-card .form-grid { grid-template-columns:1fr !important; }
    .dashboard-page .form-grid .field:nth-child(5),.dashboard-page .form-grid .field:nth-child(6) { grid-column:auto; }
    .settings-card .provider-row { padding:12px; }
  }

  /* Settings are grouped into a clean single-provider model workspace. */
  .settings-page { gap:17px !important; }
  .settings-card {
    width:100% !important; padding:clamp(18px,2.4vw,30px) !important;
    border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important;
    background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important;
  }
  .modal-head { padding-bottom:12px !important; border-bottom:1px solid var(--ts-line); }
  .modal-head .card-title { font-size:19px !important; }
  .tab-bar { width:max-content; max-width:100%; padding:4px !important; gap:4px !important; border-radius:12px !important; }
  .tab-btn { min-height:36px; padding:8px 14px !important; border-radius:9px !important; font-size:11px !important; }
  #tab-pane-api.active { display:flex; flex-direction:column; gap:19px; }
  #tab-pane-api > .field:first-child { max-width:800px; }
  .provider-row { grid-template-columns:minmax(180px,.85fr) minmax(220px,1fr) auto !important; align-items:end; gap:13px !important; }
  .model-manager-panel {
    display:flex; flex-direction:column; gap:12px; min-width:0;
    padding:18px; border:1px solid var(--ts-line); border-radius:16px;
    background:color-mix(in srgb,var(--surface) 52%,transparent);
  }
  .model-manager-heading { display:flex; align-items:center; justify-content:space-between; gap:16px; }
  .model-search { width:min(260px,42%); min-height:36px !important; }
  .model-manager-controls { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .model-filter-row { width:max-content !important; gap:4px !important; padding:4px !important; margin:0 !important; border-radius:10px !important; background:var(--surface) !important; }
  .model-filter { min-width:58px; padding:7px 12px !important; border:0 !important; border-radius:8px !important; background:transparent !important; color:var(--muted) !important; font-size:10px !important; font-weight:700 !important; }
  .model-filter.active { background:var(--pill-bg) !important; color:var(--pill-text) !important; }
  .model-manager-hint,.model-manager-foot { color:var(--muted); font-size:10px; }
  .model-list {
    display:flex !important; flex-direction:column !important; gap:6px !important;
    max-height:300px !important; overflow:auto; padding:1px 3px 1px 0 !important;
  }
  .model-opt {
    min-height:53px !important; padding:9px 12px !important; border-radius:11px !important;
    display:flex; align-items:center; border:1px solid var(--ts-line) !important;
    background:var(--ts-panel-strong) !important; cursor:grab;
  }
  .model-opt:hover { transform:none !important; background:var(--surface-hover) !important; }
  .model-opt.selected { border-color:var(--indigo) !important; box-shadow:none !important; }
  .model-name { font-size:12px !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; width:max-content; padding:2px 7px !important; margin-top:4px !important;
    border-radius:999px !important; background:var(--surface-hover) !important; color:var(--muted) !important; font-size:9px !important; }
  .model-empty { padding:15px 3px; }
  .usage-page > .card,.profiles-page > .card { border:1px solid var(--ts-line) !important; border-radius:var(--ts-radius-xl) !important; background:var(--ts-panel) !important; box-shadow:var(--ts-shadow) !important; }
  .usage-stat { border-radius:13px !important; }
  .profile-item { border-radius:11px !important; }
  .activity-card { background:var(--ts-panel) !important; }
  .modal-footer { border-color:var(--ts-line) !important; }

  @media (max-width:1100px) {
    .app-shell { grid-template-columns:215px minmax(0,1fr) !important; }
    .main-content { padding:27px 23px 34px !important; }
    .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:820px) {
    .app-shell { display:block !important; height:auto !important; min-height:100vh !important; overflow:visible !important; }
    .sidebar { position:sticky !important; top:0 !important; height:auto !important; min-height:0 !important; width:100% !important;
      flex-direction:row !important; align-items:center !important; padding:10px 13px !important; gap:10px !important; z-index:50; }
    .sidebar-brand { padding:0 7px 0 0 !important; }
    .sidebar-brand-copy { display:none; }
    .brand-icon { width:32px !important; height:32px !important; }
    .sidebar-section-label,.sidebar-foot,.sidebar-spacer { display:none !important; }
    .sidebar-nav { flex-direction:row !important; flex:1; }
    .nav-btn { width:auto !important; min-height:36px !important; padding:0 10px !important; font-size:11px !important; }
    .nav-btn:hover { transform:none; }
    .sidebar-settings { margin:0 0 0 auto !important; }
    .main-content { height:auto !important; min-height:calc(100vh - 54px); overflow:visible !important; padding:24px 16px 32px !important; }
    .page-header { margin-bottom:20px !important; }
    .grid { grid-template-columns:1fr !important; }
    .sub-grid { grid-template-columns:1fr 1fr !important; }
  }
  @media (max-width:620px) {
    .main-content { padding:19px 12px 27px !important; }
    .page-header { flex-direction:column; align-items:flex-start; gap:12px; }
    #page-heading { font-size:25px !important; }
    .form-grid,.sub-grid,.provider-row { grid-template-columns:1fr !important; }
    .model-manager-heading { align-items:stretch; flex-direction:column; }
    .model-search { width:100%; }
    .model-manager-controls { align-items:flex-start; flex-direction:column; }
    .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
    .btn-launch { width:100%; }
    .nav-btn { gap:6px !important; padding:0 8px !important; }
    .nav-btn svg { width:14px !important; height:14px !important; }
  }

  /* Profiles workspace: one calm card, accent-tinted rows, inline selected summary. */
  .profiles-card { width:100%; }
  .profile-create-panel {
    display:flex; flex-direction:column; gap:14px; margin:4px 0 16px; padding:16px;
    border:1px solid color-mix(in srgb,#d6a8ff 38%,var(--ts-line)); border-radius:10px;
    background:color-mix(in srgb,#d6a8ff 5%,var(--surface));
  }
  .profile-create-panel[hidden] { display:none !important; }
  .profile-create-head,.profile-create-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; }
  .profile-create-head .card-title { font-size:14px; font-weight:680; }
  .profile-create-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px 16px; }
  .profile-create-grid .field { min-width:0; }
  .field.is-login-hidden, .setup-field.is-login-hidden { display:none !important; }
  .login-mode-note { font-size:11px; color:var(--muted); line-height:1.45; margin-top:4px; }
  .required-mark { margin-left:5px; font-size:9px; font-weight:600; letter-spacing:.15px; color:var(--muted); text-transform:none; }
  .required-mark { color:#d6a8ff; }
  .profile-create-footer { padding-top:11px; border-top:1px solid var(--ts-line); }
  .profile-create-message { min-height:16px; }
  .profile-selected-actions { display:flex; align-items:center; gap:8px; }
  .profile-current-field { display:flex; align-items:center; gap:11px; min-width:0; }
  .profile-current-copy { display:flex; flex-direction:column; gap:3px; min-width:0; flex:1 1 auto; }
  .profile-current-name { font-family:var(--sans); font-size:14px; font-weight:650; line-height:1.3; color:var(--text); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .profile-current-name.is-empty { color:var(--muted); font-weight:600; }
  .profile-current-field #btn-dashboard-manage-profiles { flex:none; margin-left:auto; }
  .profile-current-meta { margin-top:0; font-family:var(--sans); font-size:12px; line-height:1.4; color:var(--muted); word-break:break-word; }
  .profile-list { display:flex !important; flex-direction:column !important; gap:7px !important; max-height:none !important; overflow:visible !important; padding:0 !important; }
  .profile-item {
    --pa-bg:#c9d4f8; --pa-fg:#28345f;
    display:grid !important; grid-template-columns:38px minmax(0,1fr) auto; align-items:center !important;
    gap:12px !important; width:100%; padding:11px 13px !important; margin:0;
    border:1px solid var(--ts-line) !important; border-radius:10px !important;
    background:color-mix(in srgb,var(--surface) 48%,transparent) !important;
    color:var(--text) !important; text-align:left; cursor:pointer;
    transform:none !important; transition:background .15s ease,border-color .15s ease !important;
  }
  .profile-item:hover { background:color-mix(in srgb,var(--pa-bg) 12%,var(--surface-hover)) !important; border-color:color-mix(in srgb,var(--pa-bg) 48%,var(--ts-line)) !important; transform:none !important; }
  .profile-item.active {
    background:color-mix(in srgb,var(--pa-bg) 17%,var(--card)) !important;
    border-color:color-mix(in srgb,var(--pa-bg) 72%,var(--ts-line)) !important;
    box-shadow:none !important;
  }
  .profile-item .avatar {
    display:flex !important; align-items:center; justify-content:center;
    width:38px !important; height:38px !important; border-radius:9px !important;
    background:var(--pa-bg) !important; color:var(--pa-fg) !important;
    font-size:12px !important; font-weight:750 !important; letter-spacing:.2px;
  }
  .profile-item.active .avatar { background:var(--pa-bg) !important; color:var(--pa-fg) !important; }
  .profile-copy { display:flex !important; flex-direction:column !important; align-items:flex-start; gap:2px; min-width:0; text-align:left; }
  .profile-name { display:block; max-width:100%; font-size:13px !important; font-weight:650 !important; line-height:1.3; color:var(--text) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-sub { display:block; max-width:100%; margin:0 !important; font-size:11px !important; line-height:1.35; color:var(--muted) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .profile-side { display:flex; align-items:center; gap:9px; flex-shrink:0; }
  .profile-solved { display:inline-flex; flex-direction:column; align-items:flex-end; line-height:1.15; }
  .profile-solved strong { font-size:13px; font-weight:700; color:var(--text); font-variant-numeric:tabular-nums; }
  .profile-solved small { font-size:8.5px; font-weight:700; letter-spacing:.55px; text-transform:uppercase; color:var(--muted); }
  .profile-active-badge { display:none; align-items:center; padding:3px 8px; border-radius:7px; background:var(--pa-bg); color:var(--pa-fg); font-size:9px; font-weight:750; letter-spacing:.25px; }
  .profile-item.active .profile-active-badge { display:inline-flex; }
  .profile-selected-strip {
    --pa-bg:#c9d4f8; --pa-fg:#28345f;
    display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap;
    margin-top:16px; padding:12px 14px; border:1px solid color-mix(in srgb,var(--pa-bg) 42%,var(--ts-line));
    border-radius:10px; background:color-mix(in srgb,var(--pa-bg) 10%,var(--surface));
  }
  .profile-selected-main { display:flex; align-items:center; gap:12px; min-width:0; }
  .profile-selected-avatar {
    display:flex; align-items:center; justify-content:center; flex:0 0 38px; width:38px; height:38px;
    border-radius:9px; background:var(--pa-bg); color:var(--pa-fg); font-size:12px; font-weight:750; letter-spacing:.2px;
  }
  .profile-selected-copy { min-width:0; }
  .profile-selected-title { font-size:13px; font-weight:680; color:var(--text); line-height:1.3; }
  .profile-selected-meta { margin-top:2px; font-size:11px; color:var(--muted); line-height:1.35; overflow-wrap:anywhere; }

  /* Clean model manager: compact, aligned rows with clear badges and drag ordering. */
  .model-manager-panel { gap:14px !important; }
  .model-manager-heading { align-items:flex-start !important; }
  .model-manager-controls { min-height:34px; }
  .model-manager-hint { font-size:10px; color:var(--muted); white-space:normal; overflow-wrap:anywhere; min-width:0; }
  .model-list { display:flex !important; flex-direction:column !important; grid-template-columns:none !important; gap:6px !important; max-height:360px !important; overflow-y:auto !important; padding:1px 4px 1px 0 !important; }
  .model-list-wrap { position:relative; }
  .model-list-wrap::before, .model-list-wrap::after {
    content:""; position:absolute; left:0; right:calc(var(--model-list-scrollbar, 0px) + 4px); height:36px; z-index:2;
    background:linear-gradient(to bottom, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%);
    pointer-events:none; opacity:0; transition:opacity .18s ease;
  }
  .model-list-wrap::before { top:0; }
  .model-list-wrap::after {
    bottom:0;
    background:linear-gradient(to top, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%);
  }
  .model-list-wrap.has-scroll-top::before { opacity:1; }
  .model-list-wrap.has-scroll-bottom::after { opacity:1; }
  .model-opt, .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; justify-content:flex-start !important;
    gap:11px !important; width:100%; min-height:50px !important; padding:9px 12px !important;
    border:1px solid var(--ts-line) !important; border-radius:10px !important;
    background:color-mix(in srgb,var(--card) 72%,transparent) !important;
    color:var(--text) !important; cursor:pointer; transform:none !important; text-align:left;
    box-shadow:none !important;
    transition:background .15s ease !important;
  }
  .model-opt:hover { background:var(--surface-hover) !important; border-color:color-mix(in srgb,var(--indigo) 28%,var(--ts-line)) !important; transform:none !important; }
  .model-opt.selected {
    background:color-mix(in srgb,var(--indigo) 10%,var(--card)) !important;
    border-color:color-mix(in srgb,var(--indigo) 62%,var(--ts-line)) !important;
    box-shadow:none !important;
  }
  .model-opt .model-order-num {
    display:inline-flex !important; align-items:center; justify-content:center; flex:0 0 26px !important;
    width:26px; height:26px; min-width:26px !important; margin:0 !important; border-radius:7px;
    background:var(--surface); color:var(--muted); opacity:1 !important;
    font:700 10px/1 ui-monospace,SFMono-Regular,Consolas,monospace !important;
  }
  .model-opt.selected .model-order-num { background:color-mix(in srgb,var(--indigo) 16%,var(--surface)); color:var(--text); }
  .model-opt .model-copy { display:flex; flex-direction:column; align-items:flex-start; gap:4px; flex:1; min-width:0; }
  .model-opt .model-name { display:block; max-width:100%; margin:0 !important; font-size:12.5px !important; font-weight:650 !important; line-height:1.25; color:var(--text) !important; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .model-meta { display:flex; align-items:center; gap:5px; flex-wrap:wrap; }
  .model-opt .model-tag { display:inline-flex; align-items:center; padding:2px 7px; border:0; border-radius:5px; background:var(--surface); color:var(--muted) !important; font-size:9px !important; font-weight:650; line-height:1.35; }
  .model-opt .model-tag.tag-vision { color:color-mix(in srgb,var(--mint) 80%,var(--text)) !important; background:color-mix(in srgb,var(--mint) 12%,var(--surface)); }
  .model-opt .model-tier { display:inline-flex !important; align-items:center; width:auto !important; margin:0 !important; padding:2px 7px !important; border:0 !important; border-radius:5px !important; font-size:9px !important; font-weight:700 !important; line-height:1.35 !important; }
  .model-opt .model-tier.tier-free { color:#6bd586 !important; background:rgba(107,213,134,.13) !important; }
  .model-opt .model-tier.tier-paid { color:#f2cf76 !important; background:rgba(242,207,118,.13) !important; }
  .model-selected-badge { display:none; align-items:center; padding:3px 8px; border:0; border-radius:5px; background:color-mix(in srgb,var(--indigo) 17%,transparent); color:var(--indigo); font-size:9px; font-weight:700; letter-spacing:.25px; white-space:nowrap; }
  .model-opt.selected .model-selected-badge { display:inline-flex; }
  .model-note.model-empty { display:flex !important; align-items:center; justify-content:center; width:100%; min-height:78px; padding:16px !important; border:0 !important; border-radius:10px !important; background:color-mix(in srgb,var(--surface) 55%,transparent) !important; text-align:center; line-height:1.5; }
  .model-opt .model-name { font-family:var(--mono) !important; }
  .model-opt.tier-free .model-name { color:#2f9e4f !important; }
  .model-opt.tier-paid .model-name { color:#8b8b8b !important; }
  .model-opt.tier-paid { opacity:.82 !important; }
  .model-opt.tier-paid.is-available { opacity:.96 !important; }
  .model-available-check { width:16px; height:16px; flex:0 0 16px; margin:0; cursor:pointer; accent-color:#2f9e4f; }
  .model-opt.tier-paid .model-available-check { accent-color:#666666; }
  .model-opt[draggable="true"] { cursor:grab !important; }
  .model-opt.is-locked { cursor:not-allowed !important; }
  .model-opt.is-locked .model-available-check { cursor:not-allowed; opacity:.55; }
  .ascii-fps-block { display:flex; flex-direction:column; gap:12px; }
  .ascii-fps-options { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:6px; }
  .ascii-fps-option { min-height:34px; padding:7px 9px; border:1px solid var(--card-border); border-radius:0; background:var(--surface); color:var(--text); font:600 11px var(--mono); cursor:pointer; }
  .ascii-fps-option:hover { border-color:var(--muted); }
  .ascii-fps-option.active { border-color:var(--indigo); background:var(--pill-soft-bg); }
  .ascii-fps-option[hidden] { display:none; }
  .ascii-custom-fps { display:flex; flex-direction:column; gap:6px; }
  .ascii-custom-fps-row { display:flex; gap:8px; align-items:center; }
  .ascii-custom-fps-row .input { max-width:180px; }
  .ascii-custom-fps-row .btn-pill { min-height:38px; }
  .ascii-reactivity-row { cursor:pointer; grid-column:1 / -1; align-self:stretch; width:100%; }

  @media (max-width:560px) {
    .profile-item { grid-template-columns:36px minmax(0,1fr); }
    .profile-side { display:none; }
    .profile-create-grid { grid-template-columns:1fr; }
    .profile-create-head,.profile-create-footer { align-items:flex-start; }
    .profile-selected-actions { width:100%; justify-content:flex-end; }
    .profile-selected-strip { align-items:flex-start; }
    .profile-current-field { flex-wrap:wrap; align-items:center; }
    .profile-current-copy { flex:1 1 150px; }
    .profile-current-field #btn-dashboard-manage-profiles { padding-left:9px !important; padding-right:9px !important; }
    .model-selected-badge { display:none !important; }
  }

  /* Squarer corner system and calm sidebar active state. */
  :root { --ts-radius-xl:14px; --ts-radius-lg:10px; --ts-radius-md:8px; }
  .nav-btn.active { box-shadow:none !important; }
  .nav-btn { border-radius:8px !important; border-color:transparent !important; }
  .nav-btn.active { border-color:transparent !important; outline:none !important; }
  .sidebar { box-shadow:none !important; }
  .modal-head .card-title { letter-spacing:-.35px !important; }
  .settings-card .provider-row, .model-manager-panel, .styles-box, .session-box, .usage-panel, .toggle-input-row, .key-status-box { border-radius:10px !important; }
  .input, .search-input, select, textarea, .provider-row input, .btn-pill, .btn-launch, .chip-btn, .close-btn, .tab-bar, .model-filter-row, .toggle-row, .activity-card, .usage-stat, .dashboard-ai-chip { border-radius:8px !important; }
  .tab-btn, .model-filter { border-radius:6px !important; }
  .status-chip, .sec-badge { border-radius:6px !important; }
  .model-opt { cursor:pointer !important; }

  /* Downloaded Lucide SVGs are served locally and tinted per function, not one global accent. */
  .icon-mask {
    display:inline-block; flex:none; width:15px; height:15px;
    background-color:var(--icon-color,#9caaff);
    -webkit-mask-image:var(--icon-mask); mask-image:var(--icon-mask);
    -webkit-mask-repeat:no-repeat; mask-repeat:no-repeat;
    -webkit-mask-position:center; mask-position:center;
    -webkit-mask-size:contain; mask-size:contain;
    /* Keep masked icons static: filter transitions on mask-image elements
       caused Chromium to flash the icon away on hover until first click. */
    filter:none;
    transition:none;
  }
  .nav-btn,.profile-item,.model-opt,.btn-pill,.btn-launch {
    transition:background-color .22s ease,border-color .22s ease,box-shadow .22s ease,
      color .22s ease,opacity .22s ease;
  }
  .nav-btn.active .icon-mask { opacity:1; }
  /* Full-colour provider artwork is shared across the picker, dashboard and setup wizard. */
  .provider-logo {
    display:inline-block; flex:0 0 auto; width:18px; height:18px;
    background-image:var(--provider-image);
    background-repeat:no-repeat; background-position:center; background-size:contain;
    background-color:transparent;
  }
  .provider-logo-gemini { --provider-image:url('/icons/provider-gemini.svg?v=3'); }
  .provider-logo-openai { --provider-image:url('/icons/provider-openai.svg?v=2'); }
  .provider-logo-deepseek { --provider-image:url('/icons/provider-deepseek.svg?v=2'); }
  .provider-logo-claude { --provider-image:url('/icons/provider-claude.svg?v=2'); }
  .ts-select-wrap { position:relative; display:block; width:100%; min-width:0; }
  html[data-theme] .ts-select-wrap > select { appearance:none !important; -webkit-appearance:none !important; cursor:pointer; padding-right:40px !important; }
  html[data-theme] .setup-window .ts-select-wrap > select.setup-select { padding-right:36px !important; }
  .ts-select-chevron {
    --ts-select-chevron-mask:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 20 12'%3E%3Cpath d='M2 2.5L10 9.5L18 2.5' fill='none' stroke='%23000' stroke-width='2.4' stroke-linecap='square' stroke-linejoin='miter'/%3E%3C/svg%3E");
    display:inline-block; flex:0 0 auto; width:18px; height:10px;
    background-color:currentColor;
    -webkit-mask:var(--ts-select-chevron-mask) center / contain no-repeat;
    mask:var(--ts-select-chevron-mask) center / contain no-repeat;
    transform-origin:center; pointer-events:none;
    transition:transform .22s cubic-bezier(.2,.8,.2,1), color .18s ease;
  }
  .ts-select-wrap > .ts-select-chevron {
    position:absolute; right:12px; top:50%; z-index:1;
    color:var(--muted); transform:translateY(-50%);
  }
  .ts-select-wrap:hover > .ts-select-chevron, .ts-select-wrap:focus-within > .ts-select-chevron { color:var(--text); }
  .ts-select-wrap.is-open > .ts-select-chevron { transform:translateY(-50%) rotate(180deg); }
  .ts-select-wrap:has(select:open) > .ts-select-chevron { transform:translateY(-50%) rotate(180deg); }
  .provider-select-wrap { position:relative; display:block; width:100%; }
  .provider-native-select {
    position:absolute !important; width:1px !important; height:1px !important;
    padding:0 !important; border:0 !important; opacity:0 !important;
    pointer-events:none !important; overflow:hidden !important; clip:rect(0,0,0,0) !important;
  }
  .provider-select-trigger {
    width:100%; min-height:39px; display:flex; align-items:center; gap:10px;
    padding:9px 12px !important; border:1px solid var(--card-border) !important;
    border-radius:0 !important; background:var(--surface) !important;
    color:var(--text) !important; font:inherit; text-align:left; cursor:pointer;
    transition:border-color .18s ease,background .18s ease,box-shadow .18s ease;
  }
  .provider-select-trigger:hover,.provider-select-trigger[aria-expanded="true"] {
    border-color:color-mix(in srgb,var(--indigo) 58%,var(--card-border)) !important;
    background:var(--surface-hover) !important;
  }
  .provider-select-trigger:focus-visible { outline:2px solid var(--indigo); outline-offset:2px; }
  .provider-select-value { flex:1; min-width:0; font-size:12px; font-weight:620; }
  .provider-select-chevron { color:var(--muted); transform:rotate(0deg); }
  .provider-select-trigger:hover .provider-select-chevron, .provider-select-trigger:focus-visible .provider-select-chevron { color:var(--text); }
  .provider-select-trigger[aria-expanded="true"] .provider-select-chevron { transform:rotate(180deg); }
  .provider-select-menu {
    position:absolute; left:0; right:0; top:calc(100% + 6px); z-index:100;
    display:flex; flex-direction:column; gap:3px; padding:5px;
    border:1px solid var(--card-border); border-radius:0;
    background:var(--card); box-shadow:var(--shadow);
  }
  .provider-select-menu[hidden] { display:none !important; }
  .provider-option {
    width:100%; min-height:40px; display:flex; align-items:center; gap:10px;
    padding:8px 10px; border:1px solid transparent; border-radius:0;
    background:transparent; color:var(--text); font:inherit; text-align:left;
    font-size:12px; font-weight:580; cursor:pointer;
    transition:background .16s ease,border-color .16s ease,transform .16s ease;
  }
  .provider-option:hover,.provider-option:focus-visible {
    background:var(--surface-hover); border-color:var(--card-border); outline:none;
  }
  .provider-option[aria-selected="true"] {
    background:color-mix(in srgb,var(--indigo) 10%,var(--surface));
    border-color:color-mix(in srgb,var(--indigo) 35%,var(--card-border));
  }
  .provider-option-check { margin-left:auto; color:var(--mint); opacity:0; font-size:13px; }
  .provider-option[aria-selected="true"] .provider-option-check { opacity:1; }
  html[data-theme] .provider-select-wrap #f-provider { padding-left:10px !important; }
  .sec-badge { font-size:9px !important; line-height:13px !important; }
  .icon-dashboard { --icon-mask:url('/icons/layout-dashboard.svg'); --icon-color:#a6b4ff; }
  .icon-profiles { --icon-mask:url('/icons/users-round.svg'); --icon-color:#d6a8ff; }
  .icon-usage { --icon-mask:url('/icons/chart-no-axes-column-increasing.svg'); --icon-color:#83d6b0; }
  .icon-settings { --icon-mask:url('/icons/settings-2.svg'); --icon-color:#f0c77b; }
  .icon-brand { --icon-mask:url('/icons/bolt-mask.svg'); --icon-color:#f5f5f5; }
  .icon-activity { --icon-mask:url('/icons/layers-2.svg'); --icon-color:#83d6d1; }
  .icon-signin { --icon-mask:url('/icons/shield-check.svg'); --icon-color:#86c9ed; }
  .icon-ai { --icon-mask:url('/icons/wand-sparkles.svg'); --icon-color:#d4a0ff; }
  .icon-session { --icon-mask:url('/icons/timer.svg'); --icon-color:#8ec9ff; }
  .icon-history { --icon-mask:url('/icons/timer.svg'); --icon-color:#8ec9ff; }
  .icon-profile-title { --icon-mask:url('/icons/users-round.svg'); --icon-color:#d6a8ff; }
  .icon-new-profile { --icon-mask:url('/icons/folder-plus.svg'); --icon-color:#87d9bc; }
  .icon-edit-profile { --icon-mask:url('/icons/external-link.svg'); --icon-color:#83c9e8; }
  .icon-usage-title { --icon-mask:url('/icons/chart-no-axes-column-increasing.svg'); --icon-color:#83d6b0; }
  .icon-models { --icon-mask:url('/icons/bot.svg'); --icon-color:#a6b4ff; }
  .icon-key { --icon-mask:url('/icons/key-round.svg'); --icon-color:#d4a0ff; }
  .icon-launch { --icon-mask:url('/icons/play.svg'); --icon-color:#a4f0bf; }
  .icon-bookwork { --icon-mask:url('/icons/book-open-check.svg'); --icon-color:#f0c77b; }
  .icon-search { --icon-mask:url('/icons/search.svg'); --icon-color:#93a6ff; }
  .icon-confirm { --icon-mask:url('/icons/circle-check.svg'); --icon-color:#83d6b0; }
  .icon-warning { --icon-mask:url('/icons/triangle.svg'); --icon-color:#f0c77b; }
  .nav-btn { --nav-accent:#a6b4ff; }
  .nav-dashboard { --nav-accent:#a6b4ff; }
  .nav-profiles { --nav-accent:#d6a8ff; }
  .nav-history { --nav-accent:#8ec9ff; }
  .nav-usage { --nav-accent:#83d6b0; }
  .nav-settings { --nav-accent:#f0c77b; }
  .nav-btn.active { background:color-mix(in srgb,var(--nav-accent) 15%,var(--surface)) !important; color:var(--text) !important; }
  .nav-btn:hover { background:color-mix(in srgb,var(--nav-accent) 8%,var(--surface-hover)) !important; }
  .nav-btn .nav-icon { width:17px !important; height:17px !important; opacity:.9; }
  .nav-btn.active .nav-icon { opacity:1; }
  .brand-icon { display:block; object-fit:contain; width:36px !important; height:36px !important; border-radius:8px !important; background:transparent; }
  .brand-icon.icon-mask { background-color:var(--icon-color,#c5a6ff); }
  .section-icon { width:15px; height:15px; margin-right:7px; vertical-align:-2px; }
  .button-icon { width:14px; height:14px; margin-right:7px; }
  .card-title { display:flex; align-items:center; }
  .styles-head { display:flex; align-items:center; }
  .toggle-title { display:flex; align-items:center; font-size:12.5px; font-weight:600; }
  .search-wrap:before {
    content:""; position:absolute; z-index:1; left:13px; top:50%; transform:translateY(-50%);
    width:14px; height:14px; background:#93a6ff; pointer-events:none;
    -webkit-mask:url('/icons/search.svg') center/contain no-repeat; mask:url('/icons/search.svg') center/contain no-repeat;
  }
  .search-wrap .search-input { padding-left:36px !important; }
  .status-chip.status-on:before {
    content:""; width:12px; height:12px; margin-right:5px; background:#83d6b0;
    -webkit-mask:url('/icons/circle-check.svg') center/contain no-repeat; mask:url('/icons/circle-check.svg') center/contain no-repeat;
  }
  #btn-new-profile-page, #btn-edit-profile-page, #btn-open-dashboard-profile, .btn-launch { display:inline-flex !important; align-items:center; justify-content:center; }
  .launch-arrow { margin-left:2px; }

  .input-wrap.has-actions > .input { padding-right:118px !important; }
  .input-wrap.has-actions { position:relative; display:flex; align-items:center; width:100%; }
  .input-actions {
    position:absolute; right:6px; top:50%; transform:translateY(-50%);
    display:flex; align-items:center; gap:2px; padding:2px; border-radius:7px;
    background:color-mix(in srgb,var(--surface) 92%,transparent); border:1px solid var(--ts-line);
  }
  .input-action-btn {
    border:0; background:transparent; color:var(--muted); font-size:10.5px; font-weight:650;
    padding:5px 8px; border-radius:5px; cursor:pointer; line-height:1.2; white-space:nowrap;
  }
  .input-action-btn:hover { background:var(--surface-hover); color:var(--text); }
  .input-action-btn.input-action-danger:hover { color:var(--danger-text,#f17471); }
  .input-action-btn.input-action-icon { display:inline-flex; align-items:center; justify-content:center; width:30px; min-width:30px; padding:0; }
  .input-action-icon svg { width:15px; height:15px; fill:none; stroke:currentColor; stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; }
  .input-action-icon .icon-eye-off { display:none; }
  .input-action-icon.is-visible .icon-eye-open { display:none; }
  .input-action-icon.is-visible .icon-eye-off { display:block; }
  .input-action-divider { width:1px; height:14px; background:var(--ts-line); }
  .input-wrap.has-actions input[type="password"]::-ms-reveal,
  .input-wrap.has-actions input[type="password"]::-ms-clear { display:none !important; width:0 !important; height:0 !important; }
  .input-wrap.has-actions input::-webkit-credentials-auto-fill-button { display:none !important; visibility:hidden !important; pointer-events:none !important; }
  .btn-pill:disabled, .btn-launch:disabled { opacity:.46 !important; cursor:not-allowed !important; filter:saturate(.55); box-shadow:none !important; transform:none !important; }
  @media (max-width:820px) {
    .sidebar { border-right:0 !important; border-bottom:1px solid var(--ts-line) !important; }
  }

  /* Buttons: consistent alignment, readable labels and clearly disabled states. */
  .btn-pill, .btn-launch, .btn-soft, .btn-dark, .btn-danger {
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    gap:7px !important; line-height:1.15 !important; white-space:nowrap; text-align:center;
    vertical-align:middle;
  }
  .btn-pill .button-icon, .btn-launch .button-icon { margin-right:0 !important; }
  .btn-pill { min-height:42px !important; }
  .btn-dark, .btn-launch { border:1px solid transparent !important; }
  .btn-soft { border:1px solid var(--ts-line, var(--card-border)) !important; }
  .btn-danger { border:1px solid color-mix(in srgb,var(--danger-text, #f17471) 30%,var(--ts-line, transparent)) !important; }
  .btn-pill:disabled, .btn-launch:disabled, .btn-pill[disabled], .btn-launch[disabled] {
    opacity:.4 !important; cursor:not-allowed !important; filter:grayscale(.55) saturate(.35) !important;
    box-shadow:none !important; transform:none !important; pointer-events:none;
  }
  .btn-pill:not(:disabled):hover, .btn-launch:not(:disabled):hover { transform:translateY(-1px); }
  .profile-create-footer { align-items:center !important; gap:12px !important; }
  .profile-selected-actions { align-items:center !important; gap:9px !important; }
  .btn-launch .launch-arrow { margin-left:1px; }

  /* Inline form validation: small red outline + brief shake on invalid fields. */
  .input.invalid, select.invalid, textarea.invalid {
    border-color:#e5484d !important;
    outline:1px solid #e5484d !important;
    outline-offset:1px !important;
    box-shadow:0 0 0 2px rgba(229,72,77,.20) !important;
  }
  @keyframes ts-shake {
    0%, 100% { transform:translateX(0); }
    20% { transform:translateX(-3px); }
    40% { transform:translateX(3px); }
    60% { transform:translateX(-2px); }
    80% { transform:translateX(2px); }
  }
  .shake { animation:ts-shake .26s ease !important; }
  @media (prefers-reduced-motion:reduce) {
    .shake { animation:none !important; }
  }
  .field-error { min-height:13px; margin-top:-2px; font-size:10px; line-height:1.3; color:var(--error, #f17471); }
  .validation-hint { min-width:0; font-size:11px; line-height:1.4; color:var(--muted); text-align:left; }
  .validation-hint.is-error { color:var(--error, #f17471); }
  .validation-hint.is-ready { color:var(--success, #6bd586); }

  /* Active profile lives in its own section, separate from the switchable list. */
  .profile-active-card {
    margin:2px 0 18px; padding:14px;
    border:1px solid color-mix(in srgb,var(--indigo) 32%,var(--ts-line));
    border-radius:14px; background:color-mix(in srgb,var(--indigo) 6%,var(--surface));
  }
  .profile-active-head { display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:10px; }
  .profile-active-kicker { display:inline-flex; align-items:center; gap:6px; font-size:9.5px; font-weight:750; letter-spacing:1px; text-transform:uppercase; color:var(--muted); }
  .profile-active-kicker .icon-mask { width:13px; height:13px; --icon-color:var(--indigo); }
  .profile-active-card .profile-selected-strip { margin-top:0 !important; border-color:var(--ts-line); background:color-mix(in srgb,var(--surface) 62%,transparent); }
  .profile-active-card.is-empty .profile-selected-strip { border-style:dashed; }
  .profile-selected-avatar .icon-mask { width:17px; height:17px; --icon-color:var(--muted); }
  .profile-list-head { display:flex; align-items:center; justify-content:space-between; gap:10px; margin:2px 2px 9px; font-size:10px; font-weight:750; letter-spacing:.7px; text-transform:uppercase; color:var(--muted); }
  .profile-current-avatar {
    display:inline-flex; align-items:center; justify-content:center; flex:0 0 38px; width:38px; height:38px;
    border-radius:9px; background:var(--surface); color:var(--muted); font-size:11px; font-weight:750; letter-spacing:.2px;
    border:1px solid var(--ts-line);
  }
  .profile-current-avatar .icon-mask { width:17px; height:17px; --icon-color:var(--muted); }
  .profile-current-avatar.has-initials { background:var(--pa-bg); color:var(--pa-fg); border-color:transparent; }
  .profile-current-avatar.has-initials .icon-mask { display:none; }
  .dashboard-page .profile-current-copy { min-width:0; }
  .profile-list .profile-item .profile-active-badge { display:inline-flex; background:var(--pill-soft-bg,var(--surface)); color:var(--muted); }

    /* =====================================================================
     TURBOSPARX X3 CARBON - calm workspace theme
     Near-black surfaces, fine borders, sharp corners and quiet typography.
     ===================================================================== */
  :root {
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI Variable", "Segoe UI", system-ui, sans-serif;
    --mono: "Cascadia Mono", "SF Mono", "Consolas", ui-monospace, monospace;
    --x3-bg: #050505;
    --x3-surface: #0a0a0a;
    --x3-elevated: #141414;
    --x3-hover: #1c1c1c;
    --x3-border: #2a2a2a;
    --x3-border-soft: #202020;
    --x3-border-strong: #404040;
    --x3-text: #f5f5f5;
    --x3-secondary: #aaaaaa;
    --x3-muted: #808080;
    --x3-green: #ffffff;
    --x3-cyan: #f2f2f2;
    --x3-blue: #e0e0e0;
    --x3-red: #c8c8c8;
  }
  html[data-theme] {
    --bg:#050505 !important; --bg-grad:none !important; --bg-pattern:none !important; --bg-size:auto !important; --bg-anim:none !important;
    --surface:#0f0f0f !important; --surface-hover:#1c1c1c !important; --card:#0a0a0a !important; --card-border:#2a2a2a !important;
    --shadow:none !important; --shadow-sm:none !important;
    --text:#f5f5f5 !important; --muted:#aaaaaa !important;
    --pill-bg:#ffffff !important; --pill-text:#070707 !important;
    --pill-soft-bg:#141414 !important; --pill-soft-text:#f5f5f5 !important;
    --coral:#c8c8c8 !important; --indigo:#e0e0e0 !important; --mint:#ffffff !important; --amber:#f2f2f2 !important;
    --info:#e0e0e0 !important; --success:#ffffff !important; --warning:#f2f2f2 !important; --error:#c8c8c8 !important;
    --accent-grad:linear-gradient(135deg,#f2f2f2,#e0e0e0) !important;
    --danger-bg:rgba(200,200,200,.07) !important; --danger-text:#c8c8c8 !important;
    --skel-base:#141414 !important; --skel-hi:#212121 !important;
    --ts-line:#2a2a2a !important; --ts-panel:#0a0a0a !important; --ts-panel-strong:#141414 !important;
    --ts-shadow:none !important; --ts-radius-xl:0px !important; --ts-radius-lg:0px !important; --ts-radius-md:0px !important;
    --ui-accent:#f2f2f2 !important;
    color-scheme: dark !important;
  }
  html[data-theme], html[data-theme] body {
    background:#050505 !important; color:#f5f5f5 !important;
    font-family:var(--sans) !important; -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale;
  }
  html[data-theme] body {
    background-image:none !important;
    background-repeat:no-repeat !important;
  }
  html[data-theme] ::selection { background:rgba(255,255,255,.28) !important; color:#ffffff !important; }
  html[data-theme] #bg-ascii-canvas { opacity:1 !important; }
  html[data-theme] [hidden], html[data-theme] .btn-pill[hidden], html[data-theme] .btn-launch[hidden], html[data-theme] .setup-link[hidden] { display:none !important; }
  html[data-theme] .info-tip { display:none !important; }
  html[data-theme] .icon-mask { width:16px; height:16px; }

  /* Shell + sidebar */
  html[data-theme] .app-shell {
    grid-template-columns:220px minmax(0,1fr) !important;
    background:transparent !important; background-image:none !important;
  }
  html[data-theme] .sidebar {
    background:#070707 !important; border-right:1px solid #242424 !important;
    border-bottom:0 !important; box-shadow:none !important;
    backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:22px 14px 18px !important; gap:0 !important;
  }
  html[data-theme] .sidebar-brand { padding:2px 10px 28px !important; gap:11px !important; align-items:center !important; }
  html[data-theme] .brand-icon { width:30px !important; height:30px !important; border-radius:4px !important; background:transparent !important; }
  html[data-theme] .brand-title { font-family:var(--sans) !important; font-size:15px !important; font-weight:600 !important; letter-spacing:-.02em !important; color:#f5f5f5 !important; }
  html[data-theme] .brand-sub { font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; letter-spacing:0 !important; color:#808080 !important; margin-top:2px !important; }
  html[data-theme] .sidebar-nav { gap:2px !important; }
  html[data-theme] .nav-btn {
    min-height:38px !important; padding:0 12px !important; gap:11px !important;
    background:transparent !important; border:1px solid transparent !important; border-radius:0 !important;
    color:#aaaaaa !important; font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; box-shadow:none !important; transform:none !important;
  }
  html[data-theme] .nav-btn:hover { background:#141414 !important; color:#f5f5f5 !important; transform:none !important; border-color:transparent !important; }
  html[data-theme] .nav-btn.active {
    background:#141414 !important; color:#f5f5f5 !important; border-color:#2a2a2a !important;
    box-shadow:inset 2px 0 0 #f2f2f2 !important;
  }
  html[data-theme] .nav-btn .nav-icon { width:16px !important; height:16px !important; opacity:1 !important; }
  html[data-theme] .nav-dashboard { --nav-accent:#ffffff; }
  html[data-theme] .nav-profiles { --nav-accent:#d6a8ff; }
  html[data-theme] .nav-history { --nav-accent:#8ec9ff; }
  html[data-theme] .nav-usage { --nav-accent:#83d6b0; }
  html[data-theme] .nav-settings { --nav-accent:#ffffff; }
  html[data-theme] .sidebar-foot { display:none !important; }
  html[data-theme] .sidebar-settings { margin-top:0 !important; }

  /* Main + page header */
  html[data-theme] .main-content {
    padding:34px clamp(24px,3vw,44px) 44px !important; background:transparent !important;
    scrollbar-color:#404040 transparent !important;
  }
  html[data-theme] .page-content, html[data-theme] .page-header { width:100% !important; max-width:none !important; }
  html[data-theme] .page-header {
    margin:0 0 24px !important; padding:0 0 18px !important; min-height:0 !important;
    border-bottom:1px solid #2a2a2a !important; align-items:flex-end !important; gap:20px !important;
  }
  html[data-theme] .page-eyebrow { display:none !important; }
  html[data-theme] #page-heading {
    font-family:var(--sans) !important; font-size:clamp(28px,3vw,34px) !important; font-weight:600 !important;
    line-height:1.1 !important; letter-spacing:-.03em !important; color:#f5f5f5 !important;
  }
  html[data-theme] #page-description { font-size:13.5px !important; line-height:1.55 !important; color:#aaaaaa !important; margin-top:7px !important; max-width:68ch; }

  /* Cards */
  html[data-theme] .card, html[data-theme] .grid > .card, html[data-theme] .settings-card,
  html[data-theme] .usage-page > .card, html[data-theme] .profiles-page > .card {
    background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:24px !important;
  }
  html[data-theme] .card-head {
    padding:0 0 16px !important; margin:0 0 20px !important; border-bottom:1px solid #242424 !important;
    align-items:flex-start !important; gap:14px !important;
  }
  html[data-theme] .card-title, html[data-theme] .styles-head {
    font-family:var(--sans) !important; font-size:16px !important; font-weight:600 !important;
    letter-spacing:-.015em !important; color:#f5f5f5 !important; gap:8px !important; display:flex !important; align-items:center !important;
  }
  html[data-theme] .styles-head { font-size:13.5px !important; }
  html[data-theme] .card-sub { font-size:12.5px !important; line-height:1.5 !important; color:#808080 !important; margin-top:4px !important; }
  html[data-theme] .model-note { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#808080 !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .section-icon { width:15px !important; height:15px !important; margin-right:0 !important; }
  html[data-theme] .icon-dashboard, html[data-theme] .nav-dashboard .nav-icon { --icon-color:#ffffff !important; }
  html[data-theme] .icon-profiles, html[data-theme] .nav-profiles .nav-icon, html[data-theme] .icon-profile-title { --icon-color:#d6a8ff !important; }
  html[data-theme] .icon-history, html[data-theme] .nav-history .nav-icon { --icon-color:#8ec9ff !important; }
  html[data-theme] .icon-usage, html[data-theme] .nav-usage .nav-icon { --icon-color:#83d6b0 !important; }
  html[data-theme] .icon-settings, html[data-theme] .nav-settings .nav-icon { --icon-color:#ffffff !important; }
  html[data-theme] .icon-brand { --icon-color:#f5f5f5 !important; }
  html[data-theme] .icon-launch { --icon-color:#070707 !important; }
  html[data-theme] .icon-new-profile { --icon-color:#070707 !important; }

  /* Form fields */
  html[data-theme] .label, html[data-theme] .field .label, html[data-theme] .field > label.label {
    font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; color:#aaaaaa !important;
    display:flex !important; align-items:center !important; gap:8px !important; line-height:1.3 !important;
  }
  html[data-theme] .field { gap:8px !important; }
  html[data-theme] .input, html[data-theme] .search-input, html[data-theme] select, html[data-theme] textarea, html[data-theme] .provider-row input {
    background:#0f0f0f !important; color:#f5f5f5 !important; border:1px solid #363636 !important; border-radius:0 !important;
    min-height:42px !important; padding:10px 12px !important; font-family:var(--sans) !important; font-size:13px !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important; outline:none !important;
    transition:border-color .15s ease, box-shadow .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .input:hover, html[data-theme] .search-input:hover, html[data-theme] select:hover, html[data-theme] textarea:hover { border-color:#484848 !important; }
  html[data-theme] input[type="number"] { font-family:var(--mono) !important; }
  html[data-theme] .input:focus, html[data-theme] .search-input:focus, html[data-theme] select:focus, html[data-theme] textarea:focus {
    border-color:#e0e0e0 !important; outline:none !important; box-shadow:0 0 0 3px rgba(220,220,220,.16) !important; background:#141414 !important;
  }
  html[data-theme] .input::placeholder, html[data-theme] .search-input::placeholder, html[data-theme] textarea::placeholder { color:#6b6b6b !important; opacity:1 !important; }
  html[data-theme] .search-wrap { position:relative; margin-bottom:10px !important; }
  html[data-theme] .search-wrap .search-input { padding-left:36px !important; }
  html[data-theme] .model-search { padding-left:12px !important; min-height:34px !important; height:34px !important; width:210px; font-size:12.5px !important; }
  html[data-theme] input[type="search"]::-webkit-search-cancel-button { -webkit-appearance:none; }
  html[data-theme] input[type="checkbox"], html[data-theme] input[type="radio"] {
    appearance:none !important; -webkit-appearance:none !important;
    width:18px !important; height:18px !important; min-width:18px !important; flex:0 0 18px !important;
    margin:0 !important; padding:0 !important; border:1px solid #5a5a5a !important; border-radius:0 !important;
    background:#0f0f0f !important; box-shadow:none !important; outline:none !important;
    display:inline-grid !important; place-content:center !important; vertical-align:middle !important;
    cursor:pointer !important; opacity:1 !important; accent-color:#f2f2f2 !important;
    transition:background-color .12s ease, border-color .12s ease !important;
  }
  html[data-theme] input[type="checkbox"]:hover, html[data-theme] input[type="radio"]:hover { border-color:#f5f5f5 !important; background:#1a1a1a !important; }
  html[data-theme] input[type="checkbox"]:checked {
    background-color:#f2f2f2 !important; border-color:#f2f2f2 !important;
    background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M3 8.4l3.1 3.1L13 4.7' fill='none' stroke='%230a0a0a' stroke-width='2.4' stroke-linecap='square' stroke-linejoin='miter'/%3E%3C/svg%3E") !important;
    background-repeat:no-repeat !important; background-position:center !important; background-size:12px 12px !important;
  }
  html[data-theme] input[type="radio"]:checked {
    background-color:#f2f2f2 !important; border-color:#f2f2f2 !important;
    background-image:radial-gradient(circle, #0a0a0a 0 34%, transparent 36%) !important;
    background-repeat:no-repeat !important; background-position:center !important;
  }
  html[data-theme] input[type="checkbox"]:focus-visible, html[data-theme] input[type="radio"]:focus-visible {
    outline:2px solid #f5f5f5 !important; outline-offset:2px !important;
  }
  html[data-theme] input[type="checkbox"]:disabled, html[data-theme] input[type="radio"]:disabled { opacity:.45 !important; cursor:not-allowed !important; }
  html[data-theme] input[type="checkbox"][hidden], html[data-theme] input[type="radio"][hidden] { display:none !important; }
  html[data-theme] input[type="time"] {
    color-scheme:dark !important; background:#0f0f0f !important; color:#f5f5f5 !important;
    border:1px solid #363636 !important; border-radius:0 !important; font-family:var(--mono) !important;
    font-size:13px !important; min-height:42px !important; padding:10px 12px !important;
  }
  html[data-theme] input[type="time"]:hover { border-color:#484848 !important; }
  html[data-theme] input[type="time"]:focus { border-color:#e0e0e0 !important; outline:none !important; box-shadow:0 0 0 3px rgba(220,220,220,.16) !important; background:#141414 !important; }
  html[data-theme] input[type="time"]::-webkit-calendar-picker-indicator { filter:invert(1) brightness(1.05) !important; opacity:.85 !important; cursor:pointer !important; }
  html[data-theme] input[type="time"]::-webkit-calendar-picker-indicator:hover { opacity:1 !important; }
  html[data-theme] input[type="time"]::-webkit-datetime-edit,
  html[data-theme] input[type="time"]::-webkit-datetime-edit-fields-wrapper { color:#f5f5f5 !important; }
  html[data-theme] input[type="time"]::-webkit-datetime-edit-hour-field:focus,
  html[data-theme] input[type="time"]::-webkit-datetime-edit-minute-field:focus,
  html[data-theme] input[type="time"]::-webkit-datetime-edit-ampm-field:focus { background:rgba(255,255,255,.14) !important; color:#ffffff !important; }
  html[data-theme] input[type="range"] { accent-color:#f2f2f2 !important; }
  html[data-theme] .input.invalid, html[data-theme] select.invalid, html[data-theme] textarea.invalid {
    border-color:#e5484d !important;
    outline:1px solid #e5484d !important;
    outline-offset:1px !important;
    box-shadow:0 0 0 2px rgba(229,72,77,.20) !important;
  }
  html[data-theme] .field-error { font-family:var(--sans) !important; font-size:12px !important; color:#c8c8c8 !important; letter-spacing:0 !important; line-height:1.4; }
  html[data-theme] .field-error:empty { display:none !important; }
  html[data-theme] .input-wrap { position:relative; }
  html[data-theme] .input-wrap.has-actions .input { padding-right:132px !important; }
  html[data-theme] .input-actions {
    position:absolute !important; top:50% !important; right:5px !important; transform:translateY(-50%) !important;
    display:flex !important; align-items:center !important; gap:4px !important; background:transparent !important;
    border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .input-action-btn {
    min-height:30px !important; padding:0 10px !important; border:1px solid #404040 !important; background:#1e1e1e !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#d6d6d6 !important; border-radius:0 !important;
  }
  html[data-theme] .input-action-btn:hover { background:#2b2b2b !important; border-color:#505050 !important; color:#f5f5f5 !important; }
  html[data-theme] .input-action-btn.input-action-icon { width:30px !important; min-width:30px !important; padding:0 !important; display:inline-flex !important; align-items:center !important; justify-content:center !important; }
  html[data-theme] .input-action-icon svg { width:15px !important; height:15px !important; }
  html[data-theme] .input-wrap.has-actions input[type="password"]::-ms-reveal,
  html[data-theme] .input-wrap.has-actions input[type="password"]::-ms-clear { display:none !important; width:0 !important; height:0 !important; }
  html[data-theme] .input-wrap.has-actions input::-webkit-credentials-auto-fill-button { display:none !important; visibility:hidden !important; pointer-events:none !important; }
  html[data-theme] .input-action-danger { color:#c8c8c8 !important; }
  html[data-theme] .input-action-danger:hover { color:#dcdcdc !important; border-color:rgba(200,200,200,.5) !important; }
  html[data-theme] .input-action-divider { display:none !important; }
  html[data-theme] .search-wrap:before { left:13px !important; background:#808080 !important; }
  html[data-theme] .hint-small { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#808080 !important; letter-spacing:0 !important; }
  html[data-theme] .validation-hint { font-family:var(--sans) !important; font-size:12px !important; letter-spacing:0 !important; color:#808080 !important; }
  html[data-theme] .validation-hint.is-error { color:#c8c8c8 !important; }
  html[data-theme] .validation-hint.is-ready { color:#ffffff !important; }

  /* Buttons */
  html[data-theme] .btn-pill, html[data-theme] .btn-launch {
    min-height:38px !important; padding:9px 16px !important; border-radius:0 !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important; gap:8px !important;
    box-shadow:none !important; filter:none !important; transform:none !important; white-space:nowrap; line-height:1.15 !important;
    transition:background-color .15s ease, border-color .15s ease, color .15s ease !important;
  }
  html[data-theme] .btn-launch { min-width:168px !important; min-height:42px !important; }
  html[data-theme] .btn-pill .button-icon, html[data-theme] .btn-launch .button-icon { margin-right:0 !important; width:14px !important; height:14px !important; }
  html[data-theme] .btn-dark, html[data-theme] .btn-launch { background:#ffffff !important; color:#070707 !important; border:1px solid #ffffff !important; font-weight:600 !important; }
  html[data-theme] .btn-dark:hover, html[data-theme] .btn-launch:hover { background:#e6e6e6 !important; border-color:#e6e6e6 !important; color:#070707 !important; filter:none !important; transform:none !important; }
  html[data-theme] .btn-dark .icon-mask, html[data-theme] .btn-launch .icon-mask { --icon-color:#070707 !important; }
  html[data-theme] .btn-soft { background:#141414 !important; color:#f5f5f5 !important; border:1px solid #404040 !important; }
  html[data-theme] .btn-soft:hover { background:#202020 !important; border-color:#565656 !important; color:#f5f5f5 !important; }
  html[data-theme] .btn-soft .icon-mask { --icon-color:#f2f2f2 !important; }
  html[data-theme] .btn-danger { background:rgba(200,200,200,.05) !important; color:#c8c8c8 !important; border:1px solid rgba(200,200,200,.32) !important; }
  html[data-theme] .btn-danger:hover { background:rgba(200,200,200,.11) !important; border-color:rgba(200,200,200,.6) !important; color:#dcdcdc !important; }
  html[data-theme] .btn-pill:disabled, html[data-theme] .btn-launch:disabled, html[data-theme] .btn-pill[disabled], html[data-theme] .btn-launch[disabled] {
    background:#0f0f0f !important; border-color:#2c2c2c !important; color:#707070 !important;
    opacity:1 !important; filter:none !important; box-shadow:none !important; cursor:not-allowed !important; pointer-events:auto !important;
  }
  html[data-theme] .btn-pill:disabled .icon-mask, html[data-theme] .btn-launch:disabled .icon-mask { --icon-color:#707070 !important; }
  html[data-theme] .btn-pill:focus-visible, html[data-theme] .btn-launch:focus-visible, html[data-theme] .nav-btn:focus-visible,
  html[data-theme] .profile-item:focus-visible, html[data-theme] .tab-btn:focus-visible, html[data-theme] .model-opt:focus-visible,
  html[data-theme] .activity-card:focus-visible, html[data-theme] .chip-btn:focus-visible, html[data-theme] .close-btn:focus-visible,
  html[data-theme] .setup-layout-btn:focus-visible, html[data-theme] .setup-provider-btn:focus-visible {
    outline:2px solid #f2f2f2 !important; outline-offset:2px !important;
  }
  html[data-theme] .chip-btn {
    min-height:28px !important; padding:4px 10px !important; border-radius:0 !important;
    background:#0f0f0f !important; color:#aaaaaa !important; border:1px solid #363636 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
  }
  html[data-theme] .chip-btn:hover { background:#202020 !important; border-color:#484848 !important; color:#f5f5f5 !important; }
  html[data-theme] .toast { font-family:var(--sans) !important; font-size:12px !important; color:#ffffff !important; }
  html[data-theme] .toast.err { color:#c8c8c8 !important; }
  html[data-theme] .toast.ok { color:#6bd586 !important; }
  html[data-theme] .cap-presets { display:flex !important; flex-wrap:wrap !important; gap:6px !important; margin-top:2px !important; }

  /* Dashboard */
  html[data-theme] #recent-activity-wrap { margin:0 0 22px !important; padding:0 !important; }
  html[data-theme] #recent-activity-wrap .card-head { padding:0 !important; margin:0 0 10px !important; border-bottom:0 !important; }
  html[data-theme] #recent-activity-wrap .card-title { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#aaaaaa !important; }
  html[data-theme] .activity-row { display:flex !important; gap:8px !important; overflow-x:auto !important; padding:0 0 4px !important; }
  html[data-theme] .activity-card {
    flex:0 0 auto !important; border-radius:0 !important; border:1px solid #2a2a2a !important; background:#0a0a0a !important;
    color:#aaaaaa !important; padding:8px 12px !important; box-shadow:none !important; backdrop-filter:none !important; min-width:max-content !important;
  }
  html[data-theme] .activity-card:hover { transform:none !important; border-color:#484848 !important; background:#161616 !important; }
  html[data-theme] .activity-card span { font-family:var(--sans) !important; font-size:11.5px !important; color:#aaaaaa !important; }
  html[data-theme] .activity-empty { font-family:var(--sans) !important; font-size:12px !important; color:#808080 !important; padding:2px 0 !important; }
  html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:18px 20px !important; }
  html[data-theme] .dashboard-page .form-grid .field:nth-child(n) { grid-column:auto !important; }
  html[data-theme] .dashboard-page .form-grid .field.span-2 { grid-column:1 / -1 !important; }
  html[data-theme] .profile-current-field { display:flex !important; align-items:center !important; gap:11px !important; min-width:0; }
  html[data-theme] .profile-current-copy { flex:1 1 auto !important; min-width:0 !important; }
  html[data-theme] .profile-current-name { font-family:var(--sans) !important; font-size:14px !important; font-weight:600 !important; line-height:1.3 !important; color:#f5f5f5 !important; }
  html[data-theme] .profile-current-name.is-empty { color:#808080 !important; }
  html[data-theme] .profile-current-field .btn-pill { flex:0 0 auto !important; margin-left:auto !important; min-height:42px !important; }
  html[data-theme] .profile-current-meta { margin-top:0 !important; font-family:var(--sans) !important; font-size:12px !important; line-height:1.4 !important; color:#9a9a9a !important; word-break:break-word !important; }
  html[data-theme] .profile-selected-avatar, html[data-theme] .profile-current-avatar {
    width:38px !important; height:38px !important; flex:0 0 38px !important; border-radius:0 !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; gap:0 !important; overflow:hidden;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-current-avatar.has-initials > .icon-mask { display:none !important; }
  html[data-theme] .profile-current-avatar:not(.has-initials) > #f-profile-avatar-text { display:none !important; }
  html[data-theme] .key-status-box {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0f0f0f !important; border:1px solid #363636 !important; border-radius:0 !important;
    min-height:42px !important; padding:9px 12px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
    transition:background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .key-status-box:hover { border-color:#505050 !important; background:#1c1c1c !important; }
  html[data-theme] .key-status-left { display:inline-flex !important; align-items:center !important; gap:9px !important; min-width:0; font-size:13px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] .key-status-left .dot { width:7px !important; height:7px !important; flex:0 0 7px !important; }
  html[data-theme] .key-status-action { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; color:#e0e0e0 !important; white-space:nowrap; }
  html[data-theme] .sub-grid {
    grid-template-columns:minmax(0,1.15fr) minmax(250px,.85fr) !important; gap:0 !important;
    margin-top:22px !important; border-top:1px solid #242424 !important; padding-top:20px !important;
  }
  html[data-theme] .styles-box, html[data-theme] .session-box {
    background:transparent !important; border:0 !important; border-radius:0 !important;
    padding:0 !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
  }
  html[data-theme] .dashboard-ai-card { padding-right:26px !important; border-right:1px solid #242424 !important; }
  html[data-theme] .session-box { padding-left:26px !important; }
  html[data-theme] .dashboard-ai-card:after { display:none !important; }
  html[data-theme] .dashboard-ai-top { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; }
  html[data-theme] .dashboard-ai-provider { font-family:var(--sans) !important; font-size:12px !important; color:#808080 !important; margin-top:3px !important; }
  html[data-theme] .status-chip {
    font-family:var(--sans) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; border-radius:0 !important; padding:3px 8px !important; border:1px solid #363636 !important; white-space:nowrap;
  }
  html[data-theme] .status-chip.status-on { background:rgba(255,255,255,.07) !important; border-color:rgba(255,255,255,.3) !important; color:#ffffff !important; }
  html[data-theme] .status-chip.status-off { background:#0f0f0f !important; border-color:#363636 !important; color:#808080 !important; }
  html[data-theme] .status-chip.status-on:before { display:none !important; }
  html[data-theme] .dashboard-ai-model { font-size:15px !important; font-weight:500 !important; line-height:1.4 !important; color:#f5f5f5 !important; margin-top:14px !important; }
  html[data-theme] #dashboard-ai-models { display:none !important; }
  html[data-theme] .dashboard-ai-chip {
    border-radius:0 !important; border:1px solid #2a2a2a !important; background:#141414 !important;
    color:#959595 !important; font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; padding:3px 8px !important;
  }
  html[data-theme] .dashboard-ai-chip.is-first { color:#f0f0f0 !important; border-color:rgba(220,220,220,.36) !important; background:rgba(220,220,220,.08) !important; }
  html[data-theme] .dashboard-ai-chip.is-more { background:transparent !important; border-color:transparent !important; padding-left:2px !important; }
  html[data-theme] .dashboard-ai-manage {
    display:inline-flex !important; align-items:center !important; gap:6px !important; background:transparent !important; border:0 !important;
    padding:0 !important; font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#e0e0e0 !important; margin-top:16px !important; cursor:pointer !important;
  }
  html[data-theme] .dashboard-ai-manage:hover { color:#ededed !important; }
  html[data-theme] .session-box .styles-head { margin-bottom:4px !important; }
  html[data-theme] .toggle-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #242424 !important; border-radius:0 !important;
    padding:11px 0 !important; min-height:54px !important; box-shadow:none !important;
    backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
  }
  html[data-theme] .toggle-row.is-busy { cursor:default !important; }
  html[data-theme] .toggle-row:last-child { border-bottom:0 !important; }
  html[data-theme] .toggle-title { display:inline-flex !important; align-items:center !important; gap:7px !important; font-size:13px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] #resume-sub, html[data-theme] #bookwork-sub, html[data-theme] #queue-mode-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#808080 !important; margin-top:2px !important; letter-spacing:0 !important; }
  html[data-theme] .switch {
    width:44px !important; height:24px !important; flex:0 0 44px !important; padding:0 !important; border-radius:0 !important;
    background:#181818 !important; border:1px solid #484848 !important; position:relative !important; cursor:pointer !important;
    appearance:none !important; -webkit-appearance:none !important; box-shadow:none !important; transform:none !important;
    transition:background-color .15s ease, border-color .15s ease, opacity .15s ease !important;
  }
  html[data-theme] .switch::after {
    content:"" !important; position:absolute !important; width:16px !important; height:16px !important; border-radius:0 !important;
    top:50% !important; left:3px !important; background:#808080 !important; box-shadow:none !important;
    transform:translateY(-50%) !important; transition:left .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .switch.on { background:rgba(255,255,255,.12) !important; border-color:#ffffff !important; }
  html[data-theme] .switch.on::after { left:calc(100% - 19px) !important; transform:translateY(-50%) !important; background:#ffffff !important; }
  html[data-theme] .switch:focus-visible { outline:2px solid #f5f5f5 !important; outline-offset:3px !important; }
  html[data-theme] .switch:disabled { opacity:.55 !important; cursor:default !important; }
  html[data-theme] .dashboard-launch-row {
    display:flex !important; flex-direction:column !important; align-items:stretch !important;
    gap:10px !important; margin-top:auto !important; padding-top:18px !important;
  }
  html[data-theme] .dashboard-launch-row .btn-launch { width:100%; }
  html[data-theme] .validation-hint { text-align:left !important; }
  html[data-theme] .validation-hint:empty { display:none !important; }

  /* Profiles */
  html[data-theme] .profiles-page > .card, html[data-theme] .profiles-card { padding:24px !important; }
  html[data-theme] .profile-create-panel {
    background:#0f0f0f !important; border:1px solid #3a3a3a !important; border-radius:0 !important; padding:18px !important; margin-bottom:20px !important;
  }
  html[data-theme] .profile-create-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; margin-bottom:16px !important; }
  html[data-theme] .profile-create-head .card-title { font-size:14.5px !important; }
  html[data-theme] .profile-create-grid { display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:14px 16px !important; }
  html[data-theme] .profile-create-footer { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; border-top:1px solid #242424 !important; padding-top:14px !important; margin-top:16px !important; }
  html[data-theme] .profile-active-card {
    background:#0f0f0f !important; border:1px solid #2a2a2a !important; border-left:2px solid #f2f2f2 !important;
    border-radius:0 !important; padding:15px 18px !important; margin:0 0 22px !important;
  }
  html[data-theme] .profile-active-head { display:flex !important; align-items:center !important; justify-content:space-between !important; margin:0 0 10px !important; }
  html[data-theme] .profile-active-kicker { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#aaaaaa !important; }
  html[data-theme] .profile-active-card .profile-selected-strip {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .profile-selected-main { display:flex !important; align-items:center !important; gap:12px !important; min-width:0; flex:1 1 280px; }
  html[data-theme] .profile-selected-copy { min-width:0; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar { background:#141414 !important; color:#f2f2f2 !important; border:1px solid #363636 !important; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar .icon-mask { width:16px !important; height:16px !important; --icon-color:#f2f2f2 !important; }
  html[data-theme] .profile-selected-title { font-size:15px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] .profile-selected-meta { font-family:var(--sans) !important; font-size:12px !important; color:#808080 !important; margin-top:3px !important; }
  html[data-theme] .profile-selected-actions { display:flex !important; align-items:center !important; gap:8px !important; flex-wrap:wrap; }
  html[data-theme] .profile-selected-actions .btn-pill { min-height:36px !important; padding:7px 13px !important; font-size:12px !important; }
  html[data-theme] .profile-list-head {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:10px !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#aaaaaa !important; margin:0 0 10px !important;
  }
  html[data-theme] .profile-list-head .model-note { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; }
  html[data-theme] .profile-list { display:flex !important; flex-direction:column !important; gap:8px !important; }
  html[data-theme] .profile-item {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important;
    padding:12px 14px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
  }
  html[data-theme] .profile-item:hover { background:#161616 !important; border-color:#484848 !important; transform:none !important; }
  html[data-theme] .profile-item.active { background:#141414 !important; border-color:#404040 !important; box-shadow:none !important; }
  html[data-theme] .profile-item .avatar {
    width:36px !important; height:36px !important; flex:0 0 36px !important; border-radius:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:2px; }
  html[data-theme] .profile-name { font-size:13.5px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] .profile-sub { font-family:var(--sans) !important; font-size:12px !important; color:#808080 !important; margin-top:0 !important; }
  html[data-theme] .profile-side { display:flex !important; align-items:center !important; gap:10px !important; flex:0 0 auto !important; }
  html[data-theme] .profile-solved { display:none !important; }
  html[data-theme] .profile-list .profile-item .profile-active-badge {
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    background:transparent !important; color:#aaaaaa !important; border:1px solid #404040 !important; border-radius:0 !important;
    padding:5px 11px !important; font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .profile-item:hover .profile-active-badge { color:#f5f5f5 !important; border-color:#5c5c5c !important; }
  html[data-theme] .empty-profiles {
    font-family:var(--sans) !important; font-size:12.5px !important; line-height:1.5 !important; color:#808080 !important;
    border:1px dashed #2a2a2a !important; padding:24px 16px !important; text-align:center !important;
  }

  /* Usage */
  html[data-theme] .usage-page { gap:18px !important; }
  html[data-theme] .usage-page > .card { padding:22px 24px !important; }
  html[data-theme] .usage-stats-card { padding:22px 24px !important; }
  html[data-theme] .usage-grid {
    display:grid !important; grid-template-columns:repeat(4,minmax(0,1fr)) !important; gap:0 !important;
    border:0 !important; background:transparent !important;
  }
  html[data-theme] .usage-stat {
    background:transparent !important; border:0 !important; border-right:1px solid #242424 !important; border-radius:0 !important;
    padding:2px 22px !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    display:flex !important; flex-direction:column !important; min-width:0 !important;
  }
  html[data-theme] .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-stat:last-child { border-right:0 !important; padding-right:0 !important; }
  html[data-theme] .usage-lbl { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#aaaaaa !important; }
  html[data-theme] .usage-val { font-family:var(--mono) !important; font-size:clamp(22px,2.2vw,30px) !important; font-weight:500 !important; line-height:1.05 !important; letter-spacing:-.03em !important; color:#f5f5f5 !important; margin-top:10px !important; }
  html[data-theme] .usage-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#808080 !important; margin-top:6px !important; }
  html[data-theme] .usage-chart {
    display:flex !important; align-items:flex-end !important; gap:14px !important; height:168px !important;
    border-bottom:1px solid #242424 !important; padding:10px 4px 0 !important;
  }
  html[data-theme] .usage-chart-bar { background:#e0e0e0 !important; border-radius:0 !important; width:min(26px,64%) !important; }
  html[data-theme] .usage-chart-label { font-family:var(--mono) !important; font-size:9.5px !important; color:#808080 !important; }
  html[data-theme] .usage-empty { align-self:center !important; margin:0 auto !important; font-size:12px !important; color:#808080 !important; }
  html[data-theme] .provider-status-list { display:flex !important; flex-direction:column !important; gap:0 !important; border:0 !important; background:transparent !important; padding:0 !important; }
  html[data-theme] .provider-status-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; padding:11px 0 !important; border-bottom:1px solid #242424 !important; }
  html[data-theme] .provider-status-row:last-child { border-bottom:0 !important; }
  html[data-theme] .provider-status-name { display:inline-flex !important; align-items:center !important; gap:9px !important; font-size:13px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] .provider-status-meta { font-family:var(--sans) !important; font-size:12px !important; color:#808080 !important; }
  html[data-theme] .provider-status-empty { font-family:var(--sans) !important; font-size:12.5px !important; color:#808080 !important; padding:2px 0 !important; border:0 !important; background:transparent !important; }

  /* Settings */
  html[data-theme] .settings-page { max-width:none !important; gap:0 !important; }
  html[data-theme] .settings-card { padding:24px 26px 22px !important; gap:0 !important; }
  html[data-theme] .modal-head { border-bottom:1px solid #242424 !important; padding:0 0 16px !important; align-items:flex-start !important; }
  html[data-theme] .modal-head .card-title { font-size:19px !important; }
  html[data-theme] .close-btn {
    width:32px !important; height:32px !important; border:1px solid #363636 !important; border-radius:0 !important;
    background:#0f0f0f !important; color:#aaaaaa !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; font-size:18px !important; line-height:1 !important; flex:0 0 32px !important;
  }
  html[data-theme] .close-btn:hover { border-color:#505050 !important; background:#202020 !important; color:#f5f5f5 !important; }
  html[data-theme] .tab-bar {
    width:100% !important; max-width:none !important; display:flex !important; gap:26px !important; padding:0 !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #242424 !important; border-radius:0 !important; align-self:stretch !important;
  }
  html[data-theme] .tab-btn {
    position:relative !important; min-height:44px !important; padding:12px 2px !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; color:#808080 !important; box-shadow:none !important;
    font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .tab-btn:hover { background:transparent !important; color:#aaaaaa !important; }
  html[data-theme] .tab-btn.active { background:transparent !important; color:#f5f5f5 !important; box-shadow:none !important; }
  html[data-theme] .tab-btn.active::after { content:""; position:absolute; left:0; right:0; bottom:-1px; height:2px; background:#f2f2f2; }
  html[data-theme] .tab-pane.active { display:flex !important; flex-direction:column !important; gap:0 !important; }
  html[data-theme] .settings-section {
    display:flex !important; flex-direction:column !important; gap:14px !important;
    padding:22px 0 !important; border-bottom:1px solid #242424 !important;
  }
  html[data-theme] .settings-section:last-child { border-bottom:0 !important; padding-bottom:2px !important; }
  html[data-theme] .section-heading { display:flex !important; flex-direction:column !important; gap:3px !important; }
  html[data-theme] .section-title { font-size:14.5px !important; font-weight:600 !important; letter-spacing:-.01em !important; color:#f5f5f5 !important; }
  html[data-theme] .section-desc { font-size:12px !important; line-height:1.55 !important; color:#808080 !important; max-width:72ch; }
  html[data-theme] .provider-grid { display:grid !important; grid-template-columns:220px minmax(0,1fr) !important; gap:16px !important; align-items:start !important; }
  html[data-theme] .provider-grid .field { display:flex !important; flex-direction:column !important; gap:8px !important; min-width:0; }
  html[data-theme] .provider-grid .field > .label { display:flex !important; align-items:center !important; min-height:24px !important; margin:0 !important; }
  html[data-theme] .provider-grid .provider-select-trigger,
  html[data-theme] .provider-grid .input-wrap.has-actions .input { height:44px !important; min-height:44px !important; box-sizing:border-box !important; }
  html[data-theme] .provider-grid .provider-select-trigger { padding-top:0 !important; padding-bottom:0 !important; }
  html[data-theme] .provider-grid .input-wrap.has-actions { height:44px !important; }
  html[data-theme] .provider-grid .input-wrap.has-actions .input { padding-right:128px !important; }
  html[data-theme] .gemini-plan-row { display:flex !important; align-items:flex-end !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .gemini-plan-row[hidden] { display:none !important; }
  html[data-theme] .gemini-plan-row .field { min-width:180px !important; }
  html[data-theme] .gemini-plan-row .hint-small { flex:1 1 260px; padding-bottom:12px; }
  html[data-theme] .verify-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .verify-row .hint-small { flex:1 1 220px; }
  html[data-theme] .sec-badge {
    display:inline-flex !important; align-items:center !important; background:#141414 !important; color:#959595 !important;
    border:1px solid #363636 !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:9px !important; line-height:12px !important;
    font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; white-space:nowrap;
  }
  html[data-theme] .sec-badge.is-encrypted {
    background:#0f2418 !important; color:#4ade80 !important; border-color:#1f5133 !important;
  }
  html[data-theme] .update-version-chip {
    appearance:none; -webkit-appearance:none; cursor:pointer !important; font-family:var(--sans) !important;
  }
  html[data-theme] .update-version-chip:hover { color:#d0d0d0 !important; border-color:#555555 !important; }
  html[data-theme] .update-version-chip:focus-visible { outline:2px solid #f5c542 !important; outline-offset:2px; }
  html[data-theme] .update-version-chip.is-progress {
    color:#f5c542 !important; border-color:rgba(245,197,66,.45) !important;
    background:rgba(245,197,66,.08) !important;
  }
  html[data-theme] .model-manager-panel {
    background:#0f0f0f !important; border:1px solid #2a2a2a !important; border-radius:0 !important;
    padding:16px !important; gap:12px !important; display:flex !important; flex-direction:column !important;
  }
  html[data-theme] .model-manager-heading { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-controls { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-hint { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#808080 !important; white-space:normal !important; overflow-wrap:anywhere !important; min-width:0 !important; }
  html[data-theme] .model-filter-row {
    display:flex !important; width:max-content !important; gap:4px !important; padding:0 !important; margin:0 !important;
    background:transparent !important; border:0 !important; border-radius:0 !important;
  }
  html[data-theme] .model-filter {
    min-width:0 !important; min-height:28px !important; padding:4px 12px !important; border:1px solid transparent !important; border-radius:0 !important;
    background:transparent !important; color:#959595 !important; font-family:var(--sans) !important;
    font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; cursor:pointer !important;
  }
  html[data-theme] .model-filter:hover { color:#f5f5f5 !important; background:#1c1c1c !important; }
  html[data-theme] .model-filter.active { background:#282828 !important; border-color:#484848 !important; color:#f5f5f5 !important; }
  html[data-theme] .model-list {
    display:flex !important; flex-direction:column !important; gap:5px !important; max-height:236px !important;
    overflow-y:auto !important; padding:1px 4px 1px 0 !important; grid-template-columns:none !important;
  }
  html[data-theme] .model-list-wrap::before {
    background:linear-gradient(to bottom, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%) !important;
  }
  html[data-theme] .model-list-wrap::after {
    background:linear-gradient(to top, rgba(0,0,0,.5) 0%, rgba(0,0,0,.26) 50%, rgba(0,0,0,0) 100%) !important;
  }
  html[data-theme] .model-opt.dragging { opacity:.45 !important; }
  html[data-theme] .model-opt.drag-over { outline:2px dashed #f5f5f5 !important; outline-offset:-2px; }
  html[data-theme] .model-opt, html[data-theme] .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; gap:11px !important;
    background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important;
    min-height:48px !important; padding:8px 12px !important; cursor:pointer !important; text-align:left !important; flex:0 0 auto !important;
    box-shadow:none !important;
  }
  html[data-theme] .model-opt:hover { background:#1a1a1a !important; border-color:#484848 !important; transform:none !important; }
  html[data-theme] .model-opt.selected { background:rgba(220,220,220,.07) !important; border-color:rgba(220,220,220,.5) !important; box-shadow:none !important; }
  html[data-theme] .model-opt .model-order-num { background:transparent !important; color:#808080 !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:10px !important; min-width:18px !important; }
  html[data-theme] .model-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .model-opt .model-name { font-family:var(--mono) !important; font-size:12.5px !important; font-weight:500 !important; color:#f5f5f5 !important; }
  html[data-theme] .model-opt .model-meta { display:flex !important; align-items:center !important; gap:5px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag { background:#1d1d1d !important; border:0 !important; color:#9a9a9a !important; border-radius:5px !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:2px 7px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag.tag-vision { color:#e8e8e8 !important; background:#262626 !important; border:0 !important; }
  html[data-theme] .model-opt .model-tier { border-radius:5px !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:2px 7px !important; margin:0 !important; border:0 !important; background:#1d1d1d !important; }
  html[data-theme] .model-opt .model-tier.tier-free { color:#d2d2d2 !important; background:#1e1e1e !important; border:0 !important; }
  html[data-theme] .model-opt .model-tier.tier-paid { color:#f2f2f2 !important; background:#2a2a2a !important; border:0 !important; }
  html[data-theme] .model-selected-badge { background:#2a2a2a !important; color:#ededed !important; border:0 !important; border-radius:5px !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; font-weight:500 !important; }
  html[data-theme] .model-opt:not(.selected) .model-selected-badge { display:none !important; }
  html[data-theme] .model-note.model-empty { background:#101010 !important; border:0 !important; border-radius:8px !important; font-family:var(--sans) !important; font-size:12px !important; padding:14px !important; text-align:center; }
  html[data-theme] .model-opt.tier-free .model-name { color:#6bd586 !important; }
  html[data-theme] .model-opt.tier-paid .model-name { color:#7f7f7f !important; }
  html[data-theme] .model-opt.tier-paid { background:#070707 !important; border-color:#1f1f1f !important; opacity:.82 !important; }
  html[data-theme] .model-opt.tier-paid.is-available { opacity:1 !important; }
  html[data-theme] .model-available-check { accent-color:#6bd586 !important; }
  html[data-theme] .model-opt.tier-paid .model-available-check { accent-color:#5a5a5a !important; }
  html[data-theme] .ascii-fps-option { background:#0f0f0f !important; border:1px solid #2a2a2a !important; color:#f5f5f5 !important; border-radius:0 !important; }
  html[data-theme] .toggle-input-row.ascii-reactivity-row { align-self:stretch !important; width:100% !important; justify-content:space-between !important; }
  html[data-theme] .ascii-fps-option:hover { border-color:#484848 !important; background:#1a1a1a !important; }
  html[data-theme] .ascii-fps-option.active { border-color:#f2f2f2 !important; background:#1e1e1e !important; color:#ffffff !important; }
  html[data-theme] .ascii-custom-fps .input { min-height:38px !important; height:38px !important; }
  html[data-theme] .cap-action-field { max-width:340px; }
  html[data-theme] .usage-panel {
    background:#0f0f0f !important; border:1px solid #2a2a2a !important; border-radius:0 !important; padding:18px !important;
    display:flex !important; flex-direction:column !important; gap:16px !important;
  }
  html[data-theme] .usage-panel-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-title { font-size:13.5px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .usage-panel-sub { font-size:11.5px !important; color:#808080 !important; margin-top:3px !important; }
  html[data-theme] .usage-panel-actions { display:flex !important; gap:6px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-actions .btn-pill { min-height:30px !important; padding:5px 11px !important; font-size:11.5px !important; }
  html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(4,minmax(0,1fr)) !important; }
  html[data-theme] .usage-panel .usage-stat { padding:0 18px !important; border-right:1px solid #2a2a2a !important; }
  html[data-theme] .usage-panel .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-panel .usage-stat:last-child { padding-right:0 !important; border-right:0 !important; }
  html[data-theme] .usage-panel .usage-val { font-size:20px !important; margin-top:8px !important; }
  html[data-theme] .usage-panel .usage-lbl { font-size:11.5px !important; color:#959595 !important; }
  html[data-theme] .cap-progress { display:flex !important; flex-direction:column !important; gap:6px !important; }
  html[data-theme] .cap-progress-labels { display:flex !important; justify-content:space-between !important; gap:12px !important; font-size:11.5px !important; color:#808080 !important; }
  html[data-theme] .cap-bar-track { width:100% !important; height:4px !important; border-radius:0 !important; background:#2a2a2a !important; overflow:hidden !important; border:0 !important; }
  html[data-theme] .cap-bar-fill { height:100% !important; width:0%; border-radius:0 !important; background:#e0e0e0 !important; transition:width .35s ease !important; }
  html[data-theme] .toggle-input-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:18px !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important; align-self:end !important;
    cursor:pointer !important; user-select:none !important; -webkit-user-select:none !important;
  }
  html[data-theme] .toggle-input-row b { display:block !important; font-size:13px !important; font-weight:500 !important; color:#f5f5f5 !important; margin-bottom:3px !important; }
  html[data-theme] .toggle-input-row .model-note { margin:0 !important; max-width:46ch; }
  html[data-theme] .toggle-input-row > input[type="checkbox"] { width:20px !important; height:20px !important; flex:0 0 20px !important; }
  html[data-theme] .toggle-input-row:hover > input[type="checkbox"] { border-color:#f5f5f5 !important; }
  html[data-theme] .modal-footer {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important;
    padding-top:18px !important; margin-top:0 !important; border-top:0 !important;
  }
  html[data-theme] .modal-footer-actions { display:flex !important; gap:8px !important; margin-left:auto !important; }
  html[data-theme] #settings-toast { flex:1 1 120px; }

  /* Storage & reset tab */
  html[data-theme] .storage-panel { display:flex !important; flex-direction:column !important; gap:18px !important; padding:24px 0 4px !important; }
  html[data-theme] .storage-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important; }
  html[data-theme] .storage-label { font-size:12px !important; font-weight:500 !important; color:#808080 !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .storage-total { font-family:var(--sans) !important; font-size:13.5px !important; color:#aaaaaa !important; letter-spacing:0 !important; text-transform:none !important; margin-top:5px !important; }
  html[data-theme] .storage-total b { font-family:var(--sans) !important; font-size:30px !important; font-weight:600 !important; letter-spacing:-.03em !important; color:#f5f5f5 !important; margin-right:4px !important; text-transform:none !important; }
  html[data-theme] .storage-sub { font-size:12px !important; color:#808080 !important; margin-top:4px !important; }
  html[data-theme] .storage-details { border:1px solid #2a2a2a !important; background:#0f0f0f !important; }
  html[data-theme] .storage-details summary {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important;
    padding:12px 14px !important; cursor:pointer !important; list-style:none !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; color:#aaaaaa !important; user-select:none;
  }
  html[data-theme] .storage-details summary::-webkit-details-marker { display:none !important; }
  html[data-theme] .storage-details summary::after { content:"+"; font-family:var(--mono) !important; font-size:15px !important; color:#808080 !important; line-height:1; }
  html[data-theme] .storage-details[open] summary::after { content:"−"; }
  html[data-theme] .storage-details summary:hover { color:#f5f5f5 !important; }
  html[data-theme] .storage-details-body { display:flex !important; flex-direction:column !important; gap:7px !important; padding:12px 14px 14px !important; border-top:1px solid #242424 !important; }
  html[data-theme] .storage-section-label { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#808080 !important; margin:4px 0 0 !important; }
  html[data-theme] .storage-list { display:flex !important; flex-direction:column !important; border:0 !important; background:transparent !important; }
  html[data-theme] .storage-item {
    display:grid !important; grid-template-columns:minmax(0,1fr) auto !important; gap:12px !important; align-items:center !important;
    padding:7px 0 !important; border-bottom:1px solid #1e1e1e !important; background:transparent !important;
  }
  html[data-theme] .storage-item:last-child { border-bottom:0 !important; }
  html[data-theme] .storage-item.is-kept { background:transparent !important; }
  html[data-theme] .storage-item-label { font-size:12.5px !important; font-weight:400 !important; color:#e6e6e6 !important; display:block !important; }
  html[data-theme] .storage-item-detail { font-size:11.5px !important; color:#808080 !important; line-height:1.45 !important; margin-top:1px !important; }
  html[data-theme] .storage-item-size { font-family:var(--mono) !important; font-size:11.5px !important; color:#aaaaaa !important; text-align:right !important; white-space:nowrap !important; }
  html[data-theme] .storage-item.is-kept .storage-item-size { color:#808080 !important; }
  html[data-theme] .storage-tag { display:none !important; }
  html[data-theme] .maint-section-label { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#808080 !important; margin:4px 0 -6px !important; }
  html[data-theme] .maint-card {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:22px !important; flex-wrap:wrap !important;
    padding:16px 0 !important; border:0 !important; border-top:1px solid #242424 !important; background:transparent !important;
  }
  html[data-theme] .maint-card.is-danger { border-top-color:rgba(200,200,200,.22) !important; background:transparent !important; }
  html[data-theme] .maint-copy { flex:1 1 320px !important; min-width:0 !important; }
  html[data-theme] .maint-title { font-size:13.5px !important; font-weight:600 !important; color:#f5f5f5 !important; display:block !important; }
  html[data-theme] .maint-title i { display:none !important; }
  html[data-theme] .maint-card.is-danger .maint-title { color:#dcdcdc !important; }
  html[data-theme] .maint-desc { font-size:12px !important; line-height:1.55 !important; color:#808080 !important; margin-top:3px !important; max-width:68ch !important; }
  html[data-theme] .maint-card .btn-pill { border-radius:0 !important; padding:8px 14px !important; font-size:12.5px !important; min-height:36px !important; margin:0 !important; white-space:nowrap !important; }
  html[data-theme] .maint-action { display:flex !important; align-items:center !important; justify-content:flex-end !important; gap:10px !important; flex-wrap:wrap !important; flex:0 0 auto !important; }
  html[data-theme] .maint-action-note { font-family:var(--mono) !important; font-size:11.5px !important; color:#8a8a8a !important; white-space:nowrap !important; }
  html[data-theme] .btn-pill.btn-danger-outline { background:transparent !important; color:#c8c8c8 !important; border:1px solid rgba(200,200,200,.4) !important; }
  html[data-theme] .btn-pill.btn-danger-outline:hover { background:rgba(200,200,200,.07) !important; border-color:#c8c8c8 !important; color:#dcdcdc !important; }
  html[data-theme] .btn-pill.btn-uninstall { background:#0f0f0f !important; color:#ff6b6b !important; border:1px solid #e5484d !important; }
  html[data-theme] .btn-pill.btn-uninstall:hover { background:rgba(229,72,77,.14) !important; border-color:#ff6b6b !important; color:#ff8a8a !important; }
  html[data-theme] .btn-pill.btn-uninstall:focus-visible { outline:2px solid #e5484d !important; outline-offset:2px !important; }
  html[data-theme] .btn-pill.btn-solid-danger { background:#c8c8c8 !important; color:#080808 !important; border:1px solid #c8c8c8 !important; font-weight:600 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:hover { background:#dcdcdc !important; border-color:#dcdcdc !important; color:#080808 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:disabled, html[data-theme] .btn-solid-danger[disabled] {
    opacity:1 !important; cursor:not-allowed !important;
    background:#1c1c1c !important; color:#8a8a8a !important; border:1px solid #3a3a3a !important; font-weight:500 !important;
  }
  html[data-theme] .btn-pill.btn-uninstall-confirm { background:#0f0f0f !important; color:#ff6b6b !important; border:1px solid #e5484d !important; font-weight:600 !important; }
  html[data-theme] .btn-pill.btn-uninstall-confirm:hover:not(:disabled) { background:rgba(229,72,77,.14) !important; border-color:#ff6b6b !important; color:#ff8a8a !important; }
  html[data-theme] .btn-pill.btn-uninstall-confirm:focus-visible { outline:2px solid #e5484d !important; outline-offset:2px !important; }
  html[data-theme] .btn-pill.btn-uninstall-confirm:disabled {
    opacity:.6 !important; cursor:not-allowed !important; background:#1c1c1c !important;
    color:#8a8a8a !important; border:1px solid #3a3a3a !important; font-weight:500 !important;
  }

  /* Activity, colour lab and launch overlays */
  html[data-theme] .activity-modal, html[data-theme] .ai-launch-backdrop {
    background:rgba(4,4,4,.76) !important; backdrop-filter:blur(6px) !important; -webkit-backdrop-filter:blur(6px) !important;
  }
  html[data-theme] .activity-dialog, html[data-theme] .ai-launch-dialog {
    background:#0a0a0a !important; color:#f5f5f5 !important; border:1px solid #404040 !important; border-radius:0 !important;
    box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:22px !important;
  }
  html[data-theme] .activity-detail-list { font-family:var(--mono) !important; font-size:11px !important; line-height:1.65 !important; color:#aaaaaa !important; }
  html[data-theme] .activity-row { flex-wrap:wrap !important; overflow:visible !important; align-items:stretch !important; }
  html[data-theme] .activity-card { border-radius:0 !important; border:1px solid #2a2a2a !important; background:rgba(16,16,16,.78) !important; color:#f5f5f5 !important; padding:11px 12px !important; }
  html[data-theme] .activity-card:hover { border-color:#f5f5f5 !important; }
  html[data-theme] .activity-card-open span { color:#f5f5f5 !important; }
  html[data-theme] .activity-card-open .activity-bookwork-preview { font-family:var(--sans) !important; font-size:10.5px !important; color:#8a8a8a !important; }
  html[data-theme] .activity-queue-card { flex:1 1 380px !important; min-width:min(380px,100%) !important; max-width:640px !important; white-space:normal !important; cursor:default !important; }
  html[data-theme] .activity-queue-card:hover { transform:none !important; }
  html[data-theme] .activity-queue-title { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .activity-queue-sub, html[data-theme] .activity-profile-meta, html[data-theme] .activity-profile-bookwork { font-family:var(--sans) !important; font-size:11px !important; color:#8a8a8a !important; }
  html[data-theme] .activity-profile-row { border:1px solid #2a2a2a !important; background:rgba(8,8,8,.72) !important; }
  html[data-theme] .activity-profile-open { font-family:var(--sans) !important; font-size:12px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .activity-download-btn { border:1px solid #3a3a3a !important; background:#141414 !important; color:#f5f5f5 !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; font-weight:600 !important; padding:6px 8px !important; cursor:pointer !important; }
  html[data-theme] .activity-download-btn:hover { border-color:#f5f5f5 !important; background:#222 !important; }
  html[data-theme] .activity-download-btn:disabled { opacity:.55 !important; cursor:default !important; }
  html[data-theme] .activity-modal-section { border-color:#242424 !important; }
  html[data-theme] .activity-modal-profile { font-family:var(--sans) !important; font-size:13px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .activity-modal-meta { font-family:var(--sans) !important; font-size:11.5px !important; color:#8a8a8a !important; }
  html[data-theme] .activity-modal-label { font-family:var(--sans) !important; font-size:10px !important; font-weight:600 !important; letter-spacing:.08em !important; text-transform:uppercase !important; color:#808080 !important; }
  html[data-theme] .activity-modal-code { color:#f5f5f5 !important; }
  html[data-theme] .activity-modal-answer { color:#aaaaaa !important; }
  html[data-theme] .activity-modal-logs { font-family:var(--mono) !important; font-size:11px !important; line-height:1.65 !important; color:#aaaaaa !important; }
  html[data-theme] .ai-launch-card {
    background:#0a0a0a !important; color:#f5f5f5 !important; border:1px solid #404040 !important;
    border-radius:0 !important; box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:24px !important;
  }
  html[data-theme] .ai-orb-ring { background:conic-gradient(from 0deg, #f5f5f5, #5a5a5a, #f5f5f5) !important; }
  html[data-theme] .ai-wave span { background:#f5f5f5 !important; }
  html[data-theme] .ai-launch-skeleton { width:100%; display:flex; flex-direction:column; gap:7px; }

  /* Profile queue + GitHub updates */
  html[data-theme] .queue-card { padding:24px !important; display:flex !important; flex-direction:column !important; gap:16px !important; }
  html[data-theme] .queue-card .card-head { margin-bottom:0 !important; align-items:flex-start !important; gap:12px !important; }
  html[data-theme] .queue-add-row { display:flex !important; align-items:stretch !important; gap:10px !important; flex-wrap:wrap !important; }
  html[data-theme] .queue-add-row .ts-select-wrap { flex:1 1 220px !important; min-width:0 !important; }
  html[data-theme] .queue-add-row select { flex:none !important; width:100% !important; min-width:0 !important; }
  html[data-theme] .queue-add-row .btn-pill { border-radius:0 !important; min-height:38px !important; }
  html[data-theme] .queue-list { display:flex !important; flex-direction:column !important; gap:8px !important; }
  html[data-theme] .queue-empty { padding:16px !important; border:1px dashed #2e2e2e !important; color:#8a8a8a !important; font-family:var(--sans) !important; font-size:12.5px !important; line-height:1.55 !important; }
  html[data-theme] .queue-item { display:flex !important; align-items:center !important; gap:12px !important; padding:10px 12px !important; border:1px solid #2a2a2a !important; background:rgba(16,16,16,.78) !important; border-radius:0 !important; }
  html[data-theme] .queue-item.is-incomplete { border-color:#5c4d27 !important; }
  html[data-theme] .queue-order { font-family:var(--mono) !important; font-size:11px !important; color:#8a8a8a !important; flex:0 0 24px !important; }
  html[data-theme] .queue-copy { flex:1 1 auto !important; min-width:0 !important; display:flex !important; flex-direction:column !important; gap:2px !important; }
  html[data-theme] .queue-name { font-family:var(--sans) !important; font-size:13px !important; font-weight:600 !important; color:#f5f5f5 !important; overflow:hidden !important; text-overflow:ellipsis !important; white-space:nowrap !important; }
  html[data-theme] .queue-meta { font-family:var(--sans) !important; font-size:11.5px !important; color:#8a8a8a !important; overflow:hidden !important; text-overflow:ellipsis !important; white-space:nowrap !important; }
  html[data-theme] .queue-item.is-incomplete .queue-meta { color:#d0b07a !important; white-space:normal !important; }
  html[data-theme] .queue-item-actions { display:flex !important; align-items:center !important; gap:6px !important; flex:0 0 auto !important; }
  html[data-theme] .queue-item-actions .btn-pill { min-height:30px !important; padding:5px 9px !important; font-size:11px !important; border-radius:0 !important; margin:0 !important; }
  html[data-theme] .queue-foot { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important; padding-top:14px !important; border-top:1px solid #242424 !important; }
  html[data-theme] .queue-enable-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex:1 1 320px !important; min-width:0 !important; cursor:pointer !important; font-family:var(--sans) !important; font-size:12.5px !important; color:#f5f5f5 !important; }
  html[data-theme] .queue-enable-row b { display:block !important; font-size:13px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .queue-enable-row.is-busy { cursor:default !important; }
  html[data-theme] .queue-enable-row .switch { margin-left:auto !important; }
  html[data-theme] .queue-actions { display:flex !important; align-items:center !important; justify-content:flex-end !important; gap:10px !important; flex-wrap:wrap !important; }
  html[data-theme] .queue-actions .btn-pill { border-radius:0 !important; min-height:36px !important; margin:0 !important; }
  html[data-theme] #queue-message { font-family:var(--sans) !important; font-size:11.5px !important; color:#9a9a9a !important; }
  html[data-theme] #queue-message.err { color:#f0b7b7 !important; }
  html[data-theme] #queue-count { font-family:var(--mono) !important; font-size:11px !important; color:#8a8a8a !important; white-space:nowrap !important; }
  html[data-theme] .maint-card.update-card {
    flex-direction:column !important; align-items:stretch !important; justify-content:flex-start !important; gap:14px !important;
  }
  html[data-theme] .update-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important; width:100% !important; }
  html[data-theme] .update-head .maint-copy { flex:1 1 340px !important; display:flex !important; flex-direction:column !important; gap:8px !important; }
  html[data-theme] .update-card .maint-title { display:flex !important; align-items:center !important; gap:10px !important; flex-wrap:wrap !important; }
  html[data-theme] .update-status-text { font-family:var(--sans) !important; font-size:12.5px !important; line-height:1.5 !important; color:#dcdcdc !important; }
  html[data-theme] .update-status-text.is-available { color:#ffffff !important; font-weight:600 !important; }
  html[data-theme] .update-status-text.is-error { color:#e6b3b3 !important; }
  html[data-theme] .update-toggle-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important;
    width:100% !important; max-width:none !important; box-sizing:border-box !important;
    padding:12px 14px !important; border:1px solid #2a2a2a !important; border-radius:0 !important; background:rgba(16,16,16,.72) !important;
    cursor:pointer !important; user-select:none !important; -webkit-user-select:none !important;
    font-family:var(--sans) !important; font-size:12.5px !important; color:#f5f5f5 !important;
  }
  html[data-theme] .update-toggle-row:hover { border-color:#484848 !important; background:rgba(22,22,22,.86) !important; }
  html[data-theme] .update-toggle-row b { display:block !important; font-size:12.5px !important; font-weight:600 !important; color:#f5f5f5 !important; margin-bottom:3px !important; }
  html[data-theme] .update-toggle-row .model-note { display:block !important; font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#8a8a8a !important; }
  html[data-theme] .update-toggle-row input { width:20px !important; height:20px !important; min-width:20px !important; flex:0 0 20px !important; margin:0 !important; }
  html[data-theme] .update-message { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#8f8f8f !important; min-height:1.5em !important; }
  html[data-theme] .update-message.is-error { color:#e6b3b3 !important; }
  html[data-theme] .update-actions { display:flex !important; flex-direction:row !important; align-items:center !important; justify-content:flex-end !important; gap:8px !important; flex-wrap:wrap !important; flex:0 0 auto !important; }
  html[data-theme] .update-actions .btn-pill { border-radius:0 !important; margin:0 !important; white-space:nowrap !important; }
  html[data-theme] #btn-check-update {
    border:1px solid #f5c542 !important; color:#ffe27a !important; background:transparent !important; border-radius:0 !important;
  }
  html[data-theme] #btn-check-update:hover:not([disabled]) { border-color:#ffe27a !important; color:#ffe27a !important; background:rgba(245,197,66,.08) !important; }
  html[data-theme] #btn-check-update:focus-visible { outline:2px solid #f5c542 !important; outline-offset:2px !important; }
  html[data-theme] #btn-check-update[disabled] { border-color:rgba(245,197,66,.45) !important; color:rgba(255,226,122,.6) !important; opacity:1 !important; }

  /* Scrollbars */
  html[data-theme] * { scrollbar-width:thin; scrollbar-color:#404040 transparent; }
  html[data-theme] ::-webkit-scrollbar { width:10px; height:10px; }
  html[data-theme] ::-webkit-scrollbar-track { background:transparent; }
  html[data-theme] ::-webkit-scrollbar-thumb { background:#323232; border:2px solid #050505; }
  html[data-theme] ::-webkit-scrollbar-thumb:hover { background:#484848; }

  /* Setup wizard (680 x 448 frame, shrinks to fit smaller windows) */
  html[data-theme] .setup-backdrop, html[data-theme] .maint-backdrop {
    position:fixed; inset:0; z-index:2147483646; display:none; align-items:center; justify-content:center; padding:16px;
    background:rgba(4,4,4,.86); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px);
  }
  html[data-theme] .setup-backdrop.open, html[data-theme] .maint-backdrop.open { display:flex; }
  html[data-theme] .setup-window {
    position:relative; width:680px; height:448px; max-width:100%; max-height:100%; flex:0 0 auto;
    display:flex; flex-direction:column; box-sizing:border-box; overflow:hidden; border-radius:0; text-align:left;
    background-color:rgba(9,9,9,.86); background-image:none; background-repeat:no-repeat;
    border:1px solid #363636; box-shadow:0 34px 90px rgba(0,0,0,.82);
    color:#f5f5f5; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .setup-window *, html[data-theme] .maint-dialog * { box-sizing:border-box; }
  html[data-theme] .setup-window.changelog-window {
    width:470px; height:auto; max-height:min(540px, calc(100vh - 32px)); border-radius:0;
    box-shadow:0 34px 90px rgba(0,0,0,.82), 0 0 0 1px rgba(255,255,255,.04);
  }
  html[data-theme] .changelog-window .setup-head { border-bottom:1px solid #1e1e1e; padding:13px 16px 11px; }
  html[data-theme] .changelog-window .close-btn { flex:0 0 auto; }
  html[data-theme] .changelog-body {
    flex:1 1 auto; min-height:0; overflow-y:auto; padding:16px 18px 10px;
    display:flex; flex-direction:column; gap:12px;
  }
  html[data-theme] .changelog-body::-webkit-scrollbar { width:6px; }
  html[data-theme] .changelog-body::-webkit-scrollbar-thumb { background:#343434; border:0; }
  html[data-theme] .changelog-version {
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
    font-size:11px; letter-spacing:.04em; text-transform:uppercase; color:#808080;
  }
  html[data-theme] .changelog-version-row { display:flex; align-items:center; gap:10px; }
  html[data-theme] .changelog-version-label {
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
    font-size:11px; letter-spacing:.04em; text-transform:uppercase; color:#808080;
  }
  html[data-theme] .ts-select-wrap.changelog-version-wrap { flex:0 0 auto; width:auto; min-width:136px; }
  html[data-theme] .ts-select-wrap.changelog-version-wrap > select.changelog-version-select {
    appearance:none; -webkit-appearance:none; width:100%; margin:0; min-height:28px !important;
    padding:4px 30px 4px 9px !important; border:1px solid #363636 !important; border-radius:0 !important;
    background:#0a0a0a !important; color:#d0d0d0 !important; cursor:pointer;
    font-family:var(--mono) !important; font-size:11px !important; line-height:1.5 !important;
    letter-spacing:0 !important; box-shadow:none !important;
  }
  html[data-theme] .ts-select-wrap.changelog-version-wrap > select.changelog-version-select:hover { color:#f5f5f5 !important; border-color:#484848 !important; }
  html[data-theme] .ts-select-wrap.changelog-version-wrap > select.changelog-version-select:focus-visible { outline:2px solid #f5f5f5 !important; outline-offset:2px !important; box-shadow:none !important; background:#0a0a0a !important; }
  html[data-theme] .ts-select-wrap.changelog-version-wrap > .ts-select-chevron { right:10px; width:14px; height:8px; color:#808080; }
  html[data-theme] .ts-select-wrap.changelog-version-wrap:hover > .ts-select-chevron,
  html[data-theme] .ts-select-wrap.changelog-version-wrap:focus-within > .ts-select-chevron { color:#f5f5f5; }
  html[data-theme] .changelog-title {
    margin:0; font-size:19px; font-weight:600; letter-spacing:-.025em; line-height:1.2; color:#f5f5f5;
  }
  html[data-theme] .changelog-notes { list-style:none; margin:0; padding:0; display:flex; flex-direction:column; gap:9px; }
  html[data-theme] .changelog-notes li {
    position:relative; padding-left:16px; margin:0; color:#d0d0d0;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
    font-size:12.5px; line-height:1.5; text-transform:none; letter-spacing:0;
  }
  html[data-theme] .changelog-notes li::before {
    content:""; position:absolute; left:2px; top:7px; width:5px; height:5px; border-radius:50%; background:#8a8a8a;
  }
  html[data-theme] .changelog-foot {
    flex:0 0 auto; display:flex; align-items:center; justify-content:flex-end; gap:8px;
    padding:11px 18px 13px; border-top:1px solid #1e1e1e;
  }
  html[data-theme] .changelog-foot .btn-pill { min-width:92px; border-radius:0 !important; margin:0 !important; }
  html[data-theme] .setup-head {
    display:flex; align-items:center; justify-content:space-between; gap:12px; padding:11px 20px 10px;
    border-bottom:1px solid #1e1e1e; background:transparent; flex:0 0 auto;
  }
  html[data-theme] .setup-brand { display:flex; align-items:center; gap:10px; min-width:0; }
  html[data-theme] .setup-brand-tile {
    width:28px; height:28px; flex:0 0 28px; border:1px solid #3a3a3a; background:#141414;
    display:inline-flex; align-items:center; justify-content:center;
  }
  html[data-theme] .setup-brand-tile .icon-mask { width:14px; height:14px; --icon-color:#f2f2f2; }
  html[data-theme] .setup-kicker {
    font-family:var(--sans) !important; font-size:10.5px !important; font-weight:400 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#808080 !important; line-height:1.2; margin:0;
  }
  html[data-theme] .setup-brand-name { font-size:13.5px; font-weight:600; letter-spacing:-.01em; margin-top:1px; color:#f5f5f5; }
  html[data-theme] .setup-step-count { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#808080 !important; white-space:nowrap; }
  html[data-theme] .setup-step-count b { color:#d6d6d6; font-weight:500; }
  html[data-theme] .setup-pips {
    display:flex; align-items:center; gap:4px; height:18px; padding:0 20px; border-bottom:1px solid #1e1e1e;
    background:transparent; flex:0 0 auto; overflow:hidden;
  }
  html[data-theme] .setup-pip {
    flex:1 1 0; display:flex; align-items:center; gap:0; padding:0; min-width:0; border:0; background:transparent; box-shadow:none; cursor:default;
    font-size:0 !important; line-height:0 !important; color:transparent !important; letter-spacing:0 !important; text-transform:none !important; overflow:hidden;
  }
  html[data-theme] .setup-pip i { width:100%; height:3px; flex:1 1 auto; background:#303030; display:block; }
  html[data-theme] .setup-pip.done i { background:#ffffff; }
  html[data-theme] .setup-pip.active i { background:#f2f2f2; box-shadow:none; }
  html[data-theme] .setup-body { flex:1 1 auto; min-height:0; overflow-y:auto; padding:12px 20px 8px; }
  html[data-theme] .setup-body::-webkit-scrollbar { width:6px; }
  html[data-theme] .setup-body::-webkit-scrollbar-thumb { background:#343434; border:0; }
  html[data-theme] .setup-step { display:none; flex-direction:column; gap:10px; }
  html[data-theme] .setup-step.active { display:flex; }
  html[data-theme] .setup-title { margin:0; font-size:20px; font-weight:600; letter-spacing:-.03em; line-height:1.15; color:#f5f5f5; }
  html[data-theme] .setup-lede { margin:0; font-size:12px; line-height:1.5; color:#aaaaaa; }
  html[data-theme] .setup-note { margin:0; font-size:11px; line-height:1.5; color:#808080; }
  html[data-theme] .setup-stack { display:flex; flex-direction:column; gap:10px; min-width:0; }
  html[data-theme] .setup-cols { display:grid; grid-template-columns:minmax(0,1.06fr) minmax(0,.94fr); gap:14px; align-items:start; }
  html[data-theme] .setup-field { display:flex; flex-direction:column; gap:5px; min-width:0; }
  html[data-theme] .setup-field-label, html[data-theme] .setup-field > label {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#aaaaaa !important; margin:0;
  }
  html[data-theme] .setup-window select.setup-select, html[data-theme] .setup-window input.setup-input {
    width:100%; height:34px; padding:0 10px; background:#0f0f0f !important; color:#f5f5f5 !important; border:1px solid #363636 !important;
    border-radius:0 !important; font-size:12.5px !important; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif !important;
    outline:none; box-shadow:none !important; margin:0; transition:border-color .15s ease, box-shadow .15s ease;
  }
  html[data-theme] .setup-window input.setup-input::placeholder { color:#6b6b6b !important; }
  html[data-theme] .setup-window select.setup-select:focus, html[data-theme] .setup-window input.setup-input:focus { border-color:#e0e0e0 !important; box-shadow:0 0 0 3px rgba(220,220,220,.16) !important; }
  html[data-theme] .setup-layout-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  html[data-theme] .setup-layout-btn {
    display:flex; align-items:center; gap:7px; padding:7px 9px; min-height:34px; background:#0f0f0f !important;
    border:1px solid #363636 !important; color:#aaaaaa !important; font-size:12px !important; font-weight:500 !important;
    cursor:pointer; text-align:left; border-radius:0 !important; box-shadow:none !important; margin:0;
    transition:border-color .15s ease, background-color .15s ease, color .15s ease;
  }
  html[data-theme] .setup-layout-btn:hover { border-color:#505050 !important; color:#f5f5f5 !important; }
  html[data-theme] .setup-layout-btn.active { border-color:#f2f2f2 !important; color:#f5f5f5 !important; background:#141414 !important; }
  html[data-theme] .setup-layout-glyph { width:22px; height:15px; flex:0 0 22px; border:1px solid #484848; position:relative; background:#050505; }
  html[data-theme] .setup-layout-btn.active .setup-layout-glyph { border-color:#f2f2f2; }
  html[data-theme] .setup-layout-glyph::after { content:""; position:absolute; background:currentColor; }
  html[data-theme] .setup-layout-btn[data-layout="top-wide"] .setup-layout-glyph::after { left:1px; right:1px; top:1px; height:4px; }
  html[data-theme] .setup-layout-btn[data-layout="side-left"] .setup-layout-glyph::after { left:1px; top:1px; bottom:1px; width:6px; }
  html[data-theme] .setup-layout-btn[data-layout="side-right"] .setup-layout-glyph::after { right:1px; top:1px; bottom:1px; width:6px; }
  html[data-theme] .setup-layout-btn[data-layout="corner"] .setup-layout-glyph::after { right:1px; bottom:1px; width:7px; height:5px; }
  html[data-theme] .setup-hud-preview {
    display:flex; flex-direction:column; min-width:0; min-height:206px; border:1px solid #2a2a2a; background:#040404; overflow:hidden;
  }
  html[data-theme] .setup-hud-preview-head {
    display:flex; align-items:center; justify-content:space-between; gap:8px; padding:6px 9px;
    border-bottom:1px solid #1c1c1c; background:#080808; flex:0 0 auto;
  }
  html[data-theme] .setup-hud-preview-label {
    font-family:var(--mono) !important; font-size:8px !important; letter-spacing:.1em !important; text-transform:uppercase; color:#808080;
  }
  html[data-theme] .setup-hud-caption {
    font-family:var(--sans) !important; font-size:10.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    color:#f5f5f5; text-transform:none; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  html[data-theme] .setup-hud-stage {
    position:relative; flex:1 1 auto; min-height:168px; overflow:hidden; background-color:#060606;
    background-image:radial-gradient(#1d1d1d 1px, transparent 1px); background-size:10px 10px;
  }
  html[data-theme] .setup-hud-card {
    position:absolute; display:flex; flex-direction:column; gap:4px; padding:6px 7px;
    border:1px solid #404040; background:#0a0a0a; color:#f5f5f5; min-width:0; overflow:hidden;
    box-shadow:0 8px 22px rgba(0,0,0,.55);
  }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-card { top:0; left:0; right:0; flex-direction:row; align-items:center; gap:7px; }
  html[data-theme] .setup-hud-preview[data-layout="side-left"] .setup-hud-card { top:0; bottom:0; left:0; width:112px; }
  html[data-theme] .setup-hud-preview[data-layout="side-right"] .setup-hud-card { top:0; bottom:0; right:0; width:112px; }
  html[data-theme] .setup-hud-preview[data-layout="corner"] .setup-hud-card { right:8px; bottom:8px; width:158px; }
  html[data-theme] .setup-hud-preview[data-layout="compact"] .setup-hud-card { left:50%; right:auto; bottom:8px; width:150px; transform:translateX(-50%); }
  html[data-theme] .setup-layout-btn[data-layout="compact"] .setup-layout-glyph::after { left:4px; right:4px; bottom:1px; height:5px; }
  html[data-theme] .setup-hud-head { display:flex; align-items:center; gap:5px; min-width:0; flex:0 1 auto; }
  html[data-theme] .setup-hud-copy { display:flex; flex-direction:column; gap:1px; min-width:0; overflow:hidden; }
  html[data-theme] .setup-hud-dot { width:6px; height:6px; flex:0 0 6px; background:#ffffff; }
  html[data-theme] .setup-hud-title {
    font-family:var(--mono) !important; font-size:7.5px !important; line-height:1.25 !important; letter-spacing:.06em !important;
    text-transform:uppercase; color:#f5f5f5; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  html[data-theme] .setup-hud-sub {
    font-family:var(--mono) !important; font-size:7px !important; line-height:1.3 !important; letter-spacing:.02em !important;
    color:#aaaaaa; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  html[data-theme] .setup-hud-bar { height:4px; flex:0 0 4px; background:#2a2a2a; overflow:hidden; }
  html[data-theme] .setup-hud-bar span { display:block; width:62%; height:100%; background:#e0e0e0; }
  html[data-theme] .setup-hud-actions { display:flex; gap:4px; min-width:0; }
  html[data-theme] .setup-hud-btn {
    flex:1 1 0; min-width:0; text-align:center; padding:2px 3px; font-family:var(--mono) !important; font-size:6.5px !important;
    line-height:1.3 !important; letter-spacing:.06em !important; text-transform:uppercase; border:1px solid; white-space:nowrap; overflow:hidden;
  }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-head { flex:0 1 auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-copy { flex-direction:row; align-items:baseline; gap:5px; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-title { flex:0 1 auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-sub { flex:0 1 auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-bar { flex:1 1 24px; min-width:18px; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-actions { flex:0 0 auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-btn { flex:0 0 auto; padding:2px 6px; }
  html[data-theme] .setup-hud-side { display:none; flex-direction:column; gap:5px; margin-top:auto; padding-top:5px; border-top:1px solid #242424; min-height:0; }
  html[data-theme] .setup-hud-preview[data-layout="side-left"] .setup-hud-side,
  html[data-theme] .setup-hud-preview[data-layout="side-right"] .setup-hud-side { display:flex; }
  html[data-theme] .setup-hud-graph { display:flex; align-items:flex-end; gap:2px; height:28px; }
  html[data-theme] .setup-hud-graph span { flex:1 1 0; background:#3a3a3a; min-height:2px; }
  html[data-theme] .setup-hud-graph span.hi { background:#f2f2f2; }
  html[data-theme] .setup-hud-session {
    font-family:var(--mono) !important; font-size:6.5px !important; line-height:1.35 !important; color:#aaaaaa;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
  }
  html[data-theme] .setup-saved-card {
    display:flex; align-items:center; justify-content:space-between; gap:10px; padding:9px 11px;
    border:1px solid #2a2a2a; background:#0a0a0a; min-width:0;
  }
  html[data-theme] .setup-saved-copy { display:flex; flex-direction:column; gap:2px; min-width:0; }
  html[data-theme] .setup-saved-name { font-size:12.5px; font-weight:600; color:#f5f5f5; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-saved-sub { font-size:11px; color:#808080; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-saved-card .btn-pill { flex:0 0 auto; min-height:30px !important; padding:5px 11px !important; font-size:11.5px !important; margin:0 !important; }
  html[data-theme] .setup-profile-form { display:flex; flex-direction:column; gap:8px; min-width:0; }
  html[data-theme] .setup-profile-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px 10px; min-width:0; }
  html[data-theme] .setup-profile-grid .setup-field { gap:4px; }
  html[data-theme] .setup-profile-grid input.setup-input { height:32px; }
  html[data-theme] .setup-field-err { font-family:var(--sans) !important; font-size:10.5px !important; line-height:1.35 !important; color:#d6d6d6; }
  html[data-theme] .setup-field-err:empty { display:none !important; }
  html[data-theme] .setup-window input.setup-input.invalid {
    border-color:#e5484d !important;
    outline:1px solid #e5484d !important;
    outline-offset:1px !important;
    box-shadow:0 0 0 2px rgba(229,72,77,.20) !important;
  }
  html[data-theme] #setup-profile-message { min-height:0; }
  html[data-theme] #setup-profile-message:empty { display:none !important; }
  html[data-theme] .setup-provider-tabs { display:flex; gap:4px; border:0; border-bottom:1px solid #242424; background:transparent; }
  html[data-theme] .setup-provider-btn {
    flex:1 1 0; display:flex; align-items:center; justify-content:center; gap:6px; padding:8px 6px 7px;
    border:0; border-bottom:2px solid transparent; background:transparent !important; color:#959595 !important;
    font-size:12px !important; font-weight:500 !important; cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0 0 -1px; white-space:nowrap;
  }
  html[data-theme] .setup-provider-btn:hover { color:#f5f5f5 !important; }
  html[data-theme] .setup-provider-btn.active { background:transparent !important; color:#f5f5f5 !important; border-bottom-color:#f2f2f2 !important; box-shadow:none !important; }
  html[data-theme] .setup-provider-btn small { font-family:var(--sans) !important; font-size:10px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#ffffff; }
  html[data-theme] .setup-tutorial {
    border:1px solid #2a2a2a; background:#0a0a0a; padding:9px 11px; display:flex; flex-direction:column; gap:6px; min-width:0;
  }
  html[data-theme] .setup-tutorial-head { display:flex; align-items:baseline; justify-content:space-between; gap:3px 8px; flex-wrap:wrap; }
  html[data-theme] .setup-tutorial-title, html[data-theme] #setup-tutorial-kicker {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:600 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#f5f5f5 !important; line-height:1.3 !important; margin:0 !important;
  }
  html[data-theme] .setup-ext { flex:0 0 auto; font-family:var(--mono) !important; font-size:10px !important; letter-spacing:0 !important; color:#e0e0e0 !important; text-decoration:none; white-space:nowrap; }
  html[data-theme] .setup-ext:hover { color:#ededed !important; text-decoration:underline; }
  html[data-theme] .setup-tutorial ol { margin:0; padding:0 0 0 16px; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .setup-tutorial li { font-size:11.5px; line-height:1.4; color:#d6d6d6; }
  html[data-theme] .setup-tutorial li::marker { font-family:var(--mono); font-size:9.5px; color:#f2f2f2; }
  html[data-theme] .setup-tutorial-note { font-size:10.5px; line-height:1.45; color:#808080; border-top:1px solid #242424; padding-top:7px; }
  html[data-theme] .setup-key-row { display:flex; gap:0; }
  html[data-theme] .setup-key-row input.setup-input { flex:1 1 auto; min-width:0; border-right:0 !important; }
  html[data-theme] .setup-eye {
    flex:0 0 auto; height:34px; padding:0 11px; border:1px solid #363636 !important; background:#1c1c1c !important; color:#d6d6d6 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
    cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0;
  }
  html[data-theme] .setup-eye:hover { color:#f5f5f5 !important; border-color:#505050 !important; }
  html[data-theme] .setup-status { font-size:11.5px; line-height:1.45; color:#808080; min-height:32px; }
  html[data-theme] .setup-status.ok { color:#ffffff; }
  html[data-theme] .setup-status.err { color:#c8c8c8; }
  html[data-theme] .setup-status.pending { color:#f2f2f2; }
  html[data-theme] .setup-saved-note { font-size:11px; line-height:1.45; color:#aaaaaa; }
  html[data-theme] .setup-saved-note b { color:#ffffff; font-weight:500; }
  html[data-theme] .setup-summary { border:1px solid #2a2a2a; background:#0a0a0a; }
  html[data-theme] .setup-summary-row { display:grid; grid-template-columns:92px minmax(0,1fr); gap:10px; padding:9px 12px; border-bottom:1px solid #242424; align-items:baseline; }
  html[data-theme] .setup-summary-row:last-child { border-bottom:0; }
  html[data-theme] .setup-summary-k { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#808080 !important; }
  html[data-theme] .setup-summary-v { font-size:12px; color:#f5f5f5; line-height:1.4; }
  html[data-theme] .setup-summary-v small { display:block; font-size:11px; color:#808080; margin-top:1px; }
  html[data-theme] .setup-auto-update-row { max-width:none !important; }
  html[data-theme] .setup-foot { display:flex; align-items:center; gap:10px; padding:10px 20px 12px; border-top:1px solid #1e1e1e; background:transparent; flex:0 0 auto; }
  html[data-theme] .setup-link {
    border:0; background:transparent !important; padding:4px 0; box-shadow:none !important; border-radius:0 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#808080 !important; cursor:pointer; white-space:nowrap; margin:0;
  }
  html[data-theme] .setup-link:hover { color:#f5f5f5 !important; }
  html[data-theme] .setup-foot-note { flex:1 1 auto; min-width:0; font-family:var(--sans) !important; font-size:11px !important; letter-spacing:0 !important; color:#808080; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  html[data-theme] .setup-foot-actions { display:flex; gap:8px; margin-left:auto; }
  html[data-theme] .setup-foot .btn-pill { min-height:34px !important; padding:8px 16px !important; font-size:12px !important; border-radius:0 !important; margin:0 !important; }
  @media (max-width:560px) {
    html[data-theme] .setup-head { padding:10px 14px 9px; }
    html[data-theme] .setup-pips { padding:0 14px; }
    html[data-theme] .setup-body { padding:10px 14px 6px; }
    html[data-theme] .setup-foot { padding:9px 14px 11px; flex-wrap:wrap; gap:8px 10px; }
    html[data-theme] .setup-profile-grid { grid-template-columns:1fr !important; }
    html[data-theme] .setup-summary-row { grid-template-columns:84px minmax(0,1fr); gap:8px; padding:8px 11px; }
    html[data-theme] .setup-provider-btn { flex-wrap:wrap; white-space:normal; row-gap:1px; line-height:1.25; padding:7px 4px 6px; font-size:11.5px !important; }
    html[data-theme] .setup-provider-btn small { font-size:9.5px !important; }
    html[data-theme] .setup-foot .btn-pill { padding:8px 12px !important; }
    html[data-theme] .setup-saved-card { flex-wrap:wrap; }
  }
  @media (max-width:420px) {
    html[data-theme] .setup-tutorial-head { flex-direction:column; }
    html[data-theme] .setup-ext { white-space:normal; }
    html[data-theme] .setup-foot-actions { width:100%; }
    html[data-theme] .setup-foot-actions .btn-pill { flex:1 1 0; padding:8px 10px !important; }
  }

  /* Maintenance confirmation dialog */
  html[data-theme] .maint-dialog {
    width:100%; max-width:460px; background:#0a0a0a; background-image:none; border:1px solid #404040; border-radius:0;
    box-shadow:0 28px 90px rgba(0,0,0,.75); color:#f5f5f5; padding:24px; display:flex; flex-direction:column; gap:12px; text-align:left;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .maint-dialog .setup-title { font-size:20px; }
  html[data-theme] .maint-dialog-desc { font-size:13px; line-height:1.6; color:#aaaaaa; margin:0; }
  html[data-theme] .maint-dialog-list { margin:0; padding:12px 14px; list-style:none; border:1px solid #2a2a2a; background:#0f0f0f; display:flex; flex-direction:column; gap:7px; }
  html[data-theme] .maint-dialog-list li { font-size:12.5px; line-height:1.45; color:#d6d6d6; display:flex; gap:9px; align-items:baseline; }
  html[data-theme] .maint-dialog-list li::before { content:""; width:5px; height:5px; flex:0 0 5px; background:#c8c8c8; transform:translateY(-1px); }
  html[data-theme] .maint-dialog-list li.keep::before { background:#ffffff; }
  html[data-theme] .maint-confirm-wrap { display:flex; flex-direction:column; gap:6px; }
  html[data-theme] .maint-dialog input.setup-input {
    width:100%; height:38px; padding:0 11px; margin:0; background:#0f0f0f !important; color:#f5f5f5 !important;
    border:1px solid #363636 !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:12.5px !important;
    letter-spacing:.06em; outline:none; box-shadow:none !important;
  }
  html[data-theme] .maint-dialog input.setup-input:focus { border-color:#c8c8c8 !important; box-shadow:0 0 0 3px rgba(200,200,200,.14) !important; }
  html[data-theme] .maint-dialog input.setup-input::placeholder { color:#5c5c5c !important; }
  html[data-theme] .maint-error { min-height:0; font-family:var(--sans) !important; font-size:12px !important; color:#c8c8c8; letter-spacing:0 !important; }
  html[data-theme] .maint-error:empty { display:none !important; }
  html[data-theme] .maint-actions { display:flex; justify-content:flex-end; gap:8px; }
  html[data-theme] .maint-actions .btn-pill { min-height:38px !important; border-radius:0 !important; padding:8px 16px !important; font-size:12.5px !important; margin:0 !important; }
  html[data-theme] .maint-closing { display:flex; flex-direction:column; gap:10px; padding:4px 0 2px; }
  html[data-theme] .maint-closing-head { display:flex; align-items:center; gap:10px; }
  html[data-theme] .maint-closing-title { font-size:13px; font-weight:500; color:#f2f2f2; }
  html[data-theme] .maint-spinner { width:16px; height:16px; border:2px solid #2a2a2a; border-top-color:#f2f2f2; border-radius:50%; animation:maint-spin .8s linear infinite; flex:0 0 16px; }
  @keyframes maint-spin { to { transform:rotate(360deg); } }


  /* Dynamic ASCII inverted: translucent monochrome surfaces let the live glyph field show through. */
  html[data-theme], html[data-theme] body { background:#050505 !important; }
  html[data-theme] body { background-image:none !important; }
  html[data-theme] #bg-ascii-canvas { opacity:1 !important; }
  html[data-theme] .sidebar {
    background:rgba(7,7,7,.78) !important;
    backdrop-filter:none; -webkit-backdrop-filter:none;
  }
  html[data-theme] .card, html[data-theme] .grid > .card, html[data-theme] .settings-card,
  html[data-theme] .usage-page > .card, html[data-theme] .profiles-page > .card {
    background:rgba(10,10,10,.80) !important;
    backdrop-filter:none; -webkit-backdrop-filter:none;
  }
  html[data-theme] .input, html[data-theme] .search-input, html[data-theme] select, html[data-theme] textarea, html[data-theme] .provider-row input,
  html[data-theme] .setup-window select.setup-select, html[data-theme] .setup-window input.setup-input,
  html[data-theme] .maint-dialog input.setup-input {
    background:rgba(15,15,15,.88) !important;
  }
  html[data-theme] .model-manager-panel, html[data-theme] .usage-panel, html[data-theme] .profile-create-panel,
  html[data-theme] .profile-active-card, html[data-theme] .storage-details, html[data-theme] .activity-card,
  html[data-theme] .profile-item, html[data-theme] .model-opt, html[data-theme] .key-status-box,
  html[data-theme] .setup-tutorial, html[data-theme] .setup-summary,
  html[data-theme] .maint-dialog-list,
  html[data-theme] .maint-dialog, html[data-theme] .activity-dialog, html[data-theme] .ai-launch-card,
  html[data-theme] .ai-launch-dialog {
    background:rgba(14,14,14,.78) !important;
    backdrop-filter:none; -webkit-backdrop-filter:none;
  }
  html[data-theme] .setup-window { background:rgba(9,9,9,.86) !important; backdrop-filter:blur(4px); -webkit-backdrop-filter:blur(4px); }
  html[data-theme] .setup-hud-preview { background:rgba(5,5,5,.86) !important; }
  html[data-theme] .nav-btn:hover, html[data-theme] .nav-btn.active { background:rgba(255,255,255,.08) !important; }
  html[data-theme] .btn-pill.btn-soft, html[data-theme] .btn-soft { background:rgba(255,255,255,.05) !important; }
  html[data-theme] .btn-soft:hover { background:rgba(255,255,255,.1) !important; }
  html[data-theme] .btn-pill:disabled, html[data-theme] .btn-launch:disabled, html[data-theme] .btn-pill[disabled], html[data-theme] .btn-launch[disabled] {
    background:rgba(255,255,255,.04) !important;
  }
  html[data-theme] .close-btn, html[data-theme] .chip-btn, html[data-theme] .model-filter.active,
  html[data-theme] .input-action-btn, html[data-theme] .setup-layout-btn, html[data-theme] .btn-dark {
    backdrop-filter:none;
  }
  html[data-theme] .profile-current-avatar.has-initials, html[data-theme] .profile-selected-avatar {
    background:rgba(20,20,20,.9) !important; color:#f5f5f5 !important; border:1px solid #404040 !important;
  }
  html[data-theme] .profile-selected-avatar .icon-mask { --icon-color:#f5f5f5 !important; }
  html[data-theme] .profile-active-card { border-left:2px solid #f2f2f2 !important; }
  html[data-theme] .setup-key-row input.setup-input { border-right:1px solid #363636 !important; }

  /* Responsive */
  @media (max-width:980px) {
    html[data-theme] .app-shell { grid-template-columns:200px minmax(0,1fr) !important; }
    html[data-theme] .provider-grid { grid-template-columns:1fr !important; }
    html[data-theme] .sub-grid { grid-template-columns:1fr !important; gap:20px !important; }
    html[data-theme] .dashboard-ai-card { padding-right:0 !important; border-right:0 !important; padding-bottom:20px !important; border-bottom:1px solid #242424 !important; }
    html[data-theme] .session-box { padding-left:0 !important; }
    html[data-theme] .x3-swatch-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:820px) {
    html[data-theme] .app-shell { grid-template-columns:1fr !important; height:auto !important; min-height:100vh !important; }
    html[data-theme] body { overflow:auto !important; }
    html[data-theme] .sidebar { position:sticky; top:0; z-index:30; height:auto !important; flex-direction:row !important; align-items:center !important; flex-wrap:wrap !important; gap:6px !important; padding:10px 12px !important; border-right:0 !important; border-bottom:1px solid #2a2a2a !important; }
    html[data-theme] .sidebar-brand { padding:0 10px 0 0 !important; }
    html[data-theme] .brand-sub { display:none !important; }
    html[data-theme] .sidebar-nav { flex-direction:row !important; gap:4px !important; flex-wrap:wrap; }
    html[data-theme] .sidebar-spacer { display:none !important; }
    html[data-theme] .nav-btn { min-height:34px !important; padding:0 10px !important; font-size:12px !important; }
    html[data-theme] .nav-btn.active { box-shadow:inset 0 -2px 0 #f2f2f2 !important; }
    html[data-theme] .main-content { height:auto !important; min-height:calc(100vh - 55px) !important; overflow:visible !important; padding:22px 16px 32px !important; }
    html[data-theme] .sidebar-settings { margin-left:auto !important; }
  }
  @media (max-width:680px) {
    html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid, html[data-theme] .profile-create-grid { grid-template-columns:1fr !important; }
    html[data-theme] .usage-grid, html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; row-gap:18px !important; }
    html[data-theme] .usage-stat, html[data-theme] .usage-panel .usage-stat { border-right:0 !important; padding:0 16px !important; }
    html[data-theme] .usage-stat:nth-child(odd), html[data-theme] .usage-panel .usage-stat:nth-child(odd) { padding-left:0 !important; }
    html[data-theme] .usage-stat:nth-child(even), html[data-theme] .usage-panel .usage-stat:nth-child(even) { border-left:1px solid #242424 !important; }
    html[data-theme] .page-header { flex-direction:column !important; align-items:flex-start !important; gap:12px !important; }
    html[data-theme] .btn-launch { width:100%; }
    html[data-theme] .profile-current-field { flex-wrap:wrap !important; }
    html[data-theme] .profile-current-copy { flex:1 1 150px !important; }
    html[data-theme] .tab-bar { gap:18px !important; overflow-x:auto; }
    html[data-theme] .tab-btn { white-space:nowrap; font-size:12.5px !important; }
    html[data-theme] .setup-cols { grid-template-columns:1fr !important; }
    html[data-theme] .setup-step[data-setup-step="provider"] .setup-field { order:-1 !important; }
    html[data-theme] .maint-card .btn-pill { width:100%; box-sizing:border-box !important; }
    html[data-theme] .update-head { flex-direction:column !important; align-items:stretch !important; gap:12px !important; }
    html[data-theme] .update-head .maint-copy { flex:0 0 auto !important; width:100% !important; min-width:0 !important; }
    html[data-theme] .update-actions { flex:0 0 auto !important; width:100% !important; max-width:100% !important; justify-content:flex-start !important; }
    html[data-theme] .update-actions .btn-pill { width:100% !important; max-width:100% !important; box-sizing:border-box !important; }
  }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; } }

  /* Top navigation: primary workspace tabs sit in a horizontal bar above the content. */
  html[data-theme] body { overflow:hidden !important; }
  html[data-theme] .app-shell {
    display:flex !important; flex-direction:column !important;
    width:100vw !important; height:100vh !important; min-height:0 !important;
    gap:0 !important; overflow:hidden !important;
  }
  html[data-theme] .sidebar {
    position:relative !important; top:auto !important;
    display:flex !important; flex-direction:row !important; align-items:center !important;
    flex:0 0 auto !important; width:100% !important; max-width:100vw !important;
    height:46px !important; min-height:46px !important; box-sizing:border-box !important;
    padding:0 0 0 14px !important; gap:8px !important;
    border-right:0 !important; border-bottom:1px solid #242424 !important;
    background:#070707 !important; overflow:hidden !important;
  }
  html[data-theme] .sidebar-brand { padding:0 !important; gap:8px !important; flex:0 0 auto !important; }
  html[data-theme] .sidebar-brand .brand-sub { display:none !important; }
  html[data-theme] .brand-icon.icon-mask { background-color:#f5f5f5 !important; }
  html[data-theme] .sidebar-nav {
    display:flex !important; flex-direction:row !important; align-items:center !important;
    flex-wrap:nowrap !important; gap:2px !important; margin-left:4px !important;
    flex:0 0 auto !important;
  }
  html[data-theme] .sidebar-nav .nav-btn,
  html[data-theme] .sidebar-settings {
    width:auto !important; flex:0 0 auto !important; min-height:28px !important; padding:0 8px !important; gap:6px !important;
    font-size:12.5px !important; white-space:nowrap; box-shadow:none !important;
  }
  html[data-theme] .sidebar-nav .nav-btn .nav-icon,
  html[data-theme] .sidebar-nav .nav-btn .icon-mask { width:15px !important; height:15px !important; }
  html[data-theme] .sidebar-nav .nav-btn.active { box-shadow:inset 0 -2px 0 #f2f2f2 !important; }
  html[data-theme] .sidebar-settings.active { box-shadow:none !important; }
  html[data-theme] .sidebar-spacer { display:block !important; flex:1 1 0 !important; min-width:0 !important; height:1px; }
  html[data-theme] .sidebar-settings { margin:0 !important; flex:0 0 auto !important; }
  /* The top bar uses the app surface and theme colours, stays above content and blends with the cards. */
  html[data-theme] .sidebar {
    position:sticky !important; top:0 !important; z-index:50 !important;
    background:var(--card) !important; border-bottom:1px solid var(--card-border) !important;
    box-shadow:0 8px 24px rgba(0,0,0,.38) !important;
    backdrop-filter:blur(16px) !important; -webkit-backdrop-filter:blur(16px) !important;
  }
  html[data-theme] .topbar {
    background:var(--card) !important; border:1px solid var(--card-border) !important; color:var(--text) !important;
    box-shadow:0 8px 24px rgba(0,0,0,.38) !important; backdrop-filter:blur(16px) !important; -webkit-backdrop-filter:blur(16px) !important;
  }
  html[data-theme] .main-content {
    flex:1 1 auto !important; min-height:0 !important; height:auto !important;
    overflow-y:auto !important; overflow-x:hidden !important;
    padding:26px clamp(20px,3vw,44px) 40px !important;
  }
  @media (max-width:820px) {
    html[data-theme] body { overflow:auto !important; }
    html[data-theme] .app-shell { height:auto !important; min-height:100vh !important; overflow:visible !important; }
    html[data-theme] .sidebar {
      position:sticky !important; top:0 !important; z-index:30 !important;
      flex-wrap:wrap !important; height:auto !important; min-height:0 !important;
      padding:7px 12px !important; gap:6px 8px !important; overflow:visible !important;
    }
    html[data-theme] .sidebar-nav {
      order:3 !important; flex:0 0 100% !important; width:100% !important;
      margin-left:0 !important; flex-wrap:wrap !important;
    }
    html[data-theme] .sidebar .update-header-notice {
      flex:1 1 auto !important; max-width:none !important; line-height:24px !important;
    }
    .window-controls { display:none !important; }
    html[data-theme] .sidebar-settings { margin-left:auto !important; }
    html[data-theme] .sidebar-brand-copy { display:block !important; }
    html[data-theme] .brand-title { font-size:14px !important; }
    html[data-theme] .main-content {
      height:auto !important; overflow:visible !important; padding:22px 16px 32px !important;
    }
  }
  @media (max-width:640px) {
    html[data-theme] .sidebar { padding:8px 12px !important; }
    html[data-theme] .sidebar-nav {
      display:grid !important; grid-template-columns:repeat(3,minmax(0,1fr)) !important;
      gap:4px !important; width:100% !important;
    }
    html[data-theme] .sidebar-nav .nav-btn { justify-content:center !important; padding:0 6px !important; gap:6px !important; }
  }

  /* Current version in the top-right header, directly to the left of Settings.
     Always visible in grey; yellow and clickable when an update is available
     (click to download), downloading/staging (shows progress) or staged
     (click to restart & install). */
  .update-header-notice {
    appearance:none; -webkit-appearance:none;
    display:inline-flex; align-items:center; flex:0 0 auto;
    margin:0 2px 0 8px; padding:6px 8px;
    border:0; border-radius:0; background:transparent; box-shadow:none;
    color:#f5c542; font-family:var(--sans),sans-serif; font-size:12.5px; font-weight:600;
    line-height:1.2; white-space:nowrap; cursor:pointer;
  }
  .update-header-notice:not([disabled]):hover { color:#ffe27a; text-decoration:underline; }
  .update-header-notice:focus-visible { outline:2px solid #f5c542; outline-offset:2px; }
  .update-header-notice[disabled] { cursor:default; opacity:.86; }
  .update-header-notice.is-progress { color:#f5c542; }
  .update-header-notice.is-current { color:var(--muted); }
  .update-header-notice[hidden] { display:none !important; }
  html[data-theme] .update-header-notice {
    display:inline-flex !important; align-items:center !important; flex:0 1 auto !important;
    min-width:0 !important; order:0; margin:0 0 0 4px !important; padding:0 6px !important;
    border:0 !important; border-radius:0 !important; background:transparent !important; box-shadow:none !important;
    color:#f5c542 !important; font-family:var(--sans) !important; font-size:11.5px !important;
    font-weight:600 !important; line-height:1.2 !important; white-space:nowrap !important;
    text-align:right !important; cursor:pointer !important;
  }
  html[data-theme] .sidebar .update-header-notice {
    display:block !important; overflow:hidden !important; text-overflow:ellipsis !important;
    max-width:clamp(0px, calc(100vw - 815px), 330px) !important; line-height:46px !important;
    font-size:11px !important;
  }
  .window-controls {
    display:flex !important; align-items:center !important; flex:0 0 auto !important;
    height:46px !important; margin:0 0 0 2px !important; gap:0 !important;
  }
  .window-control-btn {
    appearance:none; -webkit-appearance:none; border:0 !important; border-radius:0 !important;
    background:transparent !important; color:var(--muted) !important; box-shadow:none !important;
    width:40px !important; height:46px !important; padding:0 !important; margin:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    cursor:pointer !important; flex:0 0 auto !important; font:inherit !important;
  }
  .window-control-btn svg.window-control-icon { width:12px !important; height:12px !important; display:block !important; flex:0 0 auto !important; }
  .window-control-btn:hover { background:rgba(255,255,255,.10) !important; color:#ffffff !important; }
  .window-control-btn:focus-visible { outline:2px solid #f5f5f5 !important; outline-offset:-2px !important; }
  .window-control-btn.is-close:hover { background:#c42b1c !important; color:#ffffff !important; }
  html[data-theme] .brand-icon.icon-mask, html[data-theme] .sidebar { -webkit-user-select:none; user-select:none; }
  html[data-theme] .update-header-notice:not([disabled]):hover { color:#ffe27a !important; text-decoration:underline !important; }
  html[data-theme] .update-header-notice:focus-visible { outline:2px solid #f5c542 !important; outline-offset:2px !important; }
  html[data-theme] .update-header-notice[disabled] { cursor:default !important; opacity:.86 !important; }
  html[data-theme] .update-header-notice.is-progress { color:#f5c542 !important; }
  html[data-theme] .update-header-notice.is-current { color:#808080 !important; }
  html[data-theme] .update-header-notice[hidden] { display:none !important; }

  /* Queue page, resume banner, filters, history list, schedules and shortcuts */
  #btn-queue-page[hidden], .toggle-row[hidden], .queue-resume-banner[hidden] { display:none !important; }
  .icon-queue { --icon-mask:url('/icons/layers-2.svg'); --icon-color:#83d6d1; }
  .nav-queue { --nav-accent:#83d6d1; }
  html[data-theme] .icon-queue, html[data-theme] .nav-queue .nav-icon { --icon-color:#83d6d1 !important; }
  .queue-page { display:none; flex-direction:column; gap:15px; width:100%; max-width:none; }
  .queue-page.active { display:flex; }
  .page-content,.page-header,.queue-page { width:100% !important; max-width:none !important; }
  .queue-page > .card { padding:20px 21px; }
  .queue-item[draggable="true"] { cursor:grab; }
  .queue-item.is-dragging { opacity:.45; }
  .queue-item.is-drop-target { border-color:var(--indigo) !important; }
  html[data-theme] .queue-item.is-drop-target { border-color:#f5f5f5 !important; }
  .queue-resume-banner { display:flex; align-items:center; justify-content:space-between; gap:14px; flex-wrap:wrap; margin:0 0 12px; padding:13px 16px; border:1px solid var(--card-border); border-radius:14px; background:color-mix(in srgb,var(--card) 68%,transparent); }
  .queue-resume-copy { display:flex; flex-direction:column; gap:2px; min-width:0; }
  .queue-resume-copy b { font-size:12px; color:var(--text); }
  .queue-resume-actions { display:flex; gap:8px; flex-wrap:wrap; }
  html[data-theme] .queue-resume-banner { background:#101010 !important; border-color:#2a2a2a !important; }
  .filter-row { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin:0 0 12px; }
  .filter-row .filter-search { flex:1 1 200px; width:auto; min-width:160px; margin:0; }
  .filter-date { display:inline-flex; align-items:center; gap:6px; font-size:11px; color:var(--muted); white-space:nowrap; }
  .filter-date .input { width:auto; min-width:132px; padding:8px 10px; font-size:11px; }
  .usage-history-list { display:flex; flex-direction:column; gap:6px; margin-top:14px; max-height:320px; overflow-y:auto; }
  .usage-history-row { display:grid; grid-template-columns:minmax(88px,1fr) repeat(3,minmax(70px,auto)); gap:10px; align-items:center; padding:8px 12px; border:1px solid var(--card-border); border-radius:10px; font-size:11px; color:var(--text); background:color-mix(in srgb,var(--surface) 55%,transparent); }
  .usage-history-row .usage-history-date { font-weight:650; }
  .usage-history-row .usage-history-metric { color:var(--muted); text-align:right; white-space:nowrap; }
  .usage-history-empty { color:var(--muted); font-size:11px; padding:8px 2px; }
  html[data-theme] .usage-history-row { background:#101010 !important; border-color:#2a2a2a !important; }
  html[data-theme] .usage-history-row .usage-history-date { color:#f0f0f0 !important; }
  html[data-theme] .usage-history-row .usage-history-metric { color:#9a9a9a !important; }
  html[data-theme] .usage-history-empty { color:#8a8a8a !important; }
  .hotkey-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  .hotkey-record { display:flex; align-items:center; justify-content:flex-start; width:100%; min-height:42px; text-align:left; cursor:pointer; font-family:var(--mono,ui-monospace,Consolas,monospace); font-size:12.5px; }
  .hotkey-record.is-recording { border-color:var(--indigo) !important; box-shadow:0 0 0 3px color-mix(in srgb,var(--indigo) 22%,transparent) !important; color:var(--text) !important; }
  .hotkey-record:focus-visible { outline:2px solid var(--indigo); outline-offset:2px; }
  html[data-theme] .hotkey-record { background:#0f0f0f !important; color:#f5f5f5 !important; border-color:#363636 !important; font-family:var(--mono) !important; }
  html[data-theme] .hotkey-record:hover { border-color:#484848 !important; }
  html[data-theme] .hotkey-record.is-recording { border-color:#f5f5f5 !important; box-shadow:0 0 0 3px rgba(255,255,255,.16) !important; color:#ffffff !important; background:#141414 !important; }
  .shortcut-row { display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-top:10px; }
  .schedule-panel { display:flex; flex-direction:column; gap:14px; padding:16px; border:1px solid var(--card-border); border-radius:0; background:color-mix(in srgb,var(--surface) 55%,transparent); }
  .schedule-panel-head { display:flex; align-items:flex-start; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .schedule-panel-title { font-size:13px; font-weight:600; color:var(--text); }
  .schedule-panel-sub { margin-top:3px; font-size:11.5px; color:var(--muted); }
  .schedule-list { display:flex; flex-direction:column; gap:8px; margin:0; }
  .schedule-empty { padding:14px; border:1px dashed #363636; font-size:12px; line-height:1.5; color:var(--muted); }
  .schedule-row { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; padding:11px 12px; border:1px solid var(--card-border); border-radius:0; background:color-mix(in srgb,var(--surface) 55%,transparent); }
  .schedule-row-main { display:flex; align-items:center; gap:12px; min-width:0; flex:1 1 200px; }
  .schedule-row-time { font-family:var(--mono,ui-monospace,Consolas,monospace); font-size:16px; font-weight:600; color:var(--text); white-space:nowrap; }
  .schedule-row-copy { display:flex; flex-direction:column; gap:2px; min-width:0; font-size:11.5px; color:var(--text); }
  .schedule-row-days { font-weight:600; color:var(--text); }
  .schedule-row-meta { font-size:11px; color:var(--muted); }
  .schedule-row-actions { display:flex; align-items:center; gap:8px; flex-wrap:wrap; }
  .schedule-editor { display:flex; flex-direction:column; gap:12px; padding:12px; border:1px solid var(--card-border); border-radius:0; background:color-mix(in srgb,var(--surface) 45%,transparent); }
  .schedule-editor-head { display:flex; flex-direction:column; gap:2px; }
  .schedule-editor-title { font-size:12.5px; font-weight:600; color:var(--text); }
  .schedule-editor-sub { font-size:11.5px; line-height:1.45; color:var(--muted); }
  .schedule-field { display:flex; flex-direction:column; gap:7px; }
  .schedule-days { display:flex; align-items:center; gap:6px; flex-wrap:wrap; }
  .schedule-day-chip { display:inline-flex; align-items:center; gap:6px; min-height:34px; padding:5px 10px; border:1px solid var(--card-border); border-radius:0; font-size:11.5px; color:var(--text); cursor:pointer; user-select:none; }
  .schedule-day-chip:hover { border-color:#484848; }
  .schedule-time-row { display:flex; align-items:flex-end; gap:10px; flex-wrap:wrap; }
  .schedule-time-row .field { margin:0; min-width:120px; position:relative; }
  .schedule-time-summary { flex:1 1 180px; min-width:0; padding-bottom:10px; font-size:11.5px; line-height:1.45; color:var(--muted); }
  .schedule-time-display {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:10px !important;
    width:100% !important; min-width:132px !important; cursor:pointer !important; text-align:left !important;
    font-family:var(--mono,ui-monospace,Consolas,monospace) !important; font-size:14px !important; font-weight:600 !important;
  }
  .schedule-time-caret { color:currentColor; }
  .schedule-time-display[aria-expanded="true"] .schedule-time-caret { transform:rotate(180deg); }
  .schedule-time-panel {
    position:absolute; left:0; top:calc(100% + 6px); z-index:40; width:288px; max-width:min(300px,calc(100vw - 40px));
    display:flex; flex-direction:column; gap:12px; padding:12px; border:1px solid #3a3a3a; border-radius:0;
    background:#0d0d0d; color:#f5f5f5; box-shadow:0 18px 44px rgba(0,0,0,.78); text-align:left;
    font-family:var(--sans,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif);
  }
  .schedule-time-panel[hidden] { display:none !important; }
  .schedule-time-panel-head { display:flex; align-items:baseline; justify-content:space-between; gap:8px; }
  .schedule-time-panel-title { font-size:11.5px; font-weight:600; color:#f5f5f5; }
  .schedule-time-panel-value { font-family:var(--mono,ui-monospace,Consolas,monospace); font-size:16px; font-weight:600; color:#ffe27a; }
  .schedule-time-presets { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; }
  .schedule-time-preset, .schedule-time-option {
    appearance:none; -webkit-appearance:none; border:1px solid #363636; border-radius:0; background:#111111; color:#dcdcdc;
    font-family:var(--mono,ui-monospace,Consolas,monospace); font-size:11.5px; min-height:30px; padding:4px 6px; cursor:pointer;
  }
  .schedule-time-preset:hover, .schedule-time-option:hover { border-color:#f5f5f5; color:#ffffff; background:#1a1a1a; }
  .schedule-time-preset.is-selected, .schedule-time-option.is-selected { border-color:#f2f2f2; background:#f2f2f2; color:#0a0a0a; font-weight:600; }
  .schedule-time-preset:focus-visible, .schedule-time-option:focus-visible, .schedule-time-display:focus-visible, #schedule-time-done:focus-visible { outline:2px solid #f5f5f5; outline-offset:2px; }
  .schedule-time-cols { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px; }
  .schedule-time-col { display:flex; flex-direction:column; gap:6px; min-width:0; }
  .schedule-time-col-label { font-size:10.5px; font-weight:600; letter-spacing:.06em; text-transform:uppercase; color:#8a8a8a; }
  .schedule-time-options { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:4px; max-height:150px; overflow-y:auto; padding-right:2px; }
  .schedule-time-options .schedule-time-option { min-height:28px; padding:3px 2px; font-size:11px; }
  .schedule-time-panel-foot { display:flex; justify-content:flex-end; }
  #schedule-time-done { border-radius:0 !important; min-height:32px !important; margin:0 !important; }
  .schedule-panel-foot { display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; padding-top:14px; }
  .schedule-foot-note { flex:1 1 220px; font-size:11.5px; line-height:1.45; color:var(--muted); }
  .schedule-queue-label { display:inline-flex; align-items:center; gap:6px; font-size:11.5px; color:var(--text); cursor:pointer; user-select:none; }
  html[data-theme] .schedule-panel { background:#0f0f0f !important; border:1px solid #2a2a2a !important; border-radius:0 !important; padding:18px !important; display:flex !important; flex-direction:column !important; gap:16px !important; }
  html[data-theme] .schedule-panel-title { font-family:var(--sans) !important; font-size:13.5px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .schedule-panel-sub { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#808080 !important; }
  html[data-theme] .schedule-empty { border:1px dashed #363636 !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:12px !important; color:#8a8a8a !important; }
  html[data-theme] .schedule-row { background:#141414 !important; border-color:#2a2a2a !important; }
  html[data-theme] .schedule-row:hover { border-color:#484848 !important; }
  html[data-theme] .schedule-row-time { color:#ffffff !important; }
  html[data-theme] .schedule-row-days { color:#f5f5f5 !important; }
  html[data-theme] .schedule-row-meta { color:#8a8a8a !important; }
  html[data-theme] .schedule-editor { background:#0a0a0a !important; border:1px solid #2a2a2a !important; border-radius:0 !important; }
  html[data-theme] .schedule-editor-title { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:600 !important; color:#f5f5f5 !important; }
  html[data-theme] .schedule-editor-sub, html[data-theme] .schedule-time-summary, html[data-theme] .schedule-foot-note { font-family:var(--sans) !important; color:#8a8a8a !important; }
  html[data-theme] .schedule-day-chip { border-color:#363636 !important; background:#0f0f0f !important; color:#e8e8e8 !important; font-family:var(--sans) !important; }
  html[data-theme] .schedule-day-chip:hover { border-color:#f5f5f5 !important; color:#ffffff !important; }
  html[data-theme] .schedule-day-chip:has(input:checked) { background:rgba(255,255,255,.08) !important; border-color:rgba(245,245,245,.55) !important; color:#ffffff !important; }
  html[data-theme] .schedule-day-chip:has(input:focus-visible) { outline:2px solid #f5f5f5; outline-offset:2px; }
  html[data-theme] .schedule-panel-foot { border-top:0 !important; }
  html[data-theme] #schedule-status { font-family:var(--sans) !important; font-size:11.5px !important; color:#aaaaaa !important; }
  html[data-theme] #btn-save-schedules { border-radius:0 !important; min-height:36px !important; margin:0 !important; }
  html[data-theme] .schedule-time-display { background:#0f0f0f !important; border:1px solid #363636 !important; border-radius:0 !important; color:#f5f5f5 !important; box-shadow:none !important; font-family:var(--mono) !important; padding:10px 12px !important; }
  html[data-theme] .schedule-time-display:hover, html[data-theme] .schedule-time-display[aria-expanded="true"] { border-color:#f5f5f5 !important; color:#ffffff !important; }
  html[data-theme] .schedule-time-panel { background:#0d0d0d !important; border:1px solid #3a3a3a !important; border-radius:0 !important; color:#f5f5f5 !important; box-shadow:0 18px 44px rgba(0,0,0,.78) !important; }
  html[data-theme] .schedule-time-panel-title { color:#f5f5f5 !important; }
  html[data-theme] .schedule-time-panel-value { color:#ffe27a !important; }
  html[data-theme] .schedule-time-col-label { color:#8a8a8a !important; }
  html[data-theme] .schedule-time-preset, html[data-theme] .schedule-time-option { background:#111111 !important; border:1px solid #363636 !important; border-radius:0 !important; color:#dcdcdc !important; }
  html[data-theme] .schedule-time-preset:hover, html[data-theme] .schedule-time-option:hover { border-color:#f5f5f5 !important; color:#ffffff !important; background:#1a1a1a !important; }
  html[data-theme] .schedule-time-preset.is-selected, html[data-theme] .schedule-time-option.is-selected { background:#f2f2f2 !important; border-color:#f2f2f2 !important; color:#0a0a0a !important; }
  html[data-theme] #schedule-time-done { border-radius:0 !important; min-height:32px !important; margin:0 !important; }
  @media (max-width:640px) { .hotkey-grid { grid-template-columns:1fr !important; } }
  /* History page: full vertical list of every completed session with per-session .txt export. */
  .history-page { width:100%; max-width:none; }
  .history-page #recent-activity-wrap { margin:0 !important; padding:20px 21px; min-width:0; border:1px solid var(--ts-line); border-radius:var(--ts-radius-xl); background:var(--ts-panel); box-shadow:var(--ts-shadow); }
  .history-page #recent-activity-wrap .card-head { margin:0 0 12px !important; padding:0 !important; border-bottom:0 !important; align-items:flex-start !important; }
  .history-page .activity-filters { margin-bottom:16px; }
  .history-page .activity-row { flex-direction:column; align-items:stretch; gap:10px; overflow:visible; padding:0; }
  .history-page .activity-card { flex:none; width:100%; min-width:0; max-width:none; white-space:normal; text-align:left; }
  .history-page .activity-queue-card { flex:none; width:100%; max-width:none; }
  .history-page .activity-card-open span { white-space:normal; }
  .history-page .activity-card-open .activity-bookwork-preview { max-width:none; white-space:normal; }
  .history-page .activity-profile-meta, .history-page .activity-profile-bookwork { white-space:normal; overflow:visible; text-overflow:clip; }
  .history-page .activity-profile-row { flex-wrap:wrap; }
  html[data-theme] .history-page #recent-activity-wrap { margin:0 !important; padding:24px !important; border:1px solid #2a2a2a !important; border-radius:0 !important; background:#0a0a0a !important; box-shadow:none !important; }
  html[data-theme] .history-page .activity-row { display:flex !important; flex-direction:column !important; align-items:stretch !important; gap:10px !important; overflow:visible !important; padding:0 !important; }
  html[data-theme] .history-page .activity-card { flex:none !important; width:100% !important; min-width:0 !important; max-width:none !important; white-space:normal !important; padding:12px 14px !important; }
  html[data-theme] .history-page .activity-card span { white-space:normal !important; }
  /* v1.5: offline banner, undo toast, homework picker, profile overrides, history attempts */
  .offline-banner { display:flex; flex-wrap:wrap; align-items:center; gap:8px 10px; padding:9px 18px; background:#2a1515; border-bottom:1px solid #5c2a2a; color:#ffd9d9; font-family:var(--sans); font-size:12.5px; font-weight:600; position:sticky; top:0; z-index:60; }
  .offline-banner[hidden] { display:none !important; }
  .offline-banner-dot { width:8px; height:8px; border-radius:50%; background:#ff6b6b; display:inline-block; }
  .offline-banner-sub { font-weight:400; color:#e0b4b4; font-size:11.5px; }
  @keyframes ts-toast-timer {
    from { transform:scaleX(1); }
    to { transform:scaleX(0); }
  }
  @keyframes ts-toast-shake {
    0%, 100% { transform:translate(-50%, 0); }
    12% { transform:translate(calc(-50% - 8px), 0); }
    24% { transform:translate(calc(-50% + 8px), 0); }
    36% { transform:translate(calc(-50% - 6px), 0); }
    48% { transform:translate(calc(-50% + 6px), 0); }
    60% { transform:translate(calc(-50% - 4px), 0); }
    72% { transform:translate(calc(-50% + 4px), 0); }
    84% { transform:translate(calc(-50% - 2px), 0); }
  }
  .notification-stack { position:fixed; left:50%; bottom:24px; transform:translateX(-50%); display:flex; flex-direction:column; align-items:center; justify-content:flex-end; gap:10px; z-index:4000; pointer-events:none; width:min(calc(100vw - 28px), 560px); }
  .notification-stack .undo-toast { position:relative; left:auto; bottom:auto; transform:translateY(14px); max-width:100%; }
  .notification-stack .undo-toast.show { transform:translateY(0); }
  .undo-toast { position:fixed; left:50%; bottom:24px; transform:translate(-50%, 14px); display:flex; align-items:center; gap:10px; padding:10px 14px 12px; background:#141414; color:#f5f5f5; border:1px solid #3a3a3a; border-radius:0; box-shadow:0 14px 38px rgba(0,0,0,.65); z-index:4000; font-family:var(--sans); font-size:12.5px; opacity:0; pointer-events:none; transition:opacity .16s ease, transform .16s ease; max-width:calc(100vw - 28px); overflow:hidden; }
  .undo-toast.show { opacity:1; transform:translate(-50%, 0); pointer-events:auto; }
  .undo-toast[hidden] { display:none !important; }
  .undo-toast.is-error { border-color:#f87171; }
  .undo-toast.is-error.show { animation:ts-toast-shake .44s ease both; }
  .undo-toast.is-success { border-color:#3c6b4a; }
  .undo-toast-icon { display:inline-flex; width:16px; height:16px; color:#f5f5f5; flex:0 0 auto; }
  .undo-toast.is-error .undo-toast-icon { color:#f87171; }
  .undo-toast.is-success .undo-toast-icon { color:#6bd586; }
  .undo-toast-icon svg { width:16px; height:16px; }
  .undo-toast-btn { border:1px solid #f5f5f5; background:#f5f5f5; color:#0b0b0b; padding:4px 10px; font-family:var(--sans); font-size:11.5px; font-weight:600; cursor:pointer; white-space:nowrap; }
  .undo-toast-btn[hidden], .undo-toast-hint[hidden] { display:none !important; }
  .undo-toast-hint { font-family:var(--mono); font-size:10px; color:#9a9a9a; border:1px solid #333; padding:2px 5px; white-space:nowrap; }
  .undo-toast-close { border:0; background:transparent; color:#a8a8a8; width:24px; height:24px; padding:0; display:inline-flex; align-items:center; justify-content:center; font-family:var(--sans); font-size:18px; line-height:1; cursor:pointer; flex:0 0 auto; }
  .undo-toast-close:hover, .undo-toast-close:focus-visible { color:#ffffff; background:rgba(255,255,255,.12); outline:none; }
  .undo-toast-timer { position:absolute; left:0; bottom:0; height:3px; width:100%; background:#ffffff; transform-origin:left center; transform:scaleX(1); pointer-events:none; display:block; }
  .undo-toast.show .undo-toast-timer.is-running { animation:ts-toast-timer var(--toast-ms, 5000ms) linear forwards; }
  @media (prefers-reduced-motion:reduce) {
    .undo-toast.is-error.show { animation:none; }
    .undo-toast-timer { transition:none !important; }
  }
  /* Red error text is replaced by the notification toast. The slots stay in the
     DOM (and keep their error classes/colors) for status semantics. */
  html[data-theme] .toast.err,
  html[data-theme] .update-message.is-error, html[data-theme] .update-status-text.is-error,
  html[data-theme] .setup-status.err, html[data-theme] .maint-error:not(:empty),
  html[data-theme] #queue-message.err, html[data-theme] #homework-picker-status.err,
  html[data-theme] #schedule-status.is-error {
    position:absolute !important; width:1px !important; height:1px !important; padding:0 !important;
    margin:-1px !important; overflow:hidden !important; clip:rect(0 0 0 0) !important;
    clip-path:inset(50%) !important; white-space:nowrap !important; border:0 !important;
  }
  /* Phone & tablet pairing panel */
  .pairing-card { border:1px solid #2a2a2a; background:#0f0f0f; padding:16px; display:flex; flex-direction:column; gap:12px; }
  .pairing-card[hidden], .pairing-code-row[hidden], .pairing-addresses-wrap[hidden], .pairing-devices-wrap[hidden] { display:none !important; }
  .pairing-card-title { font-size:13.5px; font-weight:600; color:#f5f5f5; }
  .pairing-card-desc { font-size:12px; line-height:1.55; color:#808080; max-width:72ch; }
  .pairing-code-row { display:flex; align-items:center; gap:14px; flex-wrap:wrap; }
  .pairing-code { font-family:var(--mono); font-size:28px; letter-spacing:.12em; font-weight:600; color:#ffffff; border:1px dashed #505050; padding:8px 16px; background:#0a0a0a; user-select:all; }
  .pairing-code-meta { display:flex; flex-direction:column; gap:3px; font-size:12px; color:#a8a8a8; line-height:1.45; }
  .pairing-actions { display:flex; gap:8px; flex-wrap:wrap; align-items:center; }
  .pairing-field-label { font-family:var(--sans); font-size:11.5px; color:#a8a8a8; }
  .pairing-address-list { display:flex; flex-direction:column; gap:6px; margin:8px 0 0; padding:0; list-style:none; }
  .pairing-address { display:flex; align-items:center; justify-content:space-between; gap:10px; border:1px solid #2a2a2a; background:#0a0a0a; padding:8px 10px; font-family:var(--mono); font-size:12px; color:#f5f5f5; }
  .pairing-address code { font-family:var(--mono); overflow-wrap:anywhere; }
  .pairing-copy-btn { border:1px solid #363636; background:#161616; color:#d6d6d6; font-family:var(--sans); font-size:11px; padding:4px 9px; cursor:pointer; }
  .pairing-copy-btn:hover { color:#fff; border-color:#555; }
  .pairing-form-grid { display:grid; grid-template-columns:minmax(0,1.4fr) minmax(0,.8fr); gap:12px; align-items:end; }
  .pairing-field { display:flex; flex-direction:column; gap:6px; min-width:0; }
  .pairing-devices { display:flex; flex-direction:column; gap:6px; margin-top:8px; }
  .pairing-device { display:flex; align-items:center; justify-content:space-between; gap:10px; border:1px solid #2a2a2a; background:#0a0a0a; padding:8px 10px; font-size:12px; color:#d6d6d6; }
  .pairing-device small { display:block; color:#808080; font-size:10.5px; margin-top:2px; }
  .pairing-revoke-btn { border:1px solid #4a2a2a; background:#1a1010; color:#f0b7b7; font-family:var(--sans); font-size:11px; padding:4px 9px; cursor:pointer; }
  .pairing-revoke-btn[hidden], .pairing-actions .btn-pill[hidden] { display:none !important; }
  .pairing-status { font-size:11.5px; line-height:1.45; color:#a8a8a8; min-height:1.2em; }
  .pairing-status.is-ok { color:#6bd586; }
  @media (max-width:640px) {
    .pairing-form-grid { grid-template-columns:1fr; }
    .pairing-code { font-size:22px; }
  }
  .homework-picker-card { margin-top:14px; }
  .homework-picker-list { display:flex; flex-direction:column; gap:6px; margin-top:10px; }
  .homework-picker-row { display:flex; align-items:center; gap:10px; padding:8px 10px; border:1px solid #2a2a2a; background:#0d0d0d; }
  .homework-picker-row label { display:flex; align-items:center; gap:8px; flex:1; min-width:0; font-family:var(--sans); font-size:12.5px; color:#f5f5f5; cursor:pointer; }
  .homework-picker-row input[type="checkbox"] { width:15px; height:15px; accent-color:#f5f5f5; }
  .homework-picker-order { display:flex; gap:5px; }
  .homework-picker-order button { border:1px solid #363636; background:#161616; color:#e8e8e8; padding:3px 8px; font-family:var(--mono); font-size:11px; cursor:pointer; }
  .homework-picker-order button:disabled { opacity:.35; cursor:default; }
  .homework-picker-foot { position:relative; display:flex; justify-content:flex-end; align-items:center; gap:10px; margin-top:10px; min-height:36px; }
  .homework-picker-foot #homework-picker-status { flex:1 1 auto; min-width:0; }
  .homework-picker-foot #btn-save-homework-picker { flex:0 0 auto; white-space:nowrap; margin-left:auto; }
  /* v1.6: mobile HUD has one compact bottom setting that can be dragged. */
  body.ts-mobile #hud-position-field { display:none !important; }
  body:not(.ts-mobile) #hud-mobile-setting { display:none !important; }
  body.ts-mobile .setup-layout-btn:not([data-layout="compact"]) { display:none !important; }
  body:not(.ts-mobile) .setup-layout-btn[data-layout="compact"] { display:none !important; }
  html[data-theme] #hud-mobile-setting .toggle-input-row { margin:0; }
  html[data-theme] .schedule-foot-note { display:block !important; visibility:visible !important; }
  html[data-theme] #homework-picker-status.err { color:#f87171 !important; }
  html[data-theme] #homework-picker-status.ok { color:#6bd586 !important; }
  .profile-overrides { margin-top:12px; padding-top:12px; border-top:1px solid #2a2a2a; }
  .profile-overrides .styles-head { margin-bottom:8px; }
  .activity-attempts { display:flex; flex-direction:column; gap:6px; margin-top:6px; }
  .activity-attempt-row { border:1px solid #2a2a2a; background:#101010; padding:8px 10px; font-family:var(--sans); font-size:12px; color:#e8e8e8; }
  .activity-attempt-top { display:flex; flex-wrap:wrap; gap:6px 10px; align-items:baseline; }
  .activity-attempt-badge { font-family:var(--mono); font-size:10px; text-transform:uppercase; padding:2px 6px; border:1px solid #444; color:#dcdcdc; }
  .activity-attempt-badge.is-rejected { border-color:#7a3a3a; color:#ffbcbc; }
  .activity-attempt-badge.is-accepted { border-color:#3c6b4a; color:#bdf0cc; }
  .activity-attempt-feedback { margin-top:4px; color:#b8b8b8; font-size:11.5px; overflow-wrap:anywhere; }
  .activity-retry-row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-top:8px; }
  .activity-retry-row select { flex:1 1 220px; min-width:0; }
  .activity-attempt-line { margin-top:3px; color:#9f9f9f; font-size:11.5px; }
</style>
</head>
<body>
  <canvas id="bg-ascii-canvas"></canvas>

  <div class="app-shell">
    <aside class="sidebar" aria-label="Primary navigation">
      <a class="sidebar-brand" href="https://x3studios.github.io/home/" target="_blank" rel="noopener noreferrer" aria-label="Open the TurboSparx home page">
        <img id="brand-img" class="brand-icon" alt="__APP_BRAND__" style="display:none;" onload="this.style.display='block';document.getElementById('brand-icon-fallback').style.display='none';var f=document.getElementById('app-favicon');if(f)f.href='/image.png';" onerror="this.style.display='none';document.getElementById('brand-icon-fallback').style.display='block';" />
        <span id="brand-icon-fallback" class="brand-icon icon-mask icon-brand" aria-hidden="true"></span>
        <div class="sidebar-brand-copy">
          <div class="brand-title">__APP_BRAND__</div>
        </div>
      </a>

      <nav class="sidebar-nav" aria-label="Workspace">
        <button id="btn-dashboard" class="nav-btn nav-dashboard active" type="button">
          <span class="icon-mask nav-icon icon-dashboard" aria-hidden="true"></span>
          <span>Dashboard</span>
        </button>
        <button id="btn-profiles-page" class="nav-btn nav-profiles" type="button">
          <span class="icon-mask nav-icon icon-profiles" aria-hidden="true"></span>
          <span>Profiles</span>
        </button>
        <button id="btn-queue-page" class="nav-btn nav-queue" type="button" hidden>
          <span class="icon-mask nav-icon icon-queue" aria-hidden="true"></span>
          <span>Queue</span>
        </button>
        <button id="btn-history-page" class="nav-btn nav-history" type="button">
          <span class="icon-mask nav-icon icon-history" aria-hidden="true"></span>
          <span>History</span>
        </button>
        <button id="btn-usage-page" class="nav-btn nav-usage" type="button">
          <span class="icon-mask nav-icon icon-usage" aria-hidden="true"></span>
          <span>Usage</span>
        </button>
      </nav>

      <div class="sidebar-spacer"></div>
      <button id="update-header-notice" class="update-header-notice is-current" type="button" disabled aria-live="polite">v__APP_VERSION__</button>
      <button id="btn-settings" class="nav-btn nav-settings sidebar-settings" type="button">
        <span class="icon-mask nav-icon icon-settings" aria-hidden="true"></span>
        <span>Settings</span>
      </button>
      <div id="window-controls" class="window-controls" role="group" aria-label="Window controls">
        <button id="btn-window-minimize" class="window-control-btn" type="button" aria-label="Minimize" title="Minimize"><svg class="window-control-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="butt" aria-hidden="true"><path d="M5 12h14"/></svg></button>
        <button id="btn-window-maximize" class="window-control-btn" type="button" aria-label="Maximize" title="Maximize"><svg class="window-control-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" stroke-linejoin="miter" aria-hidden="true"><rect x="5" y="5" width="14" height="14"/></svg></button>
        <button id="btn-window-close" class="window-control-btn is-close" type="button" aria-label="Close" title="Close"><svg class="window-control-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" aria-hidden="true"><path d="M5.5 5.5l13 13M18.5 5.5l-13 13"/></svg></button>
      </div>
    </aside>

    <main class="main-content">
      <div id="offline-banner" class="offline-banner" role="status" aria-live="polite" hidden>
        <span class="offline-banner-dot" aria-hidden="true"></span>
        <span>No internet</span>
        <span class="offline-banner-sub">Local pages still work. TurboSparx retries automatically when the connection returns.</span>
      </div>
      <header class="page-header">
        <div class="page-heading-group">
          <div class="page-eyebrow" hidden></div>
          <h1 id="page-heading">Dashboard</h1>
          <p id="page-description">Manage profiles, connect a model and start a study session.</p>
        </div>
      </header>

      <div class="page-content">
        <section id="dashboard-page" class="dashboard-page active">
          <div class="card session-card">
            <div class="card-head">
              <div>
                <div class="card-title">Session setup</div>
                <div class="card-sub">Your active profile and session options. Edit profile details on the Profiles page.</div>
              </div>
            </div>

            <div class="form-grid">
              <div class="field span-2">
                <span class="label">Active profile</span>
                <div class="profile-current-field">
                  <span id="f-profile-avatar" class="profile-current-avatar" aria-hidden="true"><span class="icon-mask icon-profile-title"></span><span id="f-profile-avatar-text"></span></span>
                  <div class="profile-current-copy">
                    <div id="f-profile-name" class="profile-current-name is-empty" role="status" aria-live="polite" aria-label="Active profile">No active profile</div>
                    <div id="f-profile-meta" class="profile-current-meta" aria-live="polite">No saved profile selected</div>
                  </div>
                  <button id="btn-dashboard-manage-profiles" class="btn-pill btn-soft" type="button">Manage profiles</button>
                </div>
              </div>

              <div class="field span-2" id="dashboard-school-field" hidden>
                <label class="label" for="dashboard-school-select">School for this run</label>
                <span class="ts-select-wrap">
                  <select id="dashboard-school-select" class="input" aria-label="School for this run"></select>
                  <span class="ts-select-chevron" aria-hidden="true"></span>
                </span>
                <div class="hint-small">Pick which saved school to use for this launch. Queue profiles use their own saved school.</div>
              </div>

              <div class="field span-2">
                <span class="label">AI provider</span>
                <button id="btn-open-key-settings" class="key-status-box" type="button">
                  <span class="key-status-left">
                    <span id="key-provider-logo" class="provider-logo provider-logo-gemini" aria-hidden="true"></span>
                    <span id="key-status-text"><span class="skel skel-line" style="display:inline-block; width:96px; vertical-align:middle;"></span></span>
                  </span>
                  <span class="key-status-action">Change</span>
                </button>
              </div>
            </div>

            <div class="sub-grid">
              <div class="styles-box dashboard-ai-card">
                <div class="dashboard-ai-top">
                  <div>
                    <div class="styles-head">AI assistant</div>
                    <div id="dashboard-ai-provider" class="dashboard-ai-provider">Not connected</div>
                  </div>
                  <span id="dashboard-ai-status" class="status-chip status-off">Setup needed</span>
                </div>
                <div id="dashboard-ai-model" class="dashboard-ai-model">Add an API key in Settings to choose a model.</div>
                <div id="dashboard-ai-models" class="dashboard-ai-models" aria-label="Fallback order preview"></div>
                <button id="btn-open-model-settings" class="dashboard-ai-manage" type="button">AI settings <span aria-hidden="true">&rarr;</span></button>
                <div class="dashboard-launch-row">
                  <span id="toast" class="toast"></span>
                  <span id="dashboard-validation-hint" class="validation-hint" role="status"></span>
                  <button id="btn-launch" class="btn-launch" type="button" disabled><span class="icon-mask button-icon icon-launch" aria-hidden="true"></span><span id="btn-launch-label">Start session</span><span class="launch-arrow" aria-hidden="true">&rarr;</span></button>
                </div>
              </div>

              <div class="session-box">
                <div class="styles-head">Session options</div>
                <div id="resume-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Resume previous</div>
                    <div id="resume-sub">0 solved</div>
                  </div>
                  <button id="resume-switch" class="switch" type="button" role="switch" aria-checked="false" aria-label="Resume previous"></button>
                </div>
                <div id="queue-mode-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Run saved queue</div>
                    <div id="queue-mode-sub">Run queued profiles one after another</div>
                  </div>
                  <button id="queue-mode-switch" class="switch" type="button" role="switch" aria-checked="false" aria-label="Run saved queue"></button>
                </div>
                <div id="bookwork-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Track bookwork codes</div>
                    <div id="bookwork-sub">Save answers and download a text file</div>
                  </div>
                  <button id="bookwork-switch" class="switch on" type="button" role="switch" aria-checked="true" aria-label="Track bookwork codes"></button>
                </div>
              </div>
            </div>

            <div id="queue-resume-banner" class="queue-resume-banner" hidden>
              <div class="queue-resume-copy">
                <b id="queue-resume-title">Queue paused partway</b>
                <span id="queue-resume-text" class="model-note"></span>
              </div>
              <div class="queue-resume-actions">
                <button id="btn-queue-resume" class="btn-pill btn-dark" type="button">Resume queue</button>
                <button id="btn-queue-start-over" class="btn-pill btn-soft" type="button">Start over</button>
              </div>
            </div>
          </div>

          <div class="card homework-picker-card" id="homework-picker-card">
            <div class="card-head">
              <div>
                <div class="card-title">Homework picker</div>
                <div class="card-sub">Tick the tasks TurboSparx may open and set their order. Unticked tasks are skipped. New task types appear here after Sparx shows them.</div>
              </div>
            </div>
            <div id="homework-picker-list" class="homework-picker-list"></div>
            <div class="homework-picker-foot">
              <span id="homework-picker-status" class="toast" role="status"></span>
              <button id="btn-save-homework-picker" class="btn-pill btn-dark" type="button">Save homework picker</button>
            </div>
          </div>
        </section>

        <section id="profiles-page" class="profiles-page">
          <div class="card profiles-card">
            <div class="card-head">
              <div>
                <div class="card-title">Saved profiles</div>
                <div class="card-sub">The active profile is used on the dashboard. Select another to switch.</div>
              </div>
              <button id="btn-new-profile-page" class="btn-pill btn-dark" type="button">New profile</button>
            </div>

            <div id="profile-create-panel" class="profile-create-panel" hidden>
              <div class="profile-create-head">
                <div>
                  <div id="profile-create-title" class="card-title">Create your first profile</div>
                  <div id="profile-create-hint" class="card-sub">All fields are required. You can edit these details later.</div>
                </div>
                <button id="btn-cancel-profile-create" class="btn-pill btn-soft" type="button">Cancel</button>
              </div>
              <div class="profile-create-grid">
                <div class="field"><label class="label" for="new-profile-name">Profile name</label><input id="new-profile-name" class="input" type="text" maxlength="64" placeholder="e.g. School account" autocomplete="off" required /><div class="field-error" id="err-new-profile-name"></div></div>
                <div class="field"><label class="label" for="new-profile-school">School name</label><input id="new-profile-school" class="input" type="text" placeholder="School or organisation" autocomplete="organization" required /><div class="field-error" id="err-new-profile-school"></div></div>
                <div class="field"><label class="label" for="new-profile-schools">More schools (optional, one per line)</label><textarea id="new-profile-schools" class="input" rows="2" placeholder="Second School&#10;Third School" autocomplete="off"></textarea><div class="field-error" id="err-new-profile-schools"></div></div>
                <div class="field"><label class="label" for="new-profile-login-mode">Login method</label><span class="ts-select-wrap"><select id="new-profile-login-mode" class="input" autocomplete="off"><option value="password">Sparx username and password</option><option value="microsoft">Microsoft sign in</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span><div class="login-mode-note" id="new-profile-login-hint">Use your saved Sparx username and password.</div><div class="field-error" id="err-new-profile-login-mode"></div></div>
                <div class="field" id="new-profile-username-field"><label class="label" for="new-profile-username">Sparx username</label><input id="new-profile-username" class="input" type="text" placeholder="Username" autocomplete="username" required /><div class="field-error" id="err-new-profile-username"></div></div>
                <div class="field" id="new-profile-password-field"><label class="label" for="new-profile-password">Sparx password</label><input id="new-profile-password" class="input" type="password" placeholder="Password" autocomplete="new-password" required /><div class="field-error" id="err-new-profile-password"></div></div>
                <div class="field"><label class="label" for="new-profile-delay">Answer delay (seconds)</label><input id="new-profile-delay" class="input" type="number" min="0" max="60" step="1" value="2" autocomplete="off" required /><div class="field-error" id="err-new-profile-delay"></div></div>
              </div>
              <div class="profile-overrides">
                <div class="styles-head">Profile overrides <span class="model-note">Leave any field empty to follow global settings.</span></div>
                <div class="profile-create-grid">
                  <div class="field"><label class="label" for="new-profile-provider">Provider override</label><span class="ts-select-wrap"><select id="new-profile-provider" class="input"><option value="">Use global provider</option><option value="gemini">Google Gemini</option><option value="openai">OpenAI API</option><option value="deepseek">DeepSeek</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span></div>
                  <div class="field"><label class="label" for="new-profile-model-order">Model order override</label><textarea id="new-profile-model-order" class="input" rows="2" placeholder="provider:model, provider:model — empty follows global"></textarea><div class="hint-small">One provider:model per line or comma-separated. Saved fallback order stays unchanged.</div></div>
                  <div class="field"><label class="label" for="new-profile-delay-override">Delay override (seconds)</label><input id="new-profile-delay-override" class="input" type="number" min="0" max="60" step="1" placeholder="Use saved profile delay" /></div>
                  <div class="field"><label class="label" for="new-profile-hud-layout">HUD layout override</label><span class="ts-select-wrap"><select id="new-profile-hud-layout" class="input"><option value="">Use global layout</option><option value="top-wide">Top - Long</option><option value="side-left">Left sidebar</option><option value="side-right">Right sidebar</option><option value="corner">Corner</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span></div>
                  <div class="field"><label class="label" for="new-profile-browser">Browser override</label><span class="ts-select-wrap"><select id="new-profile-browser" class="input"><option value="">Use global browser</option><option value="auto">Automatic - Windows default</option><option value="edge">Microsoft Edge</option><option value="chrome">Google Chrome</option><option value="firefox">Mozilla Firefox</option><option value="brave">Brave</option><option value="safari">Safari (macOS and iOS)</option><option value="chromium">Playwright Chromium</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span></div>
                  <div class="field"><label class="label" for="new-profile-study-mode">Study mode override</label><span class="ts-select-wrap"><select id="new-profile-study-mode" class="input"><option value="">Use global study mode</option><option value="true">On</option><option value="false">Off</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span></div>
                </div>
              </div>
              <div class="profile-create-footer"><span id="profile-create-message" class="toast"></span><button id="btn-create-profile" class="btn-pill btn-dark" type="button" disabled>Create profile</button></div>
            </div>

            <div id="profile-active-section" class="profile-active-card is-empty">
              <div class="profile-active-head">
                <span class="profile-active-kicker">Active profile</span>
              </div>
              <div id="profile-selected-strip" class="profile-selected-strip">
                <div class="profile-selected-main">
                  <span id="profile-page-avatar" class="profile-selected-avatar" aria-hidden="true"><span class="icon-mask icon-profile-title"></span></span>
                  <div class="profile-selected-copy">
                    <div id="profile-page-summary" class="profile-selected-title">No active profile</div>
                    <div id="profile-page-meta" class="profile-selected-meta">Create a profile or choose one from the list below.</div>
                  </div>
                </div>
                <div class="profile-selected-actions">
                  <button id="btn-edit-profile-page" class="btn-pill btn-soft" type="button" disabled>Edit</button>
                  <button id="btn-delete-profile-page" class="btn-pill btn-danger" type="button" disabled>Delete</button>
                  <button id="btn-open-dashboard-profile" class="btn-pill btn-soft" type="button" disabled>Open on dashboard</button>
                </div>
              </div>
            </div>

            <div id="profile-other-section">
              <div class="profile-list-head"><span>Other profiles</span><span id="profile-other-count" class="model-note"></span></div>
              <div id="profile-search-wrap" class="search-wrap"><input id="profile-search-page" class="search-input" type="text" placeholder="Search profiles..." /></div>
              <div id="profile-list-page" class="profile-list"></div>
            </div>
          </div>
        </section>

        <section id="history-page" class="history-page">
          <div id="recent-activity-wrap">
            <div class="card-head">
              <div>
                <div class="card-title">Session history</div>
                <div class="card-sub">Every completed session is listed here. Search or filter by date, open a session to review its log, or export its bookwork as a .txt file.</div>
              </div>
            </div>
            <div class="filter-row activity-filters">
              <input id="recent-search" class="search-input filter-search" type="search" placeholder="Search sessions by profile, model or bookwork..." aria-label="Search sessions" />
              <label class="filter-date"><span>From</span><input id="recent-from" class="input" type="date" aria-label="Filter sessions from date" /></label>
              <label class="filter-date"><span>To</span><input id="recent-to" class="input" type="date" aria-label="Filter sessions to date" /></label>
            </div>
            <div id="recent-activity-row" class="activity-row"><div class="activity-empty">No completed sessions yet.</div></div>
          </div>
        </section>

        <section id="queue-page" class="queue-page">
          <div class="card queue-card" id="queue-card">
            <div class="card-head">
              <div>
                <div class="card-title">Profile queue</div>
                <div class="card-sub">Add saved profiles in the order they should run. Drag rows or use the arrows to reorder. TurboSparx signs out after each profile and signs in with the next one.</div>
              </div>
              <span id="queue-count" class="model-note">0 profiles</span>
            </div>
            <div class="queue-add-row">
              <span class="ts-select-wrap"><select id="queue-profile-select" class="input" aria-label="Profile to add to queue"></select><span class="ts-select-chevron" aria-hidden="true"></span></span>
              <button id="btn-queue-add" class="btn-pill btn-soft" type="button">Add to queue</button>
              <button id="btn-queue-clear" class="btn-pill btn-soft" type="button">Clear</button>
            </div>
            <div id="queue-list-page" class="queue-list" aria-label="Queued profiles"></div>
            <div class="queue-foot">
              <div id="queue-enable-row" class="queue-enable-row">
                <span>
                  <b>Enable queue mode</b>
                  <span class="model-note">Runs every queued profile in order and changes the dashboard button to Start queue.</span>
                </span>
                <button id="queue-enable-switch" class="switch" type="button" role="switch" aria-checked="false" aria-label="Enable queue mode"></button>
              </div>
              <div class="queue-actions">
                <span id="queue-message" class="toast" role="status"></span>
                <button id="btn-queue-save" class="btn-pill btn-dark" type="button">Save queue</button>
              </div>
            </div>
          </div>
        </section>

        <div id="usage-page" class="usage-page">
          <div class="card usage-stats-card">
            <div class="usage-grid">
              <div class="usage-stat"><div class="usage-lbl">Tokens used</div><div id="page-u-tokens" class="usage-val">0</div><div id="page-u-inout" class="usage-sub">0 input / 0 output</div></div>
              <div class="usage-stat"><div class="usage-lbl">API requests</div><div id="page-u-calls" class="usage-val">0</div><div class="usage-sub">Sent to your provider</div></div>
              <div class="usage-stat"><div class="usage-lbl">Cache hits</div><div id="page-u-cache" class="usage-val">0</div><div class="usage-sub">Answers reused locally</div></div>
              <div class="usage-stat"><div class="usage-lbl">Tokens saved</div><div id="page-u-saved" class="usage-val">0</div><div class="usage-sub">Estimated from cache</div></div>
            </div>
          </div>
          <div class="card">
            <div class="card-head">
              <div>
                <div class="card-title">Daily token usage</div>
                <div class="card-sub">Search and filter your usage history by date range.</div>
              </div>
            </div>
            <div class="filter-row usage-filters">
              <input id="usage-search" class="search-input filter-search" type="search" placeholder="Search usage history by date or count..." aria-label="Search usage history" />
              <label class="filter-date"><span>From</span><input id="usage-from" class="input" type="date" aria-label="Filter usage history from date" /></label>
              <label class="filter-date"><span>To</span><input id="usage-to" class="input" type="date" aria-label="Filter usage history to date" /></label>
            </div>
            <div id="usage-chart" class="usage-chart"></div>
            <div id="usage-history-list" class="usage-history-list" aria-label="Daily usage list"></div>
          </div>
          <div class="card">
            <div class="card-head">
              <div><div class="card-title">AI providers</div><div class="card-sub">Providers with a saved API key.</div></div>
              <button id="btn-open-settings-from-usage" class="btn-pill btn-soft" type="button">Manage</button>
            </div>
            <div id="usage-provider-list" class="provider-status-list"><div class="provider-status-empty">No AI provider connected yet.</div></div>
          </div>
        </div>

        <!-- Settings Page -->
        <div id="settings-page" class="settings-page" aria-labelledby="settings-title">
          <div class="card settings-card">
            <div class="modal-head">
              <div>
                <div id="settings-title" class="card-title">Settings</div>
                <div class="card-sub">AI provider, usage limits, HUD position, browser and app storage.</div>
              </div>
              <button id="btn-close-settings" class="close-btn" type="button" aria-label="Return to dashboard">&times;</button>
            </div>

            <div class="tab-bar" role="tablist">
              <button id="tab-btn-api" class="tab-btn active" type="button" data-tab="api" role="tab">AI &amp; Usage</button>
              <button id="tab-btn-storage" class="tab-btn" type="button" data-tab="storage" role="tab">Storage &amp; Reset</button>
              <button id="tab-btn-phone" class="tab-btn" type="button" data-tab="phone" role="tab">Phone &amp; Tablet</button>
            </div>

            <!-- TAB 1: AI & USAGE -->
            <div id="tab-pane-api" class="tab-pane active">
              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">AI provider</div>
                  <div class="section-desc">Choose a provider and connect its API key. Keys are stored locally in encrypted form.</div>
                </div>
                <div class="provider-grid">
                  <div class="field">
                    <label class="label" for="provider-select-trigger">Provider</label>
                    <div class="provider-select-wrap">
                      <button id="provider-select-trigger" class="input provider-select-trigger" type="button"
                        role="combobox" aria-haspopup="listbox" aria-controls="provider-select-menu" aria-expanded="false">
                        <span id="f-provider-logo" class="provider-logo provider-logo-gemini" aria-hidden="true"></span>
                        <span id="provider-select-value" class="provider-select-value">Google Gemini</span>
                        <span class="provider-select-chevron ts-select-chevron" aria-hidden="true"></span>
                      </button>
                      <div id="provider-select-menu" class="provider-select-menu" role="listbox" aria-label="AI provider" hidden>
                        <button class="provider-option" type="button" role="option" data-provider="gemini" aria-selected="true">
                          <span class="provider-logo provider-logo-gemini" aria-hidden="true"></span><span>Google Gemini</span><span class="provider-option-check" aria-hidden="true">✓</span>
                        </button>
                        <button class="provider-option" type="button" role="option" data-provider="openai" aria-selected="false">
                          <span class="provider-logo provider-logo-openai" aria-hidden="true"></span><span>OpenAI API</span><span class="provider-option-check" aria-hidden="true">✓</span>
                        </button>
                        <button class="provider-option" type="button" role="option" data-provider="deepseek" aria-selected="false">
                          <span class="provider-logo provider-logo-deepseek" aria-hidden="true"></span><span>DeepSeek</span><span class="provider-option-check" aria-hidden="true">✓</span>
                        </button>
                      </div>
                      <select id="f-provider" class="input provider-native-select" aria-hidden="true" tabindex="-1">
                        <option value="gemini">Google Gemini</option><option value="openai">OpenAI API</option><option value="deepseek">DeepSeek</option>
                      </select>
                    </div>
                  </div>
                  <div class="field">
                    <label class="label" for="f-apikey">API key <span id="key-storage-badge" class="sec-badge">Not configured</span></label>
                    <div class="input-wrap has-actions">
                      <input id="f-apikey" class="input" type="password" placeholder="Paste your provider API key..." autocomplete="off" spellcheck="false" />
                      <div class="input-actions">
                        <button id="btn-toggle-key" class="input-action-btn input-action-icon" type="button" aria-label="Show API key" aria-pressed="false" title="Show API key">
                          <svg class="icon-eye-open" viewBox="0 0 24 24" aria-hidden="true"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path><circle cx="12" cy="12" r="3"></circle></svg>
                          <svg class="icon-eye-off" viewBox="0 0 24 24" aria-hidden="true"><path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"></path><path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"></path><path d="M14.12 14.12a3 3 0 1 1-4.24-4.24"></path><line x1="1" y1="1" x2="23" y2="23"></line></svg>
                        </button>
                        <button id="btn-clear-key" class="input-action-btn input-action-danger" type="button">Clear</button>
                      </div>
                    </div>
                    <div id="key-masked-hint" class="hint-small">This is separate from a ChatGPT or Gemini app subscription.</div>
                  </div>
                </div>
                <div id="gemini-plan-row" class="gemini-plan-row">
                  <div class="field">
                    <label class="label" for="f-gemini-plan">Gemini plan</label>
                    <span class="ts-select-wrap">
                      <select id="f-gemini-plan" class="input">
                        <option value="free">Free plan</option>
                        <option value="paid">Paid plan</option>
                      </select>
                      <span class="ts-select-chevron" aria-hidden="true"></span>
                    </span>
                  </div>
                  <div id="gemini-plan-hint" class="hint-small">Free plan checks free Gemini models only. Paid Gemini models stay locked.</div>
                </div>
                <div class="verify-row">
                  <div id="provider-key-status" class="hint-small">No provider checked yet.</div>
                  <button id="btn-discover-models" class="btn-pill btn-soft" type="button">Verify &amp; load models</button>
                </div>

                <section class="model-manager-panel" aria-label="Available AI models">
                  <div class="model-manager-heading">
                    <div>
                      <div class="styles-head">Available models</div>
                      <div id="model-provider-caption" class="model-note">Verify a key to load this provider's models.</div>
                    </div>
                    <input id="model-search" class="search-input model-search" type="search" placeholder="Search models..." aria-label="Search available models" />
                  </div>
                  <div class="model-manager-controls">
                    <div class="model-filter-row" role="group" aria-label="Filter models by access tier">
                      <button class="model-filter active" type="button" data-model-tier-filter="all" aria-pressed="true">All</button>
                      <button class="model-filter" type="button" data-model-tier-filter="free" aria-pressed="false">Free</button>
                      <button class="model-filter" type="button" data-model-tier-filter="paid" aria-pressed="false">Paid</button>
                    </div>
                    <span id="model-manager-hint" class="model-manager-hint">Free models are checked automatically. Drag available rows to change fallback order. Paid Gemini models are locked on the free plan.</span>
                  </div>
                  <div class="model-list-wrap" id="model-list-wrap">
                    <div class="model-list" id="model-list">
                      <div class="model-note model-empty">Connect a provider key to see its models.</div>
                    </div>
                  </div>
                </section>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Usage limits</div>
                  <div class="section-desc">Optional limits for each study session. Set a cap to 0 to turn it off.</div>
                </div>
                <div class="form-grid">
                  <div class="field">
                    <label class="label" for="f-token-cap">Token cap per session</label>
                    <input id="f-token-cap" class="input" type="number" min="0" step="10000" placeholder="e.g. 500000" />
                    <div class="cap-presets">
                      <button class="chip-btn" type="button" data-tok="0">Unlimited</button>
                      <button class="chip-btn" type="button" data-tok="100000">100k</button>
                      <button class="chip-btn" type="button" data-tok="500000">500k</button>
                      <button class="chip-btn" type="button" data-tok="1000000">1M</button>
                    </div>
                  </div>
                  <div class="field">
                    <label class="label" for="f-spend-cap">Spending cap (USD)</label>
                    <input id="f-spend-cap" class="input" type="number" min="0" step="0.05" placeholder="e.g. 1.00" />
                    <div class="cap-presets">
                      <button class="chip-btn" type="button" data-usd="0">Off</button>
                      <button class="chip-btn" type="button" data-usd="0.25">$0.25</button>
                      <button class="chip-btn" type="button" data-usd="1.00">$1.00</button>
                      <button class="chip-btn" type="button" data-usd="5.00">$5.00</button>
                    </div>
                  </div>
                  <div class="field">
                    <label class="label" for="f-currency">Cost currency</label>
                    <span class="ts-select-wrap">
                      <select id="f-currency" class="input">
                        <option value="USD">USD - US dollar ($)</option>
                        <option value="GBP">GBP - British pound (£)</option>
                        <option value="EUR">EUR - Euro (€)</option>
                      </select>
                      <span class="ts-select-chevron" aria-hidden="true"></span>
                    </span>
                  </div>
                  <div class="field">
                    <label class="label" for="f-currency-rate">Manual rate (1 USD =)</label>
                    <input id="f-currency-rate" class="input" type="number" min="0.0001" step="0.0001" placeholder="e.g. 0.79" />
                    <div id="currency-rate-hint" class="hint-small">Costs show in your chosen currency. USD rate is fixed at 1.</div>
                  </div>
                </div>
                <div class="field cap-action-field">
                  <label class="label" for="f-cap-action">When a cap is reached</label>
                  <span class="ts-select-wrap">
                    <select id="f-cap-action" class="input">
                      <option value="pause">Pause the session</option>
                      <option value="stop">Stop the session</option>
                    </select>
                    <span class="ts-select-chevron" aria-hidden="true"></span>
                  </span>
                </div>

                <div class="usage-panel">
                  <div class="usage-panel-head">
                    <div>
                      <div class="usage-panel-title">Session usage</div>
                      <div class="usage-panel-sub">1 credit = 1,000 tokens reported by your provider.</div>
                    </div>
                    <div class="usage-panel-actions">
                      <button id="btn-reset-session-usage" class="btn-pill btn-soft" type="button">Reset session</button>
                      <button id="btn-reset-all-usage" class="btn-pill btn-danger" type="button">Reset all</button>
                    </div>
                  </div>
                  <div class="usage-grid">
                    <div class="usage-stat">
                      <div class="usage-lbl">Credits used</div>
                      <div id="u-credits" class="usage-val">0.00 cr</div>
                      <div id="u-calls" class="usage-sub">0 API calls</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Total tokens</div>
                      <div id="u-tokens" class="usage-val">0</div>
                      <div id="u-inout" class="usage-sub">0 in / 0 out</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Est. spend</div>
                      <div id="u-cost" class="usage-val">$0.0000</div>
                      <div id="u-lifetime" class="usage-sub">Lifetime: $0.0000</div>
                    </div>
                    <div class="usage-stat">
                      <div class="usage-lbl">Crop savings</div>
                      <div id="u-crop" class="usage-val">--</div>
                      <div class="usage-sub">Pixels trimmed</div>
                    </div>
                  </div>
                  <div class="cap-progress">
                    <div class="cap-progress-labels">
                      <span id="u-cap-label">No cap configured</span>
                      <span id="u-cap-pct">0%</span>
                    </div>
                    <div class="cap-bar-track"><div id="u-cap-fill" class="cap-bar-fill"></div></div>
                  </div>
                </div>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Browser</div>
                  <div class="section-desc">The browser Sparx opens in. Automatic follows your Windows default browser.</div>
                </div>
                <div class="form-grid">
                  <div class="field">
                    <label class="label" for="f-browser">Browser</label>
                    <span class="ts-select-wrap">
                      <select id="f-browser" class="input">
                        <option value="auto">Automatic - Windows default (recommended)</option>
                        <option value="edge">Microsoft Edge</option>
                        <option value="chrome">Google Chrome</option>
                        <option value="firefox">Mozilla Firefox</option>
                        <option value="brave">Brave</option>
                        <option value="safari">Safari (macOS and iOS)</option>
                        <option value="chromium">Playwright Chromium</option>
                      </select>
                      <span class="ts-select-chevron" aria-hidden="true"></span>
                    </span>
                    <div class="hint-small">If your chosen browser is unavailable, TurboSparx falls back to Windows default, then Edge, Chrome, Brave, Safari or the built-in Chromium backup.</div>
                  </div>
                </div>
              </section>

              <section class="settings-section" id="background-performance-section">
                <div class="section-heading">
                  <div class="section-title">Background animation</div>
                  <div class="section-desc">Choose how smoothly the animated background runs. 60 FPS is the normal setting; lower rates or Off reduce CPU use. Off shows one random still frame each time the app opens.</div>
                </div>
                <div class="form-grid">
                  <div class="field ascii-fps-block">
                    <span class="label" id="ascii-fps-label">Animation frame rate</span>
                    <input id="f-ascii-fps" type="hidden" value="60" />
                    <div id="ascii-fps-options" class="ascii-fps-options" role="group" aria-labelledby="ascii-fps-label">
                      <button class="ascii-fps-option" type="button" data-ascii-fps="off" aria-pressed="false">Off</button>
                      <button class="ascii-fps-option" type="button" data-ascii-fps="5" aria-pressed="false">5 FPS</button>
                      <button class="ascii-fps-option" type="button" data-ascii-fps="15" aria-pressed="false">15 FPS</button>
                      <button class="ascii-fps-option" type="button" data-ascii-fps="24" aria-pressed="false">24 FPS</button>
                      <button class="ascii-fps-option" type="button" data-ascii-fps="30" aria-pressed="false">30 FPS</button>
                      <button class="ascii-fps-option" type="button" data-ascii-fps="60" aria-pressed="false">60 FPS</button>
                    </div>
                    <div class="ascii-custom-fps">
                      <label class="label" for="f-ascii-custom-fps">Custom FPS</label>
                      <div class="ascii-custom-fps-row">
                        <input id="f-ascii-custom-fps" class="input" type="number" inputmode="numeric" min="1" max="360" step="1" placeholder="Enter 1-360" />
                        <button id="btn-apply-custom-fps" class="btn-pill btn-soft" type="button">Apply</button>
                      </div>
                      <div class="hint-small">Enter any whole number from 1 to 360. Actual FPS cannot exceed your display or browser limit.</div>
                    </div>
                    <label class="toggle-input-row ascii-reactivity-row" for="f-ascii-mouse-reactivity">
                      <span>
                        <b>React to mouse</b>
                        <span class="model-note">Let the background waves respond as your pointer moves.</span>
                      </span>
                      <input id="f-ascii-mouse-reactivity" type="checkbox" checked />
                    </label>
                    <div class="hint-small">Changes apply immediately and are saved with Settings. Animation pauses automatically when the app is hidden or unfocused.</div>
                  </div>
                </div>
              </section>

              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Question HUD</div>
                  <div class="section-desc">Pick where the progress panel sits while a session is running.</div>
                </div>
                <div class="form-grid">
                  <div class="field" id="hud-position-field">
                    <label class="label" for="f-layout">Position</label>
                    <span class="ts-select-wrap"><select id="f-layout" class="input"><option value="top-wide">Top - Long</option><option value="side-left">Left sidebar</option><option value="side-right">Right sidebar</option><option value="corner">Corner</option></select><span class="ts-select-chevron" aria-hidden="true"></span></span>
                    <div class="hint-small">Applies when the next session starts.</div>
                  </div>
                  <div class="field" id="hud-mobile-setting" hidden>
                    <label class="toggle-input-row" for="f-hud-compact">
                      <span>
                        <b>Compact HUD</b>
                        <span class="model-note">A small compact HUD sits at the bottom of the screen. Drag it to move it.</span>
                      </span>
                      <input id="f-hud-compact" type="checkbox" checked />
                    </label>
                  </div>
                  <label class="toggle-input-row" for="f-smart-save">
                    <span>
                      <b>Smart Save</b>
                      <span class="model-note">Uses the fastest suitable text model for written questions and a vision model when an image is detected.</span>
                    </span>
                    <input id="f-smart-save" type="checkbox" checked />
                  </label>
                  <label class="toggle-input-row" for="f-study-mode">
                    <span>
                      <b>Study mode</b>
                      <span class="model-note">Show the answer in the HUD and pause instead of submitting. Enter it yourself, then press Resume.</span>
                    </span>
                    <input id="f-study-mode" type="checkbox" />
                  </label>
                </div>
              </section>

              <section class="settings-section" id="hotkeys-section">
                <div class="section-heading">
                  <div class="section-title">Global hotkeys</div>
                  <div class="section-desc">Control a running session from any window. Click a box and press a modifier plus a letter or number, for example alt+h. Saved with Settings.</div>
                </div>
                <div class="form-grid hotkey-grid">
                  <div class="field">
                    <label class="label" for="f-hotkey-pause">Pause / Resume</label>
                    <button id="f-hotkey-pause" class="input hotkey-record" type="button" aria-label="Record Pause / Resume hotkey">alt+h</button>
                  </div>
                  <div class="field">
                    <label class="label" for="f-hotkey-skip">Skip Question</label>
                    <button id="f-hotkey-skip" class="input hotkey-record" type="button" aria-label="Record Skip Question hotkey">alt+s</button>
                  </div>
                  <div class="field">
                    <label class="label" for="f-hotkey-stop">Stop after current</label>
                    <button id="f-hotkey-stop" class="input hotkey-record" type="button" aria-label="Record Stop after current hotkey">ctrl+o</button>
                  </div>
                  <div class="field">
                    <label class="label" for="f-hotkey-screenshot">Recapture Screenshot</label>
                    <button id="f-hotkey-screenshot" class="input hotkey-record" type="button" aria-label="Record Recapture Screenshot hotkey">alt+r</button>
                  </div>
                </div>
              </section>

              <section class="settings-section" id="shortcuts-section">
                <div class="section-heading">
                  <div class="section-title">Shortcuts</div>
                  <div class="section-desc">Create a Desktop or Start Menu shortcut that launches TurboSparx. Shortcuts follow the install folder when updates rename it.</div>
                </div>
                <div class="shortcut-row">
                  <button id="btn-create-desktop-shortcut" class="btn-pill btn-soft" type="button">Create Desktop shortcut</button>
                  <button id="btn-create-startmenu-shortcut" class="btn-pill btn-soft" type="button">Create Start Menu shortcut</button>
                  <span id="shortcut-status" class="hint-small" role="status"></span>
                </div>
              </section>

              <section class="settings-section" id="schedules-section">
                <div class="section-heading">
                  <div class="section-title">Scheduled runs</div>
                  <div class="section-desc">Pick days and a time for TurboSparx to launch minimized, run your saved queue from start to finish and show a Windows notification when it is done. Windows Task Scheduler runs it, so TurboSparx does not need to be open.</div>
                </div>
                <div class="schedule-panel">
                  <div class="schedule-panel-head">
                    <div>
                      <div class="schedule-panel-title">Saved scheduled runs</div>
                      <div id="schedule-count" class="schedule-panel-sub">No scheduled runs saved yet.</div>
                    </div>
                  </div>
                  <div id="schedule-list" class="schedule-list"><div class="schedule-empty">No scheduled runs yet. Choose days and a time below, then add one.</div></div>
                  <div class="schedule-editor">
                    <div class="schedule-editor-head">
                      <div class="schedule-editor-title">Add a scheduled run</div>
                      <div class="schedule-editor-sub">Each scheduled run always works through your saved queue in order.</div>
                    </div>
                    <div class="schedule-field">
                      <span class="label">Days</span>
                      <div class="schedule-days" role="group" aria-label="Days of the week">
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="1" /> Mon</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="2" /> Tue</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="3" /> Wed</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="4" /> Thu</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="5" /> Fri</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="6" /> Sat</label>
                        <label class="schedule-day-chip"><input type="checkbox" class="schedule-day" data-day="0" /> Sun</label>
                      </div>
                    </div>
                    <div class="schedule-time-row">
                      <div class="field">
                        <span class="label" id="schedule-time-label">Time</span>
                        <input id="schedule-time" type="hidden" value="18:00" />
                        <button id="schedule-time-display" class="input schedule-time-display" type="button" aria-haspopup="dialog" aria-expanded="false" aria-controls="schedule-time-panel" aria-labelledby="schedule-time-label schedule-time-display-value">
                          <span id="schedule-time-display-value">18:00</span>
                          <span class="schedule-time-caret ts-select-chevron" aria-hidden="true"></span>
                        </button>
                        <div id="schedule-time-panel" class="schedule-time-panel" role="dialog" aria-modal="false" aria-label="Choose a scheduled run time" hidden>
                          <div class="schedule-time-panel-head">
                            <span class="schedule-time-panel-title">Choose a time</span>
                            <span id="schedule-time-panel-value" class="schedule-time-panel-value">18:00</span>
                          </div>
                          <div class="schedule-time-presets" role="group" aria-label="Common times">
                            <button type="button" class="schedule-time-preset" data-schedule-preset="06:00">06:00</button>
                            <button type="button" class="schedule-time-preset" data-schedule-preset="09:00">09:00</button>
                            <button type="button" class="schedule-time-preset" data-schedule-preset="12:00">12:00</button>
                            <button type="button" class="schedule-time-preset" data-schedule-preset="15:00">15:00</button>
                            <button type="button" class="schedule-time-preset" data-schedule-preset="18:00">18:00</button>
                            <button type="button" class="schedule-time-preset" data-schedule-preset="21:00">21:00</button>
                          </div>
                          <div class="schedule-time-cols">
                            <div class="schedule-time-col">
                              <span class="schedule-time-col-label">Hour</span>
                              <div id="schedule-time-hours" class="schedule-time-options" role="group" aria-label="Hour"></div>
                            </div>
                            <div class="schedule-time-col">
                              <span class="schedule-time-col-label">Minute</span>
                              <div id="schedule-time-minutes" class="schedule-time-options" role="group" aria-label="Minute"></div>
                            </div>
                          </div>
                          <div class="schedule-time-panel-foot">
                            <button id="schedule-time-done" class="btn-pill btn-soft" type="button">Done</button>
                          </div>
                        </div>
                      </div>
                      <div id="schedule-time-summary" class="schedule-time-summary">Pick at least one day to add a scheduled run.</div>
                      <button id="btn-add-schedule" class="btn-pill btn-soft" type="button">Add scheduled run</button>
                    </div>
                    <input id="schedule-queue" type="checkbox" checked hidden />
                    <div id="schedule-status" class="hint-small" role="status"></div>
                  </div>
                  <div class="schedule-panel-foot">
                    <div class="schedule-foot-note">Uses Windows Task Scheduler for every enabled run.</div>
                    <button id="btn-save-schedules" class="btn-pill btn-dark" type="button">Save schedules</button>
                  </div>
                </div>
              </section>
            </div>

            <!-- TAB 2: STORAGE & RESET -->
            <div id="tab-pane-storage" class="tab-pane">
              <div class="storage-panel">
                <div class="storage-head">
                  <div>
                    <div class="storage-label">Downloads &amp; cache</div>
                    <div class="storage-total"><b id="storage-total-size">--</b> total across all tracked files</div>
                    <div class="storage-sub">TurboSparx downloads, browser data and cached AI answers. The total includes files that Clear downloads &amp; cache keeps.</div>
                  </div>
                  <button id="btn-refresh-storage" class="btn-pill btn-soft" type="button">Recalculate</button>
                </div>

                <details class="storage-details">
                  <summary>See what gets removed and kept</summary>
                  <div class="storage-details-body">
                    <div class="storage-section-label">Removed by Clear downloads &amp; cache</div>
                    <div id="storage-list" class="storage-list"><div class="model-note">Calculating sizes...</div></div>
                    <div class="storage-section-label">Kept safe</div>
                    <div id="storage-kept-list" class="storage-list"></div>
                  </div>
                </details>

                <div class="maint-section-label">Updates</div>
                <div class="maint-card update-card" id="update-card">
                  <div class="update-head">
                    <div class="maint-copy">
                      <div class="maint-title">GitHub updates <button id="update-version-chip" class="sec-badge update-version-chip" type="button" title="View changelog" aria-label="View changelog">v__APP_VERSION__</button></div>
                      <div class="maint-desc">Checks GitHub for the latest stable release only. Drafts and pre-releases are ignored, and the ZIP is validated and staged before it can install. With Automatic updates on, a new release found when TurboSparx opens is downloaded and staged automatically in the background; TurboSparx never closes or restarts on its own. Click the yellow update prompt to download it (or, once staged, to restart and install). With it off, TurboSparx only reports that an update is available so you can download and install it manually.</div>
                    </div>
                    <div class="update-actions">
                      <button id="btn-open-changelog" class="btn-pill btn-soft" type="button">View changelog</button>
                      <button id="btn-check-update" class="btn-pill btn-soft" type="button">Check for updates</button>
                      <button id="btn-apply-update" class="btn-pill btn-dark" type="button" hidden disabled>Update now</button>
                    </div>
                  </div>
                  <div id="update-status-text" class="update-status-text">Not checked yet.</div>
                  <label class="update-toggle-row" for="f-auto-update">
                    <span>
                      <b>Automatic updates</b>
                      <span class="model-note">Install new stable releases automatically when TurboSparx opens. Turn off to only be notified and update manually from Settings.</span>
                    </span>
                    <input id="f-auto-update" type="checkbox" checked />
                  </label>
                  <div id="update-message" class="update-message" role="status"></div>
                </div>
                <div class="maint-section-label">Maintenance</div>
                <div class="maint-card">
                  <div class="maint-copy">
                    <div class="maint-title">Clear downloads &amp; cache</div>
                    <div class="maint-desc">Frees space by removing downloads, browser data and cached answers. TurboSparx restarts and downloads fresh copies. Profiles, keys and usage history stay.</div>
                  </div>
                  <div class="maint-action">
                    <span id="clear-cache-size" class="maint-action-note" title="Approximate space freed by this action">~-- MB</span>
                    <button id="btn-clear-cache" class="btn-pill btn-danger-outline" type="button">Clear &amp; re-download</button>
                  </div>
                </div>
                <div class="maint-card">
                  <div class="maint-copy">
                    <div class="maint-title">Setup wizard</div>
                    <div class="maint-desc">Walk through HUD position, AI provider and browser choice again. Your profiles, keys and history stay.</div>
                  </div>
                  <button id="btn-rerun-wizard" class="btn-pill btn-soft" type="button">Run setup again</button>
                </div>
                <div class="maint-card is-danger">
                  <div class="maint-copy">
                    <div class="maint-title">Uninstall TurboSparx</div>
                    <div class="maint-desc">Closes TurboSparx and permanently deletes the whole app folder, including profiles, API keys, history and downloads. This cannot be undone.</div>
                  </div>
                  <button id="btn-uninstall-app" class="btn-pill btn-uninstall" type="button">Uninstall</button>
                </div>
              </div>
            </div>

            <!-- TAB 3: PHONE & TABLET -->
            <div id="tab-pane-phone" class="tab-pane">
              <section class="settings-section">
                <div class="section-heading">
                  <div class="section-title">Phone &amp; tablet companion</div>
                  <div id="pairing-section-desc" class="section-desc">Connect the standalone TurboSparx Android or iOS app to this PC with a pairing code. Both devices need to be on the same home Wi-Fi; the mobile app also works on its own without pairing.</div>
                </div>
                <div id="pairing-pc-panel" class="pairing-card">
                  <div class="pairing-card-title">Pair a phone or tablet on this PC</div>
                  <div class="pairing-card-desc">The Android and iOS apps work on their own. Pairing lets your phone or tablet control TurboSparx on this PC over home Wi-Fi when you are at home. Pairing lasts until you disconnect. Keep TurboSparx open on this PC and connect both devices to the same Wi-Fi network.</div>
                  <div class="pairing-actions">
                    <button id="btn-generate-pairing-code" class="btn-pill btn-dark" type="button">Generate pairing code</button>
                    <span id="pairing-status" class="pairing-status" role="status"></span>
                  </div>
                  <div id="pairing-code-box" class="pairing-code-row" hidden>
                    <span id="pairing-code" class="pairing-code">---</span>
                    <div class="pairing-code-meta">
                      <span id="pairing-code-countdown">Enter this code in the app's Settings &gt; Phone &amp; Tablet.</span>
                      <span>Code expires after 10 minutes. Generate a new code any time.</span>
                    </div>
                  </div>
                  <div id="pairing-addresses-wrap" class="pairing-addresses-wrap" hidden>
                    <div class="pairing-field-label">PC address to enter on your phone or tablet</div>
                    <ul id="pairing-addresses" class="pairing-address-list"></ul>
                  </div>
                  <div id="pairing-devices-wrap" class="pairing-devices-wrap" hidden>
                    <div class="pairing-field-label">Paired devices</div>
                    <div id="pairing-devices" class="pairing-devices"></div>
                    <div class="pairing-actions">
                      <button id="btn-revoke-pairing" class="pairing-revoke-btn" type="button" hidden>Disconnect all devices</button>
                    </div>
                  </div>
                </div>
                <div id="pairing-mobile-panel" class="pairing-card" hidden>
                  <div class="pairing-card-title">Connect to TurboSparx on your PC</div>
                  <div class="pairing-card-desc">This app works fully on its own. To control TurboSparx on your PC while you are at home, open Settings &gt; Phone &amp; Tablet on the PC, generate a pairing code and enter the PC address and code below. Both devices must be on the same home Wi-Fi.</div>
                  <div class="pairing-form-grid">
                    <div class="pairing-field">
                      <label class="pairing-field-label" for="mobile-pairing-url">PC address</label>
                      <input id="mobile-pairing-url" class="input" type="url" inputmode="url" placeholder="http://192.168.1.20:8765/" autocomplete="off" spellcheck="false" />
                    </div>
                    <div class="pairing-field">
                      <label class="pairing-field-label" for="mobile-pairing-code">Pairing code</label>
                      <input id="mobile-pairing-code" class="input" type="text" placeholder="ABC-DEF" maxlength="9" autocomplete="off" autocapitalize="characters" spellcheck="false" />
                    </div>
                  </div>
                  <div class="pairing-actions">
                    <button id="btn-mobile-pair" class="btn-pill btn-dark" type="button">Pair with PC</button>
                    <button id="btn-mobile-unpair" class="btn-pill btn-soft" type="button" hidden>Disconnect from PC</button>
                    <span id="mobile-pairing-status" class="pairing-status" role="status">Standalone: this app is working on this device and is not paired to a PC.</span>
                  </div>
                </div>
              </section>
            </div>

            <div class="modal-footer">
              <span id="settings-toast" class="toast"></span>
              <div class="modal-footer-actions">
                <button id="btn-save-settings" class="btn-pill btn-dark" type="button">Save changes</button>
              </div>
            </div>
          </div>
        </div>
      </div><!-- /.page-content -->
    </main>
  </div><!-- /.app-shell -->

  <div id="notification-stack" class="notification-stack" aria-live="polite">
    <div id="undo-toast" class="undo-toast" role="status" aria-live="polite" hidden>
      <span class="undo-toast-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/></svg></span>
      <span id="undo-toast-text">Action done</span>
      <button id="undo-toast-btn" class="undo-toast-btn" type="button">Undo</button>
      <span class="undo-toast-hint">Ctrl+Z</span>
      <button id="undo-toast-close" class="undo-toast-close" type="button" aria-label="Close notification" title="Close">&times;</button>
      <span id="undo-toast-timer" class="undo-toast-timer" aria-hidden="true"></span>
    </div>
  </div>

  <!-- Interruptible AI Launch Animation Overlay -->
  <div id="launch-ai-overlay" class="ai-launch-backdrop" role="dialog" aria-modal="true">
    <div class="ai-launch-card">
      <div class="ai-orb-wrap">
        <div class="ai-orb-ring"></div>
        <div class="ai-wave"><span></span><span></span><span></span><span></span></div>
      </div>
      <div>
        <div style="font-size:16px; font-weight:600;">Starting your session...</div>
        <div style="font-size:12.5px; color:var(--muted); margin-top:4px;">Preparing the browser and AI assistant</div>
      </div>
      <div class="ai-launch-skeleton">
        <div class="skel skel-line" style="width:88%; margin:0 auto;"></div>
        <div class="skel skel-line" style="width:66%; margin:0 auto; height:9px;"></div>
      </div>
      <button id="btn-cancel-launch" class="btn-pill btn-danger" type="button">Cancel</button>
    </div>
  </div>

  <div id="activity-modal" class="activity-modal" role="dialog" aria-modal="true" aria-labelledby="activity-modal-title">
    <div class="activity-dialog">
      <div class="card-head">
        <div><div id="activity-modal-title" class="card-title">Study session</div><div id="activity-modal-sub" class="card-sub"></div></div>
        <button id="activity-modal-close" class="close-btn" type="button" aria-label="Close session details">&times;</button>
      </div>
      <div id="activity-modal-detail" class="activity-detail-list"></div>
    </div>
  </div>

  <!-- Changelog modal: only shown after an in-app update, never on first install -->
  <div id="changelog-modal" class="setup-backdrop changelog-backdrop" role="dialog" aria-modal="true" aria-labelledby="changelog-title" hidden>
    <div class="setup-window changelog-window">
      <div class="setup-head">
        <div class="setup-brand">
          <span class="setup-brand-tile" aria-hidden="true"><span class="icon-mask icon-brand"></span></span>
          <div>
            <div class="setup-kicker">Changelog</div>
            <div class="setup-brand-name" id="changelog-title">What's new</div>
          </div>
        </div>
        <button id="changelog-close-x" class="close-btn" type="button" aria-label="Close changelog">&times;</button>
      </div>
      <div class="changelog-body">
        <div class="changelog-version-row">
          <label class="changelog-version-label" for="changelog-version-select">Version</label>
          <span class="ts-select-wrap changelog-version-wrap">
            <select id="changelog-version-select" class="changelog-version-select" autocomplete="off"></select>
            <span class="ts-select-chevron" aria-hidden="true"></span>
          </span>
        </div>
        <div class="changelog-version" id="changelog-version" hidden></div>
        <ul id="changelog-notes" class="changelog-notes"></ul>
      </div>
      <div class="changelog-foot">
        <button id="changelog-dismiss" class="btn-pill btn-dark" type="button">Got it</button>
      </div>
    </div>
  </div>

  <!-- First-time setup wizard: API key, first profile, browser, HUD position, finish -->
  <div id="setup-wizard" class="setup-backdrop" role="dialog" aria-modal="true" aria-labelledby="setup-wizard-title">
    <div class="setup-window" id="setup-window">
      <div class="setup-head">
        <div class="setup-brand">
          <span class="setup-brand-tile" aria-hidden="true"><span class="icon-mask icon-brand"></span></span>
          <div>
            <div class="setup-kicker">Quick setup</div>
            <div class="setup-brand-name" id="setup-wizard-title">__APP_BRAND__</div>
          </div>
        </div>
        <div class="setup-step-count">Step <b id="setup-step-now">1</b> of <span id="setup-step-total">5</span></div>
      </div>
      <div class="setup-pips" id="setup-pips" aria-hidden="true"></div>
      <div class="setup-body" id="setup-body">

        <section class="setup-step active" data-setup-step="provider">
          <div class="setup-provider-tabs" role="tablist" aria-label="AI provider">
            <button class="setup-provider-btn active" type="button" data-setup-provider="gemini"><span class="provider-logo provider-logo-gemini" aria-hidden="true"></span>Google Gemini <small>Recommended</small></button>
            <button class="setup-provider-btn" type="button" data-setup-provider="openai"><span class="provider-logo provider-logo-openai" aria-hidden="true"></span>OpenAI API</button>
            <button class="setup-provider-btn" type="button" data-setup-provider="deepseek"><span class="provider-logo provider-logo-deepseek" aria-hidden="true"></span>DeepSeek</button>
          </div>
          <p class="setup-lede">Connect an AI provider now, or skip for now and add a key later in Settings.</p>
          <div class="setup-cols">
            <div class="setup-tutorial">
              <div class="setup-tutorial-head">
                <span class="setup-tutorial-title" id="setup-tutorial-kicker">How to get a Gemini key</span>
                <a class="setup-ext" id="setup-tutorial-link" href="https://aistudio.google.com/apikey" target="_blank" rel="noopener">aistudio.google.com/apikey</a>
              </div>
              <ol id="setup-tutorial-steps"></ol>
              <div class="setup-tutorial-note" id="setup-tutorial-note"></div>
            </div>
            <div class="setup-field">
              <label class="setup-field-label" for="setup-apikey" id="setup-key-label">API key</label>
              <div class="setup-key-row">
                <input id="setup-apikey" class="setup-input" type="password" placeholder="Paste your API key..." autocomplete="off" spellcheck="false" />
              </div>
              <div id="setup-key-status" class="setup-status">Keys are stored locally in encrypted form on this Windows account.</div>
              <div id="setup-key-saved" class="setup-saved-note"></div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="profile">
          <h2 class="setup-title" id="setup-profile-title">Create your first profile</h2>
          <p class="setup-lede" id="setup-profile-lede">Sparx needs a profile to sign in with. These details stay on this PC.</p>
          <div class="setup-saved-card" id="setup-profile-saved" hidden>
            <div class="setup-saved-copy">
              <div class="setup-saved-name" id="setup-profile-saved-name"></div>
              <div class="setup-saved-sub" id="setup-profile-saved-sub"></div>
            </div>
            <button id="setup-profile-add" class="btn-pill btn-soft" type="button">Add another profile</button>
          </div>
          <div class="setup-profile-form" id="setup-profile-form">
            <div class="setup-profile-grid">
              <div class="setup-field">
                <label class="setup-field-label" for="setup-profile-name">Profile name</label>
                <input id="setup-profile-name" class="setup-input" type="text" maxlength="60" autocomplete="off" placeholder="e.g. Alex Carter" />
                <div id="setup-err-profile-name" class="setup-field-err" role="alert"></div>
              </div>
              <div class="setup-field">
                <label class="setup-field-label" for="setup-profile-school">School</label>
                <input id="setup-profile-school" class="setup-input" type="text" autocomplete="organization" placeholder="e.g. Northgate High School" />
                <div id="setup-err-profile-school" class="setup-field-err" role="alert"></div>
              </div>
              <div class="setup-field" id="setup-profile-login-mode-field">
                <label class="setup-field-label" for="setup-profile-login-mode">Login method</label>
                <span class="ts-select-wrap">
                  <select id="setup-profile-login-mode" class="setup-select" autocomplete="off">
                    <option value="password">Sparx username and password</option>
                    <option value="microsoft">Microsoft sign in</option>
                  </select>
                  <span class="ts-select-chevron" aria-hidden="true"></span>
                </span>
                <div id="setup-err-profile-login-mode" class="setup-field-err" role="alert"></div>
              </div>
              <div class="setup-field" id="setup-profile-username-field">
                <label class="setup-field-label" for="setup-profile-username">Sparx username</label>
                <input id="setup-profile-username" class="setup-input" type="text" autocomplete="off" spellcheck="false" placeholder="Sparx username" />
                <div id="setup-err-profile-username" class="setup-field-err" role="alert"></div>
              </div>
              <div class="setup-field" id="setup-profile-password-field">
                <label class="setup-field-label" for="setup-profile-password">Sparx password</label>
                <input id="setup-profile-password" class="setup-input" type="password" autocomplete="new-password" placeholder="Sparx password" />
                <div id="setup-err-profile-password" class="setup-field-err" role="alert"></div>
              </div>
            </div>
            <div id="setup-profile-message" class="setup-status" role="alert"></div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="browser">
          <h2 class="setup-title">Browser</h2>
          <p class="setup-lede">Sparx opens in a browser window that TurboSparx controls.</p>
          <div class="setup-field">
            <label class="setup-field-label" for="setup-browser">Browser</label>
            <span class="ts-select-wrap">
              <select id="setup-browser" class="setup-select">
                <option value="auto">Automatic - Windows default (recommended)</option>
                <option value="edge">Microsoft Edge</option>
                <option value="chrome">Google Chrome</option>
                <option value="firefox">Mozilla Firefox</option>
                <option value="brave">Brave</option>
                <option value="safari">Safari (macOS and iOS)</option>
                <option value="chromium">Playwright Chromium</option>
              </select>
              <span class="ts-select-chevron" aria-hidden="true"></span>
            </span>
            <p class="setup-note">Automatic uses your Windows default browser. If your chosen browser is missing, TurboSparx falls back safely to the Windows default, then Edge, Chrome, Brave or the built-in Chromium backup.</p>
          </div>
        </section>

        <section class="setup-step" data-setup-step="hud">
          <h2 class="setup-title">HUD position</h2>
          <p class="setup-lede">Choose where the question HUD sits during a study session. Long sidebars also show token activity and live session info.</p>
          <div class="setup-cols">
            <div class="setup-stack">
              <div class="setup-field">
                <div class="setup-field-label">Position</div>
                <div class="setup-layout-grid" id="setup-layout-grid" role="group" aria-label="Question HUD position">
                  <button class="setup-layout-btn" type="button" data-layout="top-wide"><span class="setup-layout-glyph"></span>Top - Long</button>
                  <button class="setup-layout-btn" type="button" data-layout="side-left"><span class="setup-layout-glyph"></span>Left sidebar</button>
                  <button class="setup-layout-btn" type="button" data-layout="side-right"><span class="setup-layout-glyph"></span>Right sidebar</button>
                  <button class="setup-layout-btn" type="button" data-layout="corner"><span class="setup-layout-glyph"></span>Corner</button>
                  <button class="setup-layout-btn" type="button" data-layout="compact"><span class="setup-layout-glyph"></span>Compact - bottom of screen (movable)</button>
                </div>
              </div>
              <p class="setup-note" id="setup-layout-note"></p>
            </div>
            <div class="setup-hud-preview" id="setup-hud-preview" data-layout="corner" aria-label="Question HUD live preview">
              <div class="setup-hud-preview-head">
                <span class="setup-hud-preview-label">Live preview</span>
                <span class="setup-hud-caption" id="setup-hud-caption">Corner</span>
              </div>
              <div class="setup-hud-stage">
                <div class="setup-hud-card" id="setup-hud-card">
                  <div class="setup-hud-head">
                    <span class="setup-hud-dot" id="setup-hud-dot"></span>
                    <div class="setup-hud-copy">
                      <span class="setup-hud-title" id="setup-hud-title">Solving question 3</span>
                      <span class="setup-hud-sub" id="setup-hud-sub">Gemini · 42 tokens</span>
                    </div>
                  </div>
                  <div class="setup-hud-bar"><span id="setup-hud-bar-fill"></span></div>
                  <div class="setup-hud-actions">
                    <span class="setup-hud-btn" id="setup-hud-pause">Pause</span>
                    <span class="setup-hud-btn" id="setup-hud-stop">Stop</span>
                  </div>
                  <div class="setup-hud-side">
                    <div class="setup-hud-graph" id="setup-hud-graph" aria-hidden="true"></div>
                    <div class="setup-hud-session" id="setup-hud-session"></div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="done">
          <h2 class="setup-title">You're all set</h2>
          <p class="setup-lede">Review your choices, then finish to open your dashboard.</p>
          <div class="setup-summary" id="setup-summary"></div>
          <label class="update-toggle-row setup-auto-update-row" for="setup-auto-update">
            <span>
              <b>Automatic updates</b>
              <span class="model-note">Install new stable releases automatically when TurboSparx opens. Turn off to only be notified and update manually from Settings.</span>
            </span>
            <input id="setup-auto-update" type="checkbox" checked />
          </label>
          <p class="setup-note">You can change any of this later in Settings.</p>
          <div id="setup-save-message" class="setup-status" role="alert"></div>
        </section>
      </div>
      <div class="setup-foot">
        <button id="setup-skip" class="setup-link" type="button">Skip for now</button>
        <span id="setup-foot-note" class="setup-foot-note"></span>
        <div class="setup-foot-actions">
          <button id="setup-back" class="btn-pill btn-soft" type="button">Back</button>
          <button id="setup-next" class="btn-pill btn-dark" type="button">Continue</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Maintenance confirmation dialog (Clear downloads & cache / Uninstall) -->
  <div id="maint-modal" class="maint-backdrop" role="dialog" aria-modal="true" aria-labelledby="maint-title">
    <div class="maint-dialog">
      <h2 class="setup-title" id="maint-title"></h2>
      <p class="maint-dialog-desc" id="maint-desc"></p>
      <ul class="maint-dialog-list" id="maint-list"></ul>
      <div class="maint-confirm-wrap" id="maint-confirm-wrap" hidden>
        <label class="setup-field-label" for="maint-confirm-input">Type UNINSTALL to confirm</label>
        <input id="maint-confirm-input" class="setup-input" type="text" autocomplete="off" spellcheck="false" placeholder="UNINSTALL" />
      </div>
      <div id="maint-error" class="maint-error"></div>
      <div class="maint-actions" id="maint-actions-row">
        <button id="maint-cancel" class="btn-pill btn-soft" type="button">Cancel</button>
        <button id="maint-confirm" class="btn-pill btn-solid-danger" type="button">Confirm</button>
      </div>
      <div class="maint-closing" id="maint-closing" hidden>
        <div class="maint-closing-head"><span class="maint-spinner" aria-hidden="true"></span><span class="maint-closing-title" id="maint-closing-kicker">Please wait</span></div>
        <p class="maint-dialog-desc" id="maint-closing-desc"></p>
      </div>
    </div>
  </div>

<script>
  let state = {
    active_profile: '',
    profiles: {},
    firstRunProfileRequired: false,
    onboardingComplete: true,
    sessions: { default: { questions_solved: 0 }, profiles: {} },
    selectedModel: '',
    modelDragKey: '',
    modelTierFilter: 'all',
    modelSearch: '',
    preferredBrowser: 'auto',
    taskPicker: [],
    taskPickerSaved: [],
    pendingRetry: null,
    runSchool: '',
    asciiFps: 60,
    asciiMouseReactivity: true,
    recentActivity: [],
    aiConfig: { providers: {}, model_order: [], smart_save: true, layout: 'corner' },
    resume: false,
    trackBookwork: true,
    savedApiKey: '',
    keyInfo: { has_key: false, masked: '', storage: 'Not Configured' },
    usage: {
      token_cap: 0,
      spending_cap_usd: 0,
      cap_action: 'pause',
      last_session: { prompt_tokens: 0, output_tokens: 0, total_tokens: 0, credits: 0, cost_usd: 0, api_calls: 0, crop_samples: 0, crop_saved_pct_sum: 0 },
      lifetime: { prompt_tokens: 0, output_tokens: 0, total_tokens: 0, credits: 0, cost_usd: 0, api_calls: 0 }
    },
    appName: '__APP_NAME__',
    version: '__APP_VERSION__',
    queue: [],
    queueEnabled: false,
    queueSaving: false,
    queueProgress: { queue: [], next_index: 0, total: 0, completed: 0, updated_at: '' },
    queueResumeHidden: false,
    queueAutoResume: false,
    queueDragName: '',
    editingProfile: '',
    hotkeys: { pause: 'alt+h', skip: 'alt+s', stop: 'ctrl+o', screenshot: 'alt+r' },
    schedules: [],
    changelogHistory: [],
    autoUpdate: true,
    update: { checked: false, checking: false, applying: false, restarting: false, ready: false, available: false, latest_version: '', status: '', message: '', error: '' },
    launchCancelled: false
  };
  let updateStateRefreshPending = false;

  // ---------- Form validation feedback ----------
  let tsUserActive = false;

  const tsFieldInvalid = new WeakSet();
  const tsShakeTimers = new WeakMap();
  function shakeField(el) {
    if (!el || !el.classList || !tsUserActive) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    el.classList.remove('shake');
    void el.offsetWidth;
    el.classList.add('shake');
    const previous = tsShakeTimers.get(el);
    if (previous) clearTimeout(previous);
    tsShakeTimers.set(el, setTimeout(() => {
      el.classList.remove('shake');
      tsShakeTimers.delete(el);
    }, 320));
  }
  function setFieldInvalid(input, invalid, opts = {}) {
    if (!input || !input.classList) return;
    const flag = Boolean(invalid);
    const was = tsFieldInvalid.has(input);
    input.classList.toggle('invalid', flag);
    input.setAttribute('aria-invalid', flag ? 'true' : 'false');
    if (flag) {
      if (!was) {
        tsFieldInvalid.add(input);
        if (!opts.silent) shakeField(input);
      } else if (opts.force && !opts.silent) {
        shakeField(input);
      }
    } else if (was) {
      tsFieldInvalid.delete(input);
    }
  }
  function resetFieldInvalid(input) {
    if (!input || !input.classList) return;
    tsFieldInvalid.delete(input);
    input.classList.remove('invalid', 'shake');
    input.setAttribute('aria-invalid', 'false');
    const timer = tsShakeTimers.get(input);
    if (timer) { clearTimeout(timer); tsShakeTimers.delete(input); }
  }

  document.addEventListener('pointerdown', () => { tsUserActive = true; }, { capture: true, passive: true });
  document.addEventListener('keydown', () => { tsUserActive = true; }, { capture: true, passive: true });

  function normaliseAsciiFps(value) {
    if (typeof value === 'string') {
      const text = value.trim().toLowerCase();
      if (text === 'off') return 0;
      value = text;
    }
    const fps = Number(value);
    if (!Number.isFinite(fps) || !Number.isInteger(fps)) return 60;
    if (fps === 0) return 0;
    return (fps >= 1 && fps <= 360) ? fps : 60;
  }

  const asciiEngine = (() => {
    const canvas = document.getElementById('bg-ascii-canvas');
    const ctx = canvas ? canvas.getContext('2d', { alpha: true, desynchronized: true }) : null;
    const glyphs = [' ', '.', '·', ':', '-', '+', '*', '%', '#', '@', '/'];
    // Glyph indices 0-2 are never reached because cells with norm < 0.28 are
    // skipped, so the sprite atlas only stores the visible ones.
    const MIN_GLYPH_IDX = 3;
    const CELL_W = 16;
    const CELL_H = 20;
    const POINTER_RADIUS = 245;
    const ALPHA_LEVELS = 29; // 0.00 .. 0.28 in 0.01 steps
    let rafId = null;
    let frameTimer = null;
    let targetFps = 60;
    let frameInterval = 1000 / targetFps;
    let nextFrameAt = 0;
    let running = false;
    let inverted = false;
    let resizeTimer = 0;
    let cols = 0;
    let rows = 0;
    let colWave = null;
    let rowWave = null;
    let diagWave = null;
    let cells = null;
    let atlas = null;
    let atlasInverted = null;
    let pointerX = window.innerWidth * 0.5;
    let pointerY = window.innerHeight * 0.5;
    let targetPointerX = pointerX;
    let targetPointerY = pointerY;
    let pointerStrength = 0;
    let targetPointerStrength = 0;
    let mouseReactivity = true;
    let staticFrameT = Math.random() * Math.PI * 8;

    function trackPointer(event) {
      if (!mouseReactivity) return;
      targetPointerX = event.clientX;
      targetPointerY = event.clientY;
      targetPointerStrength = 1;
    }
    window.addEventListener('pointermove', trackPointer, { passive:true });
    window.addEventListener('pointerleave', () => { targetPointerStrength = 0; });
    window.addEventListener('blur', () => {
      targetPointerStrength = 0;
      cancelScheduledFrame();
    });
    window.addEventListener('focus', () => {
      nextFrameAt = 0;
      requestFrame();
    });

    // Pre-render every visible glyph at every alpha step once. Each frame then
    // only blits tiles instead of shaping text and formatting rgba() per cell.
    function buildAtlas(isInverted) {
      const count = glyphs.length - MIN_GLYPH_IDX;
      const sheet = document.createElement('canvas');
      sheet.width = count * CELL_W;
      sheet.height = ALPHA_LEVELS * CELL_H;
      const octx = sheet.getContext('2d');
      if (!octx) return null;
      octx.font = '12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
      octx.textBaseline = 'top';
      const rgb = isInverted ? '255,255,255' : '18,18,18';
      for (let level = 0; level < ALPHA_LEVELS; level++) {
        octx.fillStyle = 'rgba(' + rgb + ',' + (level / 100) + ')';
        for (let gi = 0; gi < count; gi++) {
          octx.fillText(glyphs[MIN_GLYPH_IDX + gi], gi * CELL_W, level * CELL_H);
        }
      }
      return sheet;
    }

    function ensureAtlas() {
      if (atlas && atlasInverted === inverted) return;
      atlas = buildAtlas(inverted);
      if (cells) cells.fill(-1);
      atlasInverted = inverted;
    }

    function resize() {
      if (!canvas) return;
      // The glyph field is a faint background, so a 1x backing store keeps fill
      // cost low on HiDPI/4K displays without visibly changing the drift.
      const w = Math.max(1, window.innerWidth);
      const h = Math.max(1, window.innerHeight);
      canvas.width = w;
      canvas.height = h;
      if (ctx) {
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.imageSmoothingEnabled = false;
      }
      cols = Math.ceil(w / CELL_W) + 1;
      rows = Math.ceil(h / CELL_H) + 1;
      cells = new Int16Array(cols * rows);
      colWave = new Float64Array(cols);
      rowWave = new Float64Array(rows);
      diagWave = new Float64Array(cols + rows);
    }

    function cancelScheduledFrame() {
      if (frameTimer !== null) clearTimeout(frameTimer);
      frameTimer = null;
      if (rafId !== null) cancelAnimationFrame(rafId);
      rafId = null;
    }

    function requestFrame() {
      if (!running || targetFps <= 0 || document.hidden || !document.hasFocus()
          || frameTimer !== null || rafId !== null) return;
      if (targetFps === 60) {
        rafId = requestAnimationFrame(draw);
      } else {
        // Lower-rate choices use a timer so they do not wake the renderer at
        // the monitor refresh rate just to skip most frames.
        const remaining = nextFrameAt ? nextFrameAt - performance.now() : frameInterval;
        frameTimer = window.setTimeout(() => {
          frameTimer = null;
          if (running && targetFps > 0 && !document.hidden && document.hasFocus()) {
            rafId = requestAnimationFrame(draw);
          }
        }, Math.max(0, remaining - 4));
      }
    }

    function draw(ts) {
      rafId = null;
      if (!running || targetFps <= 0 || !ctx || !canvas || document.hidden || !document.hasFocus()) return;
      if (nextFrameAt && ts + 0.75 < nextFrameAt) {
        requestFrame();
        return;
      }
      if (!nextFrameAt) nextFrameAt = ts;
      nextFrameAt += frameInterval;
      while (nextFrameAt <= ts) nextFrameAt += frameInterval;
      ensureAtlas();
      if (!atlas || !colWave || !rowWave || !diagWave) {
        requestFrame();
        return;
      }

      const t = ts * 0.00055;
      // One trig call per column, row and diagonal instead of three per cell.
      for (let c = 0; c < cols; c++) colWave[c] = Math.sin(c * 0.16 + t * 1.3);
      for (let r = 0; r < rows; r++) rowWave[r] = Math.cos(r * 0.21 - t * 0.9);
      for (let k = 0, n = cols + rows; k < n; k++) diagWave[k] = Math.sin(k * 0.11 + t * 0.7);

      pointerX += (targetPointerX - pointerX) * 0.22;
      pointerY += (targetPointerY - pointerY) * 0.22;
      pointerStrength += (targetPointerStrength - pointerStrength) * 0.14;
      const pointerActive = mouseReactivity && pointerStrength > 0.015;
      let cMin = 0;
      let cMax = -1;
      let rMin = 0;
      let rMax = -1;
      if (pointerActive) {
        // Pointer influence is zero outside its radius, so only cells inside
        // the pointer's bounding box pay for the distance calculation.
        cMin = Math.max(0, Math.floor((pointerX - POINTER_RADIUS) / CELL_W));
        cMax = Math.min(cols - 1, Math.ceil((pointerX + POINTER_RADIUS) / CELL_W));
        rMin = Math.max(0, Math.floor((pointerY - POINTER_RADIUS) / CELL_H));
        rMax = Math.min(rows - 1, Math.ceil((pointerY + POINTER_RADIUS) / CELL_H));
      }

      const glyphCount = glyphs.length;
      for (let r = 0; r < rows; r++) {
        const rowCos = rowWave[r];
        const y = r * CELL_H;
        const rowPointerActive = pointerActive && r >= rMin && r <= rMax;
        const dy = y + CELL_H * 0.5 - pointerY;
        const dy2 = dy * dy;
        for (let c = 0; c < cols; c++) {
          let v = (colWave[c] + rowCos + diagWave[c + r]) * 0.333;
          let pointerInfluence = 0;
          let distance = 0;
          if (rowPointerActive && c >= cMin && c <= cMax) {
            const dx = c * CELL_W + CELL_W * 0.5 - pointerX;
            distance = Math.sqrt(dx * dx + dy2);
            pointerInfluence = Math.max(0, 1 - distance / POINTER_RADIUS) * pointerStrength;
          }
          if (pointerInfluence > 0.015) {
            v += Math.sin(distance * 0.045 - t * 5) * 0.38 * pointerInfluence;
          }
          const norm = (v + 1) * 0.5;
          const cell = r * cols + c;
          if (norm < 0.28) {
            if (cells[cell] !== 0) {
              cells[cell] = 0;
              ctx.clearRect(c * CELL_W, y, CELL_W, CELL_H);
            }
            continue;
          }
          let idx = (norm * glyphCount) | 0;
          if (idx >= glyphCount) idx = glyphCount - 1;
          if (idx < MIN_GLYPH_IDX) continue;
          let alpha = 0.06 + norm * 0.18;
          if (pointerInfluence > 0.04) {
            alpha = Math.min(0.28, alpha + pointerInfluence * 0.1);
          }
          let level = (alpha * 100 + 0.5) | 0;
          if (level >= ALPHA_LEVELS) level = ALPHA_LEVELS - 1;
          // Each atlas tile has an exact glyph and opacity. Preserve unchanged pixels.
          const tile = level * glyphCount + idx;
          if (cells[cell] === tile) continue;
          cells[cell] = tile;
          ctx.clearRect(c * CELL_W, y, CELL_W, CELL_H);
          ctx.drawImage(
            atlas,
            (idx - MIN_GLYPH_IDX) * CELL_W,
            level * CELL_H,
            CELL_W,
            CELL_H,
            c * CELL_W,
            y,
            CELL_W,
            CELL_H
          );
        }
      }
      requestFrame();
    }

    function drawStaticField(seedT, threshold, alphaBoost) {
      cells.fill(-1);
      const w = window.innerWidth;
      const h = window.innerHeight;
      const glyphCount = glyphs.length;
      ctx.clearRect(0, 0, w, h);
      for (let c = 0; c < cols; c++) colWave[c] = Math.sin(c * 0.16 + seedT * 1.3);
      for (let r = 0; r < rows; r++) rowWave[r] = Math.cos(r * 0.21 - seedT * 0.9);
      for (let k = 0, n = cols + rows; k < n; k++) diagWave[k] = Math.sin(k * 0.11 + seedT * 0.7);
      let drawn = 0;
      for (let r = 0; r < rows; r++) {
        const rowCos = rowWave[r];
        const y = r * CELL_H;
        for (let c = 0; c < cols; c++) {
          const v = (colWave[c] + rowCos + diagWave[c + r]) * 0.333;
          const norm = (v + 1) * 0.5;
          if (norm < threshold) continue;
          let idx = (norm * glyphCount) | 0;
          if (idx >= glyphCount) idx = glyphCount - 1;
          if (idx < MIN_GLYPH_IDX) continue;
          let alpha = 0.06 + norm * 0.18 + alphaBoost;
          if (alpha > 0.28) alpha = 0.28;
          let level = (alpha * 100 + 0.5) | 0;
          if (level >= ALPHA_LEVELS) level = ALPHA_LEVELS - 1;
          ctx.drawImage(
            atlas,
            (idx - MIN_GLYPH_IDX) * CELL_W,
            level * CELL_H,
            CELL_W,
            CELL_H,
            c * CELL_W,
            y,
            CELL_W,
            CELL_H
          );
          drawn++;
        }
      }
      return drawn;
    }

    function drawRandomStaticFrame() {
      if (!ctx || !canvas || !colWave || !rowWave || !diagWave) return;
      ensureAtlas();
      if (!atlas) return;
      const minimumVisible = Math.ceil(cols * rows * 0.24);
      // Off picks a different random still frame each time the app opens.
      for (let attempt = 0; attempt < 16; attempt++) {
        staticFrameT = Math.random() * Math.PI * 8;
        if (drawStaticField(staticFrameT, 0.28, 0) >= minimumVisible) return;
      }
      // Last-resort density lift so the still frame is never almost blank.
      drawStaticField(staticFrameT, 0.12, 0.08);
    }

    function redrawStaticFrame() {
      if (!ctx || !canvas || !atlas || !colWave || !rowWave || !diagWave) return;
      const minimumVisible = Math.ceil(cols * rows * 0.24);
      if (drawStaticField(staticFrameT, 0.28, 0) < minimumVisible) {
        drawStaticField(staticFrameT, 0.12, 0.08);
      }
    }

    window.addEventListener('resize', () => {
      if (!running) return;
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        resize();
        if (targetFps <= 0) redrawStaticFrame();
      }, 120);
    });
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        cancelScheduledFrame();
        return;
      }
      nextFrameAt = 0;
      requestFrame();
    });

    return {
      setFps(value) {
        targetFps = normaliseAsciiFps(value);
        frameInterval = targetFps > 0 ? 1000 / targetFps : Infinity;
        nextFrameAt = 0;
        cancelScheduledFrame();
        if (targetFps <= 0) {
          if (running) drawRandomStaticFrame();
          return;
        }
        requestFrame();
      },
      setMouseReactivity(enabled) {
        mouseReactivity = enabled !== false;
        if (!mouseReactivity) {
          pointerStrength = 0;
          targetPointerStrength = 0;
        }
      },
      start(isInverted) {
        inverted = Boolean(isInverted);
        if (!canvas || !ctx) return;
        canvas.classList.add('active');
        if (!running) {
          running = true;
          resize();
          ensureAtlas();
        } else if (atlasInverted !== inverted) {
          ensureAtlas();
        }
        nextFrameAt = 0;
        if (targetFps <= 0) {
          drawRandomStaticFrame();
          return;
        }
        requestFrame();
      },
      stop() {
        running = false;
        cancelScheduledFrame();
        if (canvas) canvas.classList.remove('active');
      }
    };
  })();

  const ASCII_FPS_PRESETS = [5, 15, 24, 30, 60];

  function refreshAsciiFpsControls() {
    const mode = normaliseAsciiFps(state.asciiFps);
    const key = String(mode);
    const hidden = document.getElementById('f-ascii-fps');
    if (hidden) hidden.value = key;
    document.querySelectorAll('.ascii-fps-option').forEach(button => {
      const active = button.dataset.asciiFps === key || (mode === 0 && button.dataset.asciiFps === 'off');
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    const customInput = document.getElementById('f-ascii-custom-fps');
    if (customInput) customInput.value = (typeof mode === 'number' && mode > 0 && !ASCII_FPS_PRESETS.includes(mode)) ? String(mode) : '';
    const reactivity = document.getElementById('f-ascii-mouse-reactivity');
    if (reactivity) reactivity.checked = state.asciiMouseReactivity !== false;
  }

  async function persistAsciiFps(value) {
    const mode = normaliseAsciiFps(value);
    const previous = state.asciiFps;
    state.asciiFps = mode;
    asciiEngine.setFps(mode);
    refreshAsciiFpsControls();
    try {
      const res = await fetch('/api/save_settings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ascii_fps: mode })
      });
      const data = await res.json().catch(() => null);
      if (!res.ok || !data || !data.ok) {
        throw new Error((data && data.error) || 'Could not save frame rate.');
      }
      state.asciiFps = normaliseAsciiFps(data.ascii_fps);
      asciiEngine.setFps(state.asciiFps);
      refreshAsciiFpsControls();
      return true;
    } catch (err) {
      state.asciiFps = previous;
      asciiEngine.setFps(previous);
      refreshAsciiFpsControls();
      setSettingsToast((err && err.message) || 'Could not save frame rate.', true);
      return false;
    }
  }

  function applyAsciiFpsMode(value) {
    return persistAsciiFps(value);
  }

  function cleanBrandLogo(img) {
    if (!img || img.dataset.bgCleaned === '1') return;
    img.dataset.bgCleaned = '1';
    try {
      const w = img.naturalWidth, h = img.naturalHeight;
      if (!w || !h) return;
      const canvas = document.createElement('canvas');
      canvas.width = w; canvas.height = h;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(img, 0, 0);
      const imgData = ctx.getImageData(0, 0, w, h);
      const data = imgData.data;
      const samplePts = [
        [1, 1], [w - 2, 1], [1, h - 2], [w - 2, h - 2],
        [Math.floor(w * 0.18), Math.floor(h * 0.18)],
        [Math.floor(w * 0.82), Math.floor(h * 0.18)],
        [Math.floor(w * 0.18), Math.floor(h * 0.82)],
        [Math.floor(w * 0.82), Math.floor(h * 0.82)]
      ];
      const darkSamples = [];
      for (const [px, py] of samplePts) {
        const idx = (py * w + px) * 4;
        const r = data[idx], g = data[idx + 1], b = data[idx + 2], a = data[idx + 3];
        const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
        if (a >= 200 && mx < 75 && (mx - mn) < 35) darkSamples.push([r, g, b]);
      }
      if (darkSamples.length < 2) return;
      const bgR = darkSamples.reduce((s, p) => s + p[0], 0) / darkSamples.length;
      const bgG = darkSamples.reduce((s, p) => s + p[1], 0) / darkSamples.length;
      const bgB = darkSamples.reduce((s, p) => s + p[2], 0) / darkSamples.length;
      for (let i = 0; i < data.length; i += 4) {
        const a = data[i + 3];
        if (a === 0) continue;
        const r = data[i], g = data[i + 1], b = data[i + 2];
        const dist = Math.hypot(r - bgR, g - bgG, b - bgB);
        const sat = Math.max(r, g, b) - Math.min(r, g, b);
        if (dist < 44 && sat < 38) {
          const t = Math.max(0, Math.min(1, (dist - 16) / 28));
          data[i + 3] = Math.round(a * t);
        }
      }
      ctx.putImageData(imgData, 0, 0);
      img.src = canvas.toDataURL('image/png');
    } catch (e) {}
  }

  // The bundled app logo keeps its black rounded-square artwork as-is.

  // ---------- Toast notifications (undo / error / success / info) ----------
  const TS_NOTIFICATION_ICONS = {
    undo: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/></svg>',
    error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5"/><path d="M12 16.5h.01"/></svg>',
    success: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>',
    info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5.5"/><path d="M12 7.5h.01"/></svg>'
  };
  const TS_NOTIFICATION_HTML = '<span class="undo-toast-icon" aria-hidden="true"></span>'
    + '<span class="undo-toast-text"></span>'
    + '<button class="undo-toast-btn" type="button" hidden>Undo</button>'
    + '<span class="undo-toast-hint" hidden>Ctrl+Z</span>'
    + '<button class="undo-toast-close" type="button" aria-label="Close notification" title="Close">&times;</button>'
    + '<span class="undo-toast-timer" aria-hidden="true"></span>';
  let activeNotification = null;
  let notificationSerial = 0;
  const notificationCloneRecords = new WeakMap();

  function normaliseNotificationType(type, hasAction) {
    const value = String(type || '').trim().toLowerCase();
    if (value === 'error' || value === 'err' || value === 'danger') return 'error';
    if (value === 'success' || value === 'ok') return 'success';
    if (value === 'undo') return 'undo';
    if (value === 'info' || value === 'message') return 'info';
    return hasAction ? 'undo' : 'info';
  }

  function ensureNotificationStructure(el) {
    if (!el) return;
    if (!el.querySelector('.undo-toast-timer')) {
      el.innerHTML = TS_NOTIFICATION_HTML;
    }
    const icon = el.querySelector('.undo-toast-icon');
    if (icon && !icon.querySelector('svg')) icon.innerHTML = TS_NOTIFICATION_ICONS.undo;
    const closeBtn = el.querySelector('.undo-toast-close');
    if (closeBtn && !closeBtn.getAttribute('data-ts-bound')) {
      closeBtn.setAttribute('data-ts-bound', '1');
      closeBtn.addEventListener('click', (event) => {
        if (event) { event.preventDefault(); event.stopPropagation(); }
        hideNotification(el);
      });
    }
  }

  function hideNotification(el) {
    const target = el || (activeNotification && activeNotification.el) || document.getElementById('undo-toast');
    const cloneRecord = target ? notificationCloneRecords.get(target) : null;
    if (cloneRecord) {
      if (cloneRecord.timer) clearTimeout(cloneRecord.timer);
      notificationCloneRecords.delete(target);
    }
    if (activeNotification && (!el || activeNotification.el === el)) {
      if (activeNotification.timer) clearTimeout(activeNotification.timer);
      activeNotification = null;
    }
    if (target) {
      target.classList.remove('show', 'is-error', 'is-success', 'is-info');
      const timer = target.querySelector('.undo-toast-timer');
      if (timer) timer.classList.remove('is-running');
      target.hidden = true;
      if (target.id !== 'undo-toast' && target.classList.contains('undo-toast-stacked')) {
        target.remove();
      }
    }
  }

  function demoteNotification(el) {
    const active = activeNotification;
    if (!active || active.el !== el) return;
    const stack = document.getElementById('notification-stack');
    if (!stack || !stack.contains(el) || el.hidden || !el.classList.contains('show')) return;
    if (active.timer) { clearTimeout(active.timer); active.timer = null; }
    const clone = el.cloneNode(true);
    clone.removeAttribute('id');
    clone.querySelectorAll('[id]').forEach(node => node.removeAttribute('id'));
    clone.hidden = false;
    clone.classList.remove('show');
    clone.classList.add('undo-toast-stacked');
    const timerBar = clone.querySelector('.undo-toast-timer');
    if (timerBar) timerBar.classList.remove('is-running');
    clone.style.setProperty('--toast-ms', Math.round(active.seconds * 1000) + 'ms');
    const closeBtn = clone.querySelector('.undo-toast-close');
    if (closeBtn) closeBtn.addEventListener('click', (event) => {
      if (event) { event.preventDefault(); event.stopPropagation(); }
      hideNotification(clone);
    });
    const actionBtn = clone.querySelector('.undo-toast-btn');
    if (actionBtn && typeof active.onAction === 'function') {
      actionBtn.addEventListener('click', async (event) => {
        if (event) { event.preventDefault(); event.stopPropagation(); }
        const onAction = active.onAction;
        hideNotification(clone);
        try { await onAction(); } catch (err) { setToast((err && err.message) || 'Could not undo.', true); }
      });
    }
    // Older notifications sit above the newest one, so the stack grows upwards.
    stack.insertBefore(clone, el);
    const record = { el: clone, timer: null, token: active.token };
    notificationCloneRecords.set(clone, record);
    void clone.offsetWidth;
    requestAnimationFrame(() => {
      if (!notificationCloneRecords.has(clone)) return;
      clone.classList.add('show');
      const bar = clone.querySelector('.undo-toast-timer');
      if (bar) bar.classList.add('is-running');
    });
    record.timer = window.setTimeout(() => {
      if (notificationCloneRecords.has(clone)) hideNotification(clone);
    }, active.seconds * 1000);
  }

  function showNotification(message, opts) {
    const o = opts || {};
    const targetId = o.elementId || 'undo-toast';
    const el = document.getElementById(targetId);
    if (!el) return;
    ensureNotificationStructure(el);
    const hasAction = typeof o.onAction === 'function';
    const type = normaliseNotificationType(o.type, hasAction);
    const rawSeconds = Number(o.seconds);
    const seconds = Math.max(1, Number.isFinite(rawSeconds) && rawSeconds > 0 ? rawSeconds : 5);
    const text = message == null ? '' : String(message);
    const actionLabel = o.actionLabel || 'Undo';
    const sig = type + '\u0000' + text + '\u0000' + (hasAction ? actionLabel : '');
    if (activeNotification && activeNotification.el === el && activeNotification.type === type
        && activeNotification.sig === sig && el.classList.contains('show') && !el.hidden) {
      return;
    }
    if (activeNotification && activeNotification.el !== el) {
      hideNotification(activeNotification.el);
    } else if (activeNotification && activeNotification.el === el) {
      if (el.hidden || !el.classList.contains('show')) {
        if (activeNotification.timer) clearTimeout(activeNotification.timer);
      } else {
        demoteNotification(el);
      }
    }
    const token = ++notificationSerial;
    const icon = el.querySelector('.undo-toast-icon');
    if (icon) icon.innerHTML = TS_NOTIFICATION_ICONS[type] || TS_NOTIFICATION_ICONS.info;
    const textEl = el.querySelector('#undo-toast-text') || el.querySelector('.undo-toast-text');
    if (textEl) textEl.textContent = text || (type === 'undo' ? 'Action done' : '');
    const actionBtn = el.querySelector('.undo-toast-btn');
    const hint = el.querySelector('.undo-toast-hint');
    const showAction = hasAction && type === 'undo';
    if (actionBtn) {
      actionBtn.hidden = !showAction;
      if (hasAction) actionBtn.textContent = actionLabel;
    }
    if (hint) hint.hidden = !showAction;
    el.classList.remove('show', 'is-error', 'is-success', 'is-info');
    if (type === 'error') el.classList.add('is-error');
    else if (type === 'success') el.classList.add('is-success');
    else if (type === 'info') el.classList.add('is-info');
    const timerBar = el.querySelector('.undo-toast-timer');
    if (timerBar) timerBar.classList.remove('is-running');
    el.style.setProperty('--toast-ms', Math.round(seconds * 1000) + 'ms');
    activeNotification = {
      el, type, sig, token, seconds,
      onAction: hasAction ? o.onAction : null,
      timer: null
    };
    activeNotification.timer = window.setTimeout(() => {
      if (!activeNotification || activeNotification.token !== token) return;
      hideNotification(el);
    }, seconds * 1000);
    el.hidden = false;
    void el.offsetWidth;
    requestAnimationFrame(() => {
      if (!activeNotification || activeNotification.token !== token) return;
      el.classList.add('show');
      if (timerBar) timerBar.classList.add('is-running');
    });
  }

  async function runActiveNotificationAction() {
    const active = activeNotification;
    if (!active || typeof active.onAction !== 'function') return;
    const onAction = active.onAction;
    hideNotification(active.el);
    try {
      await onAction();
    } catch (err) {
      setToast((err && err.message) || 'Could not undo.', true);
    }
  }
  ensureNotificationStructure(document.getElementById('undo-toast'));

  // ---------- Transient feedback fade (warnings/guidance fade out, then return to normal) ----------
  const TS_FEEDBACK_HOLD_MS = 5200;
  const TS_FEEDBACK_FADE_MS = 700;
  const tsFeedbackTimers = new WeakMap();

  function cancelFeedbackFade(el) {
    if (!el) return;
    const prev = tsFeedbackTimers.get(el);
    if (prev) { clearTimeout(prev); tsFeedbackTimers.delete(el); }
    if (el.classList) el.classList.remove('ts-feedback-fading');
  }

  function setFeedbackMessage(el, text, className, opts) {
    if (!el) return;
    const msg = text == null ? '' : String(text);
    const baseClass = (opts && opts.baseClass) || el.dataset.tsFeedbackBase || className || el.className || 'toast';
    if (el.dataset && !el.dataset.tsFeedbackBase) el.dataset.tsFeedbackBase = baseClass;
    const nextClass = className || baseClass;
    const sig = msg + '\u0000' + nextClass;
    const isErrorClass = /(^|\s)(err|is-error)(\s|$)/.test(nextClass);
    if (msg && isErrorClass && !(opts && opts.notify === false)) {
      if (typeof showNotification === 'function') showNotification(msg, { type: 'error' });
    }
    if (msg && !isErrorClass && !(opts && opts.notify === false)) {
      if (typeof showNotification === 'function') {
        const notifyType = /^(saving|loading|checking|please wait|restarting|downloading|preparing|finishing)\b/i.test(msg) ? 'info' : 'success';
        showNotification(msg, { type: (opts && opts.type) || notifyType });
      }
    }
    if (msg && el.dataset && el.dataset.tsFeedbackSig === sig && !el.classList.contains('ts-feedback-fading')) {
      return;
    }
    cancelFeedbackFade(el);
    el.textContent = msg;
    el.className = nextClass;
    if (el.dataset) el.dataset.tsFeedbackSig = sig;
    if (!msg) return;
    const o = opts || {};
    const resetText = o.resetText !== undefined ? o.resetText : '';
    const resetClass = o.resetClass || baseClass;
    const holdMs = typeof o.holdMs === 'number' ? o.holdMs : TS_FEEDBACK_HOLD_MS;
    tsFeedbackTimers.set(el, setTimeout(() => {
      if (el.dataset && el.dataset.tsFeedbackSig !== sig) return;
      el.classList.add('ts-feedback-fading');
      tsFeedbackTimers.set(el, setTimeout(() => {
        if (el.dataset && el.dataset.tsFeedbackSig !== sig) return;
        tsFeedbackTimers.delete(el);
        el.classList.remove('ts-feedback-fading');
        el.textContent = resetText;
        el.className = resetClass;
        if (el.dataset) delete el.dataset.tsFeedbackSig;
      }, TS_FEEDBACK_FADE_MS));
    }, holdMs));
  }

  function setToast(msg, isErr) {
    setFeedbackMessage(
      document.getElementById('toast'),
      msg,
      'toast' + (isErr ? ' err' : ''),
      { resetText: '', resetClass: 'toast' }
    );
  }

  function setSettingsToast(msg, isErr) {
    setFeedbackMessage(
      document.getElementById('settings-toast'),
      msg,
      'toast' + (isErr ? ' err' : ''),
      { resetText: '', resetClass: 'toast' }
    );
  }

  // ---------- Profile queue ----------
  function sanitiseQueue() {
    const profiles = state.profiles || {};
    const seen = new Set();
    state.queue = (Array.isArray(state.queue) ? state.queue : []).filter(name => {
      if (!name || !profiles[name] || seen.has(name)) return false;
      seen.add(name);
      return true;
    });
    if (!state.queue.length || Object.keys(profiles).length <= 1) state.queueEnabled = false;
    return state.queue;
  }

  function normaliseLoginMode(mode) {
    return String(mode || '').trim().toLowerCase() === 'microsoft' ? 'microsoft' : 'password';
  }

  function profileLoginLabel(profile) {
    if (normaliseLoginMode(profile && profile.login_mode) === 'microsoft') return 'Microsoft sign in';
    return String(profile && profile.username || '').trim() || 'No username saved';
  }

  function profileDetailsComplete(profile) {
    if (!profile || !String(profile.school || '').trim()) return false;
    if (normaliseLoginMode(profile.login_mode) === 'microsoft') return true;
    return Boolean(String(profile.username || '').trim()) && (profile.has_password || Boolean(String(profile.password || '')));
  }

  function queuedProfileIncomplete(name) {
    return !profileDetailsComplete((state.profiles || {})[name]);
  }

  function profileDelaySeconds(profile) {
    const raw = profile && profile.delay_sec !== undefined && profile.delay_sec !== null && profile.delay_sec !== ''
      ? profile.delay_sec
      : 2;
    const value = Number(raw);
    return Number.isInteger(value) && value >= 0 && value <= 60 ? value : 2;
  }
  function profileSchoolListClient(profile) {
    const out = [];
    const primary = String((profile && profile.school) || '').trim();
    if (primary) out.push(primary);
    const list = Array.isArray(profile && profile.schools) ? profile.schools : [];
    list.forEach(item => {
      const name = String(item || '').trim();
      if (name && !out.some(x => x.toLowerCase() === name.toLowerCase())) out.push(name);
    });
    return out;
  }
  function parseModelOrderOverride(text) {
    const seen = new Set();
    return String(text || '').split(/[\n,]+/).map(s => s.trim()).filter(Boolean).map(spec => {
      const idx = spec.indexOf(':');
      if (idx <= 0) return null;
      const provider = spec.slice(0, idx).trim().toLowerCase();
      const model = spec.slice(idx + 1).trim();
      if (!['gemini', 'openai', 'deepseek'].includes(provider) || !model) return null;
      const key = provider + ':' + model;
      if (seen.has(key)) return null;
      seen.add(key);
      const models = ((state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {}).models || [];
      const found = models.find(m => m && m.id === model);
      return {
        provider, model,
        name: (found && found.name) ? found.name : model,
        vision: found && found.vision !== undefined ? Boolean(found.vision) : provider === 'gemini',
        tier: (found && found.tier) ? found.tier : (provider === 'gemini' ? 'free' : 'paid')
      };
    }).filter(Boolean);
  }
  function refreshDashboardSchoolSelect(name) {
    const field = document.getElementById('dashboard-school-field');
    const sel = document.getElementById('dashboard-school-select');
    if (!field || !sel) return;
    const profile = name && state.profiles ? state.profiles[name] : null;
    const schools = profileSchoolListClient(profile);
    sel.innerHTML = '';
    schools.forEach(school => {
      const opt = document.createElement('option');
      opt.value = school;
      opt.textContent = school;
      sel.appendChild(opt);
    });
    if (schools.length > 1) {
      field.hidden = false;
      const wanted = schools.includes(state.runSchool) ? state.runSchool : schools[0];
      sel.value = wanted;
      state.runSchool = wanted;
    } else {
      field.hidden = true;
      state.runSchool = schools[0] || '';
      if (schools[0]) sel.value = schools[0];
    }
  }

  function updateDashboardProfileMeta(name) {
    const meta = document.getElementById('f-profile-meta');
    if (!meta) return;
    const profile = name && state.profiles ? state.profiles[name] : null;
    if (!profile) {
      meta.textContent = 'No saved profile selected';
      return;
    }
    const schools = profileSchoolListClient(profile);
    const school = schools[0] || 'No school saved';
    const username = profileLoginLabel(profile);
    const overrides = profile.overrides || {};
    meta.textContent = school + ' / ' + username + ' / ' + profileDelaySeconds(profile) + 's delay';
    const extras = [];
    if (schools.length > 1) extras.push(schools.length + ' schools');
    if (overrides.provider) extras.push('provider: ' + overrides.provider);
    if (overrides.study_mode === true) extras.push('Study mode');
    if (extras.length) meta.textContent += ' / ' + extras.join(' / ');
  }

  function setQueueMessage(msg, isErr) {
    setFeedbackMessage(
      document.getElementById('queue-message'),
      msg,
      'toast' + (isErr ? ' err' : ''),
      { resetText: '', resetClass: 'toast' }
    );
  }

  function syncSwitch(el, on) {
    if (!el) return;
    el.classList.toggle('on', Boolean(on));
    el.setAttribute('aria-checked', on ? 'true' : 'false');
  }

  function queueFeatureAvailable() {
    return Object.keys(state.profiles || {}).length > 1;
  }

  function normaliseQueueProgress(raw) {
    const p = raw && typeof raw === 'object' ? raw : {};
    const queue = Array.isArray(p.queue) ? p.queue.map(name => String(name || '').trim()).filter(Boolean) : [];
    const toInt = (value) => {
      const n = parseInt(value, 10);
      return Number.isFinite(n) && n > 0 ? n : 0;
    };
    const total = queue.length || toInt(p.total);
    let nextIndex = Math.min(toInt(p.next_index), total);
    let completed = Math.min(toInt(p.completed), total);
    return {
      queue,
      next_index: nextIndex,
      total,
      completed,
      updated_at: String(p.updated_at || '')
    };
  }

  function queueResumeState() {
    const profiles = state.profiles || {};
    const queue = (state.queue || []).filter(name => profiles[name]);
    const progress = normaliseQueueProgress(state.queueProgress);
    if (!queue.length || !state.queueEnabled) return { active: false, queue, progress, nextIndex: 0 };
    const same = progress.queue.length === queue.length && progress.queue.every((name, index) => name === queue[index]);
    const midway = same && progress.next_index > 0 && progress.next_index < queue.length;
    return { active: midway, queue, progress, nextIndex: midway ? progress.next_index : 0 };
  }

  function renderQueueResumeBanner() {
    const banner = document.getElementById('queue-resume-banner');
    if (!banner) return;
    const info = queueResumeState();
    const active = Boolean(info.active) && !state.queueResumeHidden;
    banner.hidden = !active;
    if (!active) return;
    const text = document.getElementById('queue-resume-text');
    const title = document.getElementById('queue-resume-title');
    if (text) {
      const nextName = info.queue[info.nextIndex] || '';
      const remaining = info.queue.length - info.nextIndex;
      if (state.queueAutoResume) {
        if (title) title.textContent = 'Queue continuing';
        text.textContent = 'Profile ' + info.nextIndex + ' of ' + info.queue.length
          + ' finished and signed out. Starting profile ' + (info.nextIndex + 1) + ' of ' + info.queue.length
          + ' (' + nextName + ') now...';
      } else {
        if (title) title.textContent = 'Queue paused partway';
        text.textContent = 'Stopped before profile ' + (info.nextIndex + 1) + ' of ' + info.queue.length
          + ' (' + nextName + '). ' + remaining + (remaining === 1 ? ' profile' : ' profiles') + ' left in the queue.';
      }
    }
  }

  function refreshQueueModeUI() {
    const profiles = state.profiles || {};
    const available = Object.keys(profiles).length > 1;
    const queue = (state.queue || []).filter(name => profiles[name]);
    const enabled = Boolean(state.queueEnabled) && available && queue.length > 0;
    const saving = Boolean(state.queueSaving);
    const sw = document.getElementById('queue-mode-switch');
    const pageSw = document.getElementById('queue-enable-switch');
    const row = document.getElementById('queue-mode-row');
    const pageRow = document.getElementById('queue-enable-row');
    const navQueue = document.getElementById('btn-queue-page');
    const sub = document.getElementById('queue-mode-sub');
    const label = document.getElementById('btn-launch-label');
    if (navQueue) navQueue.hidden = !available;
    if (row) row.hidden = !available;
    if (sw) {
      syncSwitch(sw, enabled);
      sw.disabled = saving || !available;
      sw.setAttribute('aria-disabled', (saving || !available) ? 'true' : 'false');
    }
    if (pageSw) {
      syncSwitch(pageSw, enabled);
      pageSw.disabled = saving || !available;
      pageSw.setAttribute('aria-disabled', (saving || !available) ? 'true' : 'false');
    }
    if (row) row.classList.toggle('is-busy', saving);
    if (pageRow) pageRow.classList.toggle('is-busy', saving);
    if (sub) {
      if (!available) sub.textContent = 'Available when you have more than one saved profile';
      else if (!queue.length) sub.textContent = 'Add profiles to the queue on the Queue page';
      else if (enabled) sub.textContent = queue.length + (queue.length === 1 ? ' profile' : ' profiles') + ': ' + queue.join(', ');
      else sub.textContent = queue.length + (queue.length === 1 ? ' profile' : ' profiles') + ' queued. Switch on to run them in order.';
    }
    if (label) label.textContent = enabled ? ('Start queue (' + queue.length + ')') : 'Start session';
    if (label && isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired) label.textContent = enabled ? 'Pair a PC to run queue' : (window.TurboSparxMobileApi?.canRun ? 'Start session' : 'Open Sparx manually');
  }

  function renderQueuePage() {
    const list = document.getElementById('queue-list-page');
    if (!list) return;
    sanitiseQueue();
    const profiles = state.profiles || {};
    const available = queueFeatureAvailable();
    const queue = state.queue || [];
    const saving = Boolean(state.queueSaving);
    const select = document.getElementById('queue-profile-select');
    const countEl = document.getElementById('queue-count');
    const addBtn = document.getElementById('btn-queue-add');
    const clearBtn = document.getElementById('btn-queue-clear');
    const saveBtn = document.getElementById('btn-queue-save');
    if (countEl) countEl.textContent = queue.length ? (queue.length + (queue.length === 1 ? ' profile' : ' profiles')) : 'Empty';
    if (clearBtn) clearBtn.disabled = saving || !available || queue.length === 0;
    if (saveBtn) {
      saveBtn.disabled = saving || !available;
      saveBtn.textContent = saving ? 'Saving...' : 'Save queue';
    }
    if (select) {
      const previous = select.value;
      const availableNames = Object.keys(profiles).filter(name => !queue.includes(name));
      select.innerHTML = '';
      if (!available || !availableNames.length) {
        const opt = document.createElement('option');
        opt.value = '';
        opt.textContent = !available
          ? 'Save more than one profile to unlock queue mode'
          : (Object.keys(profiles).length ? 'All saved profiles are queued' : 'Create a profile first');
        select.appendChild(opt);
        select.disabled = true;
      } else {
        availableNames.forEach(name => {
          const opt = document.createElement('option');
          opt.value = name;
          opt.textContent = name + (queuedProfileIncomplete(name) ? ' (incomplete)' : '');
          select.appendChild(opt);
        });
        select.disabled = saving;
        if (availableNames.includes(previous)) select.value = previous;
      }
    }
    if (addBtn) addBtn.disabled = saving || !available || !select || select.disabled || !select.value;

    if (!available) {
      list.innerHTML = '<div class="queue-empty">Queue mode unlocks when you have more than one saved profile. Create another profile on the Profiles page first.</div>';
    } else if (!queue.length) {
      list.innerHTML = '<div class="queue-empty">No profiles queued yet. Add a saved profile above, then enable queue mode to run them in order.</div>';
    } else {
      list.innerHTML = '';
      queue.forEach((name, index) => {
        const p = profiles[name] || {};
        const incomplete = queuedProfileIncomplete(name);
        const row = document.createElement('div');
        row.className = 'queue-item' + (incomplete ? ' is-incomplete' : '');
        row.dataset.queueProfile = name;
        row.draggable = !saving && queue.length > 1;
        if (row.draggable) row.title = 'Drag to reorder';
        row.innerHTML = '<span class="queue-order"></span><span class="queue-copy"><span class="queue-name"></span><span class="queue-meta"></span></span><span class="queue-item-actions"><button type="button" class="btn-pill btn-soft" data-queue-action="up" aria-label="Move up">&#8593;</button><button type="button" class="btn-pill btn-soft" data-queue-action="down" aria-label="Move down">&#8595;</button><button type="button" class="btn-pill btn-danger-outline" data-queue-action="remove">Remove</button></span>';
        row.querySelector('.queue-order').textContent = String(index + 1).padStart(2, '0');
        row.querySelector('.queue-name').textContent = name;
        row.querySelector('.queue-meta').textContent = incomplete
          ? 'Incomplete: add the school and sign-in details to this saved profile before queueing.'
          : [p.school || 'No school', profileLoginLabel(p)].join(' \u00b7 ');
        const up = row.querySelector('[data-queue-action="up"]');
        const down = row.querySelector('[data-queue-action="down"]');
        const remove = row.querySelector('[data-queue-action="remove"]');
        if (up) up.disabled = saving || index === 0;
        if (down) down.disabled = saving || index === queue.length - 1;
        if (remove) remove.disabled = saving;
        row.querySelectorAll('[data-queue-action]').forEach(btn => {
          btn.addEventListener('click', () => {
            if (state.queueSaving) return;
            const action = btn.getAttribute('data-queue-action');
            const current = state.queue.slice();
            const at = current.indexOf(name);
            if (action === 'remove') state.queue = current.filter(n => n !== name);
            else if (action === 'up' && at > 0) { [current[at - 1], current[at]] = [current[at], current[at - 1]]; state.queue = current; }
            else if (action === 'down' && at >= 0 && at < current.length - 1) { [current[at + 1], current[at]] = [current[at], current[at + 1]]; state.queue = current; }
            sanitiseQueue();
            setQueueMessage('Queue changed. Save queue to keep it.');
            renderQueuePage();
            refreshDashboardValidation();
          });
        });
        if (row.draggable) {
          row.addEventListener('dragstart', (e) => {
            if (state.queueSaving || (state.queue || []).length < 2) {
              e.preventDefault();
              return;
            }
            state.queueDragName = name;
            row.classList.add('is-dragging');
            if (e.dataTransfer) {
              e.dataTransfer.effectAllowed = 'move';
              try { e.dataTransfer.setData('text/plain', name); } catch (err) {}
            }
          });
          row.addEventListener('dragover', (e) => {
            if (!state.queueDragName || state.queueDragName === name) return;
            e.preventDefault();
            if (e.dataTransfer) e.dataTransfer.dropEffect = 'move';
            row.classList.add('is-drop-target');
          });
          row.addEventListener('dragleave', () => row.classList.remove('is-drop-target'));
          row.addEventListener('drop', (e) => {
            e.preventDefault();
            row.classList.remove('is-drop-target');
            const source = state.queueDragName;
            state.queueDragName = '';
            if (!source || source === name || state.queueSaving) return;
            const current = (state.queue || []).slice();
            const from = current.indexOf(source);
            const to = current.indexOf(name);
            if (from < 0 || to < 0 || from === to) return;
            const [moved] = current.splice(from, 1);
            current.splice(to, 0, moved);
            state.queue = current;
            sanitiseQueue();
            setQueueMessage('Queue changed. Save queue to keep it.');
            renderQueuePage();
            refreshDashboardValidation();
          });
          row.addEventListener('dragend', () => {
            state.queueDragName = '';
            row.classList.remove('is-dragging');
            document.querySelectorAll('#queue-list-page .is-drop-target').forEach(el => el.classList.remove('is-drop-target'));
          });
        }
        list.appendChild(row);
      });
    }
    refreshQueueModeUI();
    renderQueueResumeBanner();
    const queuePageEl = document.getElementById('queue-page');
    if (!available && queuePageEl && queuePageEl.classList.contains('active')) showPage('dashboard');
  }

  async function clearQueueProgress() {
    try {
      const res = await fetch('/api/clear_queue_progress', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      });
      const data = await res.json();
      if (data.ok) {
        state.queueProgress = normaliseQueueProgress(data.queue_progress);
        state.queueResumeHidden = false;
        renderQueueResumeBanner();
        setToast('Queue will start from the first profile');
      }
    } catch (err) {
      setToast('Could not reset queue progress.', true);
    }
  }

  async function persistQueue() {
    if (state.queueSaving) throw new Error('A queue save is already in progress.');
    state.queueSaving = true;
    renderQueuePage();
    refreshDashboardValidation();
    try {
      const res = await fetch('/api/save_queue', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ queue: (state.queue || []).slice(), queue_enabled: Boolean(state.queueEnabled) })
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not save queue.');
      state.queue = Array.isArray(data.queue) ? data.queue.slice() : (state.queue || []).slice();
      state.queueEnabled = Boolean(data.queue_enabled) && state.queue.length > 0;
      if (data.queue_progress !== undefined) {
        state.queueProgress = normaliseQueueProgress(data.queue_progress);
      }
      sanitiseQueue();
      return data;
    } finally {
      state.queueSaving = false;
      renderQueuePage();
      refreshDashboardValidation();
    }
  }

  async function setQueueMode(enabled, persist) {
    if (state.queueSaving) return false;
    const wants = Boolean(enabled);
    const queue = (state.queue || []).filter(name => (state.profiles || {})[name]);
    if (wants && !queueFeatureAvailable()) {
      state.queueEnabled = false;
      renderQueuePage();
      refreshDashboardValidation();
      const message = 'Queue mode unlocks when you have more than one saved profile.';
      setToast(message, true);
      setQueueMessage(message, true);
      return false;
    }
    if (wants && !queue.length) {
      state.queueEnabled = false;
      renderQueuePage();
      refreshDashboardValidation();
      const message = 'Add at least one profile to the queue on the Profiles page first.';
      setToast(message, true);
      setQueueMessage(message, true);
      return false;
    }
    const snapshotQueue = (state.queue || []).slice();
    const snapshotEnabled = Boolean(state.queueEnabled);
    state.queueEnabled = wants;
    renderQueuePage();
    refreshDashboardValidation();
    if (!persist) return true;
    try {
      await persistQueue();
      const message = state.queueEnabled ? ('Queue mode on: ' + state.queue.length + ' queued') : 'Queue mode off';
      setToast(message);
      setQueueMessage(state.queueEnabled ? 'Queue mode enabled and saved.' : 'Queue mode disabled and saved.');
      return true;
    } catch (err) {
      state.queue = snapshotQueue;
      state.queueEnabled = snapshotEnabled;
      sanitiseQueue();
      renderQueuePage();
      refreshDashboardValidation();
      setToast(err.message || 'Could not save queue mode.', true);
      setQueueMessage(err.message || 'Could not save queue.', true);
      return false;
    }
  }

  // ---------- GitHub stable release updates ----------
  function updateProgressText(u, latest, compact) {
    const ver = latest
      ? (compact ? 'v' + latest : 'update v' + latest)
      : (compact ? 'update' : 'update');
    const phase = String((u && u.progress_phase) || '');
    const total = Math.max(0, Number(u && u.total_bytes) || 0);
    const done = Math.max(0, Number(u && u.downloaded_bytes) || 0);
    const pct = Math.max(0, Math.min(100, Math.round(Number(u && u.progress_percent) || 0)));
    if (phase === 'staging') return 'Staging ' + ver + '... ' + pct + '%';
    if (phase === 'downloading') {
      if (total > 0 && done >= total) return 'Finishing ' + ver + '...';
      if (total > 0) return 'Downloading ' + ver + '... ' + pct + '%';
      if (done > 0) return 'Downloading ' + ver + '... ' + (done / 1048576).toFixed(1) + ' MB';
      return 'Downloading ' + ver + '...';
    }
    return 'Preparing ' + ver + '...';
  }

  let lastUpdateErrorNotification = '';
  function syncUpdateErrorNotification(isError, message) {
    if (typeof showNotification !== 'function') return;
    if (!isError) {
      lastUpdateErrorNotification = '';
      return;
    }
    const text = String(message || 'Update check failed.');
    if (lastUpdateErrorNotification === text) return;
    lastUpdateErrorNotification = text;
    showNotification(text, { type: 'error' });
  }

  function renderUpdateUI() {
    const u = state.update || {};
    const chip = document.getElementById('update-version-chip');
    const auto = document.getElementById('f-auto-update');
    if (auto) auto.checked = state.autoUpdate !== false;
    const statusEl = document.getElementById('update-status-text');
    const msgEl = document.getElementById('update-message');
    const checkBtn = document.getElementById('btn-check-update');
    const applyBtn = document.getElementById('btn-apply-update');
    const notice = document.getElementById('update-header-notice');
    const latest = String(u.latest_version || '').replace(/^v/i, '');
    const restarting = Boolean(u.restarting);
    const progressPhase = String(u.progress_phase || '');
    const inProgress = Boolean(!restarting && (
      (u.applying || u.status === 'applying') || progressPhase === 'downloading' || progressPhase === 'staging'
    ));
    const applying = Boolean(inProgress);
    const ready = Boolean(u.ready && !restarting && !applying);
    const available = Boolean(u.available && latest && !ready && !applying && !restarting);
    const upToDate = Boolean(
      u.checked && !u.checking && !u.applying && !u.restarting && !ready && !available
      && !u.error && u.status !== 'error'
    );
    if (chip) {
      if (inProgress) {
        const progressLabel = updateProgressText(u, latest, true);
        chip.textContent = progressLabel;
        chip.className = 'sec-badge update-version-chip is-progress';
        chip.title = progressLabel;
        chip.setAttribute('aria-label', progressLabel + '. View changelog');
      } else {
        const versionLabel = 'v' + (state.version || '');
        chip.textContent = versionLabel;
        chip.className = 'sec-badge update-version-chip';
        chip.title = 'View changelog';
        chip.setAttribute('aria-label', 'View changelog for ' + versionLabel);
      }
    }
    if (notice) {
      // The current version stays visible in grey next to Settings. Yellow
      // states replace it while an update is available, downloading/staging,
      // or ready to install; it is never hidden.
      let noticeText = 'v' + (state.version || '');
      let noticeTitle = state.version ? ('TurboSparx v' + state.version) : 'TurboSparx';
      let noticeClass = 'update-header-notice is-current';
      let noticeDisabled = true;
      if (restarting) {
        noticeText = latest ? ('Restarting to install v' + latest + '...') : 'Restarting to install the update...';
        noticeTitle = 'Restarting TurboSparx to install the staged update';
        noticeClass = 'update-header-notice is-progress';
      } else if (applying) {
        noticeText = updateProgressText(u, latest, true);
        noticeTitle = noticeText;
        noticeClass = 'update-header-notice is-progress';
      } else if (ready) {
        noticeText = 'Update ready (v' + latest + ') \u2014 click to restart & install';
        noticeTitle = 'Restart TurboSparx to install v' + latest;
        noticeClass = 'update-header-notice';
        noticeDisabled = false;
      } else if (available) {
        noticeText = 'Update available (v' + latest + ') \u2014 click to download';
        noticeTitle = 'Download TurboSparx v' + latest + ' now';
        noticeClass = 'update-header-notice';
        noticeDisabled = false;
      } else if (upToDate) {
        noticeText = 'Up to date \u00b7 v' + (state.version || latest);
        noticeTitle = 'TurboSparx is up to date on v' + (state.version || latest);
      }
      notice.hidden = false;
      notice.disabled = noticeDisabled;
      notice.className = noticeClass;
      notice.textContent = noticeText;
      notice.title = noticeTitle;
      notice.setAttribute('aria-label', noticeText);
    }
    const busy = Boolean(u.checking || inProgress || u.restarting);
    let statusText = '';
    let cls = 'update-status-text';
    if (restarting) statusText = 'Restarting to install the update...';
    else if (applying) {
      statusText = updateProgressText(u, latest, false);
    } else if (ready) {
      statusText = latest ? ('Update v' + latest + ' is staged. Restart to install.') : 'Update ready. Restart to install.';
      cls += ' is-available';
    } else if (available) {
      statusText = 'Update available: v' + latest + ' (you have v' + (state.version || '?') + '). Click Update now to download it.';
      cls += ' is-available';
    } else if (u.checked && (u.status === 'error' || u.error)) {
      statusText = 'Update check failed.';
      cls += ' is-error';
    }
    if (statusEl) { statusEl.textContent = statusText; statusEl.className = cls; }
    const detail = u.error ? u.error : ((ready || available) ? (u.message || '') : '');
    const hasUpdateError = Boolean(u.error || (u.checked && u.status === 'error'));
    if (typeof syncUpdateErrorNotification === 'function') {
      syncUpdateErrorNotification(hasUpdateError, u.error || 'Update check failed.');
    }
    if (msgEl) {
      setFeedbackMessage(
        msgEl,
        detail,
        'update-message' + (u.error ? ' is-error' : ''),
        { baseClass: 'update-message', resetText: '', resetClass: 'update-message', notify: false }
      );
    }
    const cooldownUntil = (typeof updateCheckCooldownUntil === 'number') ? updateCheckCooldownUntil : 0;
    const cooldownLeft = Math.max(0, Math.ceil((cooldownUntil - Date.now()) / 1000));
    if (checkBtn) {
      checkBtn.disabled = busy || cooldownLeft > 0;
      if (u.checking) checkBtn.textContent = 'Checking...';
      else if (!busy && cooldownLeft > 0) checkBtn.textContent = 'Check again in ' + cooldownLeft + 's';
      else checkBtn.textContent = 'Check for updates';
    }
    if (applyBtn) {
      const show = Boolean(available || applying || ready || restarting);
      applyBtn.hidden = !show;
      applyBtn.disabled = Boolean(u.checking || restarting) || !(available || ready || applying);
      const pct = Math.max(0, Math.min(100, Math.round(Number(u.progress_percent) || 0)));
      if (restarting) applyBtn.textContent = 'Restarting...';
      else if (applying) {
        if (u.progress_phase === 'staging') applyBtn.textContent = 'Staging... ' + pct + '%';
        else if (u.progress_phase === 'downloading') {
          const doneBytes = Math.max(0, Number(u.downloaded_bytes) || 0);
          if (Number(u.total_bytes) > 0) applyBtn.textContent = doneBytes >= Number(u.total_bytes) ? 'Finishing...' : ('Downloading... ' + pct + '%');
          else if (doneBytes > 0) applyBtn.textContent = 'Downloading... ' + (doneBytes / 1048576).toFixed(1) + ' MB';
          else applyBtn.textContent = 'Downloading...';
        } else applyBtn.textContent = 'Preparing...';
      } else if (ready) applyBtn.textContent = 'Restart to install';
      else applyBtn.textContent = 'Update now';
    }
  }

  const UPDATE_CHECK_COOLDOWN_SECONDS = 120;
  const UPDATE_CHECK_RETRY_SECONDS = 15;
  let updateCheckCooldownUntil = 0;
  let updateCheckCooldownTimer = null;

  function setUpdateCheckCooldown(seconds) {
    const wait = Math.max(0, Number(seconds) || 0);
    updateCheckCooldownUntil = wait > 0 ? Date.now() + wait * 1000 : 0;
    if (updateCheckCooldownTimer) {
      clearInterval(updateCheckCooldownTimer);
      updateCheckCooldownTimer = null;
    }
    if (wait > 0) {
      updateCheckCooldownTimer = window.setInterval(() => {
        if (Date.now() >= updateCheckCooldownUntil) {
          clearInterval(updateCheckCooldownTimer);
          updateCheckCooldownTimer = null;
        }
        renderUpdateUI();
      }, 1000);
    }
  }

  let updateApplyInFlight = false;

  async function refreshUpdateState() {
    if (updateStateRefreshPending) return;
    updateStateRefreshPending = true;
    try {
      const res = await fetch('/api/state');
      if (!res.ok) return;
      const data = await res.json();
      if (!data || typeof data !== 'object') return;
      if (data.version) {
        state.version = data.version;
        const versionMeta = document.querySelector('meta[name="app-version"]');
        if (versionMeta) versionMeta.setAttribute('content', data.version);
      }
      if (data.auto_update !== undefined) state.autoUpdate = data.auto_update !== false;
      if (data.queue_progress !== undefined) {
        const nextProgress = normaliseQueueProgress(data.queue_progress);
        const changed = JSON.stringify(nextProgress) !== JSON.stringify(normaliseQueueProgress(state.queueProgress));
        if (changed) {
          state.queueProgress = nextProgress;
          if (!nextProgress.queue.length) state.queueResumeHidden = false;
          renderQueueResumeBanner();
        }
      }
      if (data.update && typeof data.update === 'object') {
        const merged = Object.assign({
          checked: false, checking: false, applying: false, restarting: false,
          ready: false, available: false, latest_version: '', status: '', message: '', error: '',
          progress_phase: '', progress_percent: 0, downloaded_bytes: 0, total_bytes: 0
        }, data.update);
        // Keep the optimistic downloading state while the apply POST is still
        // in flight, while still accepting live progress from the server.
        if (updateApplyInFlight && !merged.ready && !merged.restarting) merged.applying = true;
        state.update = merged;
        renderUpdateUI();
      }
    } catch (err) {
      // Transient polling errors are retried on the next interval.
    } finally {
      updateStateRefreshPending = false;
    }
  }

  async function checkForUpdates(silent) {
    if (Date.now() < updateCheckCooldownUntil) {
      if (!silent) setSettingsToast('Please wait before checking for updates again.');
      return;
    }
    if (state.update && (state.update.checking || state.update.applying || state.update.restarting)) return;
    state.update = Object.assign({}, state.update, { checking: true, error: '' });
    renderUpdateUI();
    try {
      const res = await fetch('/api/check_update');
      const data = await res.json();
      if (data && data.status === 'cooldown') {
        const wait = Math.max(1, Number(data.retry_after_seconds) || UPDATE_CHECK_COOLDOWN_SECONDS);
        state.update = Object.assign({}, state.update, { checking: false, error: '', message: data.message || '' });
        setUpdateCheckCooldown(wait);
        renderUpdateUI();
        if (!silent) setSettingsToast(data.message || 'Please wait before checking for updates again.');
        return;
      }
      state.update = Object.assign({}, state.update, {
        checking: false,
        checked: true,
        available: Boolean(data.available) && !(state.update && state.update.ready),
        latest_version: data.latest_version || '',
        status: data.status || '',
        message: data.message || '',
        error: data.ok ? '' : (data.message || 'Could not check for updates.'),
        release: data.release || null
      });
      setUpdateCheckCooldown(data.ok ? UPDATE_CHECK_COOLDOWN_SECONDS : UPDATE_CHECK_RETRY_SECONDS);
      if (!silent) {
        if (!data.ok) setSettingsToast(data.message || 'Could not check for updates.', true);
        else if (data.status === 'mobile') setSettingsToast(data.message);
        else if (data.status === 'ready') setSettingsToast('Update staged. Click Restart to install it.');
        else if (data.available) setSettingsToast('Update v' + data.latest_version + ' is available. Click Update now to download it.');
        // Nothing is shown when already on the latest release.
      }
    } catch (err) {
      state.update = Object.assign({}, state.update, {
        checking: false, checked: true, status: 'error', available: false,
        error: 'Could not check for updates.', message: ''
      });
      setUpdateCheckCooldown(UPDATE_CHECK_RETRY_SECONDS);
      if (!silent) setSettingsToast('Could not check for updates.', true);
    }
    renderUpdateUI();
  }

  async function applyPendingUpdate() {
    if (!state.update || !state.update.available) return;
    if (state.update.checking || state.update.applying || state.update.restarting) return;
    if (state.update.status === 'mobile' && window.TurboSparxMobileApi) {
      window.TurboSparxMobileApi.openExternal('https://github.com/x3studios/home/releases/latest');
      return;
    }
    updateApplyInFlight = true;
    state.update = Object.assign({}, state.update, {
      applying: true, error: '', status: 'applying',
      progress_phase: '', progress_percent: 0, downloaded_bytes: 0, total_bytes: 0
    });
    renderUpdateUI();
    try {
      const res = await fetch('/api/update/apply', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      });
      const data = await res.json();
      updateApplyInFlight = false;
      if (!data.ok) {
        state.update = Object.assign({}, state.update, {
          applying: false, error: data.error || 'The update could not be prepared.',
          progress_phase: '', progress_percent: 0, downloaded_bytes: 0, total_bytes: 0
        });
        renderUpdateUI();
        setSettingsToast(data.error || 'The update could not be prepared.', true);
        return;
      }
      const applied = String(data.version || state.update.latest_version || '').replace(/^v/i, '');
      state.update = Object.assign({}, state.update, {
        checking: false,
        applying: false, restarting: false, ready: true, available: false, latest_version: applied,
        status: 'ready', error: '', progress_phase: '', progress_percent: 100,
        downloaded_bytes: 0, total_bytes: 0,
        message: applied
          ? ('TurboSparx v' + applied + ' is ready. Restart to install.')
          : 'The update is ready. Restart to install.'
      });
      renderUpdateUI();
      setSettingsToast('Update staged. Click Restart to install it.');
    } catch (err) {
      updateApplyInFlight = false;
      state.update = Object.assign({}, state.update, {
        applying: false, error: 'The update request was interrupted.',
        progress_phase: '', progress_percent: 0, downloaded_bytes: 0, total_bytes: 0
      });
      renderUpdateUI();
      setSettingsToast('The update request was interrupted.', true);
    }
  }

  async function restartToInstallUpdate() {
    if (!state.update || !state.update.ready) return;
    if (state.update.applying || state.update.restarting) return;
    state.update = Object.assign({}, state.update, { restarting: true, error: '' });
    renderUpdateUI();
    try {
      const res = await fetch('/api/update/restart', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      });
      const data = await res.json();
      if (!data.ok) {
        state.update = Object.assign({}, state.update, {
          restarting: false, error: data.error || 'The staged update could not be started.'
        });
        renderUpdateUI();
        setSettingsToast(data.error || 'The staged update could not be started.', true);
        return;
      }
      state.update = Object.assign({}, state.update, {
        restarting: true, status: 'restarting', error: '',
        message: 'Restarting TurboSparx to install the update...'
      });
      renderUpdateUI();
      setSettingsToast('Restarting TurboSparx to install the update...');
    } catch (err) {
      state.update = Object.assign({}, state.update, {
        restarting: false, error: 'The restart request was interrupted.'
      });
      renderUpdateUI();
      setSettingsToast('The restart request was interrupted.', true);
    }
  }

  function syncProviderDropdown() {
    const select = document.getElementById('f-provider');
    const trigger = document.getElementById('provider-select-trigger');
    const label = document.getElementById('provider-select-value');
    const logo = document.getElementById('f-provider-logo');
    const menu = document.getElementById('provider-select-menu');
    if (!select) return;
    const provider = select.value || 'gemini';
    const names = { gemini:'Google Gemini', openai:'OpenAI API', deepseek:'DeepSeek' };
    const safeProvider = Object.prototype.hasOwnProperty.call(names, provider) ? provider : 'gemini';
    if (label) label.textContent = names[safeProvider];
    if (logo) logo.className = 'provider-logo provider-logo-' + safeProvider;
    if (trigger) trigger.setAttribute('aria-label', 'AI provider: ' + names[safeProvider]);
    if (menu) menu.querySelectorAll('[data-provider]').forEach(option => {
      const selected = option.getAttribute('data-provider') === safeProvider;
      option.setAttribute('aria-selected', selected ? 'true' : 'false');
    });
  }

  function closeProviderDropdown(restoreFocus) {
    const trigger = document.getElementById('provider-select-trigger');
    const menu = document.getElementById('provider-select-menu');
    if (menu) menu.hidden = true;
    if (trigger) {
      trigger.setAttribute('aria-expanded', 'false');
      if (restoreFocus) trigger.focus();
    }
  }

  const providerSelectTrigger = document.getElementById('provider-select-trigger');
  const providerSelectMenu = document.getElementById('provider-select-menu');
  if (providerSelectTrigger && providerSelectMenu) {
    providerSelectTrigger.addEventListener('click', () => {
      const open = providerSelectMenu.hidden;
      providerSelectMenu.hidden = !open;
      providerSelectTrigger.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) {
        const selected = providerSelectMenu.querySelector('[aria-selected="true"]');
        if (selected) selected.focus();
      }
    });
    providerSelectTrigger.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        providerSelectMenu.hidden = false;
        providerSelectTrigger.setAttribute('aria-expanded', 'true');
        const selected = providerSelectMenu.querySelector('[aria-selected="true"]');
        if (selected) selected.focus();
      }
    });
    providerSelectMenu.querySelectorAll('[data-provider]').forEach(option => {
      option.addEventListener('click', () => {
        const select = document.getElementById('f-provider');
        if (!select) return;
        select.value = option.getAttribute('data-provider');
        select.dispatchEvent(new Event('change', { bubbles:true }));
        closeProviderDropdown(true);
      });
    });
    providerSelectMenu.addEventListener('keydown', event => {
      if (event.key === 'Escape') {
        event.preventDefault();
        closeProviderDropdown(true);
      } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        const options = Array.from(providerSelectMenu.querySelectorAll('[data-provider]'));
        const index = options.indexOf(document.activeElement);
        const next = event.key === 'ArrowDown'
          ? (index + 1) % options.length
          : (index - 1 + options.length) % options.length;
        options[next].focus();
      }
    });
    document.addEventListener('pointerdown', event => {
      const wrap = providerSelectTrigger.closest('.provider-select-wrap');
      if (wrap && !wrap.contains(event.target)) closeProviderDropdown(false);
    }, true);
  }

  function refreshApiKeyBadge() {
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasKey = Object.values(providers).some(p => p && p.has_key) || Boolean((state.savedApiKey || '').trim());
    const names = Object.entries(providers).filter(([k,v]) => v && v.has_key).map(([k]) => k.toUpperCase());
    document.getElementById('key-status-text').innerText = hasKey ? ('Connected: ' + names.join(', ')) : 'No provider configured';
    const badge = document.getElementById('key-storage-badge');
    if (badge) {
      badge.innerText = hasKey ? 'Encrypted locally' : 'Not configured';
      badge.classList.toggle('is-encrypted', hasKey);
    }
    const hint = document.getElementById('key-masked-hint');
    if (hint) hint.innerText = hasKey ? 'Provider keys are stored encrypted on this computer.' : 'Add a provider key and use Verify & load to fetch available models.';
    if (isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired && hasKey) {
      if (badge) { badge.innerText = 'Device storage'; badge.classList.remove('is-encrypted'); }
      if (hint) hint.innerText = 'Keys are saved in this app’s local web storage. Only use a trusted device.';
    }
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const logoKey = (provider === 'openai' || provider === 'deepseek') ? provider : 'gemini';
    const keyLogo = document.getElementById('key-provider-logo');
    if (keyLogo) keyLogo.className = 'provider-logo provider-logo-' + logoKey;
    syncProviderDropdown();
    const detail = providers[provider];
    const status = document.getElementById('provider-key-status');
    if (status) status.innerText = detail && detail.has_key ? ('Connected · ' + (detail.models || []).length + ' models available') : 'No saved key for this provider.';
    refreshDashboardAiSummary();
  }

  function refreshDashboardAiSummary() {
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const labels = { gemini:'Google Gemini', openai:'OpenAI API', deepseek:'DeepSeek API' };
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const info = providers[provider] || {};
    const providerModels = sortModelEntries(((state.aiConfig && state.aiConfig.model_order) || []).filter(item => item.provider === provider));
    const firstModel = providerModels[0];
    const providerEl = document.getElementById('dashboard-ai-provider');
    const modelEl = document.getElementById('dashboard-ai-model');
    const modelsEl = document.getElementById('dashboard-ai-models');
    const statusEl = document.getElementById('dashboard-ai-status');
    if (providerEl) {
      const logoKey = (provider === 'openai' || provider === 'deepseek') ? provider : 'gemini';
      providerEl.textContent = labels[provider] || provider;
      providerEl.className = 'dashboard-ai-provider provider-logo-' + logoKey;
    }
    if (modelEl) modelEl.textContent = firstModel ? (firstModel.name || firstModel.model) : (info.has_key ? 'No compatible chat models loaded yet.' : 'Add an API key and verify it in Settings.');
    if (modelsEl) {
      modelsEl.innerHTML = '';
      providerModels.slice(0, 3).forEach((entry, index) => {
        const chip = document.createElement('span');
        chip.className = 'dashboard-ai-chip' + (index === 0 ? ' is-first' : '');
        chip.textContent = entry.name || entry.model;
        modelsEl.appendChild(chip);
      });
      if (providerModels.length > 3) {
        const more = document.createElement('span');
        more.className = 'dashboard-ai-chip is-more';
        more.textContent = '+' + (providerModels.length - 3) + ' more';
        modelsEl.appendChild(more);
      }
    }
    if (statusEl) {
      statusEl.textContent = info.has_key ? (providerModels.length ? (providerModels.length + ' model' + (providerModels.length === 1 ? '' : 's')) : 'No compatible models') : 'Setup needed';
      statusEl.classList.toggle('status-on', Boolean(info.has_key && providerModels.length));
      statusEl.classList.toggle('status-off', !(info.has_key && providerModels.length));
    }
    refreshDashboardValidation();
  }

  function currencyMeta() {
    const u = state.usage || {};
    const code = ['USD', 'GBP', 'EUR'].includes(String(u.currency || '').toUpperCase())
      ? String(u.currency).toUpperCase() : 'USD';
    const fallback = code === 'GBP' ? 0.79 : code === 'EUR' ? 0.92 : 1;
    const rateNum = Number(u.currency_rate);
    const rate = code === 'USD' ? 1 : (Number.isFinite(rateNum) && rateNum > 0 ? rateNum : fallback);
    const symbol = code === 'GBP' ? '£' : code === 'EUR' ? '€' : '$';
    return { code, rate, symbol };
  }
  function formatMoney(usd, digits = 4) {
    const meta = currencyMeta();
    return meta.symbol + (Number(usd || 0) * meta.rate).toFixed(digits);
  }
  function defaultRateForCurrency(code) {
    if (code === 'GBP') return 0.79;
    if (code === 'EUR') return 0.92;
    return 1;
  }
  function refreshCurrencyRateField(resetToDefault) {
    const sel = document.getElementById('f-currency');
    const rateInput = document.getElementById('f-currency-rate');
    const hint = document.getElementById('currency-rate-hint');
    if (!sel || !rateInput) return;
    const code = sel.value || 'USD';
    if (resetToDefault) rateInput.value = String(defaultRateForCurrency(code));
    if (code === 'USD') {
      rateInput.value = '1';
      rateInput.disabled = true;
    } else {
      rateInput.disabled = false;
      if (!rateInput.value || Number(rateInput.value) <= 0) rateInput.value = String(defaultRateForCurrency(code));
    }
    if (hint) {
      hint.textContent = code === 'USD'
        ? 'USD uses $ and a fixed rate of 1.'
        : ('1 USD = ' + rateInput.value + ' ' + code + ' (manual rate). Costs show in ' + code + '.');
    }
  }
  function refreshUsageUI() {
    const u = state.usage || {};
    const ls = u.last_session || {};
    const lt = u.lifetime || {};
    const credits = Number(ls.credits || 0);
    const totalTok = Number(ls.total_tokens || 0);
    const inTok = Number(ls.prompt_tokens || 0);
    const outTok = Number(ls.output_tokens || 0);
    const costUsd = Number(ls.cost_usd || 0);
    const calls = Number(ls.api_calls || 0);
    const ltCost = Number(lt.cost_usd || 0);
    const cropSamples = Number(ls.crop_samples || 0);
    const cropSavedAvg = cropSamples > 0 ? Math.round(Number(ls.crop_saved_pct_sum || 0) / cropSamples) : 0;

    document.getElementById('u-credits').innerText = credits.toFixed(2) + ' cr';
    document.getElementById('u-calls').innerText = calls + ' API call' + (calls === 1 ? '' : 's');
    document.getElementById('u-tokens').innerText = totalTok.toLocaleString();
    document.getElementById('u-inout').innerText = inTok.toLocaleString() + ' in / ' + outTok.toLocaleString() + ' out';
    document.getElementById('u-cost').innerText = formatMoney(costUsd);
    document.getElementById('u-lifetime').innerText = 'Lifetime: ' + formatMoney(ltCost);
    document.getElementById('u-crop').innerText = cropSamples > 0 ? ('~' + cropSavedAvg + '%') : '--';
    renderUsagePage();

    const tokCap = Number(u.token_cap || 0);
    const usdCap = Number(u.spending_cap_usd || 0);
    let pct = 0;
    const capParts = [];
    if (tokCap > 0) {
      pct = Math.max(pct, Math.min(100, (totalTok / tokCap) * 100));
      capParts.push(`${totalTok.toLocaleString()} / ${tokCap.toLocaleString()} tok`);
    }
    if (usdCap > 0) {
      pct = Math.max(pct, Math.min(100, (costUsd / usdCap) * 100));
      capParts.push(`${formatMoney(costUsd)} / ${formatMoney(usdCap, 2)}`);
    }
    document.getElementById('u-cap-label').innerText = capParts.length ? capParts.join(' • ') : 'No cap configured (unlimited)';
    document.getElementById('u-cap-pct').innerText = Math.round(pct) + '%';
    document.getElementById('u-cap-fill').style.width = Math.min(100, Math.max(0, pct)).toFixed(1) + '%';
  }

  function normalizeHudLayout(value) {
    const key = String(value || 'corner').toLowerCase().trim();
    if (key === 'side') return 'side-right';
    if (key === 'island') return 'corner';
    if (key === 'bottom' || key === 'bottom-compact' || key === 'mobile' || key === 'mini') return 'compact';
    return ['top-wide', 'side-left', 'side-right', 'corner', 'compact'].includes(key) ? key : 'corner';
  }

  function applyTheme() {
    document.documentElement.setAttribute('data-theme', 'bw-ascii-inverted');
    document.documentElement.style.removeProperty('--indigo');
    document.documentElement.style.removeProperty('--mint');
    document.documentElement.style.removeProperty('--ui-accent');
    asciiEngine.start(true);
  }

  // ---------- Phone / tablet companion pairing ----------
  let pairingInfo = null;
  let pairingPollTimer = 0;
  let pairingCountdownTimer = 0;

  function mobilePairingApi() {
    return (window.TurboSparxPairing && typeof window.TurboSparxPairing.getStatus === 'function')
      ? window.TurboSparxPairing : null;
  }
  function isStandaloneMobileApp() {
    return Boolean(window.__TS_MOBILE_STANDALONE__ || mobilePairingApi());
  }
  function applyMobileHudUi() {
    const mobile = isStandaloneMobileApp();
    if (document.body) document.body.classList.toggle('ts-mobile', mobile);
    if (!mobile) return;
    const posField = document.getElementById('hud-position-field');
    const mobileSetting = document.getElementById('hud-mobile-setting');
    if (posField) posField.hidden = true;
    if (mobileSetting) mobileSetting.hidden = false;
    const select = document.getElementById('f-layout');
    if (select) {
      select.innerHTML = '<option value="compact">Compact - bottom of screen (movable)</option>';
      select.value = 'compact';
    }
    const compactToggle = document.getElementById('f-hud-compact');
    if (compactToggle) compactToggle.checked = true;
    if (state && state.aiConfig) state.aiConfig.layout = 'compact';
  }
  function stopPairingTimers() {
    if (pairingPollTimer) { clearInterval(pairingPollTimer); pairingPollTimer = 0; }
    if (pairingCountdownTimer) { clearInterval(pairingCountdownTimer); pairingCountdownTimer = 0; }
  }
  function pairingErrorToast(message) {
    const msg = String(message || 'Pairing failed.');
    if (typeof showNotification === 'function') showNotification(msg, { type: 'error' });
    else setSettingsToast(msg, true);
  }
  function renderPairingCountdown() {
    const meta = document.getElementById('pairing-code-countdown');
    if (!meta) return;
    const info = pairingInfo || {};
    if (!info.code) return;
    const expires = Number(info.expires_at || 0) * 1000;
    if (!expires) return;
    const left = Math.max(0, Math.ceil((expires - Date.now()) / 1000));
    if (!left) {
      meta.textContent = 'Code expired. Generate a new code.';
      return;
    }
    const mins = Math.floor(left / 60);
    const secs = left % 60;
    meta.textContent = 'Code expires in ' + mins + ':' + String(secs).padStart(2, '0') + '. Enter it in Settings > Phone & Tablet on your phone or tablet.';
  }
  function renderPairingInfo(info) {
    pairingInfo = info && typeof info === 'object' ? info : {};
    const codeBox = document.getElementById('pairing-code-box');
    const codeEl = document.getElementById('pairing-code');
    const addrWrap = document.getElementById('pairing-addresses-wrap');
    const addrList = document.getElementById('pairing-addresses');
    const genBtn = document.getElementById('btn-generate-pairing-code');
    const devicesWrap = document.getElementById('pairing-devices-wrap');
    const devicesEl = document.getElementById('pairing-devices');
    const revokeAll = document.getElementById('btn-revoke-pairing');
    const code = String(pairingInfo.code || '');
    if (codeEl) codeEl.textContent = code || '---';
    if (codeBox) codeBox.hidden = !code;
    if (genBtn) genBtn.textContent = code ? 'Generate new code' : 'Generate pairing code';
    const urls = Array.isArray(pairingInfo.urls) ? pairingInfo.urls.slice() : [];
    const addresses = Array.isArray(pairingInfo.addresses) ? pairingInfo.addresses : [];
    const port = Number(pairingInfo.port || 0);
    const displayUrls = urls.length ? urls : addresses.map(addr => 'http://' + addr + (port ? ':' + port : '') + '/');
    if (addrList && addrWrap) {
      addrList.innerHTML = '';
      displayUrls.forEach(url => {
        const li = document.createElement('li');
        li.className = 'pairing-address';
        const codeTag = document.createElement('code');
        codeTag.textContent = url;
        const copyBtn = document.createElement('button');
        copyBtn.type = 'button';
        copyBtn.className = 'pairing-copy-btn';
        copyBtn.textContent = 'Copy';
        copyBtn.addEventListener('click', () => {
          const markCopied = () => {
            copyBtn.textContent = 'Copied';
            window.setTimeout(() => { copyBtn.textContent = 'Copy'; }, 1400);
          };
          try {
            if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
              navigator.clipboard.writeText(url).then(markCopied, () => {});
            }
          } catch (e) {}
        });
        li.append(codeTag, copyBtn);
        addrList.appendChild(li);
      });
      addrWrap.hidden = !displayUrls.length;
    }
    const devices = Array.isArray(pairingInfo.devices) ? pairingInfo.devices : [];
    if (devicesEl && devicesWrap) {
      devicesEl.innerHTML = '';
      devices.forEach(device => {
        const row = document.createElement('div');
        row.className = 'pairing-device';
        const copy = document.createElement('div');
        const title = document.createElement('b');
        title.textContent = String(device.name || 'Paired device');
        const meta = document.createElement('small');
        const stamp = value => String(value || '').replace('T', ' ').slice(0, 16);
        meta.textContent = 'Paired ' + stamp(device.created_at) + (device.last_seen ? ' · Last seen ' + stamp(device.last_seen) : '');
        copy.append(title, meta);
        const removeBtn = document.createElement('button');
        removeBtn.type = 'button';
        removeBtn.className = 'pairing-revoke-btn';
        removeBtn.textContent = 'Disconnect';
        removeBtn.addEventListener('click', () => revokePairingDevice(String(device.id || '')));
        row.append(copy, removeBtn);
        devicesEl.appendChild(row);
      });
      devicesWrap.hidden = !devices.length;
    }
    if (revokeAll) revokeAll.hidden = !devices.length;
    renderPairingCountdown();
  }
  async function loadPairingInfo(silent) {
    if (!document.getElementById('pairing-pc-panel')) return;
    try {
      const res = await fetch('/api/pairing/info');
      const data = await res.json().catch(() => null);
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'Could not load phone pairing.');
      renderPairingInfo(data);
    } catch (err) {
      if (!silent) {
        const msg = (err && err.message) || 'Could not load phone pairing.';
        const status = document.getElementById('pairing-status');
        if (status) status.textContent = msg;
        pairingErrorToast(msg);
      }
    }
  }
  async function generatePairingCode() {
    const btn = document.getElementById('btn-generate-pairing-code');
    if (btn) btn.disabled = true;
    try {
      const res = await fetch('/api/pairing/code', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}'
      });
      const data = await res.json().catch(() => null);
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'Could not create a pairing code.');
      renderPairingInfo(data);
      const status = document.getElementById('pairing-status');
      if (status) status.textContent = '';
      if (typeof showNotification === 'function') {
        showNotification('Pairing code ready. Enter it on your phone or tablet.', { type: 'success', seconds: 4 });
      }
    } catch (err) {
      const msg = (err && err.message) || 'Could not create a pairing code.';
      const status = document.getElementById('pairing-status');
      if (status) status.textContent = '';
      pairingErrorToast(msg);
    } finally {
      if (btn) btn.disabled = false;
    }
  }
  async function revokePairingDevice(deviceId) {
    try {
      const payload = deviceId ? { device_id: deviceId } : {};
      const res = await fetch('/api/pairing/revoke', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
      });
      const data = await res.json().catch(() => null);
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'Could not disconnect that device.');
      await loadPairingInfo(true);
      if (typeof showNotification === 'function') {
        showNotification(deviceId ? 'Device disconnected.' : 'All paired devices disconnected.', { type: 'success', seconds: 3 });
      }
    } catch (err) {
      pairingErrorToast((err && err.message) || 'Could not disconnect that device.');
    }
  }
  function renderMobilePairingStatus(status) {
    const api = mobilePairingApi();
    let st = status;
    if (!st && api) {
      try { st = api.getStatus(); } catch (e) { st = null; }
    }
    const paired = Boolean(st && st.paired);
    const statusEl = document.getElementById('mobile-pairing-status');
    const pairBtn = document.getElementById('btn-mobile-pair');
    const unpairBtn = document.getElementById('btn-mobile-unpair');
    const urlInput = document.getElementById('mobile-pairing-url');
    const codeInput = document.getElementById('mobile-pairing-code');
    if (statusEl) {
      statusEl.classList.toggle('is-ok', paired);
      statusEl.textContent = paired
        ? ('Paired with ' + String((st && st.serverName) || 'TurboSparx') + ' at ' + String((st && st.baseUrl) || '') + '. Commands run on your PC while it is open.')
        : 'Standalone: this app is working on this device and is not paired to a PC.';
    }
    if (pairBtn) { pairBtn.hidden = paired; pairBtn.disabled = false; }
    if (unpairBtn) unpairBtn.hidden = !paired;
    if (urlInput) {
      urlInput.disabled = paired;
      if (paired && st && st.baseUrl) urlInput.value = st.baseUrl;
    }
    if (codeInput) {
      codeInput.disabled = paired;
      if (paired) codeInput.value = '';
    }
  }
  function initPairingUI() {
    const mobile = isStandaloneMobileApp();
    const pcPanel = document.getElementById('pairing-pc-panel');
    const mobilePanel = document.getElementById('pairing-mobile-panel');
    const desc = document.getElementById('pairing-section-desc');
    if (pcPanel) pcPanel.hidden = mobile;
    if (mobilePanel) mobilePanel.hidden = !mobile;
    if (desc) {
      desc.textContent = mobile
        ? 'This app is a full standalone TurboSparx app for your phone or tablet. Pair it with TurboSparx on your PC when you are at home to control the PC app with a code.'
        : 'Connect the standalone TurboSparx Android or iOS app to this PC with a pairing code. Both devices need to be on the same home Wi-Fi; the mobile app also works on its own without pairing.';
    }
    if (mobile) { applyMobileHudUi(); renderMobilePairingStatus(); }
    else if (state.pairing && typeof state.pairing === 'object') renderPairingInfo(state.pairing);
  }
  async function submitMobilePairing() {
    const api = mobilePairingApi();
    if (!api) return;
    const urlInput = document.getElementById('mobile-pairing-url');
    const codeInput = document.getElementById('mobile-pairing-code');
    const pairBtn = document.getElementById('btn-mobile-pair');
    const url = String((urlInput && urlInput.value) || '').trim();
    const code = String((codeInput && codeInput.value) || '').trim();
    if (!url) {
      pairingErrorToast('Enter the PC address shown in Settings > Phone & Tablet on your PC.');
      if (urlInput) urlInput.focus();
      return;
    }
    if (!code) {
      pairingErrorToast('Enter the 6-character pairing code from your PC.');
      if (codeInput) codeInput.focus();
      return;
    }
    if (pairBtn) pairBtn.disabled = true;
    try {
      const result = await api.pair(url, code, 'Phone or tablet');
      if (result && result.ok) {
        renderMobilePairingStatus(result.status || api.getStatus());
        if (typeof showNotification === 'function') {
          showNotification('Paired with your PC. Reloading...', { type: 'success', seconds: 3 });
        }
        window.setTimeout(() => { try { window.location.reload(); } catch (e) {} }, 900);
      } else {
        const msg = (result && result.error) || 'Could not pair with that PC.';
        pairingErrorToast(msg);
        if (pairBtn) pairBtn.disabled = false;
      }
    } catch (err) {
      pairingErrorToast((err && err.message) || 'Could not pair with that PC.');
      if (pairBtn) pairBtn.disabled = false;
    }
  }
  async function disconnectMobilePairing() {
    const api = mobilePairingApi();
    if (!api) return;
    try {
      if (typeof api.disconnect === 'function') {
        const result = await api.disconnect();
        if (!result || !result.ok) {
          if (!window.confirm((result && result.error || 'Could not reach the PC.') + ' Forget this PC locally? You must also revoke this device on the PC.')) return;
          api.unpair();
          if (api.getStatus().paired) throw new Error('Could not clear local pairing.');
          window.location.reload();
          return;
        }
      } else if (typeof api.unpair === 'function') {
        api.unpair();
      }
      renderMobilePairingStatus(api.getStatus());
      if (typeof showNotification === 'function') {
        showNotification('Disconnected from your PC. Working on this device again.', { type: 'success', seconds: 3 });
      }
      window.setTimeout(() => { try { window.location.reload(); } catch (e) {} }, 900);
    } catch (err) {
      pairingErrorToast((err && err.message) || 'Could not disconnect from the PC.');
    }
  }
  function refreshPairingTab() {
    stopPairingTimers();
    initPairingUI();
    if (isStandaloneMobileApp()) {
      renderMobilePairingStatus();
      return;
    }
    loadPairingInfo(true);
    pairingCountdownTimer = window.setInterval(renderPairingCountdown, 500);
    pairingPollTimer = window.setInterval(() => {
      const pane = document.getElementById('tab-pane-phone');
      if (!pane || !pane.classList.contains('active')) { stopPairingTimers(); return; }
      loadPairingInfo(true);
    }, 3000);
  }

  function switchSettingsTab(tabName) {
    const tabs = ['api', 'storage', 'phone'];
    const active = tabs.includes(tabName) ? tabName : 'api';
    tabs.forEach(name => {
      const btn = document.getElementById('tab-btn-' + name);
      const pane = document.getElementById('tab-pane-' + name);
      if (btn) btn.classList.toggle('active', name === active);
      if (pane) pane.classList.toggle('active', name === active);
    });
    if (active === 'storage') { loadStorageInfo(); renderUpdateUI(); }
    if (active === 'api') updateModelListFade();
    if (active === 'phone') refreshPairingTab();
    else stopPairingTimers();
    const saveBtn = document.getElementById('btn-save-settings');
    if (saveBtn) saveBtn.hidden = active !== 'api';
  }

  function openSettingsModal(msg, isErr, tabName) {
    const selectedProvider = state.selectedModel.includes(':') ? state.selectedModel.split(':')[0] : '';
    const providerSelect = document.getElementById('f-provider');
    if (selectedProvider && providerSelect && Array.from(providerSelect.options).some(option => option.value === selectedProvider)) {
      providerSelect.value = selectedProvider;
    }
    const activeProvider = providerSelect.value || 'gemini';
    const providerInfo = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[activeProvider]) || {};
    const keyInputEl = document.getElementById('f-apikey');
    keyInputEl.value = '';
    keyInputEl.type = 'password';
    const keyToggleEl = document.getElementById('btn-toggle-key');
    if (keyToggleEl) {
      keyToggleEl.classList.remove('is-visible');
      keyToggleEl.setAttribute('aria-pressed', 'false');
      keyToggleEl.setAttribute('aria-label', 'Show API key');
      keyToggleEl.title = 'Show API key';
    }
    const modelSearch = document.getElementById('model-search'); if (modelSearch) modelSearch.value = '';
    state.modelSearch = '';
    keyInputEl.placeholder = providerInfo.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
    renderModelOrder();
    refreshApiKeyBadge();
    refreshModelsAutomatically();
    document.getElementById('f-smart-save').checked = !state.aiConfig || state.aiConfig.smart_save !== false;
    const studyToggle = document.getElementById('f-study-mode');
    if (studyToggle) studyToggle.checked = Boolean(state.aiConfig && state.aiConfig.study_mode);
    document.getElementById('f-layout').value = normalizeHudLayout((state.aiConfig && state.aiConfig.layout) || 'corner');
    document.getElementById('f-browser').value = state.preferredBrowser || 'auto';
    document.getElementById('f-ascii-fps').value = String(normaliseAsciiFps(state.asciiFps));
    refreshAsciiFpsControls();
    const u = state.usage || {};
    document.getElementById('f-token-cap').value = u.token_cap || 0;
    document.getElementById('f-spend-cap').value = u.spending_cap_usd || 0;
    const currencySel = document.getElementById('f-currency');
    const currencyRateInput = document.getElementById('f-currency-rate');
    if (currencySel) currencySel.value = currencyMeta().code;
    if (currencyRateInput) currencyRateInput.value = String(currencyMeta().rate);
    refreshCurrencyRateField(false);
    document.getElementById('f-cap-action').value = u.cap_action || 'pause';
    refreshUsageUI();
    renderUpdateUI();
    showPage('settings');
    switchSettingsTab(tabName || 'api');
    setSettingsToast(msg || '', isErr);
  }

  function closeSettingsModal() {
    stopPairingTimers();
    asciiEngine.setFps(state.asciiFps);
    const fpsInput = document.getElementById('f-ascii-fps');
    if (fpsInput) fpsInput.value = String(normaliseAsciiFps(state.asciiFps));
    refreshAsciiFpsControls();
    showPage('dashboard');
    setSettingsToast('');
  }

  function selectModel(model) {
    state.selectedModel = model || state.selectedModel || '';
    const chosenProvider = state.selectedModel.includes(':') ? state.selectedModel.split(':')[0] : '';
    const providerSelect = document.getElementById('f-provider');
    if (chosenProvider && providerSelect && providerSelect.value !== chosenProvider
        && Array.from(providerSelect.options).some(option => option.value === chosenProvider)) {
      providerSelect.value = chosenProvider;
      refreshApiKeyBadge();
    }
    document.querySelectorAll('.model-opt').forEach(el => {
      el.classList.toggle('selected', el.getAttribute('data-model') === state.selectedModel);
    });
  }

  const MODEL_FREE_ORDER = ['gemini-3.8-flash', 'gemini-3.6-flash', 'gemini-2.5-flash-lite'];
  function modelTier(entry) {
    const lower = String(entry.model || '').toLowerCase();
    if (entry.provider === 'gemini' && (MODEL_FREE_ORDER.includes(lower) || (lower.includes('flash') && !lower.includes('pro')))) return 'free';
    if (entry.tier) return entry.tier;
    return 'paid';
  }
  function geminiPaidPlan() {
    return ((state.aiConfig && state.aiConfig.gemini_plan) || 'free') === 'paid';
  }
  function isModelLocked(entry) {
    // On the Gemini free plan paid models stay visible but locked.
    return entry.provider === 'gemini' && !geminiPaidPlan() && modelTier(entry) !== 'free';
  }
  function refreshGeminiPlanUI() {
    const row = document.getElementById('gemini-plan-row');
    const select = document.getElementById('f-gemini-plan');
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    if (row) row.hidden = provider !== 'gemini';
    if (select) select.value = geminiPaidPlan() ? 'paid' : 'free';
    const hint = document.getElementById('gemini-plan-hint');
    if (hint) hint.textContent = geminiPaidPlan()
      ? 'Paid plan lets you tick paid Gemini models. Free models stay checked automatically.'
      : 'Free plan checks free Gemini models only. Paid Gemini models stay locked.';
    const modelHint = document.getElementById('model-manager-hint');
    if (modelHint) modelHint.textContent = geminiPaidPlan()
      ? 'Free models are checked automatically. Drag available rows to change fallback order. Paid Gemini models can be ticked on the paid plan.'
      : 'Free models are checked automatically. Drag available rows to change fallback order. Paid Gemini models are locked on the free plan.';
  }
  function modelPriorityKey(entry) {
    const lower = String(entry.model || '').toLowerCase();
    const known = MODEL_FREE_ORDER.indexOf(lower);
    const match = lower.match(/\d+(?:\.\d+)?/);
    const version = match ? parseFloat(match[0]) : 0;
    return [
      modelTier(entry) === 'free' ? 0 : 1,
      entry.vision ? 0 : 1,
      known >= 0 ? known : MODEL_FREE_ORDER.length,
      known >= 0 ? 0 : -version,
      lower,
      String(entry.provider || '')
    ];
  }
  function compareModelPriority(a, b) {
    const ka = modelPriorityKey(a), kb = modelPriorityKey(b);
    for (let i = 0; i < ka.length; i++) {
      if (ka[i] < kb[i]) return -1;
      if (ka[i] > kb[i]) return 1;
    }
    return 0;
  }
  function sortModelEntries(entries) {
    return (entries || []).slice().sort(compareModelPriority);
  }

  function modelFallbackIndex(entry) {
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    return order.findIndex(item => item && item.provider === entry.provider && item.model === entry.model);
  }
  function modelFallbackRank(entry) {
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    let rank = 0;
    for (const item of order) {
      if (!item || item.provider !== entry.provider) continue;
      rank += 1;
      if (item.model === entry.model) return rank;
    }
    return 0;
  }
  function compareModelDisplay(a, b) {
    const ai = modelFallbackIndex(a), bi = modelFallbackIndex(b);
    const aAvailable = ai >= 0 && !isModelLocked(a);
    const bAvailable = bi >= 0 && !isModelLocked(b);
    if (aAvailable && bAvailable && ai !== bi) return ai - bi;
    if (aAvailable !== bAvailable) return aAvailable ? -1 : 1;
    return compareModelPriority(a, b);
  }

  function updateModelListFade() {
    const list = document.getElementById('model-list');
    const wrap = document.getElementById('model-list-wrap') || (list && list.closest('.model-list-wrap'));
    if (!wrap || !list) return;
    const scrollbarWidth = Math.max(0, list.offsetWidth - list.clientWidth);
    wrap.style.setProperty('--model-list-scrollbar', scrollbarWidth + 'px');
    wrap.classList.toggle('has-scroll-top', list.scrollTop > 2);
    wrap.classList.toggle('has-scroll-bottom', list.scrollTop + list.clientHeight < list.scrollHeight - 2);
  }

  function modelCatalogueEntries(provider) {
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const providerEntries = order.filter(entry => entry.provider === provider);
    const orderByModel = new Map(providerEntries.map(entry => [entry.model, entry]));
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const catalogue = ((providers[provider] || {}).models) || [];
    const entries = [];
    const seen = new Set();
    if (Array.isArray(catalogue) && catalogue.length) {
      catalogue.forEach(item => {
        if (!item || !item.id || seen.has(item.id)) return;
        seen.add(item.id);
        const existing = orderByModel.get(item.id) || {};
        entries.push({
          provider,
          model: item.id,
          name: item.name || item.id,
          vision: Boolean(item.vision !== undefined ? item.vision : existing.vision),
          tier: item.tier || existing.tier || modelTier({provider, model: item.id}),
          available: orderByModel.has(item.id)
        });
      });
    }
    providerEntries.forEach(entry => {
      if (!entry || !entry.model || seen.has(entry.model)) return;
      seen.add(entry.model);
      entries.push(Object.assign({}, entry, {tier: modelTier(entry), available: true}));
    });
    return sortModelEntries(entries);
  }

  async function saveModelAvailability(entry, available) {
    if (!state.aiConfig) return;
    if (isModelLocked(entry)) {
      setSettingsToast('Paid models are locked on the free plan.', true);
      renderModelOrder();
      return;
    }
    const key = entry.provider + ':' + entry.model;
    const next = (state.aiConfig.model_order || []).filter(item => (item.provider + ':' + item.model) !== key);
    if (available) {
      next.push({provider: entry.provider, model: entry.model, name: entry.name || entry.model,
        vision: Boolean(entry.vision), tier: modelTier(entry)});
    }
    state.aiConfig = Object.assign({}, state.aiConfig, {model_order: next});
    renderModelOrder();
    const provider = entry.provider;
    try {
      const res = await fetch('/api/save_ai_config', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ provider, model_order: next,
          smart_save: document.getElementById('f-smart-save').checked,
          layout: document.getElementById('f-layout').value })
      });
      const data = await res.json();
      if (data.ok && data.ai_config) state.aiConfig = data.ai_config;
      else setSettingsToast(data.error || 'Could not update available models', true);
    } catch (error) {
      setSettingsToast('Could not update available models', true);
    }
    renderModelOrder(); refreshApiKeyBadge();
  }

  async function saveModelFallbackOrder(previousOrder, provider) {
    try {
      const res = await fetch('/api/save_ai_config', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ provider, model_order: state.aiConfig.model_order,
          smart_save: document.getElementById('f-smart-save').checked,
          layout: document.getElementById('f-layout').value })
      });
      const data = await res.json();
      if (data.ok && data.ai_config) {
        state.aiConfig = data.ai_config;
        setSettingsToast('Model fallback order saved.');
      } else {
        state.aiConfig = Object.assign({}, state.aiConfig, {model_order: previousOrder});
        setSettingsToast(data.error || 'Could not save model order', true);
      }
    } catch (error) {
      state.aiConfig = Object.assign({}, state.aiConfig, {model_order: previousOrder});
      setSettingsToast('Could not save model order', true);
    }
    renderModelOrder(); refreshApiKeyBadge();
  }

  async function refreshModelsAutomatically() {
    if (refreshModelsAutomatically.busy) return;
    refreshModelsAutomatically.busy = true;
    try {
      const res = await fetch('/api/refresh_models', {
        method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'
      });
      const data = await res.json();
      if (data && data.ok && data.ai_config) {
        state.aiConfig = data.ai_config;
        if (document.getElementById('model-list')) renderModelOrder();
        refreshApiKeyBadge();
      }
    } catch (error) {
      // Keep the saved catalogue when the automatic refresh cannot run.
    } finally {
      refreshModelsAutomatically.busy = false;
    }
  }

  function renderModelOrder() {
    const list = document.getElementById('model-list');
    if (!list) return;
    refreshGeminiPlanUI();
    list.innerHTML = '';
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const providerLabels = {gemini:'Google Gemini', openai:'OpenAI', deepseek:'DeepSeek'};
    const entries = modelCatalogueEntries(provider);
    const availableEntries = entries.filter(entry => entry.available && !isModelLocked(entry)).sort(compareModelDisplay);
    const providerCaption = document.getElementById('model-provider-caption');
    if (providerCaption) {
      providerCaption.textContent = 'Showing ' + (providerLabels[provider] || provider) + ' models only'
        + (entries.length ? ' · ' + availableEntries.length + ' of ' + entries.length + ' available' : ' · none loaded');
    }
    const tierFilter = state.modelTierFilter || 'all';
    const searchText = (document.getElementById('model-search')?.value || '').trim().toLowerCase();
    state.modelSearch = searchText;
    document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
      button.classList.toggle('active', button.dataset.modelTierFilter === tierFilter);
      button.setAttribute('aria-pressed', button.dataset.modelTierFilter === tierFilter ? 'true' : 'false');
    });
    const visibleEntries = entries.filter(entry => {
      const tier = modelTier(entry);
      const searchMatch = !searchText || (String(entry.name || '') + ' ' + String(entry.model || '')).toLowerCase().includes(searchText);
      return (tierFilter === 'all' || tier === tierFilter) && searchMatch;
    }).sort(compareModelDisplay);
    if (!entries.length) {
      list.innerHTML = '<div class="model-note model-empty">No ' + provider.toUpperCase() + ' models loaded. Add its API key, then choose <b>Verify &amp; load</b>.</div>';
      updateModelListFade();
      refreshDashboardAiSummary();
      return;
    }
    if (!visibleEntries.length) {
      const reason = searchText ? 'No models match that search.' : ('No ' + (tierFilter === 'all' ? '' : tierFilter + ' ') + 'models for ' + provider.toUpperCase() + '. Choose another filter.');
      list.innerHTML = '<div class="model-note model-empty">' + reason + '</div>';
      updateModelListFade();
      refreshDashboardAiSummary();
      return;
    }
    visibleEntries.forEach((entry, index) => {
      const tier = modelTier(entry);
      const locked = isModelLocked(entry);
      const available = Boolean(entry.available) && !locked;
      const row = document.createElement('div');
      row.className = 'model-opt tier-' + tier + (available ? ' is-available' : '') + (locked ? ' is-locked' : '');
      row.setAttribute('role', 'button');
      row.tabIndex = 0;
      row.dataset.model = entry.provider + ':' + entry.model;
      row.dataset.available = available ? '1' : '0';
      row.draggable = available;
      row.title = locked ? 'Paid models are locked on the free plan.' : (available ? 'Click to use this model. Tick the box to include or exclude it. Drag to change fallback order.' : 'Tick the box to make this paid model available.');
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.className = 'model-available-check';
      checkbox.checked = available;
      checkbox.disabled = locked;
      checkbox.title = locked ? 'Paid models are locked on the free plan.' : (available ? 'Model is available' : 'Make this model available');
      checkbox.setAttribute('aria-label', 'Make ' + (entry.name || entry.model) + ' available');
      checkbox.addEventListener('click', event => event.stopPropagation());
      checkbox.addEventListener('change', event => {
        event.stopPropagation();
        saveModelAvailability(entry, checkbox.checked);
      });
      row.appendChild(checkbox);
      const rank = document.createElement('span');
      rank.className = 'model-order-num';
      const fallbackRank = modelFallbackRank(entry);
      rank.textContent = String(fallbackRank || (index + 1)).padStart(2, '0');
      rank.title = fallbackRank ? 'Fallback order ' + fallbackRank : '';
      row.appendChild(rank);
      const copy = document.createElement('div');
      copy.className = 'model-copy';
      const name = document.createElement('div');
      name.className = 'model-name';
      name.textContent = entry.name || entry.model;
      const meta = document.createElement('div');
      meta.className = 'model-meta';
      const tagEl = document.createElement('span');
      tagEl.className = 'model-tag' + (entry.vision ? ' tag-vision' : '');
      tagEl.textContent = entry.vision ? 'Vision' : 'Text only';
      const tierEl = document.createElement('span');
      tierEl.className = 'model-tier ' + (tier === 'free' ? 'tier-free' : 'tier-paid');
      tierEl.textContent = tier === 'free' ? 'Free' : 'Paid';
      meta.append(tagEl, tierEl);
      copy.append(name, meta);
      row.appendChild(copy);
      const badge = document.createElement('span');
      badge.className = 'model-selected-badge';
      badge.textContent = 'In use';
      row.appendChild(badge);
      const selectRow = () => {
        if (locked) {
          setSettingsToast('Paid models are locked on the free plan.', true);
          return;
        }
        if (!available) {
          setSettingsToast('Tick this paid model first to make it available.', true);
          return;
        }
        state.selectedModel = entry.provider + ':' + entry.model;
        list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
      };
      row.addEventListener('click', selectRow);
      row.addEventListener('keydown', event => {
        if (event.key !== 'Enter' && event.key !== ' ') return;
        if (event.target !== row) return;
        event.preventDefault();
        selectRow();
      });
      if (available) {
        row.addEventListener('dragstart', event => {
          state.modelDragKey = entry.provider + ':' + entry.model;
          row.classList.add('dragging');
          if (event.dataTransfer) {
            event.dataTransfer.effectAllowed = 'move';
            try { event.dataTransfer.setData('text/plain', state.modelDragKey); } catch (err) {}
          }
        });
        row.addEventListener('dragover', event => {
          if (!state.modelDragKey || state.modelDragKey === entry.provider + ':' + entry.model) return;
          event.preventDefault();
          if (event.dataTransfer) event.dataTransfer.dropEffect = 'move';
          row.classList.add('drag-over');
        });
        row.addEventListener('dragleave', () => row.classList.remove('drag-over'));
        row.addEventListener('drop', event => {
          event.preventDefault();
          row.classList.remove('drag-over');
          const sourceKey = state.modelDragKey;
          const targetKey = entry.provider + ':' + entry.model;
          state.modelDragKey = '';
          if (!sourceKey || sourceKey === targetKey || !state.aiConfig) return;
          const previousOrder = (state.aiConfig.model_order || []).slice();
          const next = previousOrder.slice();
          const from = next.findIndex(item => item && (item.provider + ':' + item.model) === sourceKey);
          if (from < 0) return;
          const [moved] = next.splice(from, 1);
          const targetIndex = next.findIndex(item => item && (item.provider + ':' + item.model) === targetKey);
          if (targetIndex < 0) return;
          next.splice(targetIndex, 0, moved);
          state.aiConfig = Object.assign({}, state.aiConfig, {model_order: next});
          document.querySelectorAll('#model-list .drag-over, #model-list .dragging').forEach(el => {
            el.classList.remove('drag-over', 'dragging');
          });
          renderModelOrder();
          saveModelFallbackOrder(previousOrder, entry.provider);
        });
        row.addEventListener('dragend', () => {
          state.modelDragKey = '';
          row.classList.remove('dragging');
          document.querySelectorAll('#model-list .drag-over').forEach(el => el.classList.remove('drag-over'));
        });
      }
      list.appendChild(row);
    });
    const selectedStillAvailable = availableEntries.some(entry => (entry.provider + ':' + entry.model) === state.selectedModel);
    if (!selectedStillAvailable && availableEntries.length) state.selectedModel = availableEntries[0].provider + ':' + availableEntries[0].model;
    list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
    updateModelListFade();
    refreshDashboardAiSummary();
  }

  async function renderProviderStatus() {
    const el = document.getElementById('usage-provider-list');
    if (!el) return;
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const labels = { gemini: 'Google Gemini', openai: 'OpenAI', deepseek: 'DeepSeek' };
    const connected = Object.entries(providers).filter(([, p]) => p && p.has_key);
    if (!connected.length) {
      el.innerHTML = '<div class="provider-status-empty">No AI provider connected yet. Add a key in Settings to get started.</div>';
      return;
    }
    el.innerHTML = '';
    connected.forEach(([key, p]) => {
      const row = document.createElement('div');
      row.className = 'provider-status-row';
      const name = document.createElement('span');
      name.className = 'provider-status-name';
      if (key === 'gemini' || key === 'openai' || key === 'deepseek') {
        const logo = document.createElement('span');
        logo.className = 'provider-status-logo provider-logo provider-logo-' + key;
        logo.setAttribute('aria-hidden', 'true');
        name.appendChild(logo);
      }
      name.appendChild(document.createTextNode(labels[key] || p.label || key));
      const meta = document.createElement('span');
      meta.className = 'provider-status-meta';
      const count = (p.models || []).length;
      meta.textContent = 'Connected' + (count ? ' · ' + count + (count === 1 ? ' model' : ' models') : '');
      row.append(name, meta);
      el.appendChild(row);
    });
  }

  function usageFilterValues() {
    return {
      q: (document.getElementById('usage-search') || {}).value || '',
      from: (document.getElementById('usage-from') || {}).value || '',
      to: (document.getElementById('usage-to') || {}).value || ''
    };
  }

  function filteredUsageHistory() {
    const filters = usageFilterValues();
    const hist = ((state.usage || {}).history || []).filter(item => item && typeof item === 'object');
    return hist.filter(item => {
      if (!matchesDateRange(item.date, filters.from, filters.to)) return false;
      return matchesSearchQuery(filters.q, [item.date || '', item.tokens || 0, item.calls || 0, item.cache_hits || 0]);
    });
  }

  function renderUsagePage() {
    const u = state.usage || {}, ls = u.last_session || {};
    const set = (id, value) => { const el=document.getElementById(id); if(el) el.innerText=value; };
    set('page-u-tokens', Number(ls.total_tokens||0).toLocaleString());
    set('page-u-inout', Number(ls.prompt_tokens||0).toLocaleString()+' input / '+Number(ls.output_tokens||0).toLocaleString()+' output');
    set('page-u-calls', Number(ls.api_calls||0).toLocaleString());
    set('page-u-cache', Number(ls.cache_hits||0).toLocaleString());
    set('page-u-saved', Number(ls.cache_saved_tokens||0).toLocaleString());
    const filtered = filteredUsageHistory();
    const chart=document.getElementById('usage-chart');
    if(chart){
      const hist=filtered.slice(-14); const max=Math.max(1,...hist.map(x=>Number(x.tokens||0)));
      chart.innerHTML='';
      hist.forEach(item=>{
        const col=document.createElement('div'); col.className='usage-chart-col';
        const bar=document.createElement('div'); bar.className='usage-chart-bar';
        const amount=Number(item.tokens||0); bar.style.height=Math.max(2,(amount/max)*125)+'px'; bar.title=amount.toLocaleString()+' tokens - '+Number(item.calls||0)+' calls';
        const lbl=document.createElement('div'); lbl.className='usage-chart-label'; lbl.textContent=(item.date||'').slice(5);
        col.appendChild(bar); col.appendChild(lbl); chart.appendChild(col);
      });
    }
    const list=document.getElementById('usage-history-list');
    if(list){
      list.innerHTML='';
      if(!filtered.length){
        const empty=document.createElement('div');
        empty.className='usage-history-empty';
        empty.textContent=((u.history||[]).length) ? 'No usage history matches these filters.' : 'Usage history will appear after your first API request.';
        list.appendChild(empty);
      }
      filtered.slice().reverse().forEach(item=>{
        const row=document.createElement('div'); row.className='usage-history-row';
        const date=document.createElement('span'); date.className='usage-history-date'; date.textContent=item.date||'--';
        const tokens=document.createElement('span'); tokens.className='usage-history-metric'; tokens.textContent=Number(item.tokens||0).toLocaleString()+' tokens';
        const calls=document.createElement('span'); calls.className='usage-history-metric'; calls.textContent=Number(item.calls||0).toLocaleString()+' calls';
        const cache=document.createElement('span'); cache.className='usage-history-metric'; cache.textContent=Number(item.cache_hits||0).toLocaleString()+' cache hits';
        row.append(date,tokens,calls,cache);
        list.appendChild(row);
      });
    }
    renderProviderStatus();
  }

  function showPage(page) {
    if (page === 'queue' && Object.keys(state.profiles || {}).length <= 1) {
      page = (state.active_profile && state.profiles[state.active_profile]) ? 'dashboard' : 'profiles';
    }
    if (page === 'dashboard' && (!state.active_profile || !state.profiles[state.active_profile])) {
      const firstProfile = Object.keys(state.profiles || {})[0];
      if (firstProfile) loadFormFromProfile(firstProfile);
      else {
        page = 'profiles';
        state.firstRunProfileRequired = true;
      }
    }
    const usage = page === 'usage';
    const settings = page === 'settings';
    const profiles = page === 'profiles';
    const queue = page === 'queue';
    const history = page === 'history';
    const dashboard = !usage && !settings && !profiles && !queue && !history;
    document.getElementById('dashboard-page').classList.toggle('active', dashboard);
    document.getElementById('profiles-page').classList.toggle('active', profiles);
    const queuePageEl = document.getElementById('queue-page');
    if (queuePageEl) queuePageEl.classList.toggle('active', queue);
    const historyPageEl = document.getElementById('history-page');
    if (historyPageEl) historyPageEl.classList.toggle('active', history);
    document.getElementById('usage-page').classList.toggle('active', usage);
    document.getElementById('settings-page').classList.toggle('active', settings);
    document.getElementById('btn-dashboard').classList.toggle('active', dashboard);
    document.getElementById('btn-profiles-page').classList.toggle('active', profiles);
    const btnQueue = document.getElementById('btn-queue-page');
    if (btnQueue) btnQueue.classList.toggle('active', queue);
    const btnHistory = document.getElementById('btn-history-page');
    if (btnHistory) btnHistory.classList.toggle('active', history);
    document.getElementById('btn-usage-page').classList.toggle('active', usage);
    document.getElementById('btn-settings').classList.toggle('active', settings);
    const heading = document.getElementById('page-heading');
    const description = document.getElementById('page-description');
    if (heading) heading.textContent = settings ? 'Settings' : usage ? 'Usage' : queue ? 'Queue' : history ? 'Session history' : profiles ? 'Profiles' : 'Dashboard';
    if (description) description.textContent = settings ? 'Manage providers, usage limits, browser preference and HUD position.' : usage ? 'A clear view of API activity, cache savings and provider status.' : queue ? 'Choose the order saved profiles run in. Drag rows or use the arrows, then save and enable queue mode.' : history ? 'Every completed session, with logs and bookwork as a .txt download.' : profiles ? (state.firstRunProfileRequired ? 'Create your first profile to unlock your study dashboard.' : 'Create, select and manage your saved study profiles.') : 'Your study workspace and session controls.';
    const eyebrow = document.querySelector('.page-eyebrow');
    if (eyebrow) eyebrow.textContent = settings ? 'PREFERENCES' : usage ? 'ACTIVITY' : queue ? 'PROFILE QUEUE' : history ? 'SESSION HISTORY' : profiles ? 'SAVED PROFILES' : 'YOUR WORKSPACE';
    if (usage) renderUsagePage();
    if (profiles) renderProfilesPage();
    if (queue) { renderQueuePage(); renderQueueResumeBanner(); }
    if (history) renderRecentActivity();
  }

  function setResumeToggle(enabled) {
    state.resume = Boolean(enabled);
    syncSwitch(document.getElementById('resume-switch'), state.resume);
  }

  function getSolvedForProfile(name) {
    const trimmed = (name || '').trim();
    const profSessions = (state.sessions && state.sessions.profiles) || {};
    if (trimmed) {
      const entry = profSessions[trimmed];
      return (entry && entry.questions_solved) ? entry.questions_solved : 0;
    }
    const def = (state.sessions && state.sessions.default) || {};
    return def.questions_solved || 0;
  }

  function refreshResumeSub(name) {
    const solved = getSolvedForProfile(name);
    document.getElementById('resume-sub').innerText = solved + ' solved previously';
  }

  function setBookworkToggle(enabled) {
    state.trackBookwork = (enabled !== false);
    syncSwitch(document.getElementById('bookwork-switch'), state.trackBookwork);
    document.getElementById('bookwork-sub').innerText = state.trackBookwork
      ? 'Save answers & download .txt'
      : 'Off: solve checks from the live question';
  }

  function refreshDashboardValidation() {
    const name = state.active_profile;
    const profile = name && state.profiles ? state.profiles[name] : null;
    const formValid = profileDetailsComplete(profile);
    updateDashboardProfileMeta(name);
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const aiReady = hasProviderKey && order.length > 0 && Boolean(state.selectedModel);
    const profiles = state.profiles || {};
    const queue = (state.queue || []).filter(name => profiles[name]);
    const queueIncomplete = queue.filter(queuedProfileIncomplete);
    const queueSaving = Boolean(state.queueSaving);
    const queueEnabled = Boolean(state.queueEnabled) && queue.length > 0;
    const queueReady = !queueEnabled || (queue.length > 0 && queueIncomplete.length === 0);
    const launchLabel = document.getElementById('btn-launch-label');
    if (launchLabel) launchLabel.textContent = queueEnabled ? ('Start queue (' + queue.length + ')') : 'Start session';
    if (launchLabel && isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired) launchLabel.textContent = queueEnabled ? 'Pair a PC to run queue' : (window.TurboSparxMobileApi?.canRun ? 'Start session' : 'Open Sparx manually');
    const launchBtn = document.getElementById('btn-launch');
    const hint = document.getElementById('dashboard-validation-hint');
    if (launchBtn) launchBtn.disabled = queueSaving || !(formValid && aiReady && queueReady);
    if (launchBtn && isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired) launchBtn.disabled = queueSaving;
    if (hint) {
      let hintText = '';
      let hintClass = 'validation-hint';
      if (queueSaving) {
        hintText = 'Saving queue...';
      } else if (isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired) {
        hintText = window.TurboSparxMobileApi?.canRun ? 'Sign in and open a task. Keep the app open for automatic single-answer questions.' : 'Open Sparx manually or pair with a computer.';
      } else if (!profile) {
        hintText = 'Create or select a profile on the Profiles page to continue.';
        hintClass = 'validation-hint is-error';
      } else if (!formValid) {
        hintText = 'Profile details are incomplete. Edit the profile on the Profiles page to enable Start Session.';
        hintClass = 'validation-hint is-error';
      } else if (!aiReady) {
        hintText = 'Add a provider API key and load a model in Settings to start a session.';
        hintClass = 'validation-hint is-error';
      } else if (queueEnabled && !queue.length) {
        hintText = 'Add at least one profile to the queue on the Profiles page to run queue mode.';
        hintClass = 'validation-hint is-error';
      } else if (queueEnabled && queueIncomplete.length) {
        hintText = 'Complete these queued profiles on the Profiles page before starting: ' + queueIncomplete.join(', ') + '.';
        hintClass = 'validation-hint is-error';
      } else if (queueEnabled) {
        hintText = 'Ready to run ' + queue.length + ' queued profile' + (queue.length === 1 ? '' : 's') + ' in order.';
        hintClass = 'validation-hint is-ready';
      } else {
        hintText = 'Ready to start a session.';
        hintClass = 'validation-hint is-ready';
      }
      setFeedbackMessage(hint, hintText, hintClass, {
        baseClass: 'validation-hint', resetText: '', resetClass: 'validation-hint', notify: false
      });
    }
    return formValid;
  }

  function loadFormFromProfile(name) {
    const p = state.profiles[name];
    if (!p) return;
    state.active_profile = name;
    const nameEl = document.getElementById('f-profile-name');
    if (nameEl) { nameEl.textContent = name; nameEl.classList.remove('is-empty'); }
    updateDashboardProfileAvatar(name);
    updateDashboardProfileMeta(name);
    selectModel(p.model || ((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || ''));
    renderModelOrder();
    state.runSchool = '';
    refreshDashboardSchoolSelect(name);
    setResumeToggle(Boolean(p.resume));
    refreshResumeSub(name);
    setBookworkToggle(p.track_bookwork !== undefined ? Boolean(p.track_bookwork) : true);
    renderProfiles();
    refreshDashboardValidation();
  }

  function clearForm() {
    state.active_profile = '';
    const nameEl = document.getElementById('f-profile-name');
    if (nameEl) { nameEl.textContent = 'No active profile'; nameEl.classList.add('is-empty'); }
    updateDashboardProfileAvatar('');
    updateDashboardProfileMeta('');
    selectModel((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '');
    renderModelOrder();
    state.runSchool = '';
    refreshDashboardSchoolSelect('');
    setResumeToggle(false);
    refreshResumeSub('');
    setBookworkToggle(true);
    renderProfiles();
    refreshDashboardValidation();
  }

  function profileInitials(name) {
    const parts = String(name || '').trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return 'P';
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[1][0]).toUpperCase();
  }

  // Deterministic monochrome accent per profile name: same profile always keeps the same tone.
  const PROFILE_ACCENTS = [
    ['#1a1a1a', '#f5f5f5'], ['#222222', '#e8e8e8'], ['#2a2a2a', '#ffffff'],
    ['#141414', '#d4d4d4'], ['#1e1e1e', '#ededed'], ['#262626', '#f0f0f0'],
    ['#161616', '#dcdcdc'], ['#2e2e2e', '#fafafa'], ['#1c1c1c', '#e2e2e2'],
    ['#101010', '#cccccc']
  ];
  function profileAccent(name) {
    const text = String(name || '');
    let hash = 2166136261;
    for (let i = 0; i < text.length; i++) {
      hash ^= text.charCodeAt(i);
      hash = Math.imul(hash, 16777619);
    }
    const pair = PROFILE_ACCENTS[(hash >>> 0) % PROFILE_ACCENTS.length];
    return { bg: pair[0], fg: pair[1] };
  }
  function applyProfileAccent(el, name) {
    const accent = profileAccent(name);
    el.style.setProperty('--pa-bg', accent.bg);
    el.style.setProperty('--pa-fg', accent.fg);
  }

  function updateDashboardProfileAvatar(name) {
    const avatar = document.getElementById('f-profile-avatar');
    const text = document.getElementById('f-profile-avatar-text');
    if (!avatar || !text) return;
    const profile = name && state.profiles ? state.profiles[name] : null;
    if (!profile) {
      avatar.classList.remove('has-initials');
      avatar.style.removeProperty('--pa-bg');
      avatar.style.removeProperty('--pa-fg');
      text.textContent = '';
      return;
    }
    avatar.classList.add('has-initials');
    applyProfileAccent(avatar, name);
    text.textContent = profileInitials(name);
  }

  function renderSelectedProfileSummary() {
    const summary = document.getElementById('profile-page-summary');
    const meta = document.getElementById('profile-page-meta');
    const avatar = document.getElementById('profile-page-avatar');
    const strip = document.getElementById('profile-selected-strip');
    const section = document.getElementById('profile-active-section');
    if (!summary || !meta || !avatar || !strip) return;
    const name = state.active_profile;
    const profile = name && state.profiles ? state.profiles[name] : null;
    updateDashboardProfileAvatar(profile ? name : '');
    if (!profile) {
      if (section) section.classList.add('is-empty');
      summary.textContent = 'No active profile';
      meta.textContent = 'Create a profile or choose one from the list below to make it active.';
      avatar.innerHTML = '<span class="icon-mask icon-profile-title"></span>';
      strip.style.removeProperty('--pa-bg');
      strip.style.removeProperty('--pa-fg');
      return;
    }
    if (section) section.classList.remove('is-empty');
    const solved = getSolvedForProfile(name);
    applyProfileAccent(strip, name);
    avatar.textContent = profileInitials(name);
    summary.textContent = name;
    meta.textContent = (profile.school || 'No school set') + ' · ' + profileLoginLabel(profile) + ' · ' + solved + ' solved';
  }

  function renderProfilesPage() {
    const list = document.getElementById('profile-list-page');
    if (!list) return;
    list.innerHTML = '';
    const allNames = Object.keys(state.profiles || {});
    const activeName = (state.active_profile && state.profiles && state.profiles[state.active_profile]) ? state.active_profile : '';
    const names = allNames.filter(n => n !== activeName);
    const q = (document.getElementById('profile-search-page')?.value || '').trim().toLowerCase();
    const filtered = names.filter(n => n.toLowerCase().includes(q));
    const countEl = document.getElementById('profile-other-count');
    if (countEl) countEl.textContent = names.length ? (names.length + (names.length === 1 ? ' profile' : ' profiles')) : '';
    const otherSection = document.getElementById('profile-other-section');
    const searchWrap = document.getElementById('profile-search-wrap');
    if (otherSection) otherSection.hidden = names.length === 0;
    if (searchWrap) searchWrap.hidden = names.length < 2;
    if (!filtered.length) {
      let emptyText;
      if (allNames.length === 0) emptyText = 'No saved profiles yet. Create your first profile above to unlock the dashboard.';
      else if (!names.length) emptyText = 'No other saved profiles. Create a new profile to switch between accounts.';
      else emptyText = 'No other profiles match that search.';
      list.innerHTML = '<div class="empty-profiles">' + emptyText + '</div>';
    } else filtered.forEach(name => {
      const item = document.createElement('button');
      item.type = 'button'; item.className = 'profile-item';
      item.setAttribute('aria-label', 'Switch to profile ' + name);
      applyProfileAccent(item, name);
      item.innerHTML = '<span class="avatar" aria-hidden="true"></span><span class="profile-copy"><span class="profile-name"></span><span class="profile-sub"></span></span><span class="profile-side"><span class="profile-active-badge">Switch</span><span class="profile-solved"><strong></strong><small>Solved</small></span></span>';
      const profile = state.profiles[name] || {};
      item.querySelector('.avatar').textContent = profileInitials(name);
      item.querySelector('.profile-name').textContent = name;
      item.querySelector('.profile-sub').textContent = [profile.school || 'No school set', profileLoginLabel(profile)].join(' · ');
      item.querySelector('.profile-solved strong').textContent = String(getSolvedForProfile(name));
      item.addEventListener('click', () => {
        loadFormFromProfile(name);
        setToast('Switched to "' + name + '"');
      });
      list.appendChild(item);
    });
    renderSelectedProfileSummary();
    const activeExists = Boolean(activeName);
    const editButton = document.getElementById('btn-edit-profile-page');
    const deleteButton = document.getElementById('btn-delete-profile-page');
    const configureButton = document.getElementById('btn-open-dashboard-profile');
    if (editButton) editButton.disabled = !activeExists;
    if (deleteButton) deleteButton.disabled = !activeExists;
    if (configureButton) configureButton.disabled = !activeExists;
    renderQueuePage();
    refreshDashboardValidation();
  }

  const CREATE_PROFILE_FIELDS = [
    { id:'new-profile-name', err:'err-new-profile-name', msg:'Enter a profile name.' },
    { id:'new-profile-school', err:'err-new-profile-school', msg:'Enter your school name.' },
    { id:'new-profile-username', err:'err-new-profile-username', msg:'Enter your Sparx username.' },
    { id:'new-profile-password', err:'err-new-profile-password', msg:'Enter your Sparx password.' },
    { id:'new-profile-delay', err:'err-new-profile-delay', msg:'Enter a whole number from 0 to 60.' }
  ];

  function createLoginMode() {
    const sel = document.getElementById('new-profile-login-mode');
    return normaliseLoginMode(sel ? sel.value : 'password');
  }

  function refreshCreateLoginModeUI() {
    const mode = createLoginMode();
    ['new-profile-username-field', 'new-profile-password-field'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.classList.toggle('is-login-hidden', mode === 'microsoft');
    });
    const hint = document.getElementById('new-profile-login-hint');
    if (hint) hint.textContent = mode === 'microsoft'
      ? 'No Sparx password needed. TurboSparx clicks the Microsoft sign-in button and waits for you to finish in the browser.'
      : 'Use your saved Sparx username and password. TurboSparx never clicks Microsoft in this mode.';
  }

  function getCreateProfileErrors() {
    const errors = {};
    const mode = createLoginMode();
    CREATE_PROFILE_FIELDS.forEach(field => {
      if (mode === 'microsoft' && (field.id === 'new-profile-username' || field.id === 'new-profile-password')) return;
      const input = document.getElementById(field.id);
      const value = input ? input.value.trim() : '';
      if (!value) errors[field.id] = field.msg;
    });
    const delayInput = document.getElementById('new-profile-delay');
    if (delayInput) {
      const raw = delayInput.value.trim();
      const delay = Number(raw);
      if (raw !== '' && (!Number.isInteger(delay) || delay < 0 || delay > 60)) {
        errors['new-profile-delay'] = 'Enter a whole number from 0 to 60.';
      }
    }
    const nameInput = document.getElementById('new-profile-name');
    const name = nameInput ? nameInput.value.trim() : '';
    const editing = String(state.editingProfile || '').toLowerCase();
    if (name && Object.keys(state.profiles || {}).some(item => item.toLowerCase() === name.toLowerCase() && item.toLowerCase() !== editing)) {
      errors['new-profile-name'] = 'A profile with that name already exists.';
    }
    return errors;
  }

  function refreshCreateValidation(showAll = false, force = false) {
    const errors = getCreateProfileErrors();
    const touched = state.createTouched || {};
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      const visible = Boolean(errors[field.id]) && (showAll || touched[field.id]);
      errEl.textContent = visible ? errors[field.id] : '';
      setFieldInvalid(input, visible, { force });
    });
    const button = document.getElementById('btn-create-profile');
    if (button) button.disabled = Boolean(state.createProfileBusy) || Object.keys(errors).length > 0;
    return errors;
  }

  function openProfileCreate(firstRun = false, editName = '') {
    const panel = document.getElementById('profile-create-panel');
    if (!panel) return;
    const editing = Boolean(editName && state.profiles && state.profiles[editName]);
    state.editingProfile = editing ? editName : '';
    state.firstRunProfileRequired = editing ? false : Boolean(firstRun || !Object.keys(state.profiles || {}).length);
    state.createTouched = {};
    state.createProfileBusy = false;
    panel.hidden = false;
    document.getElementById('profile-create-title').innerHTML = editing
      ? '<span class="icon-mask section-icon icon-profile-title" aria-hidden="true"></span>Edit profile'
      : (state.firstRunProfileRequired
        ? '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create your first profile'
        : '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create a profile');
    document.getElementById('profile-create-hint').textContent = editing
      ? 'Update this saved profile. Changes are saved only on this PC and apply to future sessions.'
      : (state.firstRunProfileRequired
        ? 'All fields are required. Create a profile, then configure the rest of your study session on the dashboard.'
        : 'All fields are required. Create a separate saved study profile; session options can be changed on the dashboard.');
    document.getElementById('btn-cancel-profile-create').hidden = state.firstRunProfileRequired;
    document.getElementById('btn-create-profile').innerHTML = editing
      ? '<span class="icon-mask button-icon icon-profile-title" aria-hidden="true"></span>Save changes'
      : '<span class="icon-mask button-icon icon-new-profile" aria-hidden="true"></span>' + (state.firstRunProfileRequired ? 'Create profile &amp; continue' : 'Create profile');
    setFeedbackMessage(document.getElementById('profile-create-message'), '', 'toast', { resetClass: 'toast' });
    const profile = editing ? state.profiles[editName] : null;
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) {
        if (profile) {
          if (field.id === 'new-profile-name') input.value = editName;
          else if (field.id === 'new-profile-school') input.value = profile.school || '';
          else if (field.id === 'new-profile-username') input.value = profile.username || '';
          else if (field.id === 'new-profile-password') input.value = profile.password || '';
          else if (field.id === 'new-profile-delay') input.value = profileDelaySeconds(profile);
        } else {
          input.value = field.id === 'new-profile-delay' ? '2' : '';
        }
        resetFieldInvalid(input);
      }
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = '';
    });
    const overrides = (profile && profile.overrides) || {};
    const setOverrideValue = (id, value) => { const el = document.getElementById(id); if (el) el.value = value; };
    setOverrideValue('new-profile-provider', overrides.provider || '');
    setOverrideValue('new-profile-model-order', Array.isArray(overrides.model_order) ? overrides.model_order.map(m => (m.provider || 'gemini') + ':' + m.model).join(', ') : '');
    setOverrideValue('new-profile-delay-override', (overrides.delay_sec !== undefined && overrides.delay_sec !== null) ? String(overrides.delay_sec) : '');
    setOverrideValue('new-profile-hud-layout', overrides.hud_layout || '');
    setOverrideValue('new-profile-browser', overrides.browser || '');
    setOverrideValue('new-profile-study-mode', typeof overrides.study_mode === 'boolean' ? String(overrides.study_mode) : '');
    const extraSchools = profile ? profileSchoolListClient(profile).filter(s => s.toLowerCase() !== String(profile.school || '').toLowerCase()) : [];
    const moreSchoolsEl = document.getElementById('new-profile-schools');
    if (moreSchoolsEl) moreSchoolsEl.value = extraSchools.join('\n');
    document.getElementById('new-profile-password').type = 'password';
    const loginSelect = document.getElementById('new-profile-login-mode');
    if (loginSelect) {
      loginSelect.value = profile ? normaliseLoginMode(profile.login_mode) : 'password';
      resetFieldInvalid(loginSelect);
    }
    refreshCreateLoginModeUI();
    document.getElementById('btn-create-profile').disabled = true;
    refreshCreateValidation();
    document.getElementById('new-profile-name').focus();
  }

  function openProfileEdit(name) {
    if (!name || !state.profiles || !state.profiles[name]) return;
    openProfileCreate(false, name);
  }

  function resetProfileCreatePanel() {
    state.editingProfile = '';
    state.createTouched = {};
    state.createProfileBusy = false;
    const panel = document.getElementById('profile-create-panel');
    if (panel) panel.hidden = true;
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) {
        input.value = field.id === 'new-profile-delay' ? '2' : '';
        resetFieldInvalid(input);
      }
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = '';
    });
    ['new-profile-schools', 'new-profile-provider', 'new-profile-model-order', 'new-profile-delay-override', 'new-profile-hud-layout', 'new-profile-browser', 'new-profile-study-mode'].forEach(id => {
      const el = document.getElementById(id);
      if (el) { el.value = ''; resetFieldInvalid(el); }
    });
    const password = document.getElementById('new-profile-password');
    if (password) password.type = 'password';
    const loginSelect = document.getElementById('new-profile-login-mode');
    if (loginSelect) { loginSelect.value = 'password'; resetFieldInvalid(loginSelect); }
    refreshCreateLoginModeUI();
    const button = document.getElementById('btn-create-profile');
    if (button) button.disabled = true;
    setFeedbackMessage(document.getElementById('profile-create-message'), '', 'toast', { resetClass: 'toast' });
  }

  function closeProfileCreate() {
    if (state.firstRunProfileRequired && !Object.keys(state.profiles || {}).length) return;
    resetProfileCreatePanel();
  }

  async function createProfileFromPage() {
    const message = document.getElementById('profile-create-message');
    state.createTouched = {};
    CREATE_PROFILE_FIELDS.forEach(field => { state.createTouched[field.id] = true; });
    const errors = refreshCreateValidation(true, true);
    const firstInvalidId = Object.keys(errors)[0];
    if (firstInvalidId) {
      setFeedbackMessage(message, 'Complete all required fields to save the profile.', 'toast err', { resetText: '', resetClass: 'toast' });
      const input = document.getElementById(firstInvalidId);
      if (input) input.focus();
      return;
    }
    const editingName = state.editingProfile || '';
    const name = document.getElementById('new-profile-name').value.trim();
    const delayRaw = document.getElementById('new-profile-delay').value.trim();
    const delaySec = Number(delayRaw);
    const firstRun = state.firstRunProfileRequired;
    const firstModel = (state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '';
    const primarySchool = document.getElementById('new-profile-school').value.trim();
    const extraSchools = (document.getElementById('new-profile-schools').value || '').split(/\r?\n/).map(s => s.trim()).filter(Boolean);
    const schools = [primarySchool].concat(extraSchools.filter(s => s.toLowerCase() !== primarySchool.toLowerCase()));
    const modelOrderRaw = (document.getElementById('new-profile-model-order').value || '').trim();
    const modelOrderOverride = parseModelOrderOverride(modelOrderRaw);
    if (modelOrderRaw && !modelOrderOverride.length) {
      setFeedbackMessage(message, 'Model order override needs entries like gemini:gemini-2.5-flash-lite. Leave it empty to follow global settings.', 'toast err', { resetText: '', resetClass: 'toast' });
      return;
    }
    const delayOverrideRaw = (document.getElementById('new-profile-delay-override').value || '').trim();
    if (delayOverrideRaw) {
      const delayOverrideNum = Number(delayOverrideRaw);
      if (!Number.isInteger(delayOverrideNum) || delayOverrideNum < 0 || delayOverrideNum > 60) {
        setFeedbackMessage(message, 'Delay override must be a whole number from 0 to 60 seconds.', 'toast err', { resetText: '', resetClass: 'toast' });
        return;
      }
    }
    const overrides = {};
    const overrideProvider = document.getElementById('new-profile-provider').value || '';
    if (overrideProvider) overrides.provider = overrideProvider;
    if (modelOrderOverride.length) overrides.model_order = modelOrderOverride;
    if (delayOverrideRaw) overrides.delay_sec = Number(delayOverrideRaw);
    const overrideLayout = document.getElementById('new-profile-hud-layout').value || '';
    if (overrideLayout) overrides.hud_layout = overrideLayout;
    const overrideBrowser = document.getElementById('new-profile-browser').value || '';
    if (overrideBrowser) overrides.browser = overrideBrowser;
    const overrideStudy = document.getElementById('new-profile-study-mode').value || '';
    if (overrideStudy !== '') overrides.study_mode = overrideStudy === 'true';
    const payload = editingName ? {
      original_name: editingName,
      profile_name: name,
      school: primarySchool,
      schools,
      overrides,
      username: document.getElementById('new-profile-username').value.trim(),
      password: document.getElementById('new-profile-password').value,
      login_mode: createLoginMode(),
      delay_sec: delaySec
    } : {
      profile_name: name,
      school: primarySchool,
      schools,
      overrides,
      username: document.getElementById('new-profile-username').value.trim(),
      password: document.getElementById('new-profile-password').value,
      login_mode: createLoginMode(),
      delay_sec: delaySec,
      model: state.selectedModel || firstModel,
      resume: false,
      track_bookwork: state.trackBookwork
    };
    state.createProfileBusy = true;
    refreshCreateValidation(true);
    setFeedbackMessage(message, editingName ? 'Saving profile changes...' : 'Saving profile locally...', 'toast', { resetText: '', resetClass: 'toast' });
    let saved = false;
    try {
      const res = await fetch('/api/save_profile', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || (editingName ? 'Could not save profile changes.' : 'Could not create profile.'));
      const previousActive = state.active_profile || '';
      state.profiles = data.profiles || state.profiles;
      if (data.sessions) state.sessions = data.sessions;
      if (Array.isArray(data.queue)) state.queue = data.queue.slice();
      if (data.queue_enabled !== undefined) state.queueEnabled = Boolean(data.queue_enabled);
      sanitiseQueue();
      if (data.queue_progress) state.queueProgress = normaliseQueueProgress(data.queue_progress);
      const nextActive = data.active_profile !== undefined
        ? String(data.active_profile || '')
        : (editingName ? previousActive : name);
      const shouldLoadForm = !editingName || nextActive !== previousActive || editingName === previousActive;
      state.firstRunProfileRequired = false;
      state.createProfileBusy = false;
      state.createTouched = {};
      resetProfileCreatePanel();
      if (shouldLoadForm && nextActive && state.profiles[nextActive]) {
        loadFormFromProfile(nextActive);
      } else {
        state.active_profile = nextActive || state.active_profile || '';
        renderProfilesPage();
        refreshResumeSub(state.active_profile);
        refreshDashboardValidation();
      }
      saved = true;
      setToast(editingName ? 'Saved changes to "' + name + '"' : 'Created profile "' + name + '"');
      if (!editingName && firstRun) showPage('dashboard');
      else showPage('profiles');
    } catch (error) {
      setFeedbackMessage(message, error.message || (editingName ? 'Could not save profile changes.' : 'Could not create profile.'), 'toast err', { resetText: '', resetClass: 'toast' });
    } finally {
      state.createProfileBusy = false;
      if (!saved) refreshCreateValidation(true);
    }
  }

  function hideUndoToast() {
    const el = document.getElementById('undo-toast');
    if (activeNotification && activeNotification.el === el) hideNotification(el);
    else if (el) {
      el.classList.remove('show');
      el.hidden = true;
    }
  }
  function showUndoToast(message, onUndo, seconds) {
    showNotification(message || 'Action done', {
      type: 'undo',
      onAction: onUndo,
      actionLabel: 'Undo',
      seconds: Math.max(1, Number(seconds) || 5)
    });
  }
  async function runUndoToast() {
    await runActiveNotificationAction();
  }
  async function performServerUndo(token) {
    if (!token) return;
    const res = await fetch('/api/undo', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ token })
    });
    const data = await res.json().catch(() => null);
    if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'Could not undo.');
    if (data.kind === 'profile-delete') {
      state.profiles = data.profiles || {};
      if (data.sessions) state.sessions = data.sessions;
      if (Array.isArray(data.queue)) state.queue = data.queue.slice();
      if (data.queue_enabled !== undefined) state.queueEnabled = Boolean(data.queue_enabled);
      if (data.queue_progress) state.queueProgress = normaliseQueueProgress(data.queue_progress);
      sanitiseQueue();
      const active = data.active_profile || '';
      if (active && state.profiles[active]) {
        loadFormFromProfile(active);
      } else {
        const first = Object.keys(state.profiles)[0];
        if (first) loadFormFromProfile(first);
        else clearForm();
      }
      renderProfilesPage();
      refreshDashboardValidation();
      setToast('Profile restored');
    } else if (data.kind === 'usage-reset') {
      if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
      setSettingsToast('Usage restored');
      setToast('Usage restored');
    } else if (data.kind === 'clear-cache') {
      setToast('Clear cache cancelled');
      setSettingsToast('Clear cache cancelled');
    }
  }
  const undoToastBtn = document.getElementById('undo-toast-btn');
  if (undoToastBtn) undoToastBtn.addEventListener('click', runUndoToast);
  window.addEventListener('keydown', (event) => {
    if (!activeNotification || activeNotification.type !== 'undo' || typeof activeNotification.onAction !== 'function') return;
    if (!(event.ctrlKey || event.metaKey) || event.shiftKey || event.altKey) return;
    if (String(event.key || '').toLowerCase() !== 'z') return;
    const target = event.target || {};
    const tag = String(target.tagName || '').toLowerCase();
    if (tag === 'input' || tag === 'textarea' || tag === 'select' || target.isContentEditable) return;
    event.preventDefault();
    runUndoToast();
  });

  function updateOfflineBanner() {
    const banner = document.getElementById('offline-banner');
    const offline = typeof navigator !== 'undefined' && navigator.onLine === false;
    if (banner) banner.hidden = !offline;
    document.body.classList.toggle('is-offline', offline);
  }
  let onlineRetryTimer = 0;
  async function retryAfterReconnect() {
    if (onlineRetryTimer) clearTimeout(onlineRetryTimer);
    updateOfflineBanner();
    if (navigator.onLine === false) return;
    try {
      if (typeof refreshUpdateState === 'function') await refreshUpdateState();
    } catch (e) {}
    try {
      const res = await fetch('/api/state');
      if (res.ok) {
        const data = await res.json();
        if (data) {
          if (data.usage) state.usage = data.usage;
          if (data.update) state.update = Object.assign({}, state.update || {}, data.update);
          state.pendingRetry = data.pending_retry || state.pendingRetry;
          refreshUsageUI();
          renderUpdateUI();
          setToast('Back online');
        }
      }
    } catch (e) {
      onlineRetryTimer = window.setTimeout(() => retryAfterReconnect(), 5000);
    }
  }
  window.addEventListener('offline', updateOfflineBanner);
  window.addEventListener('online', retryAfterReconnect);

  function relativeAge(value) {
    const ms = Date.now() - new Date(value).getTime();
    if (!Number.isFinite(ms)) return 'recently';
    const mins = Math.max(0, Math.floor(ms / 60000));
    if (mins < 1) return 'just now';
    if (mins < 60) return mins + 'm ago';
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return hrs + 'h ago';
    return Math.floor(hrs / 24) + 'd ago';
  }

  function formatDuration(totalSeconds) {
    const sec = Math.max(0, Math.floor(Number(totalSeconds || 0)));
    return `${Math.floor(sec/60)}m ${String(sec%60).padStart(2,'0')}s`;
  }

  function dateOnly(value) {
    const text = String(value || '').trim();
    if (!text) return '';
    if (/^\d{4}-\d{2}-\d{2}/.test(text)) return text.slice(0, 10);
    const parsed = new Date(text);
    if (!Number.isNaN(parsed.getTime())) {
      return parsed.getFullYear() + '-' + String(parsed.getMonth() + 1).padStart(2, '0') + '-' + String(parsed.getDate()).padStart(2, '0');
    }
    return text.slice(0, 10);
  }

  function matchesDateRange(value, from, to) {
    const date = dateOnly(value);
    if (!date) return !from && !to;
    if (from && date < from) return false;
    if (to && date > to) return false;
    return true;
  }

  function matchesSearchQuery(query, parts) {
    const q = String(query || '').trim().toLowerCase();
    if (!q) return true;
    return parts.join(' ').toLowerCase().includes(q);
  }

  function activityBookworkEntries(item) {
    return (Array.isArray(item && item.bookwork) ? item.bookwork : [])
      .filter(x => x && (String(x.code || '').trim() || String(x.answer || '').trim()));
  }

  function activityBookworkPreview(entries) {
    if (!entries.length) return 'No saved bookwork codes for this session.';
    const shown = entries.slice(0, 2).map(x => `${x.code || ''} = ${x.answer || ''}`).join('  ·  ');
    return `${entries.length} saved code${entries.length === 1 ? '' : 's'}: ${shown}${entries.length > 2 ? ' …' : ''}`;
  }

  function activityQueuePosition(item) {
    const rawIndex = Number(item && item.queue_index);
    const idx = Number.isFinite(rawIndex) && rawIndex >= 0 ? rawIndex + 1 : 1;
    const rawTotal = Number(item && item.queue_total);
    const total = Number.isFinite(rawTotal) && rawTotal > 0 ? rawTotal : 0;
    return { idx, total: total || idx };
  }

  function activityDownloadButtons(item) {
    const wrap = document.createElement('div');
    wrap.className = 'activity-downloads';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'activity-download-btn';
    btn.textContent = 'Export .txt';
    btn.setAttribute('data-export-format', 'txt');
    btn.setAttribute('data-export-session', String((item && item.id) || ''));
    btn.title = `Download ${(item && item.profile) || 'this profile'}'s bookwork as a .txt file`;
    btn.addEventListener('click', (event) => {
      event.preventDefault();
      event.stopPropagation();
      exportBookwork(item && item.id);
    });
    wrap.appendChild(btn);
    return wrap;
  }

  function renderSingleActivityCard(item) {
    const card = document.createElement('div');
    card.className = 'activity-card activity-session-card';
    const open = document.createElement('button');
    open.type = 'button';
    open.className = 'activity-card-open';
    const line = document.createElement('span');
    const modelLabel = String(item.model || 'model unknown').split(':').slice(-1)[0];
    line.textContent = `${item.profile || 'Default profile'}  •  ${item.solved || 0} solved  •  ${formatDuration(item.duration_sec)}  •  ${modelLabel}  •  ${relativeAge(item.created_at)}`;
    open.appendChild(line);
    const preview = document.createElement('span');
    preview.className = 'activity-bookwork-preview';
    const previewText = activityBookworkPreview(activityBookworkEntries(item));
    preview.textContent = previewText;
    preview.title = previewText;
    open.appendChild(preview);
    const attempts = Array.isArray(item.attempts) ? item.attempts : [];
    if (attempts.length) {
      const attemptLine = document.createElement('span');
      attemptLine.className = 'activity-attempt-line';
      const rejected = attempts.filter(a => a && a.result === 'rejected').length;
      const accepted = attempts.filter(a => a && a.result === 'accepted').length;
      attemptLine.textContent = attempts.length + ' answer attempt' + (attempts.length === 1 ? '' : 's') + '  ·  ' + rejected + ' rejected  ·  ' + accepted + ' accepted';
      open.appendChild(attemptLine);
    }
    open.addEventListener('click', () => openActivityDetails(item));
    card.appendChild(open);
    card.appendChild(activityDownloadButtons(item));
    return card;
  }

  function renderQueueActivityCard(items) {
    const sorted = items.slice().sort((a, b) => activityQueuePosition(a).idx - activityQueuePosition(b).idx);
    const card = document.createElement('div');
    card.className = 'activity-card activity-queue-card';
    const totalProfiles = sorted.reduce((max, item) => Math.max(max, activityQueuePosition(item).total), 0) || sorted.length;
    const totalDuration = sorted.reduce((sum, item) => sum + Math.max(0, Number(item.duration_sec) || 0), 0);
    const totalSolved = sorted.reduce((sum, item) => sum + Math.max(0, Number(item.solved) || 0), 0);
    const newest = sorted.reduce((best, item) => {
      const stamp = String(item.created_at || '');
      return (!best || stamp > String(best.created_at || '')) ? item : best;
    }, null);
    const head = document.createElement('div');
    const title = document.createElement('div');
    title.className = 'activity-queue-title';
    title.textContent = `Queue run  ·  ${sorted.length} of ${totalProfiles} profile${totalProfiles === 1 ? '' : 's'}`;
    const sub = document.createElement('div');
    sub.className = 'activity-queue-sub';
    sub.textContent = `${totalSolved} solved  ·  ${formatDuration(totalDuration)} total  ·  ${relativeAge(newest && newest.created_at)}`;
    head.append(title, sub);
    card.appendChild(head);
    const list = document.createElement('div');
    list.className = 'activity-queue-profiles';
    sorted.forEach(item => {
      const row = document.createElement('div');
      row.className = 'activity-profile-row';
      const copy = document.createElement('div');
      copy.className = 'activity-profile-copy';
      const pos = activityQueuePosition(item);
      const name = document.createElement('button');
      name.type = 'button';
      name.className = 'activity-profile-open';
      name.textContent = `${item.profile || 'Default profile'}  ·  ${pos.idx}/${pos.total}`;
      name.title = `Review ${item.profile || 'profile'} session log and bookwork`;
      name.addEventListener('click', () => openActivityDetails(item));
      const meta = document.createElement('div');
      meta.className = 'activity-profile-meta';
      const modelLabel = String(item.model || 'Unknown model').split(':').slice(-1)[0];
      meta.textContent = `${item.solved || 0} solved  ·  ${formatDuration(item.duration_sec)} taken  ·  ${modelLabel}`;
      const bookwork = document.createElement('div');
      bookwork.className = 'activity-profile-bookwork';
      const entries = activityBookworkEntries(item);
      const previewText = activityBookworkPreview(entries);
      bookwork.textContent = previewText;
      bookwork.title = previewText;
      copy.append(name, meta, bookwork);
      row.append(copy, activityDownloadButtons(item));
      list.appendChild(row);
    });
    card.appendChild(list);
    return card;
  }

  function renderRecentActivity() {
    const row = document.getElementById('recent-activity-row');
    if (!row) return;
    row.innerHTML = '';
    const q = (document.getElementById('recent-search') || {}).value || '';
    const from = (document.getElementById('recent-from') || {}).value || '';
    const to = (document.getElementById('recent-to') || {}).value || '';
    const allItems = (state.recentActivity || []).slice().reverse();
    if (!allItems.length) { row.innerHTML = '<div class="activity-empty">No completed sessions yet.</div>'; return; }
    const items = allItems.filter(item => {
      if (!item || typeof item !== 'object') return false;
      if (!matchesDateRange(item.created_at, from, to)) return false;
      const modelLabel = String(item.model || '').split(':').slice(-1)[0];
      const bookworkText = (item.bookwork || []).map(x => ((x && x.code) || '') + ' ' + ((x && x.answer) || '')).join(' ');
      const attemptsText = (Array.isArray(item.attempts) ? item.attempts : [])
        .map(a => [a && a.model, a && a.answer, a && a.result, a && a.feedback, a && a.question].filter(Boolean).join(' ')).join(' ');
      return matchesSearchQuery(q, [item.profile || 'Default profile', item.solved || 0, modelLabel, item.model || '', bookworkText, attemptsText]);
    });
    if (!items.length) { row.innerHTML = '<div class="activity-empty">No sessions match these filters.</div>'; return; }
    const groups = [];
    const byRun = new Map();
    items.forEach(item => {
      const runId = String(item.queue_run_id || '').trim();
      if (runId) {
        let group = byRun.get(runId);
        if (!group) {
          group = { type: 'queue', items: [] };
          byRun.set(runId, group);
          groups.push(group);
        }
        group.items.push(item);
      } else {
        groups.push({ type: 'single', items: [item] });
      }
    });
    groups.forEach(group => {
      row.appendChild(group.type === 'queue' ? renderQueueActivityCard(group.items) : renderSingleActivityCard(group.items[0]));
    });
  }

  function appendActivitySection(detail, item, showLogs) {
    const section = document.createElement('section');
    section.className = 'activity-modal-section';
    const head = document.createElement('div');
    head.className = 'activity-modal-section-head';
    const copy = document.createElement('div');
    const name = document.createElement('div');
    name.className = 'activity-modal-profile';
    const pos = activityQueuePosition(item);
    name.textContent = (item.profile || 'Default profile') + (item.queue_run_id ? `  ·  Queue ${pos.idx}/${pos.total}` : '');
    const meta = document.createElement('div');
    meta.className = 'activity-modal-meta';
    const modelLabel = String(item.model || 'Unknown model').split(':').slice(-1)[0];
    meta.textContent = `${item.solved || 0} solved  ·  ${formatDuration(item.duration_sec)} taken  ·  ${modelLabel}  ·  ${relativeAge(item.created_at)}`;
    copy.append(name, meta);
    head.append(copy, activityDownloadButtons(item));
    section.appendChild(head);
    const entries = activityBookworkEntries(item);
    const bwLabel = document.createElement('div');
    bwLabel.className = 'activity-modal-label';
    bwLabel.textContent = 'Bookwork';
    section.appendChild(bwLabel);
    if (entries.length) {
      entries.forEach(entry => {
        const row = document.createElement('div');
        row.className = 'activity-modal-code-row';
        const code = document.createElement('span');
        code.className = 'activity-modal-code';
        code.textContent = entry.code || '';
        const answer = document.createElement('span');
        answer.className = 'activity-modal-answer';
        answer.textContent = entry.answer || '';
        row.append(code, answer);
        section.appendChild(row);
      });
    } else {
      const empty = document.createElement('div');
      empty.className = 'activity-modal-meta';
      empty.textContent = 'No bookwork entries recorded for this session.';
      section.appendChild(empty);
    }
    const timeLine = document.createElement('div');
    timeLine.className = 'activity-modal-meta activity-modal-time';
    timeLine.textContent = `Time taken to complete: ${formatDuration(item.duration_sec)}`;
    section.appendChild(timeLine);

    const attempts = Array.isArray(item.attempts) ? item.attempts : [];
    const attemptLabel = document.createElement('div');
    attemptLabel.className = 'activity-modal-label';
    attemptLabel.textContent = 'Answer attempts';
    section.appendChild(attemptLabel);
    if (attempts.length) {
      const attemptWrap = document.createElement('div');
      attemptWrap.className = 'activity-attempts';
      attempts.forEach(attempt => {
        if (!attempt || typeof attempt !== 'object') return;
        const attemptRow = document.createElement('div');
        attemptRow.className = 'activity-attempt-row';
        const top = document.createElement('div');
        top.className = 'activity-attempt-top';
        const badge = document.createElement('span');
        badge.className = 'activity-attempt-badge' + (attempt.result === 'rejected' ? ' is-rejected' : (attempt.result === 'accepted' ? ' is-accepted' : ''));
        const passLabel = attempt.pass === 'check_again' ? 'check again' : (attempt.pass === 'retry' ? 'retry with' : 'first try');
        badge.textContent = (attempt.result || 'try') + ' · ' + passLabel;
        const codeSpan = document.createElement('span');
        codeSpan.textContent = attempt.code || '';
        const modelSpan = document.createElement('span');
        modelSpan.textContent = String(attempt.model || '').split(':').slice(-1)[0] || 'model unknown';
        const answerSpan = document.createElement('span');
        answerSpan.textContent = 'Answer: ' + (attempt.answer || '(none)');
        top.append(badge, codeSpan, modelSpan, answerSpan);
        attemptRow.appendChild(top);
        if (attempt.feedback) {
          const fb = document.createElement('div');
          fb.className = 'activity-attempt-feedback';
          fb.textContent = 'Sparx feedback: ' + attempt.feedback;
          attemptRow.appendChild(fb);
        }
        if (attempt.question) {
          const qLine = document.createElement('div');
          qLine.className = 'activity-attempt-feedback';
          qLine.textContent = 'Question: ' + attempt.question;
          attemptRow.appendChild(qLine);
        }
        attemptWrap.appendChild(attemptRow);
      });
      section.appendChild(attemptWrap);
    } else {
      const emptyAttempts = document.createElement('div');
      emptyAttempts.className = 'activity-modal-meta';
      emptyAttempts.textContent = 'No answer attempts recorded for this session.';
      section.appendChild(emptyAttempts);
    }

    const retryTarget = attempts.slice().reverse().find(a => a && (a.result === 'rejected' || a.result === 'shown')) || attempts[attempts.length - 1];
    if (retryTarget) {
      const retryRow = document.createElement('div');
      retryRow.className = 'activity-retry-row';
      const retrySelect = document.createElement('select');
      retrySelect.className = 'input';
      retrySelect.setAttribute('aria-label', 'Model for retry');
      const autoOpt = document.createElement('option');
      autoOpt.value = 'auto';
      autoOpt.textContent = 'Pick another model...';
      retrySelect.appendChild(autoOpt);
      ((state.aiConfig && state.aiConfig.model_order) || []).forEach(entry => {
        if (!entry || !entry.provider || !entry.model) return;
        const opt = document.createElement('option');
        opt.value = entry.provider + ':' + entry.model;
        opt.textContent = entry.provider + ':' + entry.model;
        retrySelect.appendChild(opt);
      });
      const retryBtn = document.createElement('button');
      retryBtn.type = 'button';
      retryBtn.className = 'btn-pill btn-soft';
      retryBtn.textContent = 'Retry with…';
      retryBtn.title = 'Use this model for this one question on the next run. The saved fallback order stays the same.';
      retryBtn.addEventListener('click', async () => {
        retryBtn.disabled = true;
        try {
          const res = await fetch('/api/retry_question', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              model: retrySelect.value || 'auto',
              profile: item.profile || '',
              code: retryTarget.code || '',
              question: retryTarget.question || ''
            })
          });
          const data = await res.json();
          if (!data.ok) throw new Error(data.error || 'Could not queue the retry.');
          state.pendingRetry = data.pending_retry || null;
          setToast('Retry with ' + ((retrySelect.value && retrySelect.value !== 'auto') ? retrySelect.value : 'the next best model') + ' queued for the next ' + (item.profile || 'session') + ' run. Saved fallback order unchanged.');
        } catch (err) {
          setToast((err && err.message) || 'Could not queue the retry.', true);
        } finally {
          retryBtn.disabled = false;
        }
      });
      retryRow.append(retrySelect, retryBtn);
      section.appendChild(retryRow);
    }
    if (showLogs) {
      const logLabel = document.createElement('div');
      logLabel.className = 'activity-modal-label';
      logLabel.textContent = 'Session events';
      section.appendChild(logLabel);
      const logs = (item.logs || []).slice(-80);
      const logBox = document.createElement('pre');
      logBox.className = 'activity-modal-logs';
      logBox.textContent = logs.length
        ? logs.map(x => `[${(x && x.time) || '--:--:--'}] ${(x && x.message) || ''}${x && x.latency_ms != null ? ` · ${x.latency_ms} ms` : ''}`).join('\n')
        : 'No session events recorded.';
      section.appendChild(logBox);
    }
    detail.appendChild(section);
  }

  function openActivityDetails(item) {
    const title = document.getElementById('activity-modal-title');
    const sub = document.getElementById('activity-modal-sub');
    const detail = document.getElementById('activity-modal-detail');
    if (!title || !sub || !detail || !item) return;
    title.textContent = item.profile || 'Study session';
    const detailModel = String(item.model || 'Unknown model').split(':').slice(-1)[0];
    const pos = activityQueuePosition(item);
    const subBits = [];
    if (item.queue_run_id) subBits.push(`Queue ${pos.idx}/${pos.total}`);
    subBits.push(`${item.solved || 0} solved`, formatDuration(item.duration_sec), detailModel, relativeAge(item.created_at));
    sub.textContent = subBits.join(' · ');
    detail.innerHTML = '';
    let profiles = [item];
    if (item.queue_run_id) {
      const peers = (state.recentActivity || []).filter(x => x && String(x.queue_run_id || '') === String(item.queue_run_id));
      if (peers.length) {
        profiles = peers.slice().sort((a, b) => activityQueuePosition(a).idx - activityQueuePosition(b).idx);
      }
    }
    if (profiles.length > 1) {
      const intro = document.createElement('div');
      intro.className = 'activity-modal-meta';
      const totalDuration = profiles.reduce((sum, x) => sum + Math.max(0, Number(x.duration_sec) || 0), 0);
      const totalSolved = profiles.reduce((sum, x) => sum + Math.max(0, Number(x.solved) || 0), 0);
      intro.textContent = `Queue run  ·  ${profiles.length} profiles  ·  ${totalSolved} solved  ·  ${formatDuration(totalDuration)} total`;
      detail.appendChild(intro);
    }
    profiles.forEach(profileItem => {
      appendActivitySection(
        detail,
        profileItem,
        String(profileItem.id || '') === String(item.id || '') || profiles.length === 1
      );
    });
    document.getElementById('activity-modal').classList.add('open');
  }

  function renderProfiles() {
    // Backwards-compatible call sites now refresh the dedicated Profiles page.
    renderProfilesPage();
  }

  async function deleteProfileByName(name) {
    if (!name || !state.profiles[name]) return;
    const res = await fetch('/api/delete_profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name })
    });
    const data = await res.json();
    state.profiles = data.profiles || {};
    if (data.sessions) state.sessions = data.sessions;
    if (Array.isArray(data.queue)) state.queue = data.queue.slice();
    if (data.queue_enabled !== undefined) state.queueEnabled = Boolean(data.queue_enabled);
    sanitiseQueue();
    if (state.active_profile === name) {
      const next = Object.keys(state.profiles)[0];
      if (next) loadFormFromProfile(next);
      else {
        clearForm();
        state.firstRunProfileRequired = true;
        showPage('profiles');
        openProfileCreate(true);
      }
    } else {
      renderProfiles();
      refreshResumeSub(state.active_profile);
    }
    renderProfilesPage();
    const undo = data.undo || null;
    if (undo && undo.token) showUndoToast('Deleted "' + name + '"', () => performServerUndo(undo.token), undo.seconds || 5);
    else setToast('Deleted "' + name + '"');
  }

  function gatherPayload() {
    const keyVal = (state.savedApiKey || '').trim();
    const activeProfile = state.profiles && state.profiles[state.active_profile] ? state.profiles[state.active_profile] : {};
    const schoolsForActive = profileSchoolListClient(activeProfile);
    const chosenSchool = schoolsForActive.includes(state.runSchool) ? state.runSchool : (schoolsForActive[0] || '');
    return {
      profile_name: state.active_profile || '',
      school: chosenSchool,
      api_key: keyVal,
      model: state.selectedModel,
      model_order: state.aiConfig.model_order,
      smart_save: state.aiConfig.smart_save,
      layout: state.aiConfig.layout,
      resume: state.resume,
      track_bookwork: state.trackBookwork,
      queue_mode: Boolean(state.queueEnabled),
      queue: (state.queue || []).slice()
    };
  }

  document.getElementById('btn-settings').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-open-key-settings').addEventListener('click', () => {
    openSettingsModal('', false, 'api');
    setTimeout(() => document.getElementById('f-apikey').focus(), 40);
  });
  document.getElementById('btn-close-settings').addEventListener('click', closeSettingsModal);
  document.getElementById('tab-btn-api').addEventListener('click', () => switchSettingsTab('api'));

  document.querySelectorAll('.chip-btn[data-tok]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('f-token-cap').value = btn.getAttribute('data-tok');
    });
  });
  document.querySelectorAll('.chip-btn[data-usd]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('f-spend-cap').value = btn.getAttribute('data-usd');
    });
  });
  const currencySelectEl = document.getElementById('f-currency');
  if (currencySelectEl) currencySelectEl.addEventListener('change', () => refreshCurrencyRateField(true));
  const currencyRateEl = document.getElementById('f-currency-rate');
  if (currencyRateEl) currencyRateEl.addEventListener('input', () => refreshCurrencyRateField(false));

  function normaliseTaskPickerClient(raw) {
    const defaults = [
      { id: 'homework', label: 'Homework', enabled: true },
      { id: 'revision', label: 'Revision', enabled: true },
      { id: 'times_tables', label: 'Times tables', enabled: true },
      { id: 'flashcards', label: 'Flashcards', enabled: true }
    ];
    const list = Array.isArray(raw) ? raw : [];
    const out = [], seen = new Set();
    list.forEach(item => {
      if (!item || typeof item !== 'object') return;
      const id = String(item.id || '').trim();
      if (!id || seen.has(id)) return;
      seen.add(id);
      out.push({ id, label: String(item.label || id), enabled: item.enabled !== false });
    });
    defaults.forEach(d => {
      if (!out.some(x => x.id === d.id || x.label.toLowerCase() === d.label.toLowerCase())) out.push(Object.assign({}, d));
    });
    return out.length ? out : defaults.slice();
  }
  function taskPickerSnapshot(raw) {
    return normaliseTaskPickerClient(raw).map(item => ({ id: item.id, label: item.label, enabled: item.enabled !== false }));
  }
  function homeworkPickerHasUnsavedChanges() {
    return JSON.stringify(taskPickerSnapshot(state.taskPicker)) !== JSON.stringify(taskPickerSnapshot(state.taskPickerSaved));
  }
  function setHomeworkPickerStatus(message, tone) {
    const el = document.getElementById('homework-picker-status');
    if (!el) return;
    el.textContent = message || '';
    const kind = (tone === true || tone === 'err' || tone === 'error') ? ' err'
      : ((tone === 'ok' || tone === 'success') ? ' ok' : '');
    el.className = 'toast' + kind;
    if (kind === ' err' && message && typeof showNotification === 'function') {
      // Unsaved picker changes stay as a calm inline note, never a popup.
      if (!/^Unsaved changes/i.test(String(message))) showNotification(message, { type: 'error' });
    } else if (message && kind !== ' err' && typeof showNotification === 'function') {
      const notifyType = /^Saving\b/i.test(String(message)) ? 'info' : 'success';
      showNotification(message, { type: notifyType });
    }
  }
  function refreshHomeworkPickerDirtyStatus() {
    if (homeworkPickerHasUnsavedChanges()) setHomeworkPickerStatus('Unsaved changes. Click Save homework picker.', true);
    else setHomeworkPickerStatus('');
  }
  function renderHomeworkPicker() {
    const list = document.getElementById('homework-picker-list');
    if (!list) return;
    state.taskPicker = normaliseTaskPickerClient(state.taskPicker);
    list.innerHTML = '';
    state.taskPicker.forEach((item, index) => {
      const row = document.createElement('div');
      row.className = 'homework-picker-row';
      const label = document.createElement('label');
      const cb = document.createElement('input');
      cb.type = 'checkbox';
      cb.checked = item.enabled !== false;
      cb.addEventListener('change', () => {
        item.enabled = cb.checked;
        refreshHomeworkPickerDirtyStatus();
      });
      const text = document.createElement('span');
      text.textContent = item.label;
      label.append(cb, text);
      const order = document.createElement('div');
      order.className = 'homework-picker-order';
      const up = document.createElement('button');
      up.type = 'button'; up.textContent = '↑'; up.title = 'Move up'; up.setAttribute('aria-label', 'Move ' + item.label + ' up');
      up.disabled = index === 0;
      up.addEventListener('click', () => {
        if (index <= 0) return;
        const [moved] = state.taskPicker.splice(index, 1);
        state.taskPicker.splice(index - 1, 0, moved);
        renderHomeworkPicker();
        refreshHomeworkPickerDirtyStatus();
      });
      const down = document.createElement('button');
      down.type = 'button'; down.textContent = '↓'; down.title = 'Move down'; down.setAttribute('aria-label', 'Move ' + item.label + ' down');
      down.disabled = index === state.taskPicker.length - 1;
      down.addEventListener('click', () => {
        if (index >= state.taskPicker.length - 1) return;
        const [moved] = state.taskPicker.splice(index, 1);
        state.taskPicker.splice(index + 1, 0, moved);
        renderHomeworkPicker();
        refreshHomeworkPickerDirtyStatus();
      });
      order.append(up, down);
      row.append(label, order);
      list.appendChild(row);
    });
  }
  async function saveHomeworkPicker() {
    const btn = document.getElementById('btn-save-homework-picker');
    if (btn) btn.disabled = true;
    setHomeworkPickerStatus('Saving homework picker...');
    try {
      const res = await fetch('/api/save_task_picker', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task_picker: normaliseTaskPickerClient(state.taskPicker) })
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not save homework picker.');
      state.taskPicker = normaliseTaskPickerClient(data.task_picker);
      state.taskPickerSaved = taskPickerSnapshot(state.taskPicker);
      renderHomeworkPicker();
      setHomeworkPickerStatus('Homework picker saved', 'ok');
    } catch (err) {
      setHomeworkPickerStatus((err && err.message) || 'Could not save homework picker.', true);
    } finally {
      if (btn) btn.disabled = false;
    }
  }
  const savePickerBtn = document.getElementById('btn-save-homework-picker');
  if (savePickerBtn) savePickerBtn.addEventListener('click', saveHomeworkPicker);

  document.getElementById('btn-toggle-key').addEventListener('click', () => {
    const input = document.getElementById('f-apikey');
    const toggle = document.getElementById('btn-toggle-key');
    if (!input || !toggle) return;
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    toggle.classList.toggle('is-visible', show);
    toggle.setAttribute('aria-pressed', show ? 'true' : 'false');
    toggle.setAttribute('aria-label', show ? 'Hide API key' : 'Show API key');
    toggle.title = show ? 'Hide API key' : 'Show API key';
    input.focus();
  });
  document.getElementById('btn-clear-key').addEventListener('click', async () => {
    const provider = document.getElementById('f-provider').value || 'gemini';
    const res = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({provider,clear_key:true}) });
    const data = await res.json();
    if (data.ok) {
      state.aiConfig = data.ai_config || state.aiConfig;
      const keyInput = document.getElementById('f-apikey');
      const keyToggle = document.getElementById('btn-toggle-key');
      if (keyInput) {
        keyInput.value = '';
        keyInput.type = 'password';
        keyInput.placeholder = 'Paste your provider API key...';
      }
      if (keyToggle) {
        keyToggle.classList.remove('is-visible');
        keyToggle.setAttribute('aria-pressed', 'false');
        keyToggle.setAttribute('aria-label', 'Show API key');
        keyToggle.title = 'Show API key';
      }
      refreshApiKeyBadge(); renderModelOrder(); setSettingsToast(provider.toUpperCase() + ' key cleared');
    } else setSettingsToast(data.error || 'Could not clear key', true);
  });

  document.getElementById('btn-reset-session-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'session' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('Session usage reset');
    if (data.undo && data.undo.token) showUndoToast('Session usage reset', () => performServerUndo(data.undo.token), data.undo.seconds || 5);
  });

  document.getElementById('btn-reset-all-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'all' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('All usage statistics reset');
    if (data.undo && data.undo.token) showUndoToast('All usage statistics reset', () => performServerUndo(data.undo.token), data.undo.seconds || 5);
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      if (document.getElementById('launch-ai-overlay').classList.contains('open')) {
        cancelLaunchAnimation();
      } else {
        closeSettingsModal();
      }
    }
  });

  document.querySelectorAll('.ascii-fps-option').forEach(button => {
    button.addEventListener('click', () => {
      const value = button.dataset.asciiFps === 'off' ? 0 : button.dataset.asciiFps;
      applyAsciiFpsMode(value);
    });
  });
  async function applyCustomAsciiFps() {
    const input = document.getElementById('f-ascii-custom-fps');
    if (!input) return;
    const raw = (input.value || '').trim();
    const parsed = Number(raw);
    if (!raw || !Number.isInteger(parsed) || parsed < 1 || parsed > 360) {
      setSettingsToast('Enter a whole number from 1 to 360 for custom FPS.', true);
      if (input.reportValidity) {
        input.setCustomValidity('Enter a whole number from 1 to 360.');
        input.reportValidity();
        input.setCustomValidity('');
      }
      return;
    }
    const saved = await applyAsciiFpsMode(parsed);
    if (saved) setSettingsToast('Custom frame rate saved at ' + parsed + ' FPS.');
  }
  const customFpsApply = document.getElementById('btn-apply-custom-fps');
  if (customFpsApply) customFpsApply.addEventListener('click', applyCustomAsciiFps);
  const customFpsInput = document.getElementById('f-ascii-custom-fps');
  if (customFpsInput) {
    customFpsInput.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') { event.preventDefault(); applyCustomAsciiFps(); }
    });
    customFpsInput.addEventListener('input', () => customFpsInput.setCustomValidity(''));
  }
  const mouseReactivityInput = document.getElementById('f-ascii-mouse-reactivity');
  if (mouseReactivityInput) {
    mouseReactivityInput.addEventListener('change', () => {
      state.asciiMouseReactivity = mouseReactivityInput.checked;
      asciiEngine.setMouseReactivity(state.asciiMouseReactivity);
    });
  }

  document.getElementById('btn-save-settings').addEventListener('click', async () => {
    const tokenCap = Math.max(0, parseInt(document.getElementById('f-token-cap').value || '0', 10) || 0);
    const spendCap = Math.max(0, parseFloat(document.getElementById('f-spend-cap').value || '0') || 0);
    const capAction = document.getElementById('f-cap-action').value || 'pause';
    state.preferredBrowser = document.getElementById('f-browser').value || 'auto';
    const provider = document.getElementById('f-provider').value || 'gemini';
    const typedKey = document.getElementById('f-apikey').value.trim();
    const geminiPlan = document.getElementById('f-gemini-plan')?.value === 'paid' ? 'paid' : 'free';
    let asciiFps = normaliseAsciiFps(document.getElementById('f-ascii-fps').value);
    const customFpsRaw = (document.getElementById('f-ascii-custom-fps')?.value || '').trim();
    if (customFpsRaw) {
      const parsedCustomFps = Number(customFpsRaw);
      if (Number.isInteger(parsedCustomFps) && parsedCustomFps >= 1 && parsedCustomFps <= 360) {
        asciiFps = parsedCustomFps;
      }
    }
    setSettingsToast('Saving settings...');
    try {
      const aiRes = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ provider, api_key:typedKey, model_order:state.aiConfig.model_order,
          smart_save:document.getElementById('f-smart-save').checked, layout:(isStandaloneMobileApp() ? 'compact' : document.getElementById('f-layout').value),
          gemini_plan: geminiPlan, study_mode: Boolean(document.getElementById('f-study-mode')?.checked) }) });
      const aiData = await aiRes.json().catch(() => null);
      if (!aiRes.ok || !aiData || !aiData.ok) {
        setSettingsToast((aiData && aiData.error) || 'Could not save provider settings', true);
        return;
      }
      if (aiData.ai_config) state.aiConfig = aiData.ai_config;
      const currencyCode = (document.getElementById('f-currency')?.value || 'USD').toUpperCase();
      let currencyRate = 1;
      if (currencyCode !== 'USD') {
        currencyRate = Number(document.getElementById('f-currency-rate')?.value || '');
        if (!Number.isFinite(currencyRate) || currencyRate <= 0) {
          setSettingsToast('Enter a manual rate greater than 0 for ' + currencyCode + '.', true);
          return;
        }
      }
      const res = await fetch('/api/save_settings', { method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({ token_cap:tokenCap, spending_cap_usd:spendCap, cap_action:capAction,
          currency: currencyCode, currency_rate: currencyRate,
          preferred_browser:state.preferredBrowser,
          ascii_fps:asciiFps,
          ascii_mouse_reactivity:Boolean(document.getElementById('f-ascii-mouse-reactivity')?.checked),
          hotkeys:collectHotkeyInputs() }) });
      const data = await res.json().catch(() => null);
      if (!res.ok || !data || !data.ok) {
        setSettingsToast((data && data.error) || 'Could not save settings', true);
        return;
      }
      if (data.usage) state.usage = data.usage;
      state.asciiFps = normaliseAsciiFps(data.ascii_fps);
      state.asciiMouseReactivity = data.ascii_mouse_reactivity !== false;
      asciiEngine.setMouseReactivity(state.asciiMouseReactivity);
      asciiEngine.setFps(state.asciiFps);
      refreshAsciiFpsControls();
      if (data.hotkeys) { state.hotkeys = Object.assign(defaultHotkeys(), data.hotkeys); hydrateHotkeyInputs(); }
      renderModelOrder(); refreshApiKeyBadge(); refreshUsageUI();
      const providerInfo = (state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
      const keyInput = document.getElementById('f-apikey');
      const keyToggle = document.getElementById('btn-toggle-key');
      if (keyInput) {
        keyInput.value = '';
        keyInput.type = 'password';
        keyInput.placeholder = providerInfo.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
      }
      if (keyToggle) {
        keyToggle.classList.remove('is-visible');
        keyToggle.setAttribute('aria-pressed', 'false');
        keyToggle.setAttribute('aria-label', 'Show API key');
        keyToggle.title = 'Show API key';
      }
      if (typedKey && !(providerInfo.models || []).length) {
        setSettingsToast('API key saved. Click Verify & load models to fetch available models.');
      } else {
        setSettingsToast('Settings saved');
      }
      setToast('Settings saved');
    } catch (error) {
      setSettingsToast((error && error.message) || 'Could not save settings', true);
    }
  });

  // ---------- Hotkeys, schedules, shortcuts and bookwork export ----------
  const HOTKEY_FIELDS = [
    ['pause', 'f-hotkey-pause'],
    ['skip', 'f-hotkey-skip'],
    ['stop', 'f-hotkey-stop'],
    ['screenshot', 'f-hotkey-screenshot']
  ];
  function defaultHotkeys() { return { pause: 'alt+h', skip: 'alt+s', stop: 'ctrl+o', screenshot: 'alt+r' }; }
  let recordingHotkey = null;
  function stopHotkeyRecording(restore) {
    if (!recordingHotkey) return;
    const el = recordingHotkey;
    recordingHotkey = null;
    el.classList.remove('is-recording');
    el.removeAttribute('aria-pressed');
    if (restore) {
      const value = String(el.value || '').trim().toLowerCase();
      el.textContent = value;
    }
  }
  function hydrateHotkeyInputs() {
    const current = Object.assign(defaultHotkeys(), state.hotkeys || {});
    stopHotkeyRecording(false);
    HOTKEY_FIELDS.forEach(([key, id]) => {
      const el = document.getElementById(id);
      if (!el) return;
      const value = String(current[key] || defaultHotkeys()[key]).trim().toLowerCase();
      el.value = value;
      el.textContent = value;
      el.title = 'Click, then press a hotkey such as Shift+S. Escape cancels.';
    });
  }
  function collectHotkeyInputs() {
    const defaults = defaultHotkeys();
    const out = {};
    HOTKEY_FIELDS.forEach(([key, id]) => {
      const el = document.getElementById(id);
      const value = el ? String(el.value || '').trim().toLowerCase() : '';
      out[key] = value || defaults[key];
    });
    return out;
  }
  const HOTKEY_MODIFIER_KEYS = new Set(['Control', 'Alt', 'Shift', 'Meta', 'OS']);
  function hotkeyComboFromEvent(e) {
    const raw = String(e.key || '');
    if (HOTKEY_MODIFIER_KEYS.has(raw) || raw === 'Escape' || raw === 'Dead' || raw === 'Unidentified') return '';
    let key = '';
    if (/^[a-z0-9]$/i.test(raw)) key = raw.toLowerCase();
    else if (/^F(?:[1-9]|1[0-2])$/i.test(raw)) key = raw.toLowerCase();
    else {
      const match = /^(?:Key([A-Z])|Digit([0-9]))$/.exec(String(e.code || ''));
      if (match) key = (match[1] || match[2] || '').toLowerCase();
    }
    if (!key) return '';
    const parts = [];
    if (e.ctrlKey) parts.push('ctrl');
    if (e.altKey) parts.push('alt');
    if (e.shiftKey) parts.push('shift');
    if (e.metaKey) parts.push('windows');
    parts.push(key);
    return parts.join('+');
  }
  function startHotkeyRecording(el) {
    if (recordingHotkey === el) { stopHotkeyRecording(true); return; }
    stopHotkeyRecording(true);
    recordingHotkey = el;
    el.classList.add('is-recording');
    el.setAttribute('aria-pressed', 'true');
    el.textContent = 'Press a hotkey (Esc cancels)';
    try { el.focus(); } catch (e) {}
  }
  HOTKEY_FIELDS.forEach(([key, id]) => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('click', () => startHotkeyRecording(el));
    el.addEventListener('keydown', (e) => {
      if (recordingHotkey !== el) return;
      if (e.key === 'Escape') {
        e.preventDefault(); e.stopPropagation();
        stopHotkeyRecording(true);
        return;
      }
      if (HOTKEY_MODIFIER_KEYS.has(e.key)) {
        // Ignore pure modifier presses so Shift+S records the whole combo, never just Shift.
        e.preventDefault(); e.stopPropagation();
        const held = [];
        if (e.ctrlKey) held.push('Ctrl');
        if (e.altKey) held.push('Alt');
        if (e.shiftKey) held.push('Shift');
        if (e.metaKey) held.push('Windows');
        el.textContent = held.length ? (held.join('+') + '+...') : 'Press a hotkey (Esc cancels)';
        return;
      }
      const combo = hotkeyComboFromEvent(e);
      if (!combo) {
        e.preventDefault(); e.stopPropagation();
        return;
      }
      e.preventDefault(); e.stopPropagation();
      el.value = combo;
      el.textContent = combo;
      recordingHotkey = null;
      el.classList.remove('is-recording');
      el.removeAttribute('aria-pressed');
    });
    el.addEventListener('blur', () => {
      if (recordingHotkey === el) stopHotkeyRecording(true);
    });
  });
  hydrateHotkeyInputs();

  function setScheduleStatus(message, isError) {
    const el = document.getElementById('schedule-status');
    if (!el) return;
    el.textContent = message || '';
    if (el.classList) el.classList.toggle('is-error', Boolean(isError));
    el.style.color = isError ? '#e5484d' : '';
    if (isError && message && typeof showNotification === 'function') {
      showNotification(message, { type: 'error' });
    } else if (message && !isError && typeof showNotification === 'function') {
      const notifyType = /^(Saving|Adding|Removing|Updating)\b/i.test(String(message)) ? 'info' : 'success';
      showNotification(message, { type: notifyType });
    }
  }
  function newScheduleId() {
    return 's' + Date.now().toString(36) + Math.floor(Math.random() * 46656).toString(36);
  }
  function normaliseScheduleTimeText(value) {
    const match = String(value || '').trim().match(/^(\d{1,2}):(\d{2})$/);
    if (!match) return '';
    const hour = parseInt(match[1], 10);
    const minute = parseInt(match[2], 10);
    if (hour > 23 || minute > 59) return '';
    return String(hour).padStart(2, '0') + ':' + match[2];
  }
  function scheduleSlotConflict(candidate, ignoreIndex) {
    const time = normaliseScheduleTimeText(candidate && candidate.time);
    const days = Array.from(new Set((Array.isArray(candidate && candidate.days) ? candidate.days : [])
      .map(Number).filter(day => Number.isInteger(day) && day >= 0 && day <= 6))).sort((a, b) => a - b);
    if (!time || !days.length) return null;
    const existing = Array.isArray(state.schedules) ? state.schedules : [];
    for (let index = 0; index < existing.length; index += 1) {
      if (index === ignoreIndex) continue;
      const other = existing[index] || {};
      if (normaliseScheduleTimeText(other.time) !== time) continue;
      const otherDays = new Set((Array.isArray(other.days) ? other.days : []).map(Number));
      const sharedDays = days.filter(day => otherDays.has(day));
      if (sharedDays.length) return { time, days: sharedDays };
    }
    return null;
  }
  function scheduleDayNames(days) {
    const dayNames = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    const clean = (Array.isArray(days) ? days : []).map(Number).filter(d => d >= 0 && d <= 6).sort((a, b) => a - b);
    return clean.length ? clean.map(d => dayNames[d]).filter(Boolean).join(', ') : 'No days';
  }
  function updateScheduleEditorSummary() {
    const summary = document.getElementById('schedule-time-summary');
    if (!summary) return;
    const days = Array.from(document.querySelectorAll('.schedule-day:checked'))
      .map(el => Number(el.getAttribute('data-day')))
      .filter(d => Number.isInteger(d) && d >= 0 && d <= 6);
    const time = String((document.getElementById('schedule-time') || {}).value || '').trim();
    if (!days.length) {
      summary.textContent = 'Pick at least one day to add a scheduled run.';
    } else if (!/^\d{1,2}:\d{2}$/.test(time)) {
      summary.textContent = 'Choose a time for the scheduled run.';
    } else {
      summary.textContent = 'Runs ' + scheduleDayNames(days) + ' at ' + time + ' · saved queue starts automatically.';
    }
  }
  function renderSchedules() {
    const list = document.getElementById('schedule-list');
    if (!list) return;
    const schedules = Array.isArray(state.schedules) ? state.schedules : [];
    const count = document.getElementById('schedule-count');
    if (count) count.textContent = schedules.length
      ? (schedules.length + ' saved scheduled run' + (schedules.length === 1 ? '' : 's'))
      : 'No scheduled runs saved yet.';
    list.innerHTML = '';
    if (!schedules.length) {
      list.innerHTML = '<div class="schedule-empty">No scheduled runs yet. Choose days and a time below, then add one.</div>';
      return;
    }
    schedules.forEach((schedule, index) => {
      const row = document.createElement('div');
      row.className = 'schedule-row';
      const main = document.createElement('div');
      main.className = 'schedule-row-main';
      const timeEl = document.createElement('div');
      timeEl.className = 'schedule-row-time';
      timeEl.textContent = schedule.time || '--:--';
      const copy = document.createElement('div');
      copy.className = 'schedule-row-copy';
      const daysEl = document.createElement('div');
      daysEl.className = 'schedule-row-days';
      daysEl.textContent = scheduleDayNames(schedule.days);
      const metaEl = document.createElement('div');
      metaEl.className = 'schedule-row-meta';
      metaEl.textContent = (schedule.enabled === false ? 'Paused · ' : '') + 'Runs your saved queue';
      copy.append(daysEl, metaEl);
      main.append(timeEl, copy);
      const actions = document.createElement('div');
      actions.className = 'schedule-row-actions';
      const toggleLabel = document.createElement('label');
      toggleLabel.className = 'schedule-queue-label';
      const toggle = document.createElement('input');
      toggle.type = 'checkbox';
      toggle.checked = schedule.enabled !== false;
      toggle.addEventListener('change', () => {
        if (!Array.isArray(state.schedules) || !state.schedules[index]) return;
        state.schedules[index].enabled = toggle.checked;
        renderSchedules();
        setScheduleStatus('Unsaved changes. Click Save schedules.');
      });
      toggleLabel.append(toggle, document.createTextNode('Enabled'));
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'btn-pill btn-soft';
      remove.textContent = 'Remove';
      remove.addEventListener('click', () => {
        if (!Array.isArray(state.schedules)) return;
        const removed = state.schedules.splice(index, 1)[0];
        renderSchedules();
        setScheduleStatus('Unsaved changes. Click Save schedules.');
        if (removed) {
          showUndoToast('Schedule removed', () => {
            const conflict = scheduleSlotConflict(removed);
            if (conflict) {
              setScheduleStatus('Cannot restore: ' + scheduleDayNames(conflict.days) + ' at ' + conflict.time + ' is already scheduled.', true);
              return;
            }
            if (!Array.isArray(state.schedules)) state.schedules = [];
            state.schedules.splice(Math.min(index, state.schedules.length), 0, removed);
            renderSchedules();
            setScheduleStatus('Schedule restored. Click Save schedules.');
          }, 5);
        }
      });
      actions.append(toggleLabel, remove);
      row.append(main, actions);
      list.appendChild(row);
    });
  }
  const btnAddSchedule = document.getElementById('btn-add-schedule');
  if (btnAddSchedule) {
    btnAddSchedule.addEventListener('click', () => {
      const days = Array.from(document.querySelectorAll('.schedule-day:checked'))
        .map(el => Number(el.getAttribute('data-day')))
        .filter(d => Number.isInteger(d) && d >= 0 && d <= 6);
      const time = normaliseScheduleTimeText((document.getElementById('schedule-time') || {}).value || '');
      if (!days.length) { setScheduleStatus('Pick at least one day for the scheduled run.', true); return; }
      if (!time) { setScheduleStatus('Choose a time for the scheduled run.', true); return; }
      const conflict = scheduleSlotConflict({ days, time });
      if (conflict) {
        setScheduleStatus('That day and time is already scheduled: ' + scheduleDayNames(conflict.days) + ' at ' + conflict.time + '.', true);
        return;
      }
      if (!Array.isArray(state.schedules)) state.schedules = [];
      state.schedules.push({
        id: newScheduleId(),
        days: Array.from(new Set(days)).sort((a, b) => a - b),
        time,
        queue: true,
        enabled: true
      });
      renderSchedules();
      updateScheduleEditorSummary();
      setScheduleStatus('Added. Click Save schedules to register it with Windows.');
    });
  }
  const btnSaveSchedules = document.getElementById('btn-save-schedules');
  if (btnSaveSchedules) {
    btnSaveSchedules.addEventListener('click', async () => {
      if (btnSaveSchedules.disabled) return;
      if (Array.isArray(state.schedules)) {
        for (let index = 0; index < state.schedules.length; index += 1) {
          const conflict = scheduleSlotConflict(state.schedules[index], index);
          if (conflict) {
            const message = 'Each day and time can only be scheduled once. Remove the duplicate for '
              + scheduleDayNames(conflict.days) + ' at ' + conflict.time + '.';
            setScheduleStatus(message, true);
            setSettingsToast(message, true);
            return;
          }
        }
      }
      btnSaveSchedules.disabled = true;
      setScheduleStatus('Saving scheduled runs...');
      try {
        const res = await fetch('/api/save_schedules', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ schedules: state.schedules || [] })
        });
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || 'Could not save scheduled runs.');
        state.schedules = Array.isArray(data.schedules) ? data.schedules.slice() : (state.schedules || []);
        renderSchedules();
        const sync = data.task_sync || {};
        const message = sync.message || (sync.ok ? 'Scheduled runs saved.' : 'Scheduled runs saved, but Windows Task Scheduler could not be updated.');
        setScheduleStatus(message, sync.ok === false);
        setSettingsToast(message, sync.ok === false);
      } catch (err) {
        const message = err.message || 'Could not save scheduled runs.';
        setScheduleStatus(message, true);
        setSettingsToast(message, true);
      } finally {
        btnSaveSchedules.disabled = false;
      }
    });
  }
  document.querySelectorAll('.schedule-day').forEach(el => el.addEventListener('change', updateScheduleEditorSummary));
  const scheduleTimeInput = document.getElementById('schedule-time');
  if (scheduleTimeInput) {
    scheduleTimeInput.addEventListener('input', updateScheduleEditorSummary);
    scheduleTimeInput.addEventListener('change', updateScheduleEditorSummary);
  }
  const scheduleTimeDisplay = document.getElementById('schedule-time-display');
  const scheduleTimePanel = document.getElementById('schedule-time-panel');
  const scheduleTimeHours = document.getElementById('schedule-time-hours');
  const scheduleTimeMinutes = document.getElementById('schedule-time-minutes');
  const scheduleTimeDisplayValue = document.getElementById('schedule-time-display-value');
  const scheduleTimePanelValue = document.getElementById('schedule-time-panel-value');
  const scheduleTimeDone = document.getElementById('schedule-time-done');
  function normalizeScheduleTime(value) {
    const match = String(value || '').trim().match(/^(\d{1,2}):(\d{2})$/);
    if (!match) return { hour: '18', minute: '00' };
    const hour = Math.min(23, Math.max(0, parseInt(match[1], 10)));
    const minute = Math.min(59, Math.max(0, parseInt(match[2], 10)));
    return { hour: String(hour).padStart(2, '0'), minute: String(minute).padStart(2, '0') };
  }
  function scheduleTimeValue() {
    const parsed = normalizeScheduleTime((scheduleTimeInput || {}).value || '18:00');
    return parsed.hour + ':' + parsed.minute;
  }
  function syncScheduleTimePicker() {
    const value = scheduleTimeValue();
    if (scheduleTimeDisplayValue) scheduleTimeDisplayValue.textContent = value;
    if (scheduleTimePanelValue) scheduleTimePanelValue.textContent = value;
    document.querySelectorAll('.schedule-time-preset').forEach(btn => {
      const active = btn.getAttribute('data-schedule-preset') === value;
      btn.classList.toggle('is-selected', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    const parts = value.split(':');
    document.querySelectorAll('.schedule-time-option[data-schedule-hour]').forEach(btn => {
      const active = btn.getAttribute('data-schedule-hour') === parts[0];
      btn.classList.toggle('is-selected', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    document.querySelectorAll('.schedule-time-option[data-schedule-minute]').forEach(btn => {
      const active = btn.getAttribute('data-schedule-minute') === parts[1];
      btn.classList.toggle('is-selected', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }
  function setScheduleTimeValue(value, notify) {
    if (!scheduleTimeInput) return;
    const parsed = normalizeScheduleTime(value);
    const next = parsed.hour + ':' + parsed.minute;
    const changed = scheduleTimeInput.value !== next;
    scheduleTimeInput.value = next;
    syncScheduleTimePicker();
    if (notify && changed) {
      scheduleTimeInput.dispatchEvent(new Event('input', { bubbles: true }));
      scheduleTimeInput.dispatchEvent(new Event('change', { bubbles: true }));
    }
  }
  function closeScheduleTimePanel(returnFocus) {
    if (!scheduleTimePanel || !scheduleTimeDisplay) return;
    if (scheduleTimePanel.hidden) return;
    scheduleTimePanel.hidden = true;
    scheduleTimeDisplay.setAttribute('aria-expanded', 'false');
    if (returnFocus) { try { scheduleTimeDisplay.focus(); } catch (e) {} }
  }
  function openScheduleTimePanel() {
    if (!scheduleTimePanel || !scheduleTimeDisplay) return;
    scheduleTimePanel.hidden = false;
    scheduleTimeDisplay.setAttribute('aria-expanded', 'true');
    syncScheduleTimePicker();
  }
  function buildScheduleTimeOptions() {
    if (scheduleTimeHours) {
      scheduleTimeHours.innerHTML = '';
      for (let h = 0; h < 24; h += 1) {
        const value = String(h).padStart(2, '0');
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'schedule-time-option';
        btn.setAttribute('data-schedule-hour', value);
        btn.textContent = value;
        btn.addEventListener('click', () => {
          const current = scheduleTimeValue().split(':');
          setScheduleTimeValue(value + ':' + current[1], true);
        });
        scheduleTimeHours.appendChild(btn);
      }
    }
    if (scheduleTimeMinutes) {
      scheduleTimeMinutes.innerHTML = '';
      for (let m = 0; m < 60; m += 5) {
        const value = String(m).padStart(2, '0');
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'schedule-time-option';
        btn.setAttribute('data-schedule-minute', value);
        btn.textContent = value;
        btn.addEventListener('click', () => {
          const current = scheduleTimeValue().split(':');
          setScheduleTimeValue(current[0] + ':' + value, true);
        });
        scheduleTimeMinutes.appendChild(btn);
      }
    }
  }
  buildScheduleTimeOptions();
  if (scheduleTimeDisplay && scheduleTimePanel) {
    scheduleTimeDisplay.addEventListener('click', (event) => {
      event.stopPropagation();
      if (scheduleTimePanel.hidden) openScheduleTimePanel(); else closeScheduleTimePanel(false);
    });
    document.querySelectorAll('.schedule-time-preset').forEach(btn => {
      btn.addEventListener('click', () => setScheduleTimeValue(btn.getAttribute('data-schedule-preset') || '18:00', true));
    });
    if (scheduleTimeDone) scheduleTimeDone.addEventListener('click', () => closeScheduleTimePanel(true));
    document.addEventListener('click', (event) => {
      if (scheduleTimePanel.hidden) return;
      if (scheduleTimePanel.contains(event.target) || scheduleTimeDisplay.contains(event.target)) return;
      closeScheduleTimePanel(false);
    });
    document.addEventListener('keydown', (event) => {
      if (event.key !== 'Escape' || scheduleTimePanel.hidden) return;
      event.preventDefault();
      event.stopPropagation();
      closeScheduleTimePanel(true);
    });
  }
  syncScheduleTimePicker();
  renderSchedules();
  updateScheduleEditorSummary();

  function bindShortcutButton(id, kind) {
    const btn = document.getElementById(id);
    if (!btn) return;
    btn.addEventListener('click', async () => {
      const status = document.getElementById('shortcut-status');
      if (btn.disabled) return;
      btn.disabled = true;
      if (status) status.textContent = 'Creating shortcut...';
      try {
        const res = await fetch('/api/create_shortcut', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ kind })
        });
        const data = await res.json();
        if (!data.ok) throw new Error(data.error || 'Could not create the shortcut.');
        if (status) status.textContent = data.message || 'Shortcut created.';
        setSettingsToast(data.message || 'Shortcut created.');
      } catch (err) {
        const message = err.message || 'Could not create the shortcut.';
        if (status) status.textContent = message;
        setSettingsToast(message, true);
      } finally {
        btn.disabled = false;
      }
    });
  }
  bindShortcutButton('btn-create-desktop-shortcut', 'desktop');
  bindShortcutButton('btn-create-startmenu-shortcut', 'startmenu');

  async function exportBookwork(sessionId) {
    const sid = String(sessionId || '').trim();
    if (!sid) {
      setToast('Could not export that session\'s bookwork.', true);
      return;
    }
    try {
      const exportUrl = '/api/export_bookwork?format=txt&session=' + encodeURIComponent(sid);
      const res = await fetch(exportUrl);
      if (!res.ok) {
        let message = 'Could not export that session\'s bookwork.';
        try {
          const err = await res.json();
          if (err && err.error) message = err.error;
        } catch (parseErr) {}
        throw new Error(message);
      }
      const blob = await res.blob();
      const disposition = res.headers.get('Content-Disposition') || '';
      const match = /filename="([^"]+)"/.exec(disposition);
      const filename = match ? match[1] : 'turbosparx-bookwork-session.txt';
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      link.rel = 'noopener';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => { try { URL.revokeObjectURL(url); } catch (err) {} }, 4000);
      setToast('Bookwork .txt exported');
    } catch (err) {
      setToast(err.message || 'Could not export that session\'s bookwork.', true);
    }
  }

  document.getElementById('btn-discover-models').addEventListener('click', async () => {
    const provider = document.getElementById('f-provider').value || 'gemini';
    const api_key = document.getElementById('f-apikey').value.trim();
    const btn = document.getElementById('btn-discover-models');
    btn.disabled = true; btn.innerText = 'Checking...';
    try {
      const res = await fetch('/api/discover_models', { method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({provider,api_key}) });
      const data = await res.json();
      if (!data.ok) { setSettingsToast(data.error || 'Could not load models', true); }
      else {
        state.aiConfig = data.ai_config || state.aiConfig;
        document.getElementById('f-apikey').value = '';
        renderModelOrder(); refreshApiKeyBadge();
        setSettingsToast(`Loaded ${data.models.length} models for ${provider}. Tick the boxes to choose which models are available.`);
      }
    } catch (e) { setSettingsToast('Could not reach the provider. Check your connection and key.', true); }
    finally { btn.disabled = false; btn.innerText = 'Verify & load'; }
  });
  document.getElementById('model-search').addEventListener('input', () => renderModelOrder());
  const modelListEl = document.getElementById('model-list');
  if (modelListEl) {
    modelListEl.addEventListener('scroll', updateModelListFade, { passive: true });
    updateModelListFade();
  }
  document.getElementById('btn-open-model-settings').addEventListener('click', () => openSettingsModal());
  document.getElementById('f-provider').addEventListener('change', () => {
    const provider = document.getElementById('f-provider').value;
    const info = (state.aiConfig.providers || {})[provider] || {};
    document.getElementById('f-apikey').value = '';
    const modelSearch = document.getElementById('model-search'); if (modelSearch) modelSearch.value = '';
    state.modelSearch = '';
    document.getElementById('f-apikey').placeholder = info.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
    refreshApiKeyBadge();
    renderModelOrder();
    refreshModelsAutomatically();
  });
  document.getElementById('f-gemini-plan').addEventListener('change', async () => {
    const select = document.getElementById('f-gemini-plan');
    const plan = select.value === 'paid' ? 'paid' : 'free';
    const previous = (state.aiConfig && state.aiConfig.gemini_plan) || 'free';
    if (!state.aiConfig) state.aiConfig = { providers: {}, model_order: [], smart_save: true, layout: 'corner', gemini_plan: 'free' };
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    let order = (state.aiConfig.model_order || []).slice();
    if (plan === 'free') {
      order = order.filter(item => !(item && item.provider === 'gemini' && modelTier(item) !== 'free'));
    }
    state.aiConfig = Object.assign({}, state.aiConfig, { gemini_plan: plan, model_order: order });
    renderModelOrder();
    try {
      const res = await fetch('/api/save_ai_config', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, model_order: order, gemini_plan: plan,
          smart_save: document.getElementById('f-smart-save').checked,
          layout: document.getElementById('f-layout').value })
      });
      const data = await res.json();
      if (data.ok && data.ai_config) {
        state.aiConfig = data.ai_config;
        setSettingsToast(plan === 'paid' ? 'Gemini paid plan saved. You can now tick paid models.' : 'Gemini free plan saved. Paid models are locked.');
      } else {
        state.aiConfig = Object.assign({}, state.aiConfig, { gemini_plan: previous });
        setSettingsToast(data.error || 'Could not save Gemini plan', true);
      }
    } catch (error) {
      state.aiConfig = Object.assign({}, state.aiConfig, { gemini_plan: previous });
      setSettingsToast('Could not save Gemini plan', true);
    }
    renderModelOrder(); refreshApiKeyBadge();
  });
  document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
    button.addEventListener('click', () => {
      state.modelTierFilter = button.dataset.modelTierFilter || 'all';
      renderModelOrder();
    });
  });
  document.getElementById('btn-dashboard').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-profiles-page').addEventListener('click', () => showPage('profiles'));
  document.getElementById('btn-queue-page').addEventListener('click', () => showPage('queue'));
  document.getElementById('btn-history-page').addEventListener('click', () => showPage('history'));
  document.getElementById('btn-usage-page').addEventListener('click', () => showPage('usage'));
  ['recent-search', 'recent-from', 'recent-to'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('input', renderRecentActivity);
    el.addEventListener('change', renderRecentActivity);
  });
  ['usage-search', 'usage-from', 'usage-to'].forEach(id => {
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('input', renderUsagePage);
    el.addEventListener('change', renderUsagePage);
  });
  document.getElementById('btn-open-settings-from-usage').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-dashboard-manage-profiles').addEventListener('click', () => showPage('profiles'));

  document.getElementById('profile-search-page').addEventListener('input', renderProfilesPage);
  document.getElementById('btn-new-profile-page').addEventListener('click', () => openProfileCreate(false));
  document.getElementById('btn-create-profile').addEventListener('click', createProfileFromPage);
  const createLoginSelect = document.getElementById('new-profile-login-mode');
  if (createLoginSelect) createLoginSelect.addEventListener('change', () => {
    refreshCreateLoginModeUI();
    if (state.createTouched) {
      state.createTouched['new-profile-username'] = true;
      state.createTouched['new-profile-password'] = true;
    }
    refreshCreateValidation(true);
  });
  CREATE_PROFILE_FIELDS.forEach(field => {
    const input = document.getElementById(field.id);
    if (!input) return;
    input.addEventListener('input', () => refreshCreateValidation());
    input.addEventListener('blur', () => {
      if (!state.createTouched) state.createTouched = {};
      state.createTouched[field.id] = true;
      refreshCreateValidation();
    });
    input.addEventListener('keydown', e => {
      if (e.key === 'Enter') {
        e.preventDefault();
        if (!document.getElementById('btn-create-profile').disabled) createProfileFromPage();
        else refreshCreateValidation(true);
      }
    });
  });
  document.getElementById('f-layout').addEventListener('change', async () => {
    const layout = normalizeHudLayout(isStandaloneMobileApp() ? 'compact' : (document.getElementById('f-layout').value || 'corner'));
    if (state.aiConfig) state.aiConfig.layout = layout;
    const provider = document.getElementById('f-provider').value || 'gemini';
    try {
      const res = await fetch('/api/save_ai_config', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ provider, model_order: state.aiConfig.model_order, smart_save: document.getElementById('f-smart-save').checked, layout })
      });
      const data = await res.json();
      if (data.ok) {
        if (data.ai_config) state.aiConfig = data.ai_config;
        setSettingsToast('HUD layout updated to "' + document.getElementById('f-layout').selectedOptions[0].textContent + '". Applies to the next session.');
      } else setSettingsToast(data.error || 'Could not save HUD layout', true);
    } catch (error) {
      setSettingsToast('Could not save HUD layout', true);
    }
  });
  const mobileHudToggle = document.getElementById('f-hud-compact');
  if (mobileHudToggle) mobileHudToggle.addEventListener('change', async () => {
    if (!isStandaloneMobileApp()) return;
    const layout = mobileHudToggle.checked ? 'compact' : 'corner';
    if (state.aiConfig) state.aiConfig.layout = layout;
    const provider = document.getElementById('f-provider').value || 'gemini';
    try {
      const res = await fetch('/api/save_ai_config', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ provider, model_order: state.aiConfig.model_order, smart_save: document.getElementById('f-smart-save').checked, layout })
      });
      const data = await res.json();
      if (data.ok) {
        if (data.ai_config) state.aiConfig = data.ai_config;
        setSettingsToast(layout === 'compact' ? 'Compact HUD at the bottom of the screen.' : 'HUD layout updated.');
      } else setSettingsToast(data.error || 'Could not save HUD layout', true);
    } catch (error) {
      setSettingsToast('Could not save HUD layout', true);
    }
  });
  document.getElementById('btn-cancel-profile-create').addEventListener('click', closeProfileCreate);
  document.getElementById('btn-edit-profile-page').addEventListener('click', () => openProfileEdit(state.active_profile));
  document.getElementById('btn-open-dashboard-profile').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-delete-profile-page').addEventListener('click', async () => {
    const name = state.active_profile;
    if (!name || !state.profiles[name]) return;
    if (!window.confirm('Delete profile "' + name + '" and its saved session count?')) return;
    await deleteProfileByName(name);
  });
  document.getElementById('activity-modal-close').addEventListener('click', () => document.getElementById('activity-modal').classList.remove('open'));
  document.getElementById('activity-modal').addEventListener('click', e => { if (e.target.id === 'activity-modal') e.currentTarget.classList.remove('open'); });


  const dashSchoolSel = document.getElementById('dashboard-school-select');
  if (dashSchoolSel) dashSchoolSel.addEventListener('change', () => { state.runSchool = dashSchoolSel.value || ''; });
  document.getElementById('resume-row').addEventListener('click', () => setResumeToggle(!state.resume));
  document.getElementById('bookwork-row').addEventListener('click', () => setBookworkToggle(!state.trackBookwork));
  document.getElementById('queue-mode-row').addEventListener('click', () => setQueueMode(!state.queueEnabled, true));
  document.getElementById('queue-enable-row').addEventListener('click', () => setQueueMode(!state.queueEnabled, true));
  document.getElementById('queue-profile-select').addEventListener('change', (e) => {
    const addBtn = document.getElementById('btn-queue-add');
    if (addBtn) addBtn.disabled = Boolean(state.queueSaving) || !e.target.value;
  });
  document.getElementById('btn-queue-add').addEventListener('click', () => {
    if (state.queueSaving) return;
    const select = document.getElementById('queue-profile-select');
    const name = select ? select.value : '';
    if (!name || !state.profiles || !state.profiles[name]) {
      setQueueMessage('Choose a saved profile to add.', true);
      return;
    }
    if (!(state.queue || []).includes(name)) state.queue = (state.queue || []).concat(name);
    sanitiseQueue();
    setQueueMessage('Added "' + name + '". Save queue to keep it.');
    renderQueuePage();
    refreshDashboardValidation();
  });
  document.getElementById('btn-queue-clear').addEventListener('click', () => {
    if (state.queueSaving || !(state.queue || []).length) return;
    state.queue = [];
    state.queueEnabled = false;
    setQueueMessage('Queue cleared. Save queue to keep it.');
    renderQueuePage();
    refreshDashboardValidation();
  });
  document.getElementById('btn-queue-save').addEventListener('click', async () => {
    if (state.queueSaving) return;
    setQueueMessage('Saving queue...');
    try {
      await persistQueue();
      setQueueMessage('Queue saved');
      setToast('Queue saved');
    } catch (err) {
      setQueueMessage(err.message || 'Could not save queue.', true);
    } finally {
      renderQueuePage();
    }
  });
  document.getElementById('btn-queue-resume').addEventListener('click', () => { startSessionLaunch({ resumeQueue: true }); });
  document.getElementById('btn-queue-start-over').addEventListener('click', () => { clearQueueProgress(); });

  document.getElementById('btn-check-update').addEventListener('click', () => checkForUpdates(false));
  const openChangelogBtn = document.getElementById('btn-open-changelog');
  if (openChangelogBtn) openChangelogBtn.addEventListener('click', () => openChangelogFromSettings(state.version));
  const versionChipBtn = document.getElementById('update-version-chip');
  if (versionChipBtn) versionChipBtn.addEventListener('click', () => openChangelogFromSettings(state.version));
  document.getElementById('btn-apply-update').addEventListener('click', () => {
    if (state.update && state.update.ready) restartToInstallUpdate();
    else applyPendingUpdate();
  });
  document.getElementById('update-header-notice').addEventListener('click', () => {
    if (state.update && state.update.ready) restartToInstallUpdate();
    else applyPendingUpdate();
  });
  document.getElementById('f-auto-update').addEventListener('change', async (e) => {
    const value = Boolean(e.target.checked);
    state.autoUpdate = value;
    renderUpdateUI();
    try {
      const res = await fetch('/api/save_settings', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ auto_update: value })
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not save update preference.');
      state.autoUpdate = data.auto_update !== false;
      setSettingsToast(state.autoUpdate ? 'Automatic updates enabled' : 'Automatic updates disabled');
    } catch (err) {
      state.autoUpdate = !value;
      setSettingsToast(err.message || 'Could not save update preference.', true);
    }
    renderUpdateUI();
  });

  function cancelLaunchAnimation() {
    state.launchCancelled = true;
    document.getElementById('launch-ai-overlay').classList.remove('open');
    setToast('Launch interrupted');
  }
  document.getElementById('btn-cancel-launch').addEventListener('click', cancelLaunchAnimation);

  async function startSessionLaunch(opts = {}) {
    if (isStandaloneMobileApp() && !mobilePairingApi()?.getStatus().paired) {
      if (state.queueEnabled) {
        setToast('Pair a PC in Settings > Phone & Tablet to run a queue.', true);
        return;
      }
      if (window.TurboSparxMobileApi?.canRun) {
        if (!Object.values(state.aiConfig.providers || {}).some(p => p?.has_key) || !state.aiConfig.model_order?.length) {
          openSettingsModal('Add a provider key and load a model first', true, 'api');
          return;
        }
        if (window.confirm('After you sign in and open a task, TurboSparx will send supported question text to your configured AI provider and submit answers automatically. Answers may be wrong and API charges may apply. Continue?')) {
          window.TurboSparxMobileApi.startSession();
        }
        return;
      }
      if (!window.TurboSparxMobileApi?.openExternal('https://www.sparx.co.uk/login')) setToast('Could not open Sparx.', true);
      return;
    }
    if (!state.active_profile || !state.profiles[state.active_profile]) {
      setToast('Create or select a profile before starting a session.', true);
      showPage('profiles');
      if (!Object.keys(state.profiles || {}).length) openProfileCreate(true);
      return;
    }
    const payload = gatherPayload();
    if (state.queueEnabled) {
      const queue = (state.queue || []).filter(name => state.profiles && state.profiles[name]);
      if (!queue.length) {
        setToast('Add at least one profile to the queue before starting queue mode.', true);
        showPage('profiles');
        return;
      }
      const incomplete = queue.filter(queuedProfileIncomplete);
      if (incomplete.length) {
        setToast('Complete these queued profiles first: ' + incomplete.join(', ') + '.', true);
        showPage('profiles');
        return;
      }
    }
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    if (!hasProviderKey || !payload.model_order.length || !state.selectedModel) {
      openSettingsModal('Add a provider key and load at least one model first', true, 'api');
      setTimeout(() => document.getElementById('f-apikey').focus(), 40);
      return;
    }
    if (opts && opts.resumeQueue) {
      const resumeInfo = queueResumeState();
      if (resumeInfo.active) payload.resume_queue = true;
    }
    state.launchCancelled = false;
    document.getElementById('launch-ai-overlay').classList.add('open');
    await new Promise(r => setTimeout(r, 420));
    if (state.launchCancelled) return;

    const overlay = document.getElementById('launch-ai-overlay');
    try {
    const res = await fetch('/api/launch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!data.ok) {
      document.getElementById('launch-ai-overlay').classList.remove('open');
      setToast(data.error || 'Could not launch', true);
    } else if (data.mobile) {
      overlay.classList.remove('open');
      setToast('Opened Sparx for manual use. Pair with your computer for automatic sessions.');
    } else if (payload.queue_mode) {
      state.queueResumeHidden = true;
      renderQueueResumeBanner();
      setToast(payload.resume_queue ? 'Resuming the queue' : 'Queue launched');
    }
    } catch (error) {
      overlay.classList.remove('open');
      setToast('Could not reach TurboSparx. Check your connection and try again.', true);
    }
  }
  document.getElementById('btn-launch').addEventListener('click', () => startSessionLaunch());

  // ---------- First-time setup wizard: API key -> profile -> browser -> HUD -> finish ----------
  const SETUP_STEPS = ['provider', 'profile', 'browser', 'hud', 'done'];
  const SETUP_PIP_LABELS = ['API key', 'Profile', 'Browser', 'HUD', 'Finish'];
  const SETUP_LAYOUT_LABELS = { 'top-wide': 'Top - Long', 'side-left': 'Left sidebar', 'side-right': 'Right sidebar', 'corner': 'Corner', 'compact': 'Compact - bottom of screen' };
  const SETUP_LAYOUT_NOTES = {
    'top-wide': 'A slim bar across the top of the Sparx window.',
    'side-left': 'A full-height panel on the left edge with token activity and session info.',
    'side-right': 'A full-height panel on the right edge with token activity and session info.',
    'corner': 'A compact panel in the bottom-right corner.',
    'compact': 'A small compact HUD at the bottom of the screen. Drag it to move it.'
  };
  const SETUP_FOOT_NOTES = {
    provider: 'Keys are stored locally in encrypted form',
    profile: 'Saved only on this PC',
    browser: 'You can change this later in Settings',
    hud: 'HUD position can be changed later in Settings',
    done: 'Changes apply to your next session'
  };
  const SETUP_PROVIDERS = {
    gemini: {
      name: 'Google Gemini', short: 'Gemini', kicker: 'How to get a Gemini key',
      url: 'https://aistudio.google.com/apikey', urlLabel: 'aistudio.google.com/apikey',
      steps: [
        'Open Google AI Studio and sign in with your Google account.',
        'Click "Create API key" - the free tier is enough to start.',
        'Copy the key, paste it on the right, then press "Verify & continue".'
      ],
      note: 'Gemini is recommended because it has a free tier and understands image questions.'
    },
    openai: {
      name: 'OpenAI API', short: 'OpenAI', kicker: 'How to get an OpenAI API key',
      url: 'https://platform.openai.com/api-keys', urlLabel: 'platform.openai.com/api-keys',
      steps: [
        'Open the OpenAI Platform and sign in to your account.',
        'Go to API keys and click "Create new secret key" - it starts with sk-.',
        'Copy the key here and make sure the platform has billing credit.'
      ],
      note: 'A ChatGPT Plus or Pro subscription does not include API access. The API is billed separately on the OpenAI platform.'
    },
    deepseek: {
      name: 'DeepSeek', short: 'DeepSeek', kicker: 'How to get a DeepSeek API key',
      url: 'https://platform.deepseek.com/api_keys', urlLabel: 'platform.deepseek.com/api_keys',
      steps: [
        'Open the DeepSeek Platform and sign in to your account.',
        'Open "API keys" and click "Create new API key".',
        'Copy the key here and top up a small balance on DeepSeek first.'
      ],
      note: 'DeepSeek is text-focused and very cheap. Questions that contain images still need a vision-capable provider such as Gemini or OpenAI.'
    }
  };
  const SETUP_HUD_THEMES = {
    'bw-ascii-inverted': { name: 'Dynamic ASCII Inverted', bg: 'rgba(11,11,11,.92)', border: 'rgba(255,255,255,.22)', text: '#f5f5f5', muted: '#aaaaaa', dot: '#ffffff', accent: '#f2f2f2', track: 'rgba(255,255,255,.14)', pauseBg: 'rgba(255,255,255,.08)', pauseBorder: 'rgba(255,255,255,.3)', pauseText: '#f5f5f5', stopBg: '#f5f5f5', stopBorder: '#f5f5f5', stopText: '#0a0a0a' }
  };
  const SETUP_PROFILE_FIELDS = [
    { key: 'name', id: 'setup-profile-name', err: 'setup-err-profile-name', msg: 'Enter a profile name.' },
    { key: 'school', id: 'setup-profile-school', err: 'setup-err-profile-school', msg: 'Enter your school name.' },
    { key: 'username', id: 'setup-profile-username', err: 'setup-err-profile-username', msg: 'Enter your Sparx username.' },
    { key: 'password', id: 'setup-profile-password', err: 'setup-err-profile-password', msg: 'Enter your Sparx password.' }
  ];
  const setupState = { step: 0, provider: 'gemini', layout: 'corner', providerStatus: {}, busy: false, profileEditing: false, profileTouched: false, autoUpdate: true };
  function setupDefaultLayout() {
    return isStandaloneMobileApp() ? 'compact' : 'corner';
  }

  function setupEscape(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
  }
  function setupProfileNames() {
    return Object.keys(state.profiles || {});
  }
  function setupActiveProfileName() {
    const names = setupProfileNames();
    if (state.active_profile && state.profiles[state.active_profile]) return state.active_profile;
    return names[0] || '';
  }
  function setupCurrentProfile() {
    const names = setupProfileNames();
    const active = setupActiveProfileName();
    return { names, active, profile: active ? (state.profiles[active] || {}) : null };
  }
  function setupModelLabel() {
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const first = order[0];
    let model = '';
    if (first) {
      if (typeof first === 'string') model = first;
      else if (first.provider && first.model) model = first.provider + ':' + first.model;
      else model = first.model || first.name || '';
    }
    if (!model && state.selectedModel) model = state.selectedModel;
    const label = String(model || '').split(':').slice(-1)[0];
    if (label) return label;
    const provider = setupState.provider || 'gemini';
    return (SETUP_PROVIDERS[provider] && SETUP_PROVIDERS[provider].short) || 'AI model';
  }
  function setupProfileDirty() {
    return SETUP_PROFILE_FIELDS.some(field => {
      const input = document.getElementById(field.id);
      return Boolean(input && input.value.trim());
    });
  }

  function setupRenderPips() {
    const pips = document.getElementById('setup-pips');
    if (!pips) return;
    pips.innerHTML = SETUP_PIP_LABELS.map(label => '<span class="setup-pip"><i></i>' + label + '</span>').join('');
  }
  function setupNextLabel() {
    const key = SETUP_STEPS[setupState.step];
    if (key === 'provider') {
      const inp = document.getElementById('setup-apikey');
      return inp && inp.value.trim() ? 'Verify & continue' : 'Continue';
    }
    if (key === 'profile') {
      const forced = setupProfileNames().length === 0;
      if (forced || setupState.profileEditing || setupProfileDirty()) return 'Create profile & continue';
      return 'Continue';
    }
    if (key === 'done') return 'Finish setup';
    return 'Continue';
  }
  function setupSetBusy(busy) {
    setupState.busy = Boolean(busy);
    ['setup-next', 'setup-back', 'setup-skip', 'setup-profile-add'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.disabled = Boolean(busy);
    });
    SETUP_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) input.disabled = Boolean(busy);
    });
  }
  function setupRenderLayoutButtons() {
    if (isStandaloneMobileApp()) setupState.layout = 'compact';
    document.querySelectorAll('.setup-layout-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-layout') === (isStandaloneMobileApp() ? 'compact' : setupState.layout));
    });
  }
  function setupRenderHudGraph() {
    const graph = document.getElementById('setup-hud-graph');
    if (!graph || graph.childElementCount) return;
    const heights = [22, 40, 30, 62, 48, 82, 58, 100, 72, 90, 54, 68];
    graph.innerHTML = heights.map((h, i) => '<span' + (i === 7 ? ' class="hi"' : '') + ' style="height:' + h + '%"></span>').join('');
  }
  function setupRenderHudPreview() {
    const t = SETUP_HUD_THEMES['bw-ascii-inverted'];
    const card = document.getElementById('setup-hud-card');
    const preview = document.getElementById('setup-hud-preview');
    if (!card || !preview) return;
    const layout = normalizeHudLayout(setupState.layout || 'corner');
    preview.setAttribute('data-layout', layout);
    const caption = document.getElementById('setup-hud-caption');
    if (caption) caption.textContent = SETUP_LAYOUT_LABELS[layout] || 'Corner';
    const note = document.getElementById('setup-layout-note');
    if (note) note.textContent = SETUP_LAYOUT_NOTES[layout] || '';
    card.style.background = t.bg; card.style.borderColor = t.border; card.style.color = t.text;
    document.getElementById('setup-hud-dot').style.background = t.dot;
    document.getElementById('setup-hud-title').style.color = t.text;
    const sub = document.getElementById('setup-hud-sub');
    if (sub) { sub.style.color = t.muted; sub.textContent = setupModelLabel() + ' · 42 tokens'; }
    const bar = document.getElementById('setup-hud-bar-fill');
    bar.style.background = t.accent; bar.parentElement.style.background = t.track;
    const pause = document.getElementById('setup-hud-pause');
    pause.style.background = t.pauseBg; pause.style.borderColor = t.pauseBorder; pause.style.color = t.pauseText;
    const stop = document.getElementById('setup-hud-stop');
    stop.style.background = t.stopBg; stop.style.borderColor = t.stopBorder; stop.style.color = t.stopText;
    setupRenderHudGraph();
    const session = document.getElementById('setup-hud-session');
    if (session) {
      session.style.color = t.muted;
      const profile = setupActiveProfileName();
      const solved = profile ? getSolvedForProfile(profile) : 0;
      session.textContent = (profile || 'New profile') + ' · ' + solved + ' solved';
    }
  }
  function setupRefreshProviderSaved() {
    const provider = setupState.provider;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const note = document.getElementById('setup-key-saved');
    if (!note) return;
    if (info.has_key) {
      const count = (info.models || []).length;
      note.innerHTML = '<b>Saved</b> ' + setupEscape(info.masked || '') + (count ? ' - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded' : '') + '. Leave the field blank to keep this key.';
    } else {
      note.textContent = 'No key saved for ' + SETUP_PROVIDERS[provider].name + ' yet.';
    }
  }
  function setupSelectProvider(provider) {
    if (!SETUP_PROVIDERS[provider]) provider = 'gemini';
    setupState.provider = provider;
    document.querySelectorAll('.setup-provider-btn').forEach(btn => {
      const active = btn.getAttribute('data-setup-provider') === provider;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    const info = SETUP_PROVIDERS[provider];
    document.getElementById('setup-tutorial-kicker').textContent = info.kicker;
    const link = document.getElementById('setup-tutorial-link');
    link.textContent = info.urlLabel; link.href = info.url;
    document.getElementById('setup-tutorial-steps').innerHTML = info.steps.map(s => '<li>' + s + '</li>').join('');
    document.getElementById('setup-tutorial-note').textContent = info.note;
    document.getElementById('setup-key-label').textContent = info.name + ' API key';
    document.getElementById('setup-apikey').placeholder = 'Paste your ' + info.short + ' API key...';
    setupRefreshProviderSaved();
    if (!setupState.providerStatus[provider]) {
      setSetupKeyStatus(SETUP_KEY_NORMAL);
    }
    if (SETUP_STEPS[setupState.step] === 'provider') setupRenderChrome();
  }
  function setupRenderChrome() {
    const step = setupState.step;
    const key = SETUP_STEPS[step];
    document.querySelectorAll('#setup-pips .setup-pip').forEach((pip, idx) => {
      pip.classList.toggle('active', idx === step);
      pip.classList.toggle('done', idx < step);
    });
    const now = document.getElementById('setup-step-now'); if (now) now.textContent = String(step + 1);
    const total = document.getElementById('setup-step-total'); if (total) total.textContent = String(SETUP_STEPS.length);
    const back = document.getElementById('setup-back'); if (back) back.hidden = step === 0;
    const skip = document.getElementById('setup-skip'); if (skip) skip.hidden = key !== 'provider';
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES[key] || '';
  }

  const SETUP_KEY_NORMAL = 'Keys are stored locally in encrypted form on this Windows account.';

  function setSetupKeyStatus(text, kind) {
    const el = document.getElementById('setup-key-status');
    if (!el) return;
    const msg = text || '';
    if (!kind && msg === SETUP_KEY_NORMAL) {
      cancelFeedbackFade(el);
      if (el.dataset) delete el.dataset.tsFeedbackSig;
      el.className = 'setup-status';
      el.textContent = SETUP_KEY_NORMAL;
      return;
    }
    setFeedbackMessage(
      el,
      msg,
      'setup-status' + (kind ? ' ' + kind : ''),
      { baseClass: 'setup-status', resetText: SETUP_KEY_NORMAL, resetClass: 'setup-status' }
    );
  }

  function setupProfileMessage(text, kind) {
    const el = document.getElementById('setup-profile-message');
    if (!el) return;
    const msg = text || '';
    if (!msg) {
      cancelFeedbackFade(el);
      if (el.dataset) delete el.dataset.tsFeedbackSig;
      el.className = 'setup-status';
      el.textContent = '';
      return;
    }
    setFeedbackMessage(
      el,
      msg,
      'setup-status' + (kind ? ' ' + kind : ''),
      { baseClass: 'setup-status', resetText: '', resetClass: 'setup-status' }
    );
  }
  function setupSaveMessage(text, kind) {
    const el = document.getElementById('setup-save-message');
    if (!el) return;
    const msg = text || '';
    if (!msg) {
      cancelFeedbackFade(el);
      if (el.dataset) delete el.dataset.tsFeedbackSig;
      el.className = 'setup-status';
      el.textContent = '';
      return;
    }
    setFeedbackMessage(
      el,
      msg,
      'setup-status' + (kind ? ' ' + kind : ''),
      { baseClass: 'setup-status', resetText: '', resetClass: 'setup-status' }
    );
  }
  function setupLoginMode() {
    const sel = document.getElementById('setup-profile-login-mode');
    return normaliseLoginMode(sel ? sel.value : 'password');
  }
  function setupRefreshLoginModeUI() {
    const mode = setupLoginMode();
    ['setup-profile-username-field', 'setup-profile-password-field'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.classList.toggle('is-login-hidden', mode === 'microsoft');
    });
  }
  function setupProfileErrors() {
    const errors = {};
    const mode = setupLoginMode();
    SETUP_PROFILE_FIELDS.forEach(field => {
      if (mode === 'microsoft' && (field.key === 'username' || field.key === 'password')) return;
      const input = document.getElementById(field.id);
      const value = input ? input.value.trim() : '';
      if (!value) errors[field.key] = field.msg;
    });
    const nameInput = document.getElementById('setup-profile-name');
    const name = nameInput ? nameInput.value.trim() : '';
    if (name && setupProfileNames().some(item => item.toLowerCase() === name.toLowerCase())) {
      errors.name = 'A profile with that name already exists.';
    }
    return errors;
  }
  function setupRenderProfileErrors(errors, showAll, force = false) {
    SETUP_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      const message = errors[field.key] || '';
      const visible = Boolean(message) && (showAll || setupState.profileTouched);
      errEl.textContent = visible ? message : '';
      setFieldInvalid(input, visible, { force });
    });
  }
  function setupClearProfileFields() {
    SETUP_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) { input.value = ''; resetFieldInvalid(input); }
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = '';
    });
    const pw = document.getElementById('setup-profile-password');
    if (pw) pw.type = 'password';
    const loginSel = document.getElementById('setup-profile-login-mode');
    if (loginSel) { loginSel.value = 'password'; resetFieldInvalid(loginSel); }
    setupRefreshLoginModeUI();
    setupState.profileTouched = false;
    setupProfileMessage('');
  }
  function setupRenderProfileStep() {
    const forced = setupProfileNames().length === 0;
    const editing = forced || setupState.profileEditing;
    const title = document.getElementById('setup-profile-title');
    const lede = document.getElementById('setup-profile-lede');
    const saved = document.getElementById('setup-profile-saved');
    const form = document.getElementById('setup-profile-form');
    const add = document.getElementById('setup-profile-add');
    if (title) title.textContent = forced ? 'Create your first profile' : 'Your profile';
    if (lede) lede.textContent = forced
      ? 'Sparx needs a profile to sign in with. Required details stay on this PC.'
      : 'Your saved profile is ready. Add another profile now, or leave the form blank and continue.';
    setupRefreshLoginModeUI();
    if (saved) {
      saved.hidden = forced;
      if (!forced) {
        const current = setupCurrentProfile();
        const nameEl = document.getElementById('setup-profile-saved-name');
        const subEl = document.getElementById('setup-profile-saved-sub');
        if (nameEl) nameEl.textContent = current.active || 'Saved profile';
        const bits = [];
        if (current.profile && current.profile.school) bits.push(current.profile.school);
        if (current.profile) bits.push(profileLoginLabel(current.profile));
        if (subEl) subEl.textContent = bits.length ? bits.join(' · ') : 'Stored on this PC';
        if (add) add.hidden = editing;
      }
    }
    if (form) form.hidden = !editing;
    setupRenderProfileErrors(setupProfileErrors(), setupState.profileTouched);
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
  }
  async function setupCreateProfile() {
    const values = {};
    SETUP_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const raw = input ? input.value : '';
      values[field.key] = field.key === 'password' ? raw : raw.trim();
    });
    const firstEntry = (state.aiConfig && state.aiConfig.model_order && state.aiConfig.model_order[0]) || null;
    const firstModel = firstEntry ? (firstEntry.provider + ':' + firstEntry.model) : '';
    const loginMode = setupLoginMode();
    const payload = {
      profile_name: values.name,
      school: values.school,
      username: values.username,
      password: values.password,
      login_mode: loginMode,
      delay_sec: 2,
      model: state.selectedModel || firstModel,
      resume: false,
      track_bookwork: state.trackBookwork
    };
    setupSetBusy(true);
    setupProfileMessage('Saving profile locally...');
    try {
      const res = await fetch('/api/save_profile', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!data || !data.ok) throw new Error((data && data.error) || 'Could not create profile.');
      const fallbackProfile = { school: values.school, username: values.username, password: values.password, login_mode: loginMode, delay_sec: 2, model: payload.model, track_bookwork: Boolean(state.trackBookwork), resume: false };
      const saved = Object.assign({}, state.profiles, data.profiles || {});
      if (!saved[values.name]) saved[values.name] = fallbackProfile;
      state.profiles = saved;
      if (data.sessions) state.sessions = data.sessions;
      state.active_profile = values.name;
      state.firstRunProfileRequired = false;
      setupState.profileEditing = false;
      setupState.profileTouched = false;
      setupClearProfileFields();
      loadFormFromProfile(values.name);
      renderProfilesPage();
      refreshApiKeyBadge();
      setupSetBusy(false);
      setToast('Created profile "' + values.name + '"');
      return true;
    } catch (error) {
      setupProfileMessage((error && error.message) || 'Could not create profile.', 'err');
      setupSetBusy(false);
      return false;
    }
  }

  function setupRenderSummary() {
    const wrap = document.getElementById('setup-summary');
    if (!wrap) return;
    const layout = normalizeHudLayout(isStandaloneMobileApp() ? 'compact' : (setupState.layout || 'corner'));
    const layoutLabel = SETUP_LAYOUT_LABELS[layout] || 'Corner';
    const provider = setupState.provider || 'gemini';
    const providerInfo = SETUP_PROVIDERS[provider] || SETUP_PROVIDERS.gemini;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const models = (info.models || []).length;
    let provLine = providerInfo.name;
    let provSub = 'No key added yet - you can add one later in Settings';
    if (info.has_key) {
      provLine = providerInfo.name + ' connected';
      provSub = models ? (models + ' model' + (models === 1 ? '' : 's') + ' loaded, priority ranked automatically') : 'API key saved';
    }
    const current = setupCurrentProfile();
    let profLine = current.active || 'No profile saved';
    let profSub = 'Stored on this PC';
    if (current.profile) {
      const bits = [];
      if (current.profile.school) bits.push(current.profile.school);
      bits.push(profileLoginLabel(current.profile));
      if (bits.length) profSub = bits.join(' · ');
    }
    const browserSel = document.getElementById('setup-browser');
    const preferred = (browserSel && browserSel.selectedOptions.length)
      ? browserSel.selectedOptions[0].textContent
      : 'Automatic - Windows default (recommended)';
    const browserSub = (browserSel && browserSel.value === 'auto')
      ? 'Uses your Windows default browser'
      : 'Falls back to your Windows default browser if unavailable';
    const autoOn = setupState.autoUpdate !== false;
    const autoInput = document.getElementById('setup-auto-update');
    if (autoInput) autoInput.checked = autoOn;
    wrap.innerHTML =
      '<div class="setup-summary-row"><div class="setup-summary-k">AI provider</div><div class="setup-summary-v">' + setupEscape(provLine) + '<small>' + setupEscape(provSub) + '</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">Profile</div><div class="setup-summary-v">' + setupEscape(profLine) + '<small>' + setupEscape(profSub) + '</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">Browser</div><div class="setup-summary-v">' + setupEscape(preferred) + '<small>' + setupEscape(browserSub) + '</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">HUD position</div><div class="setup-summary-v">' + setupEscape(layoutLabel) + '<small>Question HUD placement</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">Auto update</div><div class="setup-summary-v">' + (autoOn ? 'On' : 'Off') + '<small>' + (autoOn ? 'Downloads and stages new stable releases when TurboSparx opens' : 'Only reports available updates so you can install them manually') + '</small></div></div>';
  }
  function setupGo(step) {
    const max = SETUP_STEPS.length - 1;
    setupState.step = Math.max(0, Math.min(max, Number(step) || 0));
    const key = SETUP_STEPS[setupState.step];
    document.querySelectorAll('.setup-step').forEach(el => el.classList.toggle('active', el.getAttribute('data-setup-step') === key));
    if (key === 'profile') {
      setupState.profileEditing = setupProfileNames().length === 0;
      setupState.profileTouched = false;
      setupProfileMessage('');
      setupRenderProfileStep();
    }
    if (key === 'provider') setupRefreshProviderSaved();
    if (key === 'hud') {
      setupRenderLayoutButtons();
      setupRenderHudPreview();
    }
    if (key === 'done') setupRenderSummary();
    setupRenderChrome();
    const body = document.getElementById('setup-body'); if (body) body.scrollTop = 0;
    // Focus before returning control. A delayed focus can steal fast input
    // from the next field or a password manager.
    if (key === 'provider') {
      document.getElementById('setup-apikey')?.focus({ preventScroll: true });
    }
    if (key === 'profile') {
      const form = document.getElementById('setup-profile-form');
      const target = (form && !form.hidden) ? document.getElementById('setup-profile-name') : document.getElementById('setup-profile-add');
      if (target && !target.hidden) target.focus({ preventScroll: true });
    }
  }
  function setupOpen() {
    setupState.step = 0;
    setupState.providerStatus = {};
    setupState.busy = false;
    setupState.profileEditing = false;
    setupState.profileTouched = false;
    setupState.autoUpdate = state.autoUpdate !== false;
    const savedProvider = Object.keys((state.aiConfig && state.aiConfig.providers) || {}).find(name => state.aiConfig.providers[name] && state.aiConfig.providers[name].has_key);
    setupState.provider = savedProvider || 'gemini';
    setupState.layout = normalizeHudLayout(isStandaloneMobileApp() ? 'compact' : ((state.aiConfig && state.aiConfig.layout) || 'corner'));
    if (isStandaloneMobileApp()) applyMobileHudUi();
    const keyInput = document.getElementById('setup-apikey');
    if (keyInput) { keyInput.value = ''; keyInput.type = 'password'; }
    setSetupKeyStatus(SETUP_KEY_NORMAL);
    const browserSel = document.getElementById('setup-browser');
    if (browserSel) {
      const preferred = state.preferredBrowser || 'auto';
      const hasOption = Array.from(browserSel.options).some(option => option.value === preferred);
      browserSel.value = hasOption ? preferred : 'auto';
    }
    setupClearProfileFields();
    setupSaveMessage('');
    setupRenderPips();
    setupRenderLayoutButtons();
    setupRenderHudPreview();
    setupSelectProvider(setupState.provider);
    setupSetBusy(false);
    setupGo(0);
    document.getElementById('setup-wizard').classList.add('open');
  }
  async function setupVerifyKey(advance) {
    const provider = setupState.provider;
    const keyEl = document.getElementById('setup-apikey');
    const key = (keyEl.value || '').trim();
    if (!key) {
      resetFieldInvalid(keyEl);
      if (advance) setupGo(setupState.step + 1);
      return;
    }
    resetFieldInvalid(keyEl);
    setupSetBusy(true);
    setSetupKeyStatus('Checking the key with ' + SETUP_PROVIDERS[provider].name + '...', 'pending');
    try {
      const res = await fetch('/api/discover_models', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, api_key: key })
      });
      const data = await res.json();
      if (data && data.ok) {
        if (data.ai_config) state.aiConfig = data.ai_config;
        const info = (state.aiConfig.providers || {})[provider] || {};
        const count = Array.isArray(data.models) ? data.models.length : ((info.models || []).length);
        setupState.providerStatus[provider] = { ok: true, count };
        keyEl.value = '';
        keyEl.type = 'password';
        setSetupKeyStatus('Connected - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded. Priority is ranked automatically.', 'ok');
        refreshApiKeyBadge(); renderModelOrder();
        setupSetBusy(false);
        setupRefreshProviderSaved();
        if (advance) setupGo(setupState.step + 1);
        return;
      }
      setupState.providerStatus[provider] = { ok: false, error: (data && data.error) || 'Could not verify this key.' };
      setSetupKeyStatus(setupState.providerStatus[provider].error, 'err');
      setFieldInvalid(keyEl, true, { force: true });
    } catch (e) {
      setSetupKeyStatus('Could not reach the provider. Check your connection, then try again or leave the key blank.', 'err');
      setFieldInvalid(keyEl, true, { force: true });
    }
    const note = document.getElementById('setup-foot-note');
    if (note) note.textContent = 'Fix the key, or clear the field to continue without one';
    setupSetBusy(false);
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
  }
  async function setupNext() {
    if (setupState.busy) return;
    const key = SETUP_STEPS[setupState.step];
    if (key === 'provider') {
      const typed = (document.getElementById('setup-apikey').value || '').trim();
      if (typed) { await setupVerifyKey(true); return; }
      setupGo(setupState.step + 1); return;
    }
    if (key === 'profile') {
      const names = setupProfileNames();
      const editing = !names.length || setupState.profileEditing;
      const dirty = setupProfileDirty();
      if (!editing && !dirty) { setupGo(setupState.step + 1); return; }
      setupState.profileTouched = true;
      const errors = setupProfileErrors();
      setupRenderProfileErrors(errors, true, true);
      const firstKey = Object.keys(errors)[0];
      if (firstKey) {
        setupProfileMessage('Complete all required fields to create the profile.', 'err');
        const field = SETUP_PROFILE_FIELDS.find(item => item.key === firstKey);
        const input = field ? document.getElementById(field.id) : null;
        if (input) input.focus();
        const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
        return;
      }
      const created = await setupCreateProfile();
      if (created) setupGo(setupState.step + 1);
      return;
    }
    if (key === 'done') { await setupComplete(); return; }
    setupGo(setupState.step + 1);
  }
  async function setupComplete() {
    if (setupState.busy) return;
    setupSetBusy(true);
    setupSaveMessage('Saving your setup...', 'pending');
    const provider = setupState.provider || 'gemini';
    const layout = normalizeHudLayout(isStandaloneMobileApp() ? 'compact' : (setupState.layout || 'corner'));
    const browserSel = document.getElementById('setup-browser');
    const preferred = (browserSel && browserSel.value) || 'auto';
    if (!state.aiConfig) state.aiConfig = { providers: {}, model_order: [], smart_save: true, layout: 'corner' };
    const smartSave = state.aiConfig.smart_save !== false;
    const autoUpdate = setupState.autoUpdate !== false;
    applyTheme();
    try {
      const [aiRes, settingsRes] = await Promise.all([
        fetch('/api/save_ai_config', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ provider, model_order: state.aiConfig.model_order || [], smart_save: smartSave, layout })
        }),
        fetch('/api/save_settings', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ preferred_browser: preferred, auto_update: autoUpdate })
        })
      ]);
      const aiData = await aiRes.json().catch(() => null);
      const settingsData = await settingsRes.json().catch(() => null);
      if (!aiRes.ok || !aiData || !aiData.ok) {
        throw new Error((aiData && aiData.error) || 'Could not save AI provider settings.');
      }
      if (!settingsRes.ok || !settingsData || !settingsData.ok) {
        throw new Error((settingsData && settingsData.error) || 'Could not save app settings.');
      }
      const onboardingRes = await fetch('/api/onboarding/complete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      const onboardingData = await onboardingRes.json().catch(() => null);
      if (!onboardingRes.ok || !onboardingData || !onboardingData.ok) {
        throw new Error((onboardingData && onboardingData.error) || 'Could not finish setup.');
      }
      if (aiData.ai_config) state.aiConfig = aiData.ai_config;
      state.preferredBrowser = settingsData.preferred_browser || preferred;
      state.autoUpdate = settingsData.auto_update !== false;
      state.onboardingComplete = true;
      setupSaveMessage('');
      setupSetBusy(false);
      document.getElementById('setup-wizard').classList.remove('open');
      document.body.classList.remove('onboarding-open');
      refreshApiKeyBadge(); renderModelOrder(); refreshUsageUI(); renderUpdateUI();
      setToast('Setup complete');
      enterWorkspace();
    } catch (error) {
      setupSaveMessage((error && error.message) || 'Could not save setup. Please try again.', 'err');
      setupSetBusy(false);
      const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    }
  }
  function setupSkip() {
    if (setupState.busy) return;
    if (SETUP_STEPS[setupState.step] !== 'provider') return;
    const keyEl = document.getElementById('setup-apikey');
    if (keyEl) { keyEl.value = ''; keyEl.type = 'password'; }
    setSetupKeyStatus(SETUP_KEY_NORMAL);
    setupState.providerStatus[setupState.provider] = null;
    setupGo(setupState.step + 1);
  }
  function enterWorkspace() {
    if (state.active_profile && state.profiles[state.active_profile]) {
      loadFormFromProfile(state.active_profile);
      showPage('dashboard');
    } else {
      const first = Object.keys(state.profiles || {})[0];
      if (first) {
        loadFormFromProfile(first);
        showPage('dashboard');
      } else {
        clearForm();
        showPage('profiles');
        openProfileCreate(true);
      }
    }
  }
  document.getElementById('setup-next').addEventListener('click', setupNext);
  document.getElementById('setup-back').addEventListener('click', () => { if (!setupState.busy) setupGo(setupState.step - 1); });
  document.getElementById('setup-skip').addEventListener('click', setupSkip);
  const setupAutoUpdateInput = document.getElementById('setup-auto-update');
  if (setupAutoUpdateInput) setupAutoUpdateInput.addEventListener('change', (e) => {
    setupState.autoUpdate = Boolean(e.target.checked);
    setupRenderSummary();
  });
  document.querySelectorAll('.setup-provider-btn').forEach(btn => {
    btn.addEventListener('click', () => setupSelectProvider(btn.getAttribute('data-setup-provider')));
  });
  document.querySelectorAll('.setup-layout-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      setupState.layout = normalizeHudLayout(btn.getAttribute('data-layout') || 'corner');
      setupRenderLayoutButtons(); setupRenderHudPreview();
    });
  });
  const setupProfileAddBtn = document.getElementById('setup-profile-add');
  if (setupProfileAddBtn) setupProfileAddBtn.addEventListener('click', () => {
    setupState.profileEditing = true;
    setupState.profileTouched = false;
    setupProfileMessage('');
    setupRenderProfileStep();
    document.getElementById('setup-profile-name')?.focus();
  });
  const setupLoginSelect = document.getElementById('setup-profile-login-mode');
  if (setupLoginSelect) setupLoginSelect.addEventListener('change', () => {
    setupRefreshLoginModeUI();
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    if (setupState.profileTouched) setupRenderProfileErrors(setupProfileErrors(), true);
    else resetFieldInvalid(setupLoginSelect);
  });
  SETUP_PROFILE_FIELDS.forEach(field => {
    const input = document.getElementById(field.id);
    if (!input) return;
    input.addEventListener('input', () => {
      const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
      if (setupState.profileTouched) {
        setupRenderProfileErrors(setupProfileErrors(), true);
        if (!Object.keys(setupProfileErrors()).length) setupProfileMessage('');
      } else {
        const errEl = document.getElementById(field.err);
        if (errEl) errEl.textContent = '';
        resetFieldInvalid(input);
      }
    });
    input.addEventListener('blur', () => {
      const value = input.value.trim();
      if (!value && !setupState.profileTouched) return;
      const errors = setupProfileErrors();
      const message = (errors[field.key] && (value || setupState.profileTouched)) ? errors[field.key] : '';
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = message;
      setFieldInvalid(input, Boolean(message));
    });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') { e.preventDefault(); setupNext(); }
    });
  });
  document.getElementById('setup-apikey').addEventListener('input', () => {
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const status = document.getElementById('setup-key-status');
    resetFieldInvalid(document.getElementById('setup-apikey'));
    if (status && status.classList.contains('err')) {
      setSetupKeyStatus(SETUP_KEY_NORMAL);
    }
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES.provider || '';
  });
  document.getElementById('setup-apikey').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); setupNext(); }
  });
  document.getElementById('setup-wizard').addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    const t = e.target;
    if (!t || ['BUTTON', 'A', 'INPUT', 'SELECT', 'TEXTAREA'].includes(t.tagName)) return;
    e.preventDefault(); setupNext();
  });

  // ---------- Settings: Storage tab & maintenance confirmation ----------
  const MAINT_ACTIONS = {
    'clear-cache': {
      title: 'Remove downloads and cache?',
      desc: 'TurboSparx closes, removes the items below, then reopens and downloads fresh copies. This can take a few minutes.',
      confirmLabel: 'Clear & re-download',
      items: [
        ['remove', 'Downloaded runtime, packages and browser engines'],
        ['remove', 'Browser session data, cached answers and setup logs'],
        ['keep', 'Profiles, API keys and settings'],
        ['keep', 'Usage history and preferences']
      ],
      requireText: '',
      closingKicker: 'Clearing downloads & cache',
      closingDesc: 'TurboSparx is closing and removing the downloaded files. Setup reopens automatically and downloads fresh copies. Keep this PC on while it finishes.'
    },
    'uninstall': {
      title: 'Uninstall TurboSparx?',
      desc: 'This permanently deletes the whole TurboSparx folder from this PC, including everything listed below. This cannot be undone.',
      confirmLabel: 'Uninstall TurboSparx',
      items: [
        ['remove', 'The TurboSparx app, runtime and downloads'],
        ['remove', 'Profiles, API keys, history and cached answers']
      ],
      requireText: 'UNINSTALL',
      closingKicker: 'Uninstalling TurboSparx',
      closingDesc: 'TurboSparx is closing and deleting its folder. The window closes when removal finishes.'
    }
  };
  let maintState = { kind: 'clear-cache', confirmLabel: 'Confirm', running: false };

  function formatStorageBytes(bytes) {
    let n = Number(bytes) || 0;
    if (n < 1024) return Math.round(n) + ' B';
    const units = ['KB', 'MB', 'GB', 'TB'];
    let i = -1;
    do { n /= 1024; i += 1; } while (n >= 1024 && i < units.length - 1);
    return (n >= 100 ? n.toFixed(0) : n.toFixed(1)) + ' ' + units[i];
  }
  function storageItemHtml(item) {
    return '<div class="storage-item' + (item.kept ? ' is-kept' : '') + '">' +
      '<div><div class="storage-item-label">' + item.label + '</div><div class="storage-item-detail">' + item.detail + '</div></div>' +
      '<div class="storage-item-size">' + formatStorageBytes(item.size) + '</div></div>';
  }
  async function loadStorageInfo() {
    const list = document.getElementById('storage-list');
    const kept = document.getElementById('storage-kept-list');
    const total = document.getElementById('storage-total-size');
    const clearSize = document.getElementById('clear-cache-size');
    if (list) list.innerHTML = '<div class="model-note" style="padding:12px;">Calculating sizes...</div>';
    if (kept) kept.innerHTML = '';
    if (total) total.textContent = '--';
    if (clearSize) clearSize.textContent = '~-- MB';
    try {
      const res = await fetch('/api/storage');
      const data = await res.json();
      if (!data || !data.ok || !Array.isArray(data.items)) throw new Error('Storage information is unavailable.');
      const removable = data.items.filter(item => !item.kept);
      const keptItems = data.items.filter(item => item.kept);
      const allTotal = data.items.reduce((sum, item) => sum + (Number(item && item.size) || 0), 0);
      if (total) total.textContent = formatStorageBytes(allTotal);
      if (clearSize) clearSize.textContent = '~' + Math.max(0, Math.round((Number(data.removable_total) || 0) / 1048576)) + ' MB';
      if (list) list.innerHTML = removable.length ? removable.map(storageItemHtml).join('') : '<div class="model-note" style="padding:12px;">Nothing to clear.</div>';
      if (kept) kept.innerHTML = keptItems.length ? keptItems.map(storageItemHtml).join('') : '<div class="model-note" style="padding:12px;">No saved data yet.</div>';
    } catch (e) {
      if (list) list.innerHTML = '<div class="model-note" style="padding:12px;">Storage details are unavailable right now.</div>';
    }
  }
  function openMaintenanceModal(kind) {
    const cfg = MAINT_ACTIONS[kind];
    if (!cfg) return;
    maintState = { kind, confirmLabel: cfg.confirmLabel, running: false };
    document.getElementById('maint-title').textContent = cfg.title;
    document.getElementById('maint-desc').textContent = cfg.desc;
    document.getElementById('maint-list').hidden = false;
    document.getElementById('maint-list').innerHTML = cfg.items.map(item => '<li class="' + (item[0] === 'keep' ? 'keep' : 'remove') + '">' + item[1] + '</li>').join('');
    const wrap = document.getElementById('maint-confirm-wrap');
    const input = document.getElementById('maint-confirm-input');
    wrap.hidden = !cfg.requireText;
    input.value = '';
    input.setAttribute('placeholder', cfg.requireText || '');
    document.getElementById('maint-error').textContent = '';
    const btn = document.getElementById('maint-confirm');
    btn.textContent = cfg.confirmLabel;
    btn.className = 'btn-pill ' + (kind === 'uninstall' ? 'btn-uninstall-confirm' : 'btn-solid-danger');
    btn.disabled = Boolean(cfg.requireText);
    document.getElementById('maint-actions-row').hidden = false;
    document.getElementById('maint-closing').hidden = true;
    document.getElementById('maint-modal').classList.add('open');
    setTimeout(() => { try { if (cfg.requireText) input.focus(); else btn.focus(); } catch (e) {} }, 40);
  }
  function closeMaintenanceModal() {
    if (maintState.running) return;
    document.getElementById('maint-modal').classList.remove('open');
  }
  async function runMaintenanceAction() {
    if (maintState.running) return;
    const cfg = MAINT_ACTIONS[maintState.kind];
    const input = document.getElementById('maint-confirm-input');
    if (cfg.requireText && (input.value || '').trim().toUpperCase() !== cfg.requireText) return;
    const btn = document.getElementById('maint-confirm');
    maintState.running = true;
    btn.disabled = true;
    btn.textContent = 'Working...';
    document.getElementById('maint-error').textContent = '';
    try {
      const maintPayload = maintState.kind === 'uninstall' ? { confirm: (input.value || '').trim() } : {};
      const res = await fetch(maintState.kind === 'uninstall' ? '/api/uninstall' : '/api/clear_cache', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(maintPayload)
      });
      const data = await res.json();
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'The action could not be started.');
      if (maintState.kind === 'clear-cache') {
        maintState.running = false;
        document.getElementById('maint-modal').classList.remove('open');
        const undo = data.undo || {};
        const seconds = Number(undo.seconds) > 0 ? Number(undo.seconds) : 5;
        showUndoToast('Clearing downloads & cache in ' + seconds + 's', () => performServerUndo(undo.token), seconds);
        window.setTimeout(async () => {
          try {
            const stateRes = await fetch('/api/state');
            if (!stateRes.ok) return;
            const latest = await stateRes.json();
            if (latest && latest.clear_cache && latest.clear_cache.error) {
              setToast(latest.clear_cache.error, true);
              setSettingsToast(latest.clear_cache.error, true);
            }
          } catch (e) {}
        }, (seconds + 1) * 1000);
        return;
      }
      document.getElementById('maint-actions-row').hidden = true;
      document.getElementById('maint-confirm-wrap').hidden = true;
      document.getElementById('maint-desc').textContent = '';
      document.getElementById('maint-list').innerHTML = '';
      document.getElementById('maint-list').hidden = true;
      document.getElementById('maint-error').textContent = '';
      document.getElementById('maint-closing-kicker').textContent = cfg.closingKicker;
      document.getElementById('maint-closing-desc').textContent = cfg.closingDesc;
      document.getElementById('maint-closing').hidden = false;
      document.getElementById('maint-title').textContent = maintState.kind === 'uninstall' ? 'Uninstalling TurboSparx' : 'Clearing downloads & cache';
    } catch (e) {
      maintState.running = false;
      btn.disabled = false;
      btn.textContent = cfg.confirmLabel;
      const maintErrorText = (e && e.message) ? e.message : 'Could not start this action.';
      document.getElementById('maint-error').textContent = maintErrorText;
      if (typeof showNotification === 'function') showNotification(maintErrorText, { type: 'error' });
    }
  }
  document.getElementById('tab-btn-storage').addEventListener('click', () => switchSettingsTab('storage'));
  const tabBtnPhone = document.getElementById('tab-btn-phone');
  if (tabBtnPhone) tabBtnPhone.addEventListener('click', () => switchSettingsTab('phone'));
  const generatePairingBtn = document.getElementById('btn-generate-pairing-code');
  if (generatePairingBtn) generatePairingBtn.addEventListener('click', generatePairingCode);
  const revokePairingBtn = document.getElementById('btn-revoke-pairing');
  if (revokePairingBtn) revokePairingBtn.addEventListener('click', () => revokePairingDevice(''));
  const mobilePairBtn = document.getElementById('btn-mobile-pair');
  if (mobilePairBtn) mobilePairBtn.addEventListener('click', submitMobilePairing);
  const mobileUnpairBtn = document.getElementById('btn-mobile-unpair');
  if (mobileUnpairBtn) mobileUnpairBtn.addEventListener('click', disconnectMobilePairing);
  const mobilePairCodeInput = document.getElementById('mobile-pairing-code');
  if (mobilePairCodeInput) mobilePairCodeInput.addEventListener('keydown', event => {
    if (event.key === 'Enter') { event.preventDefault(); submitMobilePairing(); }
  });
  document.getElementById('btn-refresh-storage').addEventListener('click', loadStorageInfo);
  document.getElementById('btn-clear-cache').addEventListener('click', () => openMaintenanceModal('clear-cache'));
  document.getElementById('btn-rerun-wizard').addEventListener('click', () => {
    document.getElementById('maint-modal').classList.remove('open');
    ['activity-modal', 'launch-ai-overlay'].forEach(id => {
      const el = document.getElementById(id); if (el) el.classList.remove('open');
    });
    document.body.classList.add('onboarding-open');
    setupOpen();
  });
  document.getElementById('btn-uninstall-app').addEventListener('click', () => openMaintenanceModal('uninstall'));
  document.getElementById('maint-cancel').addEventListener('click', closeMaintenanceModal);
  document.getElementById('maint-confirm').addEventListener('click', runMaintenanceAction);
  document.getElementById('maint-confirm-input').addEventListener('input', (e) => {
    const cfg = MAINT_ACTIONS[maintState.kind];
    const btn = document.getElementById('maint-confirm');
    if (btn) btn.disabled = Boolean(cfg && cfg.requireText) && (e.target.value || '').trim().toUpperCase() !== ((cfg && cfg.requireText) || '');
  });
  document.getElementById('maint-confirm-input').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); if (!document.getElementById('maint-confirm').disabled) runMaintenanceAction(); }
  });
  document.getElementById('maint-modal').addEventListener('click', (e) => { if (e.target.id === 'maint-modal') closeMaintenanceModal(); });

  let windowStateTimer = null;
  let lastWindowStateSent = '';
  async function reportWindowState() {
    const width = Math.round(Number(window.outerWidth || 0));
    const height = Math.round(Number(window.outerHeight || 0));
    if (!(width >= 100 && height >= 100)) return;
    const payload = {
      x: Math.round(Number(window.screenX || 0)),
      y: Math.round(Number(window.screenY || 0)),
      width,
      height
    };
    const key = [payload.x, payload.y, payload.width, payload.height].join(',');
    if (key === lastWindowStateSent) return;
    lastWindowStateSent = key;
    try {
      const res = await fetch('/api/window_state', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) lastWindowStateSent = '';
    } catch (err) {
      lastWindowStateSent = '';
    }
  }
  function scheduleWindowStateReport() {
    if (windowStateTimer) clearTimeout(windowStateTimer);
    windowStateTimer = setTimeout(reportWindowState, 300);
  }
  window.addEventListener('resize', scheduleWindowStateReport);
  window.addEventListener('resize', updateModelListFade);
  window.addEventListener('focus', scheduleWindowStateReport);
  window.addEventListener('pagehide', () => { reportWindowState(); });

  const HOME_PAGE_URL = 'https://x3studios.github.io/home/';
  function showHomeOpenError(message) {
    const text = String(message || 'Could not open the TurboSparx home page.');
    const settingsPage = document.getElementById('settings-page');
    const dashboardPage = document.getElementById('dashboard-page');
    if (settingsPage && settingsPage.classList.contains('active')) {
      setSettingsToast(text, true);
      return;
    }
    if (dashboardPage && dashboardPage.classList.contains('active')) {
      setToast(text, true);
      return;
    }
    let el = document.getElementById('home-open-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'home-open-toast';
      el.className = 'undo-toast home-open-toast';
      el.setAttribute('role', 'alert');
      document.body.appendChild(el);
    }
    showNotification(text, { type: 'error', elementId: 'home-open-toast', seconds: 5 });
  }
  async function openHomeWindow(event) {
    if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    try {
      const res = await fetch('/api/open_home', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) throw new Error(data.error || 'Could not open the TurboSparx home page.');
    } catch (error) {
      showHomeOpenError(error && error.message ? error.message : 'Could not open the TurboSparx home page.');
    }
  }
  const brandHomeLink = document.querySelector('a.sidebar-brand');
  if (brandHomeLink) brandHomeLink.addEventListener('click', openHomeWindow);

  function changelogHistoryList() {
    return Array.isArray(state.changelogHistory) ? state.changelogHistory : [];
  }

  function changelogEntryFor(version) {
    const wanted = String(version || '').replace(/^v/i, '').trim();
    if (!wanted) return null;
    return changelogHistoryList().find(entry => String(entry.version || '') === wanted) || null;
  }

  function renderChangelogVersionOptions(activeVersion) {
    const select = document.getElementById('changelog-version-select');
    if (!select) return;
    const active = String(activeVersion || '');
    const currentVersion = String(state.version || '');
    select.innerHTML = '';
    changelogHistoryList().forEach(entry => {
      const version = String(entry.version || '');
      if (!version) return;
      const option = document.createElement('option');
      option.value = version;
      option.textContent = 'v' + version + (version === currentVersion ? ' (current)' : '');
      if (version === active) option.selected = true;
      select.appendChild(option);
    });
    if (active && !Array.from(select.options).some(option => option.value === active)) {
      const option = document.createElement('option');
      option.value = active;
      option.textContent = 'v' + active + (active === currentVersion ? ' (current)' : '');
      select.appendChild(option);
    }
    select.value = active;
  }

  function renderChangelogEntry(entry, previous) {
    const modal = document.getElementById('changelog-modal');
    if (!modal || !entry) return;
    const version = String(entry.version || state.version || '');
    const titleEl = document.getElementById('changelog-title');
    const versionEl = document.getElementById('changelog-version');
    const notesEl = document.getElementById('changelog-notes');
    const title = entry.title || ('What\u2019s new in TurboSparx' + (version ? ' v' + version : ''));
    if (titleEl) titleEl.textContent = title;
    if (versionEl) {
      const fromLabel = (previous && previous !== version) ? 'Updated from v' + previous : '';
      versionEl.textContent = fromLabel;
      versionEl.hidden = !fromLabel;
    }
    const notes = Array.isArray(entry.notes) && entry.notes.length ? entry.notes : ['Bug fixes and improvements.'];
    if (notesEl) {
      notesEl.innerHTML = '';
      notes.forEach(note => {
        const li = document.createElement('li');
        li.textContent = String(note);
        notesEl.appendChild(li);
      });
    }
    renderChangelogVersionOptions(version);
    modal.hidden = false;
    modal.classList.add('open');
    state.changelog = Object.assign({}, state.changelog || {}, {
      show: true, seen: true, version, previous_version: previous || '', title, notes
    });
    const dismissBtn = document.getElementById('changelog-dismiss');
    setTimeout(() => { try { if (dismissBtn) dismissBtn.focus(); } catch (e) {} }, 40);
  }

  function openChangelog(changelog) {
    if (!changelog || !changelog.show) return;
    const version = String(changelog.version || state.version || '');
    const historyEntry = changelogEntryFor(version);
    const incomingNotes = Array.isArray(changelog.notes) ? changelog.notes.map(String).filter(Boolean) : [];
    renderChangelogEntry({
      version,
      title: changelog.title || (historyEntry && historyEntry.title) || ('What\u2019s new in TurboSparx' + (version ? ' v' + version : '')),
      notes: incomingNotes.length ? incomingNotes : ((historyEntry && historyEntry.notes) || ['Bug fixes and improvements.'])
    }, String(changelog.previous_version || ''));
  }

  function openChangelogFromSettings(version) {
    const wanted = String(version || state.version || '');
    const entry = changelogEntryFor(wanted) || changelogEntryFor(state.version);
    if (entry) renderChangelogEntry(entry, '');
    else renderChangelogEntry({
      version: wanted,
      title: 'What\u2019s new in TurboSparx' + (wanted ? ' v' + wanted : ''),
      notes: ['Bug fixes and improvements.']
    }, '');
  }

  async function dismissChangelog() {
    const modal = document.getElementById('changelog-modal');
    if (modal) {
      modal.classList.remove('open');
      modal.hidden = true;
    }
    state.changelog = Object.assign({}, state.changelog || {}, { show: false, seen: true });
    try {
      await fetch('/api/changelog/seen', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      });
    } catch (err) {
      // Hiding locally is enough; the marker is retried on the next launch.
    }
  }

  const changelogVersionSelect = document.getElementById('changelog-version-select');
  if (changelogVersionSelect) {
    changelogVersionSelect.addEventListener('change', () => {
      const selected = changelogEntryFor(changelogVersionSelect.value);
      if (selected) renderChangelogEntry(selected, '');
    });
  }
  document.getElementById('changelog-dismiss').addEventListener('click', dismissChangelog);
  document.getElementById('changelog-close-x').addEventListener('click', dismissChangelog);
  document.getElementById('changelog-modal').addEventListener('click', (e) => {
    if (e.target && e.target.id === 'changelog-modal') dismissChangelog();
  });
  document.addEventListener('keydown', (e) => {
    const modal = document.getElementById('changelog-modal');
    if (e.key === 'Escape' && modal && modal.classList.contains('open')) dismissChangelog();
  });

  async function init() {
    applyMobileHudUi();
    updateOfflineBanner();
    const initial = window.__initialState;
    delete window.__initialState;
    const data = (await initial) || await (await fetch('/api/state')).json();
    if (data.has_app_image) document.getElementById('brand-img').src = '/image.png';
    state.profiles = data.profiles || {};
    state.taskPicker = normaliseTaskPickerClient(data.task_picker);
    state.taskPickerSaved = taskPickerSnapshot(state.taskPicker);
    state.pendingRetry = data.pending_retry || null;
    renderHomeworkPicker();
    state.active_profile = data.active_profile || '';
    state.firstRunProfileRequired = !Object.keys(state.profiles).length;
    state.onboardingComplete = data.onboarding_complete !== false;
    state.recentActivity = data.recent_activity || [];
    state.preferredBrowser = data.preferred_browser || 'auto';
    state.sessions = data.sessions || { default: { questions_solved: 0 }, profiles: {} };
    if (data.app_name) {
      state.appName = data.app_name;
      document.title = data.app_name;
    }
    if (data.version) {
      state.version = data.version;
      const versionMeta = document.querySelector('meta[name="app-version"]');
      if (versionMeta) versionMeta.setAttribute('content', data.version);
    }
    state.queue = Array.isArray(data.queue) ? data.queue.slice() : [];
    state.queueEnabled = Boolean(data.queue_enabled) && state.queue.length > 0;
    state.queueProgress = normaliseQueueProgress(data.queue_progress);
    state.queueResumeHidden = false;
    state.queueAutoResume = Boolean(window.__TS_AUTO_RESUME_QUEUE__);
    state.hotkeys = Object.assign(defaultHotkeys(), data.hotkeys && typeof data.hotkeys === 'object' ? data.hotkeys : {});
    state.schedules = Array.isArray(data.schedules) ? data.schedules.map(item => Object.assign({}, item)) : [];
    state.autoUpdate = data.auto_update !== false;
    state.asciiFps = normaliseAsciiFps(data.ascii_fps);
    state.asciiMouseReactivity = data.ascii_mouse_reactivity !== false;
    asciiEngine.setMouseReactivity(state.asciiMouseReactivity);
    asciiEngine.setFps(state.asciiFps);
    refreshAsciiFpsControls();
    state.update = Object.assign({ checked: false, checking: false, applying: false, restarting: false, ready: false, available: false, latest_version: '', status: '', message: '', error: '' }, data.update || {});
    state.changelog = Object.assign({ show: false, seen: true, version: '', previous_version: '', title: '', notes: [] }, data.changelog || {});
    state.changelogHistory = Array.isArray(data.changelog_history) ? data.changelog_history.filter(item => item && item.version).map(item => ({
      version: String(item.version || ''),
      title: String(item.title || ''),
      notes: Array.isArray(item.notes) ? item.notes.map(String) : []
    })) : [];
    sanitiseQueue();
    hydrateHotkeyInputs();
    renderSchedules();
    renderRecentActivity();
    renderProfilesPage();
    renderQueueResumeBanner();
    renderUpdateUI();
    state.active_profile = data.active_profile || '';
    state.savedApiKey = data.api_key || '';
    state.aiConfig = data.ai_config || state.aiConfig;
    const availableProvider = (state.aiConfig.model_order && state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider)
      || Object.keys(state.aiConfig.providers || {}).find(name => state.aiConfig.providers[name] && state.aiConfig.providers[name].has_key)
      || 'gemini';
    document.getElementById('f-provider').value = availableProvider;
    if (data.key_info) state.keyInfo = data.key_info;
    if (data.usage) state.usage = data.usage;
    setBookworkToggle(data.track_bookwork !== undefined ? Boolean(data.track_bookwork) : true);
    applyTheme();
    refreshApiKeyBadge();
    renderModelOrder();
    if (Object.values(state.aiConfig.providers || {}).some(provider => provider?.has_key)) {
      refreshModelsAutomatically();
    }
    refreshUsageUI();

    document.getElementById('f-apikey').value = '';
    scheduleWindowStateReport();

    if (!state.onboardingComplete) {
      // Fresh install: run the first-time setup wizard before the profile form opens.
      document.body.classList.add('onboarding-open');
      setupOpen();
      document.documentElement.setAttribute('data-app-ready', '1');
      return;
    }
    enterWorkspace();
    if (state.changelog && state.changelog.show) openChangelog(state.changelog);
    if (state.queueAutoResume && queueResumeState().active) {
      state.queueResumeHidden = false;
      renderQueueResumeBanner();
      const resumeInfo = queueResumeState();
      const nextName = resumeInfo.queue[resumeInfo.nextIndex] || 'next profile';
      setToast('Queue continuing with ' + nextName);
      setTimeout(() => {
        if (queueResumeState().active) startSessionLaunch({ resumeQueue: true });
      }, 1600);
    }
    document.documentElement.setAttribute('data-app-ready', '1');
  }


  const supportsNativeSelectOpen = (() => {
    try {
      return Boolean(window.CSS && CSS.supports('selector(select:open)') && CSS.supports('selector(:has(*))'));
    } catch (error) {
      return false;
    }
  })();
  function initNativeSelectArrows() {
    // Modern browsers follow the real popup state with :has(select:open), so
    // the arrow turns back when the popup closes by any route, including a second click.
    if (supportsNativeSelectOpen) return;
    document.querySelectorAll('.ts-select-wrap').forEach(wrap => {
      const select = wrap.querySelector('select');
      if (!select) return;
      const setOpen = open => wrap.classList.toggle('is-open', open);
      select.addEventListener('pointerdown', () => {
        if (wrap.classList.contains('is-open')) setOpen(false);
        else setOpen(true);
      });
      select.addEventListener('keydown', event => {
        if (event.key === 'Escape' || event.key === 'Tab') setOpen(false);
        else if (event.key === 'ArrowDown' || event.key === 'ArrowUp' || event.key === 'Enter' || event.key === ' ') setOpen(true);
      });
      select.addEventListener('change', () => setOpen(false));
      select.addEventListener('blur', () => setOpen(false));
    });
    document.addEventListener('pointerdown', event => {
      document.querySelectorAll('.ts-select-wrap.is-open').forEach(wrap => {
        if (!wrap.contains(event.target)) wrap.classList.remove('is-open');
      });
    }, true);
    document.addEventListener('keydown', event => {
      if (event.key !== 'Escape') return;
      document.querySelectorAll('.ts-select-wrap.is-open').forEach(wrap => wrap.classList.remove('is-open'));
    });
  }
  document.querySelectorAll('[data-tip]').forEach(el => { el.setAttribute('aria-label', el.getAttribute('data-tip')); el.setAttribute('title', el.getAttribute('data-tip')); });
  // Poll slowly while idle. Only poll every second while an update is
  // actively downloading/staging; hidden windows back off even further.
  async function refreshUpdateStateLoop() {
    if (!document.hidden) await refreshUpdateState();
    const updateBusy = Boolean(state.update && (
      state.update.checking || state.update.applying || state.update.restarting
    ));
    window.setTimeout(refreshUpdateStateLoop, updateBusy ? 1000 : (document.hidden ? 30000 : 15000));
  }
  window.addEventListener('focus', () => { refreshUpdateState(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshUpdateState(); });
  window.__TS_AUTO_RESUME_QUEUE__ = Boolean(__AUTO_RESUME_QUEUE__);
  function initWindowControls() {
    const sendWindowAction = async (action) => {
      try {
        const res = await fetch('/api/window_control', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action })
        });
        return await res.json().catch(() => ({}));
      } catch (err) {
        return {};
      }
    };
    const minimizeBtn = document.getElementById('btn-window-minimize');
    const maximizeBtn = document.getElementById('btn-window-maximize');
    const closeBtn = document.getElementById('btn-window-close');
    if (minimizeBtn) minimizeBtn.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); sendWindowAction('minimize'); });
    if (maximizeBtn) maximizeBtn.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); sendWindowAction('maximize'); });
    if (closeBtn) closeBtn.addEventListener('click', (event) => { event.preventDefault(); event.stopPropagation(); sendWindowAction('close'); });
    const sidebar = document.querySelector('.sidebar');
    if (!sidebar) return;
    const isControl = (target) => Boolean(target && typeof target.closest === 'function' && target.closest('button, a, input, select, textarea, [role="button"]'));
    sidebar.addEventListener('mousedown', (event) => {
      if (event.button !== 0 || isControl(event.target)) return;
      event.preventDefault();
      sendWindowAction('drag');
    });
    sidebar.addEventListener('dblclick', (event) => {
      if (isControl(event.target)) return;
      event.preventDefault();
      sendWindowAction('maximize');
    });
  }
  initWindowControls();
  initNativeSelectArrows();
  init();
  window.setTimeout(refreshUpdateStateLoop, 15000);

  // Platform wording: the desktop app runs on Windows, macOS, Linux and ChromeOS.
  // Keep Windows wording for Windows; swap it at runtime on the other systems.
  const TS_UI_IS_WINDOWS = /Windows/i.test(
    (navigator.userAgentData && navigator.userAgentData.platform)
    || navigator.platform || navigator.userAgent || ''
  );
  const TS_PLATFORM_REPLACEMENTS = [
    ['Automatic - Windows default (recommended)', 'Automatic - system default (recommended)'],
    ['Windows Task Scheduler', 'your user crontab'],
    ['Windows notification', 'desktop notification'],
    ['register it with Windows.', 'register it with your user crontab.'],
    ['on this Windows account.', 'in your user account.'],
    ['Windows account', 'user account'],
    ['the Windows default, then Edge, Chrome, Brave or the built-in Chromium backup.', 'the system default, then Chrome, Chromium, Firefox, Safari or the built-in Chromium backup.'],
    ['Windows default', 'system default'],
    ['Create Start Menu shortcut', 'Create app shortcut'],
    ['Desktop or Start Menu shortcut', 'Desktop or Applications shortcut'],
  ];
  function tsLocalisePlatformText(root) {
    if (TS_UI_IS_WINDOWS || !root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const value = node.nodeValue || '';
      if (!value.includes('Windows') && !value.includes('Start Menu')) continue;
      const host = node.parentElement;
      if (host && host.closest('script,style,.schedule-foot-note')) continue;
      let next = value;
      for (const [from, to] of TS_PLATFORM_REPLACEMENTS) {
        if (next.includes(from)) next = next.split(from).join(to);
      }
      if (next !== value) node.nodeValue = next;
    }
  }
  if (!TS_UI_IS_WINDOWS) {
    tsLocalisePlatformText(document.body);
    try {
      new MutationObserver((mutations) => {
        const changed = new Set();
        for (const mutation of mutations) {
          if (mutation.type === 'characterData') {
            const parent = mutation.target.parentNode;
            if (parent) changed.add(parent);
          } else {
            mutation.addedNodes.forEach((added) => {
              if (added.nodeType === 1) changed.add(added);
              else if (added.parentNode) changed.add(added.parentNode);
            });
          }
        }
        changed.forEach(tsLocalisePlatformText);
      }).observe(document.body, { subtree: true, childList: true, characterData: true });
    } catch (err) {}
  }
</script>
</body>
</html>
"""
