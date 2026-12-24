"""Launcher workspace HTML served by the local dashboard HTTP server.

The page is a self-contained single-file UI (markup, theme CSS and vanilla JS).
``__APP_TOKEN__`` is replaced per launch with a random per-session token that the
front-end attaches as ``X-App-Token`` to every ``/api/*`` request.
"""

LAUNCHER_HTML = r"""<!DOCTYPE html>
<html lang="en" data-theme="opencode-dark">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="dark" />
<meta name="app-token" content="__APP_TOKEN__" />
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
})();
</script>
<title>TurboSparx - Study Workspace</title>
<link id="app-favicon" rel="icon" type="image/svg+xml" href="/icons/sparkles.svg" />
<style>
  :root, [data-theme="light"] {
    --bg: oklch(0.968 0.008 265);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.985 0.006 265), oklch(0.952 0.014 250));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.003 265 / 0.94); --card-border: oklch(0.20 0.02 272 / 0.07);
    --shadow: 0 22px 54px oklch(0.22 0.04 268 / 0.08); --shadow-sm: 0 8px 24px oklch(0.22 0.04 268 / 0.06);
    --text: oklch(0.20 0.025 272); --muted: oklch(0.55 0.03 272);
    --surface: oklch(0.96 0.008 265); --surface-hover: oklch(0.93 0.012 265);
    --pill-bg: oklch(0.20 0.025 272); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.945 0.012 265); --pill-soft-text: oklch(0.20 0.025 272);
    --coral: oklch(0.68 0.20 22); --indigo: oklch(0.62 0.21 275); --mint: oklch(0.77 0.16 168);
    --amber: oklch(0.78 0.16 75);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.20 22), oklch(0.62 0.21 275), oklch(0.77 0.16 168));
    --danger-bg: oklch(0.68 0.20 22 / 0.11); --danger-text: oklch(0.56 0.20 22);
    --skel-base: oklch(0.92 0.008 265); --skel-hi: oklch(0.98 0.004 265);
  }

  /* ── B&W DYNAMIC TEXTURES (LIGHT + INVERTED DARK) ── */
  [data-theme="bw-ascii"] {
    --bg: oklch(0.975 0 0);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.99 0 0), oklch(0.945 0 0));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.992 0 0 / 0.88); --card-border: oklch(0.15 0 0 / 0.12);
    --shadow: 0 22px 54px oklch(0.10 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.10 0 0 / 0.06);
    --text: oklch(0.14 0 0); --muted: oklch(0.45 0 0);
    --surface: oklch(0.945 0 0); --surface-hover: oklch(0.905 0 0);
    --pill-bg: oklch(0.14 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.935 0 0); --pill-soft-text: oklch(0.14 0 0);
    --coral: oklch(0.28 0 0); --indigo: oklch(0.18 0 0); --mint: oklch(0.40 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.14 0 0), oklch(0.45 0 0), oklch(0.22 0 0));
    --danger-bg: oklch(0.14 0 0 / 0.09); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-ascii-inverted"] {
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

  [data-theme="bw-graphite"] {
    --bg: oklch(0.948 0 0);
    --bg-grad: radial-gradient(circle at 20% 20% in oklch, oklch(0.98 0 0), oklch(0.915 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23g)' opacity='0.14'/%3E%3Ccircle cx='18' cy='24' r='1.1' fill='%23111' opacity='0.28'/%3E%3Ccircle cx='62' cy='48' r='0.9' fill='%23111' opacity='0.22'/%3E%3Ccircle cx='115' cy='18' r='1.3' fill='%23111' opacity='0.24'/%3E%3Ccircle cx='142' cy='92' r='1' fill='%23111' opacity='0.3'/%3E%3Ccircle cx='40' cy='118' r='1.2' fill='%23111' opacity='0.25'/%3E%3Ccircle cx='96' cy='135' r='0.9' fill='%23111' opacity='0.28'/%3E%3C/svg%3E");
    --bg-size: 160px 160px; --bg-anim: ts-bg-drift 32s linear infinite;
    --card: oklch(0.99 0 0 / 0.90); --card-border: oklch(0.18 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.15 0 0 / 0.09); --shadow-sm: 0 8px 22px oklch(0.15 0 0 / 0.06);
    --text: oklch(0.17 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.935 0 0); --surface-hover: oklch(0.895 0 0);
    --pill-bg: oklch(0.18 0 0); --pill-text: oklch(0.98 0 0);
    --pill-soft-bg: oklch(0.925 0 0); --pill-soft-text: oklch(0.17 0 0);
    --coral: oklch(0.34 0 0); --indigo: oklch(0.20 0 0); --mint: oklch(0.46 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.20 0 0), oklch(0.48 0 0));
    --danger-bg: oklch(0.18 0 0 / 0.09); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.89 0 0); --skel-hi: oklch(0.96 0 0);
  }
  [data-theme="bw-graphite-inverted"] {
    --bg: oklch(0.145 0 0);
    --bg-grad: radial-gradient(circle at 80% 20% in oklch, oklch(0.20 0 0), oklch(0.11 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='160'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='160' height='160' filter='url(%23g)' opacity='0.17'/%3E%3Ccircle cx='18' cy='24' r='1.1' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='62' cy='48' r='0.9' fill='%23fff' opacity='0.20'/%3E%3Ccircle cx='115' cy='18' r='1.3' fill='%23fff' opacity='0.24'/%3E%3Ccircle cx='142' cy='92' r='1' fill='%23fff' opacity='0.28'/%3E%3Ccircle cx='40' cy='118' r='1.2' fill='%23fff' opacity='0.22'/%3E%3Ccircle cx='96' cy='135' r='0.9' fill='%23fff' opacity='0.26'/%3E%3C/svg%3E");
    --bg-size: 160px 160px; --bg-anim: ts-bg-drift 32s linear infinite;
    --card: oklch(0.185 0 0 / 0.90); --card-border: oklch(0.95 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.55); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.40);
    --text: oklch(0.955 0 0); --muted: oklch(0.67 0 0);
    --surface: oklch(0.235 0 0); --surface-hover: oklch(0.285 0 0);
    --pill-bg: oklch(0.955 0 0); --pill-text: oklch(0.14 0 0);
    --pill-soft-bg: oklch(0.245 0 0); --pill-soft-text: oklch(0.955 0 0);
    --coral: oklch(0.80 0 0); --indigo: oklch(0.94 0 0); --mint: oklch(0.72 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.95 0 0), oklch(0.62 0 0));
    --danger-bg: oklch(0.95 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.24 0 0); --skel-hi: oklch(0.33 0 0);
  }

  [data-theme="bw-grainy-gradient"] {
    --bg: oklch(0.94 0 0);
    --bg-grad: radial-gradient(120% 90% at 12% 10% in oklch, oklch(0.995 0 0) 0%, oklch(0.86 0 0) 52%, oklch(0.955 0 0) 100%);
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='0.18'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 20s steps(10) infinite;
    --card: oklch(0.99 0 0 / 0.86); --card-border: oklch(0.15 0 0 / 0.10);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.09); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.06);
    --text: oklch(0.16 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.93 0 0); --surface-hover: oklch(0.89 0 0);
    --pill-bg: oklch(0.16 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.92 0 0); --pill-soft-text: oklch(0.16 0 0);
    --coral: oklch(0.32 0 0); --indigo: oklch(0.18 0 0); --mint: oklch(0.44 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.16 0 0), oklch(0.50 0 0), oklch(0.22 0 0));
    --danger-bg: oklch(0.16 0 0 / 0.10); --danger-text: oklch(0.22 0 0);
    --skel-base: oklch(0.89 0 0); --skel-hi: oklch(0.96 0 0);
  }
  [data-theme="bw-grainy-gradient-inverted"] {
    --bg: oklch(0.12 0 0);
    --bg-grad: radial-gradient(120% 90% at 88% 12% in oklch, oklch(0.28 0 0) 0%, oklch(0.11 0 0) 54%, oklch(0.19 0 0) 100%);
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)' opacity='0.20'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 20s steps(10) infinite;
    --card: oklch(0.175 0 0 / 0.86); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.23 0 0); --surface-hover: oklch(0.28 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.24 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.82 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.74 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.95 0 0), oklch(0.60 0 0), oklch(0.88 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  [data-theme="bw-contours"] {
    --bg: oklch(0.98 0 0);
    --bg-grad: linear-gradient(160deg in oklch, oklch(0.995 0 0), oklch(0.955 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180' fill='none'%3E%3Cpath d='M-20 45 C 35 15, 75 75, 130 40 C 160 22, 185 35, 200 45' stroke='%23161616' stroke-opacity='0.14' stroke-width='1.2'/%3E%3Cpath d='M-20 85 C 30 55, 85 115, 140 78 C 170 58, 190 72, 200 85' stroke='%23161616' stroke-opacity='0.11' stroke-width='1.1'/%3E%3Cpath d='M-20 128 C 28 96, 82 152, 145 118 C 172 103, 188 115, 200 128' stroke='%23161616' stroke-opacity='0.14' stroke-width='1.2'/%3E%3Cpath d='M-20 168 C 40 140, 90 186, 150 156 C 174 144, 190 155, 200 168' stroke='%23161616' stroke-opacity='0.09' stroke-width='1'/%3E%3Cellipse cx='58' cy='58' rx='26' ry='15' stroke='%23161616' stroke-opacity='0.13' stroke-width='1.1'/%3E%3Cellipse cx='138' cy='138' rx='22' ry='12' stroke='%23161616' stroke-opacity='0.12' stroke-width='1.1'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 28s linear infinite;
    --card: oklch(0.995 0 0 / 0.90); --card-border: oklch(0.15 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.05);
    --text: oklch(0.15 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.94 0 0); --surface-hover: oklch(0.90 0 0);
    --pill-bg: oklch(0.15 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.93 0 0); --pill-soft-text: oklch(0.15 0 0);
    --coral: oklch(0.30 0 0); --indigo: oklch(0.16 0 0); --mint: oklch(0.42 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.15 0 0), oklch(0.45 0 0));
    --danger-bg: oklch(0.15 0 0 / 0.09); --danger-text: oklch(0.20 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-contours-inverted"] {
    --bg: oklch(0.125 0 0);
    --bg-grad: linear-gradient(160deg in oklch, oklch(0.105 0 0), oklch(0.165 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180' viewBox='0 0 180 180' fill='none'%3E%3Cpath d='M-20 45 C 35 15, 75 75, 130 40 C 160 22, 185 35, 200 45' stroke='%23ffffff' stroke-opacity='0.16' stroke-width='1.2'/%3E%3Cpath d='M-20 85 C 30 55, 85 115, 140 78 C 170 58, 190 72, 200 85' stroke='%23ffffff' stroke-opacity='0.12' stroke-width='1.1'/%3E%3Cpath d='M-20 128 C 28 96, 82 152, 145 118 C 172 103, 188 115, 200 128' stroke='%23ffffff' stroke-opacity='0.16' stroke-width='1.2'/%3E%3Cpath d='M-20 168 C 40 140, 90 186, 150 156 C 174 144, 190 155, 200 168' stroke='%23ffffff' stroke-opacity='0.10' stroke-width='1'/%3E%3Cellipse cx='58' cy='58' rx='26' ry='15' stroke='%23ffffff' stroke-opacity='0.14' stroke-width='1.1'/%3E%3Cellipse cx='138' cy='138' rx='22' ry='12' stroke='%23ffffff' stroke-opacity='0.13' stroke-width='1.1'/%3E%3C/svg%3E");
    --bg-size: 180px 180px; --bg-anim: ts-bg-drift 28s linear infinite;
    --card: oklch(0.17 0 0 / 0.90); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.225 0 0); --surface-hover: oklch(0.275 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.235 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.76 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.64 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  [data-theme="bw-square-grid"] {
    --bg: oklch(0.98 0 0);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.992 0 0), oklch(0.952 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20'%3E%3Crect x='2' y='2' width='2.5' height='2.5' fill='%23111111' fill-opacity='0.22'/%3E%3C/svg%3E");
    --bg-size: 20px 20px; --bg-anim: ts-bg-drift 36s linear infinite;
    --card: oklch(0.995 0 0 / 0.91); --card-border: oklch(0.15 0 0 / 0.11);
    --shadow: 0 22px 54px oklch(0.14 0 0 / 0.08); --shadow-sm: 0 8px 22px oklch(0.14 0 0 / 0.05);
    --text: oklch(0.15 0 0); --muted: oklch(0.46 0 0);
    --surface: oklch(0.94 0 0); --surface-hover: oklch(0.90 0 0);
    --pill-bg: oklch(0.15 0 0); --pill-text: oklch(0.985 0 0);
    --pill-soft-bg: oklch(0.93 0 0); --pill-soft-text: oklch(0.15 0 0);
    --coral: oklch(0.30 0 0); --indigo: oklch(0.16 0 0); --mint: oklch(0.42 0 0);
    --amber: oklch(0.55 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.15 0 0), oklch(0.48 0 0));
    --danger-bg: oklch(0.15 0 0 / 0.09); --danger-text: oklch(0.20 0 0);
    --skel-base: oklch(0.90 0 0); --skel-hi: oklch(0.97 0 0);
  }
  [data-theme="bw-square-grid-inverted"] {
    --bg: oklch(0.125 0 0);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.105 0 0), oklch(0.16 0 0));
    --bg-pattern: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20'%3E%3Crect x='2' y='2' width='2.5' height='2.5' fill='%23ffffff' fill-opacity='0.22'/%3E%3C/svg%3E");
    --bg-size: 20px 20px; --bg-anim: ts-bg-drift 36s linear infinite;
    --card: oklch(0.17 0 0 / 0.91); --card-border: oklch(0.96 0 0 / 0.12);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0 0); --muted: oklch(0.68 0 0);
    --surface: oklch(0.225 0 0); --surface-hover: oklch(0.275 0 0);
    --pill-bg: oklch(0.96 0 0); --pill-text: oklch(0.13 0 0);
    --pill-soft-bg: oklch(0.235 0 0); --pill-soft-text: oklch(0.96 0 0);
    --coral: oklch(0.84 0 0); --indigo: oklch(0.95 0 0); --mint: oklch(0.76 0 0);
    --amber: oklch(0.80 0 0);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.96 0 0), oklch(0.64 0 0));
    --danger-bg: oklch(0.96 0 0 / 0.13); --danger-text: oklch(0.92 0 0);
    --skel-base: oklch(0.23 0 0); --skel-hi: oklch(0.32 0 0);
  }

  /* ── OKLCH COLOR & MINIMAL PALETTES ── */
  [data-theme="mini-dots"] {
    --bg: oklch(0.968 0.008 265);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.985 0.006 265), oklch(0.955 0.012 250));
    --bg-pattern: radial-gradient(oklch(0.20 0.025 272 / 0.10) 1.25px, transparent 1.25px);
    --bg-size: 18px 18px; --bg-anim: none;
  }
  [data-theme="mini-dots-inverted"] {
    --bg: oklch(0.14 0.018 272);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.18 0.025 268));
    --bg-pattern: radial-gradient(oklch(0.98 0 0 / 0.11) 1.25px, transparent 1.25px);
    --bg-size: 18px 18px; --bg-anim: none;
    --card: oklch(0.19 0.02 272 / 0.94); --card-border: oklch(0.98 0 0 / 0.08);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.48); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.36);
    --text: oklch(0.965 0.006 270); --muted: oklch(0.68 0.028 272);
    --surface: oklch(0.24 0.024 272); --surface-hover: oklch(0.29 0.028 272);
    --pill-bg: oklch(0.98 0 0); --pill-text: oklch(0.18 0.02 272);
    --pill-soft-bg: oklch(0.25 0.025 272); --pill-soft-text: oklch(0.965 0.006 270);
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.75 0.17 22);
    --skel-base: oklch(0.24 0.02 272); --skel-hi: oklch(0.32 0.025 272);
  }
  [data-theme="dark"] {
    --bg: oklch(0.14 0.018 272);
    --bg-grad: linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.17 0.025 268));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.19 0.02 272 / 0.94); --card-border: oklch(0.98 0 0 / 0.08);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.48); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.36);
    --text: oklch(0.965 0.006 270); --muted: oklch(0.68 0.028 272);
    --surface: oklch(0.24 0.024 272); --surface-hover: oklch(0.29 0.028 272);
    --pill-bg: oklch(0.98 0 0); --pill-text: oklch(0.18 0.02 272);
    --pill-soft-bg: oklch(0.25 0.025 272); --pill-soft-text: oklch(0.965 0.006 270);
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.75 0.17 22);
    --skel-base: oklch(0.24 0.02 272); --skel-hi: oklch(0.32 0.025 272);
  }
  [data-theme="midnight-indigo"] {
    --bg: oklch(0.15 0.045 268);
    --bg-grad: radial-gradient(circle at 20% 10% in oklch, oklch(0.23 0.08 272), oklch(0.13 0.04 266));
    --bg-pattern: radial-gradient(oklch(0.70 0.16 272 / 0.16) 1.2px, transparent 1.2px);
    --bg-size: 20px 20px; --bg-anim: none;
    --card: oklch(0.20 0.045 268 / 0.93); --card-border: oklch(0.70 0.15 272 / 0.14);
    --shadow: 0 24px 60px oklch(0.08 0.03 268 / 0.60); --shadow-sm: 0 10px 28px oklch(0.08 0.03 268 / 0.42);
    --text: oklch(0.955 0.02 268); --muted: oklch(0.69 0.055 268);
    --surface: oklch(0.255 0.055 268); --surface-hover: oklch(0.305 0.065 268);
    --pill-bg: oklch(0.62 0.21 275); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.27 0.055 268); --pill-soft-text: oklch(0.955 0.02 268);
    --coral: oklch(0.70 0.19 12); --indigo: oklch(0.69 0.18 275); --mint: oklch(0.79 0.14 180);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.69 0.18 275), oklch(0.79 0.14 180));
    --danger-bg: oklch(0.70 0.19 12 / 0.15); --danger-text: oklch(0.78 0.15 12);
    --skel-base: oklch(0.25 0.05 268); --skel-hi: oklch(0.34 0.07 268);
  }
  [data-theme="nordic-frost"] {
    --bg: oklch(0.95 0.015 245);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.975 0.010 245), oklch(0.925 0.025 235));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.004 245 / 0.94); --card-border: oklch(0.35 0.08 250 / 0.09);
    --text: oklch(0.24 0.05 248); --muted: oklch(0.54 0.04 248);
    --surface: oklch(0.95 0.014 245); --surface-hover: oklch(0.91 0.020 245);
    --pill-bg: oklch(0.35 0.085 250); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.018 245); --pill-soft-text: oklch(0.24 0.05 248);
    --coral: oklch(0.65 0.21 15); --indigo: oklch(0.62 0.18 255); --mint: oklch(0.70 0.14 182);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.62 0.18 255), oklch(0.70 0.14 182));
    --skel-base: oklch(0.91 0.015 245); --skel-hi: oklch(0.97 0.008 245);
  }
  [data-theme="matcha-cream"] {
    --bg: oklch(0.96 0.014 130);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.98 0.010 125), oklch(0.935 0.022 140));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.006 130 / 0.94); --card-border: oklch(0.30 0.055 150 / 0.09);
    --text: oklch(0.25 0.045 148); --muted: oklch(0.54 0.03 148);
    --surface: oklch(0.95 0.014 130); --surface-hover: oklch(0.915 0.018 135);
    --pill-bg: oklch(0.33 0.065 150); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.018 135); --pill-soft-text: oklch(0.25 0.045 148);
    --coral: oklch(0.70 0.18 14); --indigo: oklch(0.68 0.16 158); --mint: oklch(0.72 0.18 148);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.16 158), oklch(0.72 0.18 148));
    --skel-base: oklch(0.91 0.015 135); --skel-hi: oklch(0.97 0.008 130);
  }
  [data-theme="pitch"] {
    --bg: oklch(0.105 0 0); --bg-grad: linear-gradient(135deg, oklch(0.105 0 0), oklch(0.14 0 0));
    --bg-pattern:none; --card: oklch(0.17 0 0 / .78); --card-border: oklch(.96 0 0 / .12);
    --text:oklch(.96 0 0); --muted:oklch(.66 0 0); --surface:oklch(.15 0 0); --surface-hover:oklch(.23 0 0);
    --pill-bg:oklch(.96 0 0); --pill-text:oklch(.1 0 0); --pill-soft-bg:oklch(.24 0 0); --pill-soft-text:oklch(.96 0 0);
    --indigo:oklch(.86 0 0); --mint:oklch(.86 0 0);
  }
  [data-theme="cyber-mint"] {
    --bg: oklch(0.14 0.025 185);
    --bg-grad: radial-gradient(circle at 80% 15% in oklch, oklch(0.21 0.05 178), oklch(0.12 0.022 188));
    --bg-pattern: radial-gradient(oklch(0.78 0.16 168 / 0.14) 1.2px, transparent 1.2px);
    --bg-size: 20px 20px; --bg-anim: none;
    --card: oklch(0.19 0.028 185 / 0.93); --card-border: oklch(0.78 0.15 168 / 0.15);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.56); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.42);
    --text: oklch(0.96 0.025 178); --muted: oklch(0.68 0.045 178);
    --surface: oklch(0.24 0.032 185); --surface-hover: oklch(0.29 0.038 185);
    --pill-bg: oklch(0.78 0.16 168); --pill-text: oklch(0.16 0.03 175);
    --pill-soft-bg: oklch(0.25 0.034 185); --pill-soft-text: oklch(0.96 0.025 178);
    --coral: oklch(0.68 0.20 22); --indigo: oklch(0.78 0.13 205); --mint: oklch(0.78 0.16 168);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.78 0.16 168), oklch(0.78 0.13 205));
    --danger-bg: oklch(0.68 0.20 22 / 0.16); --danger-text: oklch(0.76 0.16 22);
    --skel-base: oklch(0.24 0.03 185); --skel-hi: oklch(0.32 0.04 180);
  }
  [data-theme="rose-quartz"] {
    --bg: oklch(0.96 0.014 350);
    --bg-grad: linear-gradient(145deg in oklch, oklch(0.98 0.010 350), oklch(0.935 0.022 338));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.995 0.006 350 / 0.94); --card-border: oklch(0.32 0.06 335 / 0.09);
    --text: oklch(0.25 0.045 338); --muted: oklch(0.55 0.04 338);
    --surface: oklch(0.95 0.016 350); --surface-hover: oklch(0.91 0.022 342);
    --pill-bg: oklch(0.30 0.068 335); --pill-text: oklch(0.99 0 0);
    --pill-soft-bg: oklch(0.93 0.02 345); --pill-soft-text: oklch(0.25 0.045 338);
    --coral: oklch(0.65 0.21 15); --indigo: oklch(0.64 0.22 308); --mint: oklch(0.70 0.15 162);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.65 0.21 15), oklch(0.64 0.22 308));
    --skel-base: oklch(0.91 0.016 345); --skel-hi: oklch(0.97 0.008 350);
  }
  [data-theme="sunset-ember"] {
    --bg: oklch(0.16 0.022 15);
    --bg-grad: radial-gradient(circle at 18% 12% in oklch, oklch(0.25 0.065 35), oklch(0.14 0.02 15));
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: oklch(0.21 0.025 15 / 0.93); --card-border: oklch(0.74 0.16 48 / 0.15);
    --shadow: 0 24px 60px oklch(0 0 0 / 0.54); --shadow-sm: 0 10px 28px oklch(0 0 0 / 0.40);
    --text: oklch(0.96 0.015 48); --muted: oklch(0.67 0.03 25);
    --surface: oklch(0.265 0.028 15); --surface-hover: oklch(0.315 0.034 15);
    --pill-bg: oklch(0.74 0.17 45); --pill-text: oklch(0.16 0.03 30);
    --pill-soft-bg: oklch(0.275 0.03 15); --pill-soft-text: oklch(0.96 0.015 48);
    --coral: oklch(0.68 0.21 16); --indigo: oklch(0.74 0.17 45); --mint: oklch(0.84 0.16 84);
    --accent-grad: linear-gradient(135deg in oklch, oklch(0.68 0.21 16), oklch(0.74 0.17 45), oklch(0.84 0.16 84));
    --danger-bg: oklch(0.68 0.21 16 / 0.16); --danger-text: oklch(0.76 0.17 16);
    --skel-base: oklch(0.26 0.025 15); --skel-hi: oklch(0.35 0.04 28);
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
  .theme-pill { border:none; background:var(--pill-bg); color:var(--pill-text); padding:9px 16px; border-radius:999px; font-size:12.5px; font-weight:600; cursor:pointer; display:flex; align-items:center; gap:7px; transition:transform .15s,opacity .15s; }
  .theme-pill:hover { opacity:.9; transform:translateY(-1px); }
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
  .switch { width:38px; height:22px; border-radius:999px; background:var(--surface-hover); position:relative; transition:background .2s; flex-shrink:0; }
  .switch.on { background:var(--mint); }
  .switch::after { content:""; position:absolute; width:16px; height:16px; border-radius:50%; background:#fff; top:3px; left:3px; transition:transform .2s; box-shadow:0 2px 5px rgba(0,0,0,.2); }
  .switch.on::after { transform:translateX(16px); }
  .footer-bar { margin-top:20px; padding-top:16px; border-top:1px solid var(--card-border); display:flex; align-items:center; justify-content:space-between; gap:12px; flex-wrap:wrap; }
  .footer-actions { display:flex; align-items:center; gap:8px; }
  .btn-launch { border:none; border-radius:999px; padding:12px 26px; background:var(--pill-bg); color:var(--pill-text); font-size:13.5px; font-weight:700; cursor:pointer; box-shadow:var(--shadow-sm); transition:transform .15s,opacity .15s; }
  .btn-launch:hover { transform:translateY(-1px); opacity:.93; }
  .toast { font-size:12px; font-weight:600; color:var(--indigo); min-height:18px; }
  .toast.err { color:var(--danger-text); }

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
  .settings-page { display:none; width:100%; max-width:1100px; flex-direction:column; gap:16px; }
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

  /* ── THEME BUTTONS WITH REAL THEME PREVIEW BACKGROUNDS ── */
  .theme-group-title { font-size:11px; font-weight:700; color:var(--muted); text-transform:uppercase; letter-spacing:.6px; margin-bottom:8px; }
  .theme-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; }
  .theme-card {
    position:relative; overflow:hidden;
    border:2px solid var(--card-border);
    border-radius:16px; padding:14px 13px; min-height:76px;
    cursor:pointer; display:flex; flex-direction:column; justify-content:space-between; gap:8px; text-align:left;
    transition:transform .14s,border-color .15s,box-shadow .15s;
  }
  .theme-card:hover { transform:translateY(-2px); box-shadow:var(--shadow-sm); }
  .theme-card.active { border-color:var(--indigo); box-shadow:0 0 0 2px var(--indigo), var(--shadow-sm); }
  .theme-card-top { display:flex; align-items:center; justify-content:space-between; width:100%; gap:8px; position:relative; z-index:1; }
  .theme-swatch-dots { display:inline-flex; align-items:center; gap:4px; padding:3px 7px; border-radius:999px; backdrop-filter:blur(6px); }
  .sw-dot { width:7px; height:7px; border-radius:50%; display:inline-block; }
  .theme-badge { font-size:9.5px; font-weight:700; padding:3px 7px; border-radius:999px; text-transform:uppercase; letter-spacing:.45px; backdrop-filter:blur(6px); }
  .theme-card-name { font-size:12.5px; font-weight:700; position:relative; z-index:1; padding:3px 8px; border-radius:8px; align-self:flex-start; backdrop-filter:blur(6px); }
  .modal-footer { display:flex; align-items:center; justify-content:space-between; gap:12px; padding-top:10px; border-top:1px solid var(--card-border); }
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
  }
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
  .sidebar-status {
    display:flex;
    align-items:center;
    gap:9px;
    margin:0 8px 13px;
    padding:11px 10px;
    border-top:1px solid var(--ui-border);
    color:#7c8691;
    font-size:10.5px;
  }
  .sidebar-status .dot { width:7px; height:7px; background:#68a184 !important; }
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
    max-width:1220px;
    margin:0 auto 29px;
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
  .page-header-actions { display:flex; align-items:center; gap:10px; flex:none; }
  .header-metric {
    display:flex;
    align-items:center;
    gap:9px;
    min-width:106px;
    padding:8px 12px;
    border:1px solid var(--ui-border);
    border-radius:8px;
    background:#fff;
    color:var(--ui-text);
  }
  .header-metric .dot { width:7px; height:7px; background:#65a184 !important; }
  .header-metric strong { display:block; font-size:11.5px; font-weight:680; font-variant-numeric:tabular-nums; }
  .header-metric small { display:block; margin-top:2px; color:#929aa4; font-size:8px; font-weight:700; letter-spacing:.75px; }
  .page-content { width:100%; max-width:1220px; margin:0 auto; }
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
  .switch { width:30px; height:17px; border-radius:99px; background:#d6dbe1; box-shadow:none; }
  .switch::after { width:13px; height:13px; top:2px; left:2px; }
  .switch.on { background:#557b69; }
  .switch.on::after { transform:translateX(13px); }
  .footer-bar {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:12px;
    margin-top:18px;
    padding-top:15px;
    border-top:1px solid #edf0f2;
  }
  .footer-actions { display:flex; align-items:center; flex-wrap:wrap; gap:7px; }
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
  .modal-footer { padding-top:13px; border-top:1px solid #e9edf0; }
  .theme-grid { grid-template-columns:repeat(3, minmax(0,1fr)); gap:8px; }
  .theme-card { border-width:1px; border-radius:8px; box-shadow:none; }
  .theme-card:hover { transform:none; box-shadow:none; }
  .theme-card.active { box-shadow:inset 0 0 0 1px var(--ui-accent); }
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
    .brand-sub, .sidebar-section-label, .sidebar-status, .sidebar-foot, .sidebar-spacer { display:none; }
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
    .page-header-actions { width:100%; justify-content:space-between; }
    #page-heading { font-size:23px; }
    .grid, .sub-grid, .form-grid { grid-template-columns:1fr; }
    .provider-row { grid-template-columns:1fr; }
    .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .theme-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .footer-bar { align-items:stretch; flex-direction:column; }
    .btn-launch { width:100%; }
    .sidebar { gap:7px; }
    .brand-title { font-size:13px; }
    .nav-btn { gap:6px; padding:0 8px; }
    .nav-btn svg { width:14px; height:14px; }
  }


  /* Full theme coverage for the flat workspace (light, dark and textured presets). */
  .app-shell { background:var(--bg-grad, var(--bg)) !important; background-image:var(--bg-pattern, none), var(--bg-grad, var(--bg)) !important; background-size:var(--bg-size, auto); }
  .sidebar, .card, .header-metric, .toggle-row, .usage-panel .usage-stat {
    background:var(--card) !important; color:var(--text) !important; border-color:var(--card-border) !important;
  }
  .main-content { color:var(--text); scrollbar-color:var(--muted) transparent; }
  .brand-title, #page-heading, .card-title, .profile-name, .model-name, .usage-val, .styles-head { color:var(--text) !important; }
  .brand-sub, .sidebar-section-label, .sidebar-foot, .page-eyebrow, #page-description,
  .header-metric small, .profile-sub, .label, .model-tag, .model-note,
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
  .footer-bar, .modal-footer, .usage-chart { border-color:var(--card-border) !important; }
  .usage-chart-bar { background:var(--indigo) !important; }
  .avatar { background:var(--pill-soft-bg) !important; color:var(--pill-soft-text) !important; }
  .switch.on { background:var(--mint) !important; }
  .theme-card { color:var(--text); }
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
  .page-content,.page-header,.dashboard-page,.usage-page,.settings-page,.profiles-page { width:100% !important; max-width:none !important; }
  .card,.settings-card,.styles-box,.session-box,.usage-panel,.usage-stat,.toggle-row,.toggle-input-row,.key-status-box,.header-metric {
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
    box-shadow:inset 3px 0 0 var(--indigo) !important; }
  .model-left { gap:10px !important; }
  .model-order-num { min-width:16px; font-size:10px !important; opacity:.7; }
  .model-name { font-size:12px !important; font-weight:700 !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; padding:2px 7px; margin-top:4px; border-radius:999px;
    background:color-mix(in srgb,var(--surface-hover) 82%,transparent); font-size:9px !important; }
  .browser-support-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin-top:9px; }
  .browser-support-option { display:flex; align-items:center; gap:8px; min-width:0; padding:10px 11px; border:1px solid var(--card-border);
    border-radius:11px; background:color-mix(in srgb,var(--card) 62%,transparent); color:var(--text); font-size:11px; cursor:pointer; }
  .browser-support-option input { accent-color:var(--indigo); width:15px; height:15px; flex:0 0 auto; }
  .browser-support-option span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  .profiles-page { display:none; flex-direction:column; gap:15px; }
  @media (max-width:820px) { .browser-support-grid { grid-template-columns:repeat(2,minmax(0,1fr)); } }
  .profiles-page.active { display:flex; }
  #recent-activity-wrap { margin:0 0 14px; min-width:0; }
  .activity-row { display:flex; gap:8px; overflow-x:auto; padding:2px 1px 8px; scrollbar-width:thin; }
  .activity-card { flex:0 0 auto; min-width:max-content; max-width:none; text-align:left; padding:9px 12px; border-radius:11px;
    border:1px solid var(--card-border); background:color-mix(in srgb,var(--card) 54%,transparent); color:var(--text);
    backdrop-filter:blur(18px); cursor:pointer; transition:transform .16s,border-color .16s; white-space:nowrap; }
  .activity-card:hover { transform:translateY(-2px); border-color:var(--indigo); }
  .activity-card span { display:block; color:var(--text); font-size:10.5px; white-space:nowrap; }
  .activity-empty { color:var(--muted); font-size:11px; padding:9px 2px; }
  .activity-modal { display:none; position:fixed; inset:0; z-index:9999; align-items:center; justify-content:center; padding:20px;
    background:rgba(0,0,0,.42); backdrop-filter:blur(12px); }
  .activity-modal.open { display:flex; }
  .activity-dialog { width:min(680px,94vw); max-height:80vh; overflow:auto; padding:22px; border-radius:18px;
    background:var(--card); color:var(--text); border:1px solid var(--card-border); box-shadow:0 24px 90px rgba(0,0,0,.25); }
  .activity-detail-list { font:11px/1.6 ui-monospace,Consolas,monospace; color:var(--muted); white-space:pre-wrap; }
  #secret-accent-modal { display:none; position:fixed; inset:0; z-index:10001; align-items:center; justify-content:center;
    padding:20px; background:rgba(0,0,0,.45); backdrop-filter:blur(12px); }
  #secret-accent-modal.open { display:flex; }
  .secret-dialog { width:min(440px,94vw); padding:20px; border-radius:18px; background:var(--card); color:var(--text);
    border:1px solid var(--card-border); box-shadow:0 24px 90px rgba(0,0,0,.32); }
  .hsv-sv { position:relative; height:170px; border-radius:12px; cursor:crosshair; touch-action:none;
    background:linear-gradient(to top,#000,transparent),linear-gradient(to right,#fff,red); overflow:hidden; }
  .hsv-cursor { position:absolute; width:14px; height:14px; border:2px solid white; border-radius:50%; box-shadow:0 1px 5px #000; transform:translate(-50%,-50%); pointer-events:none; }
  .secret-input-row { display:flex; gap:8px; align-items:center; margin-top:10px; }
  .secret-input-row input { min-width:0; flex:1; }
  .secret-actions { display:flex; justify-content:space-between; gap:8px; margin-top:14px; }
  [data-theme="pitch"] { --bg:oklch(0.105 0 0); --bg-grad:linear-gradient(135deg,oklch(0.105 0 0),oklch(0.14 0 0));
    --bg-pattern:none; --card:oklch(0.17 0 0 / .78); --card-border:oklch(.96 0 0 / .12); --text:oklch(.96 0 0);
    --muted:oklch(.66 0 0); --surface:oklch(.15 0 0); --surface-hover:oklch(.23 0 0);
    --pill-bg:oklch(.96 0 0); --pill-text:oklch(.1 0 0); --pill-soft-bg:oklch(.24 0 0); --pill-soft-text:oklch(.96 0 0);
    --indigo:oklch(.86 0 0); --mint:oklch(.86 0 0); --ui-accent:oklch(.86 0 0); }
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
  .sidebar-status { margin:0 5px 14px !important; padding:13px 10px !important; font-size:10.5px !important; }
  .sidebar-foot { margin:15px 10px 0 !important; }
  .main-content {
    padding:34px clamp(22px,3.6vw,58px) 44px !important;
    scrollbar-width:thin;
  }
  .page-header {
    max-width:1280px !important; min-height:76px !important; margin:0 auto 27px !important;
    padding:0 0 21px !important; border-bottom:1px solid var(--ts-line);
  }
  .page-eyebrow { font-size:9px !important; letter-spacing:1.55px !important; margin-bottom:8px !important; }
  #page-heading { font-size:29px !important; line-height:1.08 !important; letter-spacing:-1.1px !important; }
  #page-description { font-size:12.5px !important; margin-top:8px !important; }
  .header-metric {
    min-width:120px !important; padding:10px 14px !important; border-radius:13px !important;
    background:var(--ts-panel) !important; box-shadow:none !important;
  }
  .page-content,.page-header { max-width:1280px !important; }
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
  .dashboard-ai-provider { margin-top:5px; font-size:12px; color:var(--muted); }
  .status-chip { display:inline-flex; flex:none; padding:5px 9px; border-radius:999px; font-size:9px; font-weight:700; letter-spacing:.2px; }
  .status-chip.status-on { background:color-mix(in srgb,var(--mint) 18%,transparent); color:var(--mint); }
  .status-chip.status-off { background:color-mix(in srgb,var(--muted) 13%,transparent); color:var(--muted); }
  .dashboard-ai-model-label { margin-top:20px; font-size:9px; font-weight:750; letter-spacing:1px; color:var(--muted); }
  .dashboard-ai-model { margin-top:5px; min-height:22px; font-size:13px; font-weight:650; color:var(--text); overflow-wrap:anywhere; }
  .dashboard-ai-models { display:flex; flex-wrap:wrap; gap:6px; margin-top:11px; min-height:24px; }
  .dashboard-ai-chip { display:inline-flex; align-items:center; max-width:100%; padding:4px 9px; border:1px solid var(--ts-line); border-radius:8px; background:color-mix(in srgb,var(--surface) 55%,transparent); color:var(--muted); font-size:10px; font-weight:600; line-height:1.3; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  .dashboard-ai-chip.is-first { color:var(--text); border-color:color-mix(in srgb,var(--indigo) 45%,var(--ts-line)); background:color-mix(in srgb,var(--indigo) 10%,var(--surface)); }
  .dashboard-ai-chip.is-more { background:transparent; border-style:dashed; }
  .dashboard-ai-manage { margin-top:15px; padding:0; border:0; background:transparent; color:var(--indigo); font-size:11px; font-weight:700; cursor:pointer; }
  .dashboard-ai-manage span { margin-left:6px; transition:transform .15s; display:inline-block; }
  .dashboard-ai-manage:hover span { transform:translateX(3px); }
  .toggle-row { padding:12px 11px !important; border-radius:11px !important; }
  .footer-bar {
    margin-top:22px !important; padding-top:17px !important;
    border-top:1px solid var(--ts-line) !important;
  }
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
  .dashboard-ai-card { position:relative; overflow:hidden; }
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
  .browser-support-grid { gap:8px !important; }
  .browser-support-option { min-height:43px !important; padding:10px 12px !important; }
  .footer-bar { gap:14px !important; }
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
  .model-opt.selected { border-color:var(--indigo) !important; box-shadow:inset 3px 0 0 var(--indigo) !important; }
  .model-name { font-size:12px !important; }
  .model-tag { font-size:10px !important; }
  .model-tier { display:inline-flex !important; width:max-content; padding:2px 7px !important; margin-top:4px !important;
    border-radius:999px !important; background:var(--surface-hover) !important; color:var(--muted) !important; font-size:9px !important; }
  .model-empty { padding:15px 3px; }
  .browser-support-option { border-radius:11px !important; }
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
    .sidebar-section-label,.sidebar-status,.sidebar-foot,.sidebar-spacer { display:none !important; }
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
    .footer-bar { align-items:stretch; flex-direction:column; }
    .footer-actions { width:100%; }
    .btn-launch { width:100%; }
    .nav-btn { gap:6px !important; padding:0 8px !important; }
    .nav-btn svg { width:14px !important; height:14px !important; }
    .browser-support-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }

  /* ── OPENCODE DARK (default) ────────────────────────────────────── */
  [data-theme="opencode-dark"] {
    --bg: #161616;
    --bg-grad: linear-gradient(160deg, #1c1c1c 0%, #161616 44%, #0f0f0f 100%);
    --bg-pattern: none; --bg-size: auto; --bg-anim: none;
    --card: #1c1c1c; --card-border: #ffffff14;
    --shadow: 0 24px 60px rgba(0,0,0,.55); --shadow-sm: 0 10px 28px rgba(0,0,0,.40);
    --text: #ededed; --muted: #8a8a8a;
    --surface: #1f1f1f; --surface-hover: #242424;
    --pill-bg: #637ef8; --pill-text: #ffffff;
    --pill-soft-bg: #242424; --pill-soft-text: #ededed;
    --coral: #f17471; --indigo: #637ef8; --mint: #6bd586; --amber: #f2cf76;
    --info: #7698fd; --success: #6bd586; --warning: #f2cf76; --error: #f17471;
    --accent-grad: linear-gradient(135deg, #637ef8, #7698fd);
    --danger-bg: rgba(241,116,113,.14); --danger-text: #f17471;
    --skel-base: #1f1f1f; --skel-hi: #2a2a2a;
    --ts-line: #ffffff14;
    --ts-panel: color-mix(in srgb, #242424 78%, transparent);
    --ts-panel-strong: color-mix(in srgb, #242424 92%, transparent);
    --ts-shadow: 0 22px 60px rgba(0,0,0,.42);
  }
  [data-theme="opencode-dark"] { color-scheme: dark; }
  [data-theme="opencode-dark"] body { background-color:#161616; }
  [data-theme="opencode-dark"] ::selection { background:rgba(99,126,248,.35); color:#ffffff; }
  [data-theme="opencode-dark"] .sidebar {
    background:color-mix(in srgb, #0f0f0f 82%, transparent) !important;
    border-right-color:#ffffff14 !important;
  }
  [data-theme="opencode-dark"] .nav-btn.active { box-shadow:none !important; background:color-mix(in srgb,var(--surface-hover) 88%,var(--indigo)) !important; color:var(--text) !important; }
  [data-theme="opencode-dark"] .activity-modal { background:rgba(0,0,0,.62); }
  [data-theme="opencode-dark"] .ai-launch-backdrop { background:rgba(10,10,10,.66); }
  [data-theme="opencode-dark"] .btn-launch:hover { filter:brightness(1.08); }
  [data-theme="opencode-dark"] .sec-badge { background:#242424; color:#ededed; border:1px solid #ffffff14; }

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
  .required-mark,.optional-mark { margin-left:5px; font-size:9px; font-weight:600; letter-spacing:.15px; color:var(--muted); text-transform:none; }
  .required-mark { color:#d6a8ff; }
  .profile-create-footer { padding-top:11px; border-top:1px solid var(--ts-line); }
  .profile-create-message { min-height:16px; }
  .profile-selected-actions { display:flex; align-items:center; gap:8px; }
  .profile-current-field { display:flex; align-items:center; gap:7px; min-width:0; }
  .profile-current-field .input { min-width:0; flex:1; }
  .profile-current-field #btn-dashboard-manage-profiles { flex:none; }
  #f-profile-name[readonly] { cursor:default; opacity:.88; }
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
  .model-manager-hint { font-size:10px; color:var(--muted); white-space:nowrap; }
  .model-list { display:flex !important; flex-direction:column !important; grid-template-columns:none !important; gap:6px !important; max-height:360px !important; overflow-y:auto !important; padding:1px 4px 1px 0 !important; }
  .model-opt, .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; justify-content:flex-start !important;
    gap:11px !important; width:100%; min-height:50px !important; padding:9px 12px !important;
    border:1px solid var(--ts-line) !important; border-radius:10px !important;
    background:color-mix(in srgb,var(--card) 72%,transparent) !important;
    color:var(--text) !important; cursor:pointer; transform:none !important; text-align:left;
    transition:background .15s ease,border-color .15s ease !important;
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
  .model-opt .model-tag { display:inline-flex; align-items:center; padding:2px 7px; border-radius:6px; background:var(--surface); color:var(--muted) !important; font-size:9px !important; font-weight:650; line-height:1.35; }
  .model-opt .model-tag.tag-vision { color:color-mix(in srgb,var(--mint) 80%,var(--text)) !important; background:color-mix(in srgb,var(--mint) 12%,var(--surface)); }
  .model-opt .model-tier { display:inline-flex !important; align-items:center; width:auto !important; margin:0 !important; padding:2px 7px !important; border-radius:6px !important; font-size:9px !important; font-weight:700 !important; line-height:1.35 !important; }
  .model-opt .model-tier.tier-free { color:#6bd586 !important; background:rgba(107,213,134,.13) !important; }
  .model-opt .model-tier.tier-paid { color:#f2cf76 !important; background:rgba(242,207,118,.13) !important; }
  .model-selected-badge { display:none; align-items:center; padding:3px 8px; border-radius:6px; background:color-mix(in srgb,var(--indigo) 17%,transparent); color:var(--indigo); font-size:9px; font-weight:700; letter-spacing:.25px; white-space:nowrap; }
  .model-opt.selected .model-selected-badge { display:inline-flex; }
  .model-note.model-empty { display:flex !important; align-items:center; justify-content:center; width:100%; min-height:78px; padding:16px !important; border:1px dashed var(--ts-line); border-radius:10px; background:color-mix(in srgb,var(--surface) 35%,transparent); text-align:center; line-height:1.5; }

  @media (max-width:560px) {
    .profile-item { grid-template-columns:36px minmax(0,1fr); }
    .profile-side { display:none; }
    .profile-create-grid { grid-template-columns:1fr; }
    .profile-create-head,.profile-create-footer { align-items:flex-start; }
    .profile-selected-actions { width:100%; justify-content:flex-end; }
    .profile-selected-strip { align-items:flex-start; }
    .profile-current-field { align-items:stretch; }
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
  .input, .search-input, select, textarea, .provider-row input, .btn-pill, .btn-launch, .chip-btn, .close-btn, .browser-support-option, .tab-bar, .model-filter-row, .header-metric, .toggle-row, .activity-card, .usage-stat, .dashboard-ai-chip { border-radius:8px !important; }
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
  }
  .icon-dashboard { --icon-mask:url('/icons/layout-dashboard.svg'); --icon-color:#a6b4ff; }
  .icon-profiles { --icon-mask:url('/icons/users-round.svg'); --icon-color:#d6a8ff; }
  .icon-usage { --icon-mask:url('/icons/chart-no-axes-column-increasing.svg'); --icon-color:#83d6b0; }
  .icon-settings { --icon-mask:url('/icons/settings-2.svg'); --icon-color:#f0c77b; }
  .icon-brand { --icon-mask:url('/icons/sparkles.svg'); --icon-color:#c5a6ff; }
  .icon-activity { --icon-mask:url('/icons/layers-2.svg'); --icon-color:#83d6d1; }
  .icon-signin { --icon-mask:url('/icons/shield-check.svg'); --icon-color:#86c9ed; }
  .icon-ai { --icon-mask:url('/icons/wand-sparkles.svg'); --icon-color:#d4a0ff; }
  .icon-session { --icon-mask:url('/icons/timer.svg'); --icon-color:#8ec9ff; }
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
  #btn-new-profile-page, #btn-open-dashboard-profile, .btn-launch { display:inline-flex !important; align-items:center; justify-content:center; }
  .launch-arrow { margin-left:2px; }

  .input-wrap.has-actions > .input { padding-right:118px !important; }
  .input-wrap.has-actions > #f-password { padding-right:70px !important; }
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
  .input-action-divider { width:1px; height:14px; background:var(--ts-line); }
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
  .footer-actions { align-items:center !important; gap:10px !important; flex-wrap:wrap; }
  .profile-create-footer { align-items:center !important; gap:12px !important; }
  .profile-selected-actions { align-items:center !important; gap:9px !important; }
  .btn-launch .launch-arrow { margin-left:1px; }

  /* Inline form validation. */
  .input.invalid, select.invalid, textarea.invalid {
    border-color:var(--error, #f17471) !important;
    box-shadow:0 0 0 3px color-mix(in srgb,var(--error, #f17471) 14%,transparent) !important;
  }
  .field-error { min-height:13px; margin-top:-2px; font-size:10px; line-height:1.3; color:var(--error, #f17471); }
  .validation-hint { flex:1 1 180px; min-width:0; font-size:11px; line-height:1.4; color:var(--muted); text-align:right; }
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
  .dashboard-page .profile-current-field .input { min-width:0; }
  .profile-list .profile-item .profile-active-badge { display:inline-flex; background:var(--pill-soft-bg,var(--surface)); color:var(--muted); }

    /* =====================================================================
     TURBOSPARX X3 CARBON - calm workspace theme
     Near-black surfaces, fine borders, sharp corners and quiet typography.
     ===================================================================== */
  :root {
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI Variable", "Segoe UI", system-ui, sans-serif;
    --mono: "Cascadia Mono", "SF Mono", "Consolas", ui-monospace, monospace;
    --x3-bg: #070708;
    --x3-surface: #0b0b0d;
    --x3-elevated: #101013;
    --x3-hover: #141418;
    --x3-border: #1e1e22;
    --x3-border-soft: #18181c;
    --x3-border-strong: #2e2e34;
    --x3-text: #f4f4f5;
    --x3-secondary: #a1a1aa;
    --x3-muted: #71717a;
    --x3-green: #4ade80;
    --x3-cyan: #22d3ee;
    --x3-blue: #60a5fa;
    --x3-red: #f87171;
  }
  html[data-theme] {
    --bg:#070708 !important; --bg-grad:none !important; --bg-pattern:none !important; --bg-size:auto !important; --bg-anim:none !important;
    --surface:#0e0e11 !important; --surface-hover:#141418 !important; --card:#0b0b0d !important; --card-border:#1e1e22 !important;
    --shadow:none !important; --shadow-sm:none !important;
    --text:#f4f4f5 !important; --muted:#a1a1aa !important;
    --pill-bg:#fafafa !important; --pill-text:#09090b !important;
    --pill-soft-bg:#101013 !important; --pill-soft-text:#f4f4f5 !important;
    --coral:#f87171 !important; --indigo:#60a5fa !important; --mint:#4ade80 !important; --amber:#22d3ee !important;
    --info:#60a5fa !important; --success:#4ade80 !important; --warning:#22d3ee !important; --error:#f87171 !important;
    --accent-grad:linear-gradient(135deg,#22d3ee,#60a5fa) !important;
    --danger-bg:rgba(248,113,113,.07) !important; --danger-text:#f87171 !important;
    --skel-base:#101013 !important; --skel-hi:#18181d !important;
    --ts-line:#1e1e22 !important; --ts-panel:#0b0b0d !important; --ts-panel-strong:#101013 !important;
    --ts-shadow:none !important; --ts-radius-xl:0px !important; --ts-radius-lg:0px !important; --ts-radius-md:0px !important;
    --ui-accent:#22d3ee !important;
    color-scheme: dark !important;
  }
  html[data-theme], html[data-theme] body {
    background:#070708 !important; color:#f4f4f5 !important;
    font-family:var(--sans) !important; -webkit-font-smoothing:antialiased; -moz-osx-font-smoothing:grayscale;
  }
  html[data-theme] body {
    background-image:radial-gradient(1000px 420px at 72% -12%, rgba(96,165,250,.055), transparent 72%) !important;
    background-repeat:no-repeat !important;
  }
  html[data-theme] ::selection { background:rgba(34,211,238,.28) !important; color:#ffffff !important; }
  html[data-theme] #bg-ascii-canvas { opacity:0 !important; }
  html[data-theme] [hidden], html[data-theme] .btn-pill[hidden], html[data-theme] .btn-launch[hidden], html[data-theme] .setup-link[hidden] { display:none !important; }
  html[data-theme] .info-tip { display:none !important; }
  html[data-theme] .icon-mask { width:16px; height:16px; }

  /* Shell + sidebar */
  html[data-theme] .app-shell {
    grid-template-columns:220px minmax(0,1fr) !important;
    background:transparent !important; background-image:none !important;
  }
  html[data-theme] .sidebar {
    background:#09090b !important; border-right:1px solid #1a1a1e !important;
    border-bottom:0 !important; box-shadow:none !important;
    backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:22px 14px 18px !important; gap:0 !important;
  }
  html[data-theme] .sidebar-brand { padding:2px 10px 28px !important; gap:11px !important; align-items:center !important; }
  html[data-theme] .brand-icon { width:30px !important; height:30px !important; border-radius:4px !important; background:transparent !important; }
  html[data-theme] .brand-title { font-family:var(--sans) !important; font-size:15px !important; font-weight:600 !important; letter-spacing:-.02em !important; color:#f4f4f5 !important; }
  html[data-theme] .brand-sub { font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; letter-spacing:0 !important; color:#71717a !important; margin-top:2px !important; }
  html[data-theme] .sidebar-nav { gap:2px !important; }
  html[data-theme] .nav-btn {
    min-height:38px !important; padding:0 12px !important; gap:11px !important;
    background:transparent !important; border:1px solid transparent !important; border-radius:0 !important;
    color:#a1a1aa !important; font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; box-shadow:none !important; transform:none !important;
  }
  html[data-theme] .nav-btn:hover { background:#101013 !important; color:#f4f4f5 !important; transform:none !important; border-color:transparent !important; }
  html[data-theme] .nav-btn.active {
    background:#101013 !important; color:#f4f4f5 !important; border-color:#1e1e22 !important;
    box-shadow:inset 2px 0 0 #22d3ee !important;
  }
  html[data-theme] .nav-btn .nav-icon { width:16px !important; height:16px !important; opacity:1 !important; }
  html[data-theme] .nav-dashboard { --nav-accent:#60a5fa; }
  html[data-theme] .nav-profiles { --nav-accent:#22d3ee; }
  html[data-theme] .nav-usage { --nav-accent:#4ade80; }
  html[data-theme] .nav-settings { --nav-accent:#a1a1aa; }
  html[data-theme] .sidebar-status {
    margin:0 0 8px !important; padding:8px 12px !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important;
    color:#71717a !important; display:flex !important; align-items:center !important; gap:8px !important;
  }
  html[data-theme] .sidebar-status .dot { width:6px !important; height:6px !important; flex:0 0 6px !important; background:#4ade80 !important; }
  html[data-theme] .sidebar-foot { display:none !important; }
  html[data-theme] .sidebar-settings { margin-top:0 !important; }

  /* Main + page header */
  html[data-theme] .main-content {
    padding:34px clamp(24px,3vw,44px) 44px !important; background:transparent !important;
    scrollbar-color:#2e2e34 transparent !important;
  }
  html[data-theme] .page-content, html[data-theme] .page-header { max-width:1180px !important; }
  html[data-theme] .page-header {
    max-width:1180px !important; margin:0 auto 24px !important; padding:0 0 18px !important; min-height:0 !important;
    border-bottom:1px solid #1e1e22 !important; align-items:flex-end !important; gap:20px !important;
  }
  html[data-theme] .page-eyebrow { display:none !important; }
  html[data-theme] #page-heading {
    font-family:var(--sans) !important; font-size:clamp(28px,3vw,34px) !important; font-weight:600 !important;
    line-height:1.1 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important;
  }
  html[data-theme] #page-description { font-size:13.5px !important; line-height:1.55 !important; color:#a1a1aa !important; margin-top:7px !important; max-width:68ch; }
  html[data-theme] .page-header-actions { flex:none; }
  html[data-theme] .header-metric {
    min-width:0 !important; padding:0 !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; box-shadow:none !important; backdrop-filter:none !important;
    display:flex !important; align-items:center !important; gap:8px !important; white-space:nowrap;
  }
  html[data-theme] .header-metric .dot { width:6px !important; height:6px !important; background:#4ade80 !important; flex:0 0 6px !important; }
  html[data-theme] .header-metric strong { display:inline !important; font-family:var(--mono) !important; font-size:12px !important; font-weight:500 !important; color:#f4f4f5 !important; letter-spacing:0 !important; }
  html[data-theme] .header-metric small { display:inline !important; margin:0 !important; font-family:var(--sans) !important; font-size:11.5px !important; font-weight:400 !important; letter-spacing:0 !important; color:#71717a !important; }

  /* Cards */
  html[data-theme] .card, html[data-theme] .grid > .card, html[data-theme] .settings-card,
  html[data-theme] .usage-page > .card, html[data-theme] .profiles-page > .card {
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    padding:24px !important;
  }
  html[data-theme] .card-head {
    padding:0 0 16px !important; margin:0 0 20px !important; border-bottom:1px solid #1a1a1e !important;
    align-items:flex-start !important; gap:14px !important;
  }
  html[data-theme] .card-title, html[data-theme] .styles-head {
    font-family:var(--sans) !important; font-size:16px !important; font-weight:600 !important;
    letter-spacing:-.015em !important; color:#f4f4f5 !important; gap:8px !important; display:flex !important; align-items:center !important;
  }
  html[data-theme] .styles-head { font-size:13.5px !important; }
  html[data-theme] .card-sub { font-size:12.5px !important; line-height:1.5 !important; color:#71717a !important; margin-top:4px !important; }
  html[data-theme] .model-note { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#71717a !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .section-icon { width:15px !important; height:15px !important; margin-right:0 !important; }
  html[data-theme] .icon-dashboard, html[data-theme] .nav-dashboard .nav-icon { --icon-color:#60a5fa !important; }
  html[data-theme] .icon-profiles, html[data-theme] .nav-profiles .nav-icon, html[data-theme] .icon-profile-title { --icon-color:#22d3ee !important; }
  html[data-theme] .icon-usage, html[data-theme] .nav-usage .nav-icon { --icon-color:#4ade80 !important; }
  html[data-theme] .icon-settings, html[data-theme] .nav-settings .nav-icon { --icon-color:#a1a1aa !important; }
  html[data-theme] .icon-brand { --icon-color:#f4f4f5 !important; }
  html[data-theme] .icon-launch { --icon-color:#09090b !important; }
  html[data-theme] .icon-new-profile { --icon-color:#09090b !important; }

  /* Form fields */
  html[data-theme] .label, html[data-theme] .field .label, html[data-theme] .field > label.label {
    font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important;
    display:flex !important; align-items:center !important; gap:8px !important; line-height:1.3 !important;
  }
  html[data-theme] .field { gap:8px !important; }
  html[data-theme] .input, html[data-theme] .search-input, html[data-theme] select, html[data-theme] textarea, html[data-theme] .provider-row input {
    background:#0e0e11 !important; color:#f4f4f5 !important; border:1px solid #26262c !important; border-radius:0 !important;
    min-height:42px !important; padding:10px 12px !important; font-family:var(--sans) !important; font-size:13px !important;
    box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important; outline:none !important;
    transition:border-color .15s ease, box-shadow .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .input:hover, html[data-theme] .search-input:hover, html[data-theme] select:hover, html[data-theme] textarea:hover { border-color:#34343c !important; }
  html[data-theme] input[type="number"] { font-family:var(--mono) !important; }
  html[data-theme] .input:focus, html[data-theme] .search-input:focus, html[data-theme] select:focus, html[data-theme] textarea:focus {
    border-color:#60a5fa !important; outline:none !important; box-shadow:0 0 0 3px rgba(96,165,250,.16) !important; background:#101013 !important;
  }
  html[data-theme] .input::placeholder, html[data-theme] .search-input::placeholder, html[data-theme] textarea::placeholder { color:#5b5b66 !important; opacity:1 !important; }
  html[data-theme] .search-wrap { position:relative; margin-bottom:10px !important; }
  html[data-theme] .search-wrap .search-input { padding-left:36px !important; }
  html[data-theme] .model-search { padding-left:12px !important; min-height:34px !important; height:34px !important; width:210px; font-size:12.5px !important; }
  html[data-theme] input[type="search"]::-webkit-search-cancel-button { -webkit-appearance:none; }
  html[data-theme] input[type="checkbox"], html[data-theme] input[type="radio"] { accent-color:#22d3ee !important; width:16px; height:16px; }
  html[data-theme] input[type="range"] { accent-color:#22d3ee !important; }
  html[data-theme] .browser-support-option input { accent-color:#4ade80 !important; }
  html[data-theme] .input.invalid, html[data-theme] select.invalid, html[data-theme] textarea.invalid {
    border-color:#f87171 !important; box-shadow:0 0 0 3px rgba(248,113,113,.12) !important;
  }
  html[data-theme] .field-error { font-family:var(--sans) !important; font-size:12px !important; color:#f87171 !important; letter-spacing:0 !important; line-height:1.4; }
  html[data-theme] .field-error:empty { display:none !important; }
  html[data-theme] .input-wrap { position:relative; }
  html[data-theme] .input-wrap.has-actions .input { padding-right:132px !important; }
  html[data-theme] .input-actions {
    position:absolute !important; top:50% !important; right:5px !important; transform:translateY(-50%) !important;
    display:flex !important; align-items:center !important; gap:4px !important; background:transparent !important;
    border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .input-action-btn {
    min-height:30px !important; padding:0 10px !important; border:1px solid #2e2e34 !important; background:#17171b !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#d4d4d8 !important; border-radius:0 !important;
  }
  html[data-theme] .input-action-btn:hover { background:#1e1e24 !important; border-color:#3f3f48 !important; color:#f4f4f5 !important; }
  html[data-theme] .input-action-danger { color:#f87171 !important; }
  html[data-theme] .input-action-danger:hover { color:#fca5a5 !important; border-color:rgba(248,113,113,.5) !important; }
  html[data-theme] .input-action-divider { display:none !important; }
  html[data-theme] .search-wrap:before { left:13px !important; background:#71717a !important; }
  html[data-theme] .hint-small { font-family:var(--sans) !important; font-size:11.5px !important; line-height:1.5 !important; color:#71717a !important; letter-spacing:0 !important; }
  html[data-theme] .validation-hint { font-family:var(--sans) !important; font-size:12px !important; letter-spacing:0 !important; color:#71717a !important; }
  html[data-theme] .validation-hint.is-error { color:#f87171 !important; }
  html[data-theme] .validation-hint.is-ready { color:#4ade80 !important; }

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
  html[data-theme] .btn-dark, html[data-theme] .btn-launch { background:#fafafa !important; color:#09090b !important; border:1px solid #fafafa !important; font-weight:600 !important; }
  html[data-theme] .btn-dark:hover, html[data-theme] .btn-launch:hover { background:#e4e4e7 !important; border-color:#e4e4e7 !important; color:#09090b !important; filter:none !important; transform:none !important; }
  html[data-theme] .btn-dark .icon-mask, html[data-theme] .btn-launch .icon-mask { --icon-color:#09090b !important; }
  html[data-theme] .btn-soft { background:#101013 !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important; }
  html[data-theme] .btn-soft:hover { background:#17171c !important; border-color:#43434d !important; color:#f4f4f5 !important; }
  html[data-theme] .btn-soft .icon-mask { --icon-color:#22d3ee !important; }
  html[data-theme] .btn-danger { background:rgba(248,113,113,.05) !important; color:#f87171 !important; border:1px solid rgba(248,113,113,.32) !important; }
  html[data-theme] .btn-danger:hover { background:rgba(248,113,113,.11) !important; border-color:rgba(248,113,113,.6) !important; color:#fca5a5 !important; }
  html[data-theme] .btn-pill:disabled, html[data-theme] .btn-launch:disabled, html[data-theme] .btn-pill[disabled], html[data-theme] .btn-launch[disabled] {
    background:#0e0e11 !important; border-color:#1f1f24 !important; color:#5f5f69 !important;
    opacity:1 !important; filter:none !important; box-shadow:none !important; cursor:not-allowed !important; pointer-events:auto !important;
  }
  html[data-theme] .btn-pill:disabled .icon-mask, html[data-theme] .btn-launch:disabled .icon-mask { --icon-color:#5f5f69 !important; }
  html[data-theme] .btn-pill:focus-visible, html[data-theme] .btn-launch:focus-visible, html[data-theme] .nav-btn:focus-visible,
  html[data-theme] .profile-item:focus-visible, html[data-theme] .tab-btn:focus-visible, html[data-theme] .model-opt:focus-visible,
  html[data-theme] .activity-card:focus-visible, html[data-theme] .chip-btn:focus-visible, html[data-theme] .close-btn:focus-visible,
  html[data-theme] .setup-layout-btn:focus-visible, html[data-theme] .setup-provider-btn:focus-visible {
    outline:2px solid #22d3ee !important; outline-offset:2px !important;
  }
  html[data-theme] .chip-btn {
    min-height:28px !important; padding:4px 10px !important; border-radius:0 !important;
    background:#0e0e11 !important; color:#a1a1aa !important; border:1px solid #26262c !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
  }
  html[data-theme] .chip-btn:hover { background:#17171c !important; border-color:#34343c !important; color:#f4f4f5 !important; }
  html[data-theme] .toast { font-family:var(--sans) !important; font-size:12px !important; color:#4ade80 !important; }
  html[data-theme] .toast.err { color:#f87171 !important; }
  html[data-theme] .cap-presets { display:flex !important; flex-wrap:wrap !important; gap:6px !important; margin-top:2px !important; }

  /* Dashboard */
  html[data-theme] #recent-activity-wrap { margin:0 0 22px !important; padding:0 !important; }
  html[data-theme] #recent-activity-wrap .card-head { padding:0 !important; margin:0 0 10px !important; border-bottom:0 !important; }
  html[data-theme] #recent-activity-wrap .card-title { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .activity-row { display:flex !important; gap:8px !important; overflow-x:auto !important; padding:0 0 4px !important; }
  html[data-theme] .activity-card {
    flex:0 0 auto !important; border-radius:0 !important; border:1px solid #1e1e22 !important; background:#0b0b0d !important;
    color:#a1a1aa !important; padding:8px 12px !important; box-shadow:none !important; backdrop-filter:none !important; min-width:max-content !important;
  }
  html[data-theme] .activity-card:hover { transform:none !important; border-color:#34343c !important; background:#111114 !important; }
  html[data-theme] .activity-card span { font-family:var(--sans) !important; font-size:11.5px !important; color:#a1a1aa !important; }
  html[data-theme] .activity-empty { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; padding:2px 0 !important; }
  html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:18px 20px !important; }
  html[data-theme] .dashboard-page .form-grid .field:nth-child(n) { grid-column:auto !important; }
  html[data-theme] .dashboard-page .form-grid .field.span-2 { grid-column:1 / -1 !important; }
  html[data-theme] .profile-current-field { display:flex !important; align-items:center !important; gap:8px !important; min-width:0; }
  html[data-theme] .profile-current-field .input { flex:1 1 auto !important; min-width:0 !important; }
  html[data-theme] .profile-current-field .btn-pill { flex:0 0 auto !important; min-height:42px !important; }
  html[data-theme] .profile-selected-avatar, html[data-theme] .profile-current-avatar {
    width:38px !important; height:38px !important; flex:0 0 38px !important; border-radius:0 !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; gap:0 !important; overflow:hidden;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-current-avatar.has-initials > .icon-mask { display:none !important; }
  html[data-theme] .profile-current-avatar:not(.has-initials) > #f-profile-avatar-text { display:none !important; }
  html[data-theme] .key-status-box {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0e0e11 !important; border:1px solid #26262c !important; border-radius:0 !important;
    min-height:42px !important; padding:9px 12px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
    transition:background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .key-status-box:hover { border-color:#3f3f48 !important; background:#141418 !important; }
  html[data-theme] .key-status-left { display:inline-flex !important; align-items:center !important; gap:9px !important; min-width:0; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .key-status-left .dot { width:7px !important; height:7px !important; flex:0 0 7px !important; }
  html[data-theme] .key-status-action { font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important; color:#60a5fa !important; white-space:nowrap; }
  html[data-theme] .sub-grid {
    grid-template-columns:minmax(0,1.15fr) minmax(250px,.85fr) !important; gap:0 !important;
    margin-top:22px !important; border-top:1px solid #1a1a1e !important; padding-top:20px !important;
  }
  html[data-theme] .styles-box, html[data-theme] .session-box {
    background:transparent !important; border:0 !important; border-radius:0 !important;
    padding:0 !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
  }
  html[data-theme] .dashboard-ai-card { padding-right:26px !important; border-right:1px solid #1a1a1e !important; }
  html[data-theme] .session-box { padding-left:26px !important; }
  html[data-theme] .dashboard-ai-card:after { display:none !important; }
  html[data-theme] .dashboard-ai-top { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; }
  html[data-theme] .dashboard-ai-provider { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .status-chip {
    font-family:var(--sans) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; border-radius:0 !important; padding:3px 8px !important; border:1px solid #26262c !important; white-space:nowrap;
  }
  html[data-theme] .status-chip.status-on { background:rgba(74,222,128,.07) !important; border-color:rgba(74,222,128,.3) !important; color:#4ade80 !important; }
  html[data-theme] .status-chip.status-off { background:#0e0e11 !important; border-color:#26262c !important; color:#71717a !important; }
  html[data-theme] .status-chip.status-on:before { display:none !important; }
  html[data-theme] .dashboard-ai-model { font-size:15px !important; font-weight:500 !important; line-height:1.4 !important; color:#f4f4f5 !important; margin-top:14px !important; }
  html[data-theme] #dashboard-ai-models { display:none !important; }
  html[data-theme] .dashboard-ai-chip {
    border-radius:0 !important; border:1px solid #1e1e22 !important; background:#101013 !important;
    color:#8b8b95 !important; font-family:var(--sans) !important; font-size:11px !important; font-weight:400 !important; padding:3px 8px !important;
  }
  html[data-theme] .dashboard-ai-chip.is-first { color:#dbeafe !important; border-color:rgba(96,165,250,.36) !important; background:rgba(96,165,250,.08) !important; }
  html[data-theme] .dashboard-ai-chip.is-more { background:transparent !important; border-color:transparent !important; padding-left:2px !important; }
  html[data-theme] .dashboard-ai-manage {
    display:inline-flex !important; align-items:center !important; gap:6px !important; background:transparent !important; border:0 !important;
    padding:0 !important; font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#60a5fa !important; margin-top:16px !important; cursor:pointer !important;
  }
  html[data-theme] .dashboard-ai-manage:hover { color:#93c5fd !important; }
  html[data-theme] .session-box .styles-head { margin-bottom:4px !important; }
  html[data-theme] .toggle-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #1a1a1e !important; border-radius:0 !important;
    padding:11px 0 !important; min-height:54px !important; box-shadow:none !important;
  }
  html[data-theme] .toggle-row:last-child { border-bottom:0 !important; }
  html[data-theme] .toggle-title { display:inline-flex !important; align-items:center !important; gap:7px !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] #resume-sub, html[data-theme] #bookwork-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#71717a !important; margin-top:2px !important; letter-spacing:0 !important; }
  html[data-theme] .switch {
    width:38px !important; height:22px !important; flex:0 0 38px !important; border-radius:0 !important;
    background:#121216 !important; border:1px solid #34343c !important; position:relative !important; cursor:pointer !important;
    transition:background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .switch::after {
    content:"" !important; position:absolute !important; width:14px !important; height:14px !important; border-radius:0 !important;
    top:3px !important; left:3px !important; background:#71717a !important; box-shadow:none !important; transform:none !important;
    transition:transform .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .switch.on { background:rgba(74,222,128,.12) !important; border-color:#4ade80 !important; }
  html[data-theme] .switch.on::after { transform:translateX(16px) !important; background:#4ade80 !important; }
  html[data-theme] .footer-bar {
    margin-top:22px !important; padding-top:18px !important; border-top:1px solid #1a1a1e !important;
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important;
  }
  html[data-theme] .footer-actions { display:flex !important; align-items:center !important; gap:10px !important; min-width:0; flex-wrap:wrap; }
  html[data-theme] .validation-hint { flex:1 1 120px !important; text-align:right !important; }
  html[data-theme] .validation-hint:empty { display:none !important; }

  /* Profiles */
  html[data-theme] .profiles-page > .card, html[data-theme] .profiles-card { padding:24px !important; }
  html[data-theme] .profile-create-panel {
    background:#0e0e11 !important; border:1px solid #2a2a31 !important; border-radius:0 !important; padding:18px !important; margin-bottom:20px !important;
  }
  html[data-theme] .profile-create-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; margin-bottom:16px !important; }
  html[data-theme] .profile-create-head .card-title { font-size:14.5px !important; }
  html[data-theme] .profile-create-grid { display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important; gap:14px 16px !important; }
  html[data-theme] .profile-create-footer { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; border-top:1px solid #1a1a1e !important; padding-top:14px !important; margin-top:16px !important; }
  html[data-theme] .profile-active-card {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-left:2px solid #22d3ee !important;
    border-radius:0 !important; padding:15px 18px !important; margin:0 0 22px !important;
  }
  html[data-theme] .profile-active-head { display:flex !important; align-items:center !important; justify-content:space-between !important; margin:0 0 10px !important; }
  html[data-theme] .profile-active-kicker { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .profile-active-card .profile-selected-strip {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important;
  }
  html[data-theme] .profile-selected-main { display:flex !important; align-items:center !important; gap:12px !important; min-width:0; flex:1 1 280px; }
  html[data-theme] .profile-selected-copy { min-width:0; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar { background:#101013 !important; color:#22d3ee !important; border:1px solid #26262c !important; }
  html[data-theme] .profile-active-card.is-empty .profile-selected-avatar .icon-mask { width:16px !important; height:16px !important; --icon-color:#22d3ee !important; }
  html[data-theme] .profile-selected-title { font-size:15px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .profile-selected-meta { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .profile-selected-actions { display:flex !important; align-items:center !important; gap:8px !important; flex-wrap:wrap; }
  html[data-theme] .profile-selected-actions .btn-pill { min-height:36px !important; padding:7px 13px !important; font-size:12px !important; }
  html[data-theme] .profile-list-head {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:10px !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#a1a1aa !important; margin:0 0 10px !important;
  }
  html[data-theme] .profile-list-head .model-note { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; }
  html[data-theme] .profile-list { display:flex !important; flex-direction:column !important; gap:8px !important; }
  html[data-theme] .profile-item {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; width:100%;
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    padding:12px 14px !important; box-shadow:none !important; cursor:pointer !important; text-align:left !important;
  }
  html[data-theme] .profile-item:hover { background:#111114 !important; border-color:#34343c !important; transform:none !important; }
  html[data-theme] .profile-item.active { background:#101013 !important; border-color:#2e2e34 !important; box-shadow:none !important; }
  html[data-theme] .profile-item .avatar {
    width:36px !important; height:36px !important; flex:0 0 36px !important; border-radius:0 !important;
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    font-family:var(--mono) !important; font-size:11px !important; font-weight:500 !important; letter-spacing:.02em !important;
  }
  html[data-theme] .profile-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:2px; }
  html[data-theme] .profile-name { font-size:13.5px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .profile-sub { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; margin-top:0 !important; }
  html[data-theme] .profile-side { display:flex !important; align-items:center !important; gap:10px !important; flex:0 0 auto !important; }
  html[data-theme] .profile-solved { display:none !important; }
  html[data-theme] .profile-list .profile-item .profile-active-badge {
    display:inline-flex !important; align-items:center !important; justify-content:center !important;
    background:transparent !important; color:#a1a1aa !important; border:1px solid #2e2e34 !important; border-radius:0 !important;
    padding:5px 11px !important; font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important;
    letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .profile-item:hover .profile-active-badge { color:#f4f4f5 !important; border-color:#4a4a55 !important; }
  html[data-theme] .empty-profiles {
    font-family:var(--sans) !important; font-size:12.5px !important; line-height:1.5 !important; color:#71717a !important;
    border:1px dashed #1e1e22 !important; padding:24px 16px !important; text-align:center !important;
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
    background:transparent !important; border:0 !important; border-right:1px solid #1a1a1e !important; border-radius:0 !important;
    padding:2px 22px !important; box-shadow:none !important; backdrop-filter:none !important; -webkit-backdrop-filter:none !important;
    display:flex !important; flex-direction:column !important; min-width:0 !important;
  }
  html[data-theme] .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-stat:last-child { border-right:0 !important; padding-right:0 !important; }
  html[data-theme] .usage-lbl { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#a1a1aa !important; }
  html[data-theme] .usage-val { font-family:var(--mono) !important; font-size:clamp(22px,2.2vw,30px) !important; font-weight:500 !important; line-height:1.05 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-top:10px !important; }
  html[data-theme] .usage-sub { font-family:var(--sans) !important; font-size:11.5px !important; color:#71717a !important; margin-top:6px !important; }
  html[data-theme] .usage-chart {
    display:flex !important; align-items:flex-end !important; gap:14px !important; height:168px !important;
    border-bottom:1px solid #1a1a1e !important; padding:10px 4px 0 !important;
  }
  html[data-theme] .usage-chart-bar { background:#60a5fa !important; border-radius:0 !important; width:min(26px,64%) !important; }
  html[data-theme] .usage-chart-label { font-family:var(--mono) !important; font-size:9.5px !important; color:#71717a !important; }
  html[data-theme] .usage-empty { align-self:center !important; margin:0 auto !important; font-size:12px !important; color:#71717a !important; }
  html[data-theme] .provider-status-list { display:flex !important; flex-direction:column !important; gap:0 !important; border:0 !important; background:transparent !important; padding:0 !important; }
  html[data-theme] .provider-status-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; padding:11px 0 !important; border-bottom:1px solid #1a1a1e !important; }
  html[data-theme] .provider-status-row:last-child { border-bottom:0 !important; }
  html[data-theme] .provider-status-name { display:inline-flex !important; align-items:center !important; gap:9px !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .provider-status-name i { width:7px !important; height:7px !important; display:inline-block !important; background:#4ade80 !important; }
  html[data-theme] .provider-status-row.is-off .provider-status-name i { background:#3f3f46 !important; }
  html[data-theme] .provider-status-meta { font-family:var(--sans) !important; font-size:12px !important; color:#71717a !important; }
  html[data-theme] .provider-status-empty { font-family:var(--sans) !important; font-size:12.5px !important; color:#71717a !important; padding:2px 0 !important; border:0 !important; background:transparent !important; }

  /* Settings */
  html[data-theme] .settings-page { max-width:1180px !important; gap:0 !important; }
  html[data-theme] .settings-card { padding:24px 26px 22px !important; gap:0 !important; }
  html[data-theme] .modal-head { border-bottom:1px solid #1a1a1e !important; padding:0 0 16px !important; align-items:flex-start !important; }
  html[data-theme] .modal-head .card-title { font-size:19px !important; }
  html[data-theme] .close-btn {
    width:32px !important; height:32px !important; border:1px solid #26262c !important; border-radius:0 !important;
    background:#0e0e11 !important; color:#a1a1aa !important; display:inline-flex !important;
    align-items:center !important; justify-content:center !important; font-size:18px !important; line-height:1 !important; flex:0 0 32px !important;
  }
  html[data-theme] .close-btn:hover { border-color:#3f3f48 !important; background:#17171c !important; color:#f4f4f5 !important; }
  html[data-theme] .tab-bar {
    width:100% !important; max-width:none !important; display:flex !important; gap:26px !important; padding:0 !important;
    background:transparent !important; border:0 !important; border-bottom:1px solid #1a1a1e !important; border-radius:0 !important; align-self:stretch !important;
  }
  html[data-theme] .tab-btn {
    position:relative !important; min-height:44px !important; padding:12px 2px !important; border:0 !important; border-radius:0 !important;
    background:transparent !important; color:#71717a !important; box-shadow:none !important;
    font-family:var(--sans) !important; font-size:13px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
  }
  html[data-theme] .tab-btn:hover { background:transparent !important; color:#a1a1aa !important; }
  html[data-theme] .tab-btn.active { background:transparent !important; color:#f4f4f5 !important; box-shadow:none !important; }
  html[data-theme] .tab-btn.active::after { content:""; position:absolute; left:0; right:0; bottom:-1px; height:2px; background:#22d3ee; }
  html[data-theme] .tab-pane.active { display:flex !important; flex-direction:column !important; gap:0 !important; }
  html[data-theme] .settings-section {
    display:flex !important; flex-direction:column !important; gap:14px !important;
    padding:22px 0 !important; border-bottom:1px solid #1a1a1e !important;
  }
  html[data-theme] .settings-section:last-child { border-bottom:0 !important; padding-bottom:2px !important; }
  html[data-theme] .section-heading { display:flex !important; flex-direction:column !important; gap:3px !important; }
  html[data-theme] .section-title { font-size:14.5px !important; font-weight:600 !important; letter-spacing:-.01em !important; color:#f4f4f5 !important; }
  html[data-theme] .section-desc { font-size:12px !important; line-height:1.55 !important; color:#71717a !important; max-width:72ch; }
  html[data-theme] .provider-grid { display:grid !important; grid-template-columns:220px minmax(0,1fr) !important; gap:16px !important; align-items:start !important; }
  html[data-theme] .provider-grid .input-wrap.has-actions .input { padding-right:128px !important; }
  html[data-theme] .verify-row { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .verify-row .hint-small { flex:1 1 220px; }
  html[data-theme] .sec-badge {
    display:inline-flex !important; align-items:center !important; background:#101013 !important; color:#8b8b95 !important;
    border:1px solid #26262c !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important;
    font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; white-space:nowrap;
  }
  html[data-theme] .model-manager-panel {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    padding:16px !important; gap:12px !important; display:flex !important; flex-direction:column !important;
  }
  html[data-theme] .model-manager-heading { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-controls { display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .model-manager-hint { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#71717a !important; }
  html[data-theme] .model-filter-row {
    display:flex !important; width:max-content !important; gap:4px !important; padding:0 !important; margin:0 !important;
    background:transparent !important; border:0 !important; border-radius:0 !important;
  }
  html[data-theme] .model-filter {
    min-width:0 !important; min-height:28px !important; padding:4px 12px !important; border:1px solid transparent !important; border-radius:0 !important;
    background:transparent !important; color:#8b8b95 !important; font-family:var(--sans) !important;
    font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; cursor:pointer !important;
  }
  html[data-theme] .model-filter:hover { color:#f4f4f5 !important; background:#141418 !important; }
  html[data-theme] .model-filter.active { background:#1b1b20 !important; border-color:#34343c !important; color:#f4f4f5 !important; }
  html[data-theme] .model-list {
    display:flex !important; flex-direction:column !important; gap:5px !important; max-height:236px !important;
    overflow-y:auto !important; padding:1px 4px 1px 0 !important; grid-template-columns:none !important;
  }
  html[data-theme] .model-opt, html[data-theme] .model-manager-panel .model-opt {
    display:flex !important; align-items:center !important; gap:11px !important;
    background:#0b0b0d !important; border:1px solid #1e1e22 !important; border-radius:0 !important;
    min-height:48px !important; padding:8px 12px !important; cursor:pointer !important; text-align:left !important; flex:0 0 auto !important;
  }
  html[data-theme] .model-opt:hover { background:#131317 !important; border-color:#34343c !important; transform:none !important; }
  html[data-theme] .model-opt.selected { background:rgba(96,165,250,.07) !important; border-color:rgba(96,165,250,.5) !important; box-shadow:inset 2px 0 0 #60a5fa !important; }
  html[data-theme] .model-opt .model-order-num { background:transparent !important; color:#71717a !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:10px !important; min-width:18px !important; }
  html[data-theme] .model-copy { flex:1 1 auto; min-width:0; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .model-opt .model-name { font-size:12.5px !important; font-weight:500 !important; color:#f4f4f5 !important; }
  html[data-theme] .model-opt .model-meta { display:flex !important; align-items:center !important; gap:5px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag { background:#101013 !important; border:1px solid #1e1e22 !important; color:#8b8b95 !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:1px 6px !important; margin:0 !important; }
  html[data-theme] .model-opt .model-tag.tag-vision { color:#4ade80 !important; background:rgba(74,222,128,.06) !important; border-color:rgba(74,222,128,.22) !important; }
  html[data-theme] .model-opt .model-tier { border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; padding:1px 6px !important; margin:0 !important; border:1px solid transparent !important; background:transparent !important; }
  html[data-theme] .model-opt .model-tier.tier-free { color:#4ade80 !important; background:rgba(74,222,128,.06) !important; border-color:rgba(74,222,128,.22) !important; }
  html[data-theme] .model-opt .model-tier.tier-paid { color:#22d3ee !important; background:rgba(34,211,238,.06) !important; border-color:rgba(34,211,238,.2) !important; }
  html[data-theme] .model-selected-badge { background:rgba(96,165,250,.1) !important; color:#60a5fa !important; border:1px solid rgba(96,165,250,.3) !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; text-transform:none !important; padding:2px 7px !important; font-weight:500 !important; }
  html[data-theme] .model-opt:not(.selected) .model-selected-badge { display:none !important; }
  html[data-theme] .model-note.model-empty { background:transparent !important; border:1px dashed #26262c !important; border-radius:0 !important; font-family:var(--sans) !important; font-size:12px !important; padding:14px !important; text-align:center; }
  html[data-theme] .cap-action-field { max-width:340px; }
  html[data-theme] .usage-panel {
    background:#0e0e11 !important; border:1px solid #1e1e22 !important; border-radius:0 !important; padding:18px !important;
    display:flex !important; flex-direction:column !important; gap:16px !important;
  }
  html[data-theme] .usage-panel-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:12px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-title { font-size:13.5px !important; font-weight:600 !important; color:#f4f4f5 !important; }
  html[data-theme] .usage-panel-sub { font-size:11.5px !important; color:#71717a !important; margin-top:3px !important; }
  html[data-theme] .usage-panel-actions { display:flex !important; gap:6px !important; flex-wrap:wrap !important; }
  html[data-theme] .usage-panel-actions .btn-pill { min-height:30px !important; padding:5px 11px !important; font-size:11.5px !important; }
  html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(4,minmax(0,1fr)) !important; }
  html[data-theme] .usage-panel .usage-stat { padding:0 18px !important; border-right:1px solid #1e1e22 !important; }
  html[data-theme] .usage-panel .usage-stat:first-child { padding-left:0 !important; }
  html[data-theme] .usage-panel .usage-stat:last-child { padding-right:0 !important; border-right:0 !important; }
  html[data-theme] .usage-panel .usage-val { font-size:20px !important; margin-top:8px !important; }
  html[data-theme] .usage-panel .usage-lbl { font-size:11.5px !important; color:#8b8b95 !important; }
  html[data-theme] .cap-progress { display:flex !important; flex-direction:column !important; gap:6px !important; }
  html[data-theme] .cap-progress-labels { display:flex !important; justify-content:space-between !important; gap:12px !important; font-size:11.5px !important; color:#71717a !important; }
  html[data-theme] .cap-bar-track { width:100% !important; height:4px !important; border-radius:0 !important; background:#1e1e22 !important; overflow:hidden !important; border:0 !important; }
  html[data-theme] .cap-bar-fill { height:100% !important; width:0%; border-radius:0 !important; background:#60a5fa !important; transition:width .35s ease !important; }
  html[data-theme] .browser-support-grid { display:flex !important; flex-wrap:wrap !important; gap:8px !important; margin-top:0 !important; }
  html[data-theme] .browser-support-option {
    display:inline-flex !important; align-items:center !important; gap:8px !important; min-width:0 !important;
    padding:10px 12px !important; border:1px solid #26262c !important; border-radius:0 !important; background:#0e0e11 !important;
    color:#d4d4d8 !important; font-size:12.5px !important; cursor:pointer !important;
  }
  html[data-theme] .browser-support-option:hover { border-color:#3f3f48 !important; background:#141418 !important; }
  html[data-theme] .browser-support-option input { accent-color:#4ade80 !important; margin:0 !important; }
  html[data-theme] .browser-support-option span { overflow:visible !important; text-overflow:clip !important; white-space:nowrap !important; }
  html[data-theme] .toggle-input-row {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:18px !important;
    background:transparent !important; border:0 !important; border-radius:0 !important; padding:0 !important; align-self:end !important;
  }
  html[data-theme] .toggle-input-row b { display:block !important; font-size:13px !important; font-weight:500 !important; color:#f4f4f5 !important; margin-bottom:3px !important; }
  html[data-theme] .toggle-input-row .model-note { margin:0 !important; max-width:46ch; }
  html[data-theme] .toggle-input-row > input[type="checkbox"] { width:18px !important; height:18px !important; flex:0 0 18px !important; }
  html[data-theme] .modal-footer {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:14px !important; flex-wrap:wrap !important;
    padding-top:18px !important; margin-top:0 !important; border-top:1px solid #1a1a1e !important;
  }
  html[data-theme] .modal-footer-actions { display:flex !important; gap:8px !important; margin-left:auto !important; }
  html[data-theme] #settings-toast { flex:1 1 120px; }

  /* Appearance tab */
  html[data-theme] .x3-appearance { display:flex !important; flex-direction:column !important; gap:14px !important; padding:26px 0 6px !important; }
  html[data-theme] .x3-kicker { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; }
  html[data-theme] .x3-appearance-title { font-size:28px !important; font-weight:600 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-top:0 !important; }
  html[data-theme] .x3-appearance-desc { font-size:13.5px !important; line-height:1.65 !important; color:#a1a1aa !important; max-width:62ch; margin:0 !important; }
  html[data-theme] .x3-palette { display:flex !important; gap:6px !important; margin-top:2px !important; }
  html[data-theme] .x3-palette i { width:30px !important; height:6px !important; display:block !important; border:1px solid rgba(255,255,255,.08) !important; }
  html[data-theme] .x3-appearance-note { font-size:12.5px !important; line-height:1.6 !important; color:#71717a !important; margin:2px 0 0 !important; max-width:64ch; }
  html[data-theme] .x3-appearance-note b { color:#a1a1aa !important; font-weight:500 !important; }

  /* Storage & reset tab */
  html[data-theme] .storage-panel { display:flex !important; flex-direction:column !important; gap:18px !important; padding:24px 0 4px !important; }
  html[data-theme] .storage-head { display:flex !important; align-items:flex-start !important; justify-content:space-between !important; gap:16px !important; flex-wrap:wrap !important; }
  html[data-theme] .storage-label { font-size:12px !important; font-weight:500 !important; color:#71717a !important; letter-spacing:0 !important; text-transform:none !important; }
  html[data-theme] .storage-total { font-family:var(--sans) !important; font-size:13.5px !important; color:#a1a1aa !important; letter-spacing:0 !important; text-transform:none !important; margin-top:5px !important; }
  html[data-theme] .storage-total b { font-family:var(--sans) !important; font-size:30px !important; font-weight:600 !important; letter-spacing:-.03em !important; color:#f4f4f5 !important; margin-right:4px !important; text-transform:none !important; }
  html[data-theme] .storage-sub { font-size:12px !important; color:#71717a !important; margin-top:4px !important; }
  html[data-theme] .storage-details { border:1px solid #1e1e22 !important; background:#0e0e11 !important; }
  html[data-theme] .storage-details summary {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:12px !important;
    padding:12px 14px !important; cursor:pointer !important; list-style:none !important;
    font-family:var(--sans) !important; font-size:12.5px !important; font-weight:500 !important; color:#a1a1aa !important; user-select:none;
  }
  html[data-theme] .storage-details summary::-webkit-details-marker { display:none !important; }
  html[data-theme] .storage-details summary::after { content:"+"; font-family:var(--mono) !important; font-size:15px !important; color:#71717a !important; line-height:1; }
  html[data-theme] .storage-details[open] summary::after { content:"−"; }
  html[data-theme] .storage-details summary:hover { color:#f4f4f5 !important; }
  html[data-theme] .storage-details-body { display:flex !important; flex-direction:column !important; gap:7px !important; padding:12px 14px 14px !important; border-top:1px solid #1a1a1e !important; }
  html[data-theme] .storage-section-label { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; margin:4px 0 0 !important; }
  html[data-theme] .storage-list { display:flex !important; flex-direction:column !important; border:0 !important; background:transparent !important; }
  html[data-theme] .storage-item {
    display:grid !important; grid-template-columns:minmax(0,1fr) auto !important; gap:12px !important; align-items:center !important;
    padding:7px 0 !important; border-bottom:1px solid #17171b !important; background:transparent !important;
  }
  html[data-theme] .storage-item:last-child { border-bottom:0 !important; }
  html[data-theme] .storage-item.is-kept { background:transparent !important; }
  html[data-theme] .storage-item-label { font-size:12.5px !important; font-weight:400 !important; color:#e4e4e7 !important; display:block !important; }
  html[data-theme] .storage-item-detail { font-size:11.5px !important; color:#71717a !important; line-height:1.45 !important; margin-top:1px !important; }
  html[data-theme] .storage-item-size { font-family:var(--mono) !important; font-size:11.5px !important; color:#a1a1aa !important; text-align:right !important; white-space:nowrap !important; }
  html[data-theme] .storage-item.is-kept .storage-item-size { color:#71717a !important; }
  html[data-theme] .storage-tag { display:none !important; }
  html[data-theme] .maint-section-label { font-family:var(--sans) !important; font-size:12px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; margin:4px 0 -6px !important; }
  html[data-theme] .maint-card {
    display:flex !important; align-items:center !important; justify-content:space-between !important; gap:22px !important; flex-wrap:wrap !important;
    padding:16px 0 !important; border:0 !important; border-top:1px solid #1a1a1e !important; background:transparent !important;
  }
  html[data-theme] .maint-card.is-danger { border-top-color:rgba(248,113,113,.22) !important; background:transparent !important; }
  html[data-theme] .maint-copy { flex:1 1 320px !important; min-width:0 !important; }
  html[data-theme] .maint-title { font-size:13.5px !important; font-weight:600 !important; color:#f4f4f5 !important; display:block !important; }
  html[data-theme] .maint-title i { display:none !important; }
  html[data-theme] .maint-card.is-danger .maint-title { color:#fca5a5 !important; }
  html[data-theme] .maint-desc { font-size:12px !important; line-height:1.55 !important; color:#71717a !important; margin-top:3px !important; max-width:68ch !important; }
  html[data-theme] .maint-card .btn-pill { border-radius:0 !important; padding:8px 14px !important; font-size:12.5px !important; min-height:36px !important; margin:0 !important; white-space:nowrap !important; }
  html[data-theme] .btn-pill.btn-danger-outline { background:transparent !important; color:#f87171 !important; border:1px solid rgba(248,113,113,.4) !important; }
  html[data-theme] .btn-pill.btn-danger-outline:hover { background:rgba(248,113,113,.07) !important; border-color:#f87171 !important; color:#fca5a5 !important; }
  html[data-theme] .btn-pill.btn-solid-danger { background:#f87171 !important; color:#1a0808 !important; border:1px solid #f87171 !important; font-weight:600 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:hover { background:#fca5a5 !important; border-color:#fca5a5 !important; color:#1a0808 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:disabled { opacity:.38 !important; cursor:not-allowed !important; }

  /* Activity, colour lab and launch overlays */
  html[data-theme] .activity-modal, html[data-theme] .ai-launch-backdrop, html[data-theme] #secret-accent-modal {
    background:rgba(4,4,6,.76) !important; backdrop-filter:blur(6px) !important; -webkit-backdrop-filter:blur(6px) !important;
  }
  html[data-theme] .activity-dialog, html[data-theme] .secret-dialog, html[data-theme] .ai-launch-dialog {
    background:#0b0b0d !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important; border-radius:0 !important;
    box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:22px !important;
  }
  html[data-theme] .activity-detail-list { font-family:var(--mono) !important; font-size:11px !important; line-height:1.65 !important; color:#a1a1aa !important; }
  html[data-theme] .ai-launch-card {
    background:#0b0b0d !important; color:#f4f4f5 !important; border:1px solid #2e2e34 !important;
    border-radius:0 !important; box-shadow:0 28px 90px rgba(0,0,0,.7) !important; padding:24px !important;
  }
  html[data-theme] .ai-launch-skeleton { width:100%; display:flex; flex-direction:column; gap:7px; }
  html[data-theme] .hsv-sv { border-radius:0 !important; }
  html[data-theme] .secret-actions { align-items:center !important; gap:8px !important; }
  html[data-theme] .secret-action-group { display:flex; gap:8px; }

  /* Scrollbars */
  html[data-theme] * { scrollbar-width:thin; scrollbar-color:#2e2e34 transparent; }
  html[data-theme] ::-webkit-scrollbar { width:10px; height:10px; }
  html[data-theme] ::-webkit-scrollbar-track { background:transparent; }
  html[data-theme] ::-webkit-scrollbar-thumb { background:#242429; border:2px solid #070708; }
  html[data-theme] ::-webkit-scrollbar-thumb:hover { background:#34343c; }

  /* Setup wizard (fixed 624 x 388 frame, same as the installer splash) */
  html[data-theme] .setup-backdrop, html[data-theme] .maint-backdrop {
    position:fixed; inset:0; z-index:2147483646; display:none; align-items:center; justify-content:center; padding:16px;
    background:rgba(4,4,6,.86); backdrop-filter:blur(8px); -webkit-backdrop-filter:blur(8px);
  }
  html[data-theme] .setup-backdrop.open, html[data-theme] .maint-backdrop.open { display:flex; }
  html[data-theme] .setup-window {
    position:relative; width:624px; height:388px; max-width:100%; max-height:100%; flex:0 0 auto;
    display:flex; flex-direction:column; box-sizing:border-box; overflow:hidden; border-radius:0; text-align:left;
    background-color:#070708; background-image:radial-gradient(560px 220px at 76% -18%, rgba(96,165,250,.07), transparent 72%); background-repeat:no-repeat;
    border:1px solid #26262c; box-shadow:0 34px 90px rgba(0,0,0,.82);
    color:#f4f4f5; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .setup-window *, html[data-theme] .maint-dialog * { box-sizing:border-box; }
  html[data-theme] .setup-head {
    display:flex; align-items:center; justify-content:space-between; gap:12px; padding:11px 20px 10px;
    border-bottom:1px solid #17171b; background:transparent; flex:0 0 auto;
  }
  html[data-theme] .setup-brand { display:flex; align-items:center; gap:10px; min-width:0; }
  html[data-theme] .setup-brand-tile {
    width:28px; height:28px; flex:0 0 28px; border:1px solid #2a2a31; background:#101013;
    display:inline-flex; align-items:center; justify-content:center;
  }
  html[data-theme] .setup-brand-tile .icon-mask { width:14px; height:14px; --icon-color:#22d3ee; }
  html[data-theme] .setup-kicker {
    font-family:var(--sans) !important; font-size:10.5px !important; font-weight:400 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#71717a !important; line-height:1.2; margin:0;
  }
  html[data-theme] .setup-brand-name { font-size:13.5px; font-weight:600; letter-spacing:-.01em; margin-top:1px; color:#f4f4f5; }
  html[data-theme] .setup-step-count { font-family:var(--sans) !important; font-size:11.5px !important; letter-spacing:0 !important; color:#71717a !important; white-space:nowrap; }
  html[data-theme] .setup-step-count b { color:#d4d4d8; font-weight:500; }
  html[data-theme] .setup-pips {
    display:flex; align-items:center; gap:4px; height:18px; padding:0 20px; border-bottom:1px solid #17171b;
    background:transparent; flex:0 0 auto; overflow:hidden;
  }
  html[data-theme] .setup-pip {
    flex:1 1 0; display:flex; align-items:center; gap:0; padding:0; min-width:0; border:0; background:transparent; box-shadow:none; cursor:default;
    font-size:0 !important; line-height:0 !important; color:transparent !important; letter-spacing:0 !important; text-transform:none !important; overflow:hidden;
  }
  html[data-theme] .setup-pip i { width:100%; height:3px; flex:1 1 auto; background:#222227; display:block; }
  html[data-theme] .setup-pip.done i { background:#4ade80; }
  html[data-theme] .setup-pip.active i { background:#22d3ee; box-shadow:none; }
  html[data-theme] .setup-body { flex:1 1 auto; min-height:0; overflow-y:auto; padding:12px 20px 8px; }
  html[data-theme] .setup-body::-webkit-scrollbar { width:6px; }
  html[data-theme] .setup-body::-webkit-scrollbar-thumb { background:#26262b; border:0; }
  html[data-theme] .setup-step { display:none; flex-direction:column; gap:10px; }
  html[data-theme] .setup-step.active { display:flex; }
  html[data-theme] .setup-title { margin:0; font-size:20px; font-weight:600; letter-spacing:-.03em; line-height:1.15; color:#f4f4f5; }
  html[data-theme] .setup-lede { margin:0; font-size:12px; line-height:1.5; color:#a1a1aa; }
  html[data-theme] .setup-tiles { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; }
  html[data-theme] .setup-tile { border:1px solid #1e1e22; background:#0b0b0d; padding:10px 11px; display:flex; flex-direction:column; gap:3px; min-width:0; }
  html[data-theme] .setup-tile-k { display:none !important; }
  html[data-theme] .setup-tile-t { font-size:12.5px; font-weight:600; color:#f4f4f5; }
  html[data-theme] .setup-tile-d { font-size:11px; line-height:1.45; color:#71717a; }
  html[data-theme] .setup-privacy { margin:2px 0 0; font-size:11px; line-height:1.5; color:#71717a; }
  html[data-theme] .setup-note { margin:0; font-size:11px; line-height:1.5; color:#71717a; }
  html[data-theme] .setup-stack { display:flex; flex-direction:column; gap:10px; min-width:0; }
  html[data-theme] .setup-cols { display:grid; grid-template-columns:minmax(0,1.06fr) minmax(0,.94fr); gap:14px; align-items:start; }
  html[data-theme] .setup-field { display:flex; flex-direction:column; gap:5px; min-width:0; }
  html[data-theme] .setup-field-label, html[data-theme] .setup-field > label {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#a1a1aa !important; margin:0;
  }
  html[data-theme] .setup-window select.setup-select, html[data-theme] .setup-window input.setup-input {
    width:100%; height:34px; padding:0 10px; background:#0e0e11 !important; color:#f4f4f5 !important; border:1px solid #26262c !important;
    border-radius:0 !important; font-size:12.5px !important; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif !important;
    outline:none; box-shadow:none !important; margin:0; transition:border-color .15s ease, box-shadow .15s ease;
  }
  html[data-theme] .setup-window input.setup-input::placeholder { color:#5b5b66 !important; }
  html[data-theme] .setup-window select.setup-select:focus, html[data-theme] .setup-window input.setup-input:focus { border-color:#60a5fa !important; box-shadow:0 0 0 3px rgba(96,165,250,.16) !important; }
  html[data-theme] .setup-layout-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  html[data-theme] .setup-layout-btn {
    display:flex; align-items:center; gap:7px; padding:7px 9px; min-height:34px; background:#0e0e11 !important;
    border:1px solid #26262c !important; color:#a1a1aa !important; font-size:12px !important; font-weight:500 !important;
    cursor:pointer; text-align:left; border-radius:0 !important; box-shadow:none !important; margin:0;
    transition:border-color .15s ease, background-color .15s ease, color .15s ease;
  }
  html[data-theme] .setup-layout-btn:hover { border-color:#3f3f48 !important; color:#f4f4f5 !important; }
  html[data-theme] .setup-layout-btn.active { border-color:#22d3ee !important; color:#f4f4f5 !important; background:#0c1719 !important; }
  html[data-theme] .setup-layout-glyph { width:22px; height:15px; flex:0 0 22px; border:1px solid #34343c; position:relative; background:#070708; }
  html[data-theme] .setup-layout-btn.active .setup-layout-glyph { border-color:#22d3ee; }
  html[data-theme] .setup-layout-glyph::after { content:""; position:absolute; background:currentColor; }
  html[data-theme] .setup-layout-btn[data-layout="top-wide"] .setup-layout-glyph::after { left:1px; right:1px; top:1px; height:4px; }
  html[data-theme] .setup-layout-btn[data-layout="side"] .setup-layout-glyph::after { right:1px; top:1px; bottom:1px; width:6px; }
  html[data-theme] .setup-layout-btn[data-layout="corner"] .setup-layout-glyph::after { right:1px; bottom:1px; width:7px; height:5px; }
  html[data-theme] .setup-layout-btn[data-layout="island"] .setup-layout-glyph::after { left:50%; bottom:1px; width:10px; height:5px; transform:translateX(-50%); }
  html[data-theme] .setup-hud-preview {
    display:flex; flex-direction:column; min-height:154px; padding:10px; border:1px solid #1e1e22; background:#050506;
  }
  html[data-theme] .setup-hud-card { width:192px; padding:8px 9px; border:1px solid #2e2e34; background:#0b0b0d; color:#f4f4f5; display:flex; flex-direction:column; gap:5px; margin-left:auto; }
  html[data-theme] .setup-hud-preview[data-layout="top-wide"] .setup-hud-card { width:100%; }
  html[data-theme] .setup-hud-preview[data-layout="side"] .setup-hud-card { width:172px; margin-left:auto; }
  html[data-theme] .setup-hud-preview[data-layout="corner"] .setup-hud-card { width:192px; margin-left:auto; margin-top:auto; }
  html[data-theme] .setup-hud-preview[data-layout="island"] .setup-hud-card { width:182px; margin:0 auto; }
  html[data-theme] .setup-hud-top { display:flex; align-items:center; gap:6px; }
  html[data-theme] .setup-hud-dot { width:7px; height:7px; flex:0 0 7px; background:#4ade80; }
  html[data-theme] .setup-hud-title { font-family:var(--mono) !important; font-size:8px !important; letter-spacing:.08em; text-transform:uppercase; color:#f4f4f5; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-hud-sub { font-family:var(--mono) !important; font-size:8px !important; color:#a1a1aa; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  html[data-theme] .setup-hud-bar { height:4px; background:#1e1e22; overflow:hidden; }
  html[data-theme] .setup-hud-bar span { display:block; width:62%; height:100%; background:#60a5fa; }
  html[data-theme] .setup-hud-actions { display:flex; gap:5px; }
  html[data-theme] .setup-hud-btn { flex:1 1 0; text-align:center; padding:3px 4px; font-family:var(--mono) !important; font-size:7.5px !important; letter-spacing:.06em; text-transform:uppercase; border:1px solid; }
  html[data-theme] .setup-hud-caption { margin-top:auto; padding-top:7px; font-family:var(--sans) !important; font-size:10.5px !important; letter-spacing:0 !important; color:#71717a; text-transform:none; }
  html[data-theme] .setup-provider-tabs { display:flex; gap:4px; border:0; border-bottom:1px solid #1a1a1e; background:transparent; }
  html[data-theme] .setup-provider-btn {
    flex:1 1 0; display:flex; align-items:center; justify-content:center; gap:6px; padding:8px 6px 7px;
    border:0; border-bottom:2px solid transparent; background:transparent !important; color:#8b8b95 !important;
    font-size:12px !important; font-weight:500 !important; cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0 0 -1px; white-space:nowrap;
  }
  html[data-theme] .setup-provider-btn:hover { color:#f4f4f5 !important; }
  html[data-theme] .setup-provider-btn.active { background:transparent !important; color:#f4f4f5 !important; border-bottom-color:#22d3ee !important; box-shadow:none !important; }
  html[data-theme] .setup-provider-btn small { font-family:var(--sans) !important; font-size:10px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#4ade80; }
  html[data-theme] .setup-tutorial {
    border:1px solid #1e1e22; background:#0b0b0d; padding:9px 11px; display:flex; flex-direction:column; gap:6px; min-width:0;
  }
  html[data-theme] .setup-tutorial-head { display:flex; align-items:baseline; justify-content:space-between; gap:3px 8px; flex-wrap:wrap; }
  html[data-theme] .setup-tutorial-title, html[data-theme] #setup-tutorial-kicker {
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:600 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#f4f4f5 !important; line-height:1.3 !important; margin:0 !important;
  }
  html[data-theme] .setup-ext { flex:0 0 auto; font-family:var(--mono) !important; font-size:10px !important; letter-spacing:0 !important; color:#60a5fa !important; text-decoration:none; white-space:nowrap; }
  html[data-theme] .setup-ext:hover { color:#93c5fd !important; text-decoration:underline; }
  html[data-theme] .setup-tutorial ol { margin:0; padding:0 0 0 16px; display:flex; flex-direction:column; gap:4px; }
  html[data-theme] .setup-tutorial li { font-size:11.5px; line-height:1.4; color:#d4d4d8; }
  html[data-theme] .setup-tutorial li::marker { font-family:var(--mono); font-size:9.5px; color:#22d3ee; }
  html[data-theme] .setup-tutorial-note { font-size:10.5px; line-height:1.45; color:#71717a; border-top:1px solid #1a1a1e; padding-top:7px; }
  html[data-theme] .setup-key-row { display:flex; gap:0; }
  html[data-theme] .setup-key-row input.setup-input { flex:1 1 auto; min-width:0; border-right:0 !important; }
  html[data-theme] .setup-eye {
    flex:0 0 auto; height:34px; padding:0 11px; border:1px solid #26262c !important; background:#141418 !important; color:#d4d4d8 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important;
    cursor:pointer; border-radius:0 !important; box-shadow:none !important; margin:0;
  }
  html[data-theme] .setup-eye:hover { color:#f4f4f5 !important; border-color:#3f3f48 !important; }
  html[data-theme] .setup-status { font-size:11.5px; line-height:1.45; color:#71717a; min-height:32px; }
  html[data-theme] .setup-status.ok { color:#4ade80; }
  html[data-theme] .setup-status.err { color:#f87171; }
  html[data-theme] .setup-status.pending { color:#22d3ee; }
  html[data-theme] .setup-saved-note { font-size:11px; line-height:1.45; color:#a1a1aa; }
  html[data-theme] .setup-saved-note b { color:#4ade80; font-weight:500; }
  html[data-theme] .setup-support-grid { display:grid; grid-template-columns:1fr 1fr; gap:6px; }
  html[data-theme] .setup-support {
    display:flex; align-items:center; gap:8px; padding:7px 9px; border:1px solid #26262c; background:#0e0e11;
    font-size:11.5px; color:#d4d4d8; cursor:pointer; min-height:34px;
  }
  html[data-theme] .setup-support:hover { border-color:#3f3f48; }
  html[data-theme] .setup-support input { margin:0; accent-color:#4ade80; }
  html[data-theme] .setup-summary { border:1px solid #1e1e22; background:#0b0b0d; }
  html[data-theme] .setup-summary-row { display:grid; grid-template-columns:92px minmax(0,1fr); gap:10px; padding:9px 12px; border-bottom:1px solid #1a1a1e; align-items:baseline; }
  html[data-theme] .setup-summary-row:last-child { border-bottom:0; }
  html[data-theme] .setup-summary-k { font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important; text-transform:none !important; color:#71717a !important; }
  html[data-theme] .setup-summary-v { font-size:12px; color:#f4f4f5; line-height:1.4; }
  html[data-theme] .setup-summary-v small { display:block; font-size:11px; color:#71717a; margin-top:1px; }
  html[data-theme] .setup-foot { display:flex; align-items:center; gap:10px; padding:10px 20px 12px; border-top:1px solid #17171b; background:transparent; flex:0 0 auto; }
  html[data-theme] .setup-link {
    border:0; background:transparent !important; padding:4px 0; box-shadow:none !important; border-radius:0 !important;
    font-family:var(--sans) !important; font-size:11.5px !important; font-weight:500 !important; letter-spacing:0 !important;
    text-transform:none !important; color:#71717a !important; cursor:pointer; white-space:nowrap; margin:0;
  }
  html[data-theme] .setup-link:hover { color:#f4f4f5 !important; }
  html[data-theme] .setup-foot-note { flex:1 1 auto; min-width:0; font-family:var(--sans) !important; font-size:11px !important; letter-spacing:0 !important; color:#71717a; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
  html[data-theme] .setup-foot-actions { display:flex; gap:8px; margin-left:auto; }
  html[data-theme] .setup-foot .btn-pill { min-height:34px !important; padding:8px 16px !important; font-size:12px !important; border-radius:0 !important; margin:0 !important; }

  /* Maintenance confirmation dialog */
  html[data-theme] .maint-dialog {
    width:100%; max-width:460px; background:#0b0b0d; background-image:none; border:1px solid #2e2e34; border-radius:0;
    box-shadow:0 28px 90px rgba(0,0,0,.75); color:#f4f4f5; padding:24px; display:flex; flex-direction:column; gap:12px; text-align:left;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI Variable","Segoe UI",system-ui,sans-serif;
  }
  html[data-theme] .maint-dialog .setup-title { font-size:20px; }
  html[data-theme] .maint-dialog-desc { font-size:13px; line-height:1.6; color:#a1a1aa; margin:0; }
  html[data-theme] .maint-dialog-list { margin:0; padding:12px 14px; list-style:none; border:1px solid #1e1e22; background:#0e0e11; display:flex; flex-direction:column; gap:7px; }
  html[data-theme] .maint-dialog-list li { font-size:12.5px; line-height:1.45; color:#d4d4d8; display:flex; gap:9px; align-items:baseline; }
  html[data-theme] .maint-dialog-list li::before { content:""; width:5px; height:5px; flex:0 0 5px; background:#f87171; transform:translateY(-1px); }
  html[data-theme] .maint-dialog-list li.keep::before { background:#4ade80; }
  html[data-theme] .maint-confirm-wrap { display:flex; flex-direction:column; gap:6px; }
  html[data-theme] .maint-dialog input.setup-input {
    width:100%; height:38px; padding:0 11px; margin:0; background:#0e0e11 !important; color:#f4f4f5 !important;
    border:1px solid #26262c !important; border-radius:0 !important; font-family:var(--mono) !important; font-size:12.5px !important;
    letter-spacing:.06em; outline:none; box-shadow:none !important;
  }
  html[data-theme] .maint-dialog input.setup-input:focus { border-color:#f87171 !important; box-shadow:0 0 0 3px rgba(248,113,113,.14) !important; }
  html[data-theme] .maint-dialog input.setup-input::placeholder { color:#4a4a54 !important; }
  html[data-theme] .maint-error { min-height:0; font-family:var(--sans) !important; font-size:12px !important; color:#f87171; letter-spacing:0 !important; }
  html[data-theme] .maint-error:empty { display:none !important; }
  html[data-theme] .maint-actions { display:flex; justify-content:flex-end; gap:8px; }
  html[data-theme] .maint-actions .btn-pill { min-height:38px !important; border-radius:0 !important; padding:8px 16px !important; font-size:12.5px !important; margin:0 !important; }
  html[data-theme] .maint-closing { display:flex; flex-direction:column; gap:10px; padding:4px 0 2px; }
  html[data-theme] .maint-closing-head { display:flex; align-items:center; gap:10px; }
  html[data-theme] .maint-closing-title { font-size:13px; font-weight:500; color:#22d3ee; }
  html[data-theme] .maint-spinner { width:16px; height:16px; border:2px solid #1e1e22; border-top-color:#22d3ee; border-radius:50%; animation:maint-spin .8s linear infinite; flex:0 0 16px; }
  @keyframes maint-spin { to { transform:rotate(360deg); } }

  /* Responsive */
  @media (max-width:980px) {
    html[data-theme] .app-shell { grid-template-columns:200px minmax(0,1fr) !important; }
    html[data-theme] .provider-grid { grid-template-columns:1fr !important; }
    html[data-theme] .sub-grid { grid-template-columns:1fr !important; gap:20px !important; }
    html[data-theme] .dashboard-ai-card { padding-right:0 !important; border-right:0 !important; padding-bottom:20px !important; border-bottom:1px solid #1a1a1e !important; }
    html[data-theme] .session-box { padding-left:0 !important; }
    html[data-theme] .x3-swatch-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
  }
  @media (max-width:820px) {
    html[data-theme] .app-shell { grid-template-columns:1fr !important; height:auto !important; min-height:100vh !important; }
    html[data-theme] body { overflow:auto !important; }
    html[data-theme] .sidebar { position:sticky; top:0; z-index:30; height:auto !important; flex-direction:row !important; align-items:center !important; flex-wrap:wrap !important; gap:6px !important; padding:10px 12px !important; border-right:0 !important; border-bottom:1px solid #1e1e22 !important; }
    html[data-theme] .sidebar-brand { padding:0 10px 0 0 !important; }
    html[data-theme] .brand-sub { display:none !important; }
    html[data-theme] .sidebar-nav { flex-direction:row !important; gap:4px !important; flex-wrap:wrap; }
    html[data-theme] .sidebar-spacer { display:none !important; }
    html[data-theme] .sidebar-status { display:none !important; }
    html[data-theme] .nav-btn { min-height:34px !important; padding:0 10px !important; font-size:12px !important; }
    html[data-theme] .nav-btn.active { box-shadow:inset 0 -2px 0 #22d3ee !important; }
    html[data-theme] .main-content { height:auto !important; min-height:calc(100vh - 55px) !important; overflow:visible !important; padding:22px 16px 32px !important; }
    html[data-theme] .sidebar-settings { margin-left:auto !important; }
  }
  @media (max-width:680px) {
    html[data-theme] .dashboard-page .form-grid, html[data-theme] .settings-card .form-grid, html[data-theme] .profile-create-grid { grid-template-columns:1fr !important; }
    html[data-theme] .usage-grid, html[data-theme] .usage-panel .usage-grid { grid-template-columns:repeat(2,minmax(0,1fr)) !important; row-gap:18px !important; }
    html[data-theme] .usage-stat, html[data-theme] .usage-panel .usage-stat { border-right:0 !important; padding:0 16px !important; }
    html[data-theme] .usage-stat:nth-child(odd), html[data-theme] .usage-panel .usage-stat:nth-child(odd) { padding-left:0 !important; }
    html[data-theme] .usage-stat:nth-child(even), html[data-theme] .usage-panel .usage-stat:nth-child(even) { border-left:1px solid #1a1a1e !important; }
    html[data-theme] .browser-support-grid { display:grid !important; grid-template-columns:repeat(2,minmax(0,1fr)) !important; }
    html[data-theme] .page-header { flex-direction:column !important; align-items:flex-start !important; gap:12px !important; }
    html[data-theme] .footer-bar { align-items:stretch !important; flex-direction:column !important; }
    html[data-theme] .footer-actions { width:100%; }
    html[data-theme] .validation-hint { text-align:left !important; flex-basis:auto !important; }
    html[data-theme] .btn-launch { width:100%; }
    html[data-theme] .profile-current-field { flex-wrap:wrap !important; }
    html[data-theme] .profile-current-field .input { flex-basis:calc(100% - 100px) !important; }
    html[data-theme] .tab-bar { gap:18px !important; overflow-x:auto; }
    html[data-theme] .tab-btn { white-space:nowrap; font-size:12.5px !important; }
    html[data-theme] .setup-cols { grid-template-columns:1fr !important; }
    html[data-theme] .maint-card .btn-pill { width:100%; }
  }
  @media (max-height:440px) {
    html[data-theme] .setup-window { height:388px; }
  }
  @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; } }

  /* ══════════════════════════════════════════════════════════════════
     MINIMAL UI THEME — flat surfaces, neutral accents, calm spacing.
     Placed last so it wins over the legacy theme layers above.
     ══════════════════════════════════════════════════════════════════ */
  html[data-theme] {
    --bg: #0a0a0c !important;
    --bg-grad: #0a0a0c !important;
    --bg-pattern: none !important;
    --card: #101013 !important;
    --card-border: #1e1e24 !important;
    --surface: #141418 !important;
    --surface-hover: #1a1a20 !important;
    --text: #ececef !important;
    --muted: #8a8a95 !important;
    --pill-bg: #fafafa !important;
    --pill-text: #0a0a0c !important;
    --pill-soft-bg: #17171c !important;
    --pill-soft-text: #e4e4e7 !important;
    --indigo: #e4e4e7 !important;
    --coral: #f87171 !important;
    --mint: #86efac !important;
    --info: #d4d4d8 !important;
    --success: #86efac !important;
    --warning: #fcd34d !important;
    --error: #f87171 !important;
    --accent-grad: none !important;
    --ts-line: #1e1e24 !important;
    --ts-panel: #101013 !important;
    --ts-panel-strong: #121216 !important;
    --shadow: none !important;
    --shadow-sm: none !important;
    --ts-shadow: none !important;
    --danger-bg: rgba(248,113,113,.08) !important;
    --danger-text: #f87171 !important;
    --skel-base: #17171c !important;
    --skel-hi: #22222a !important;
  }
  html[data-theme] *, html[data-theme] *::before, html[data-theme] *::after { box-sizing: border-box; }
  html[data-theme] body {
    background: #0a0a0c !important; background-image: none !important;
    color: #ececef !important;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI Variable", "Segoe UI", Inter, system-ui, sans-serif !important;
    -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility;
  }
  html[data-theme] [hidden] { display: none !important; }
  html[data-theme] #bg-ascii-canvas { display: none !important; }
  html[data-theme] ::selection { background: rgba(255,255,255,.18) !important; color: #fff !important; }
  html[data-theme] :focus-visible { outline: 2px solid #52525b !important; outline-offset: 2px !important; }
  html[data-theme] .icon-mask { background-color: currentColor; --icon-color: currentColor; width: 16px; height: 16px; }

  /* Shell */
  html[data-theme] .app-shell {
    background: #0a0a0c !important; background-image: none !important;
    grid-template-columns: 232px minmax(0,1fr) !important;
  }
  html[data-theme] .sidebar {
    background: #0c0c0f !important; border-right: 1px solid #191920 !important;
    padding: 20px 14px 16px !important; gap: 4px !important;
    box-shadow: none !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important;
  }
  html[data-theme] .sidebar-brand { padding: 4px 8px 20px !important; gap: 10px !important; border: 0 !important; background: transparent !important; }
  html[data-theme] .brand-icon, html[data-theme] #brand-img.brand-icon { width: 28px !important; height: 28px !important; border-radius: 7px !important; }
  html[data-theme] .brand-title { font-size: 14px !important; font-weight: 600 !important; letter-spacing: -.01em !important; color: #fafafa !important; }
  html[data-theme] .brand-sub { margin-top: 2px !important; font-size: 11px !important; font-weight: 400 !important; letter-spacing: 0 !important; text-transform: none !important; color: #6b6b76 !important; }
  html[data-theme] .sidebar-nav { display: flex !important; flex-direction: column !important; gap: 2px !important; }
  html[data-theme] .nav-btn {
    width: 100% !important; height: 36px !important; min-height: 36px !important;
    padding: 0 10px !important; border-radius: 8px !important;
    gap: 10px !important; justify-content: flex-start !important;
    background: transparent !important; border: 1px solid transparent !important;
    color: #9b9ba6 !important; font-size: 13px !important; font-weight: 500 !important;
    box-shadow: none !important; transform: none !important;
  }
  html[data-theme] .nav-btn::before, html[data-theme] .nav-btn::after { display: none !important; content: none !important; }
  html[data-theme] .nav-btn:hover { background: #141418 !important; color: #e4e4e7 !important; }
  html[data-theme] .nav-btn.active { background: #17171c !important; color: #fafafa !important; border-color: #22222a !important; box-shadow: none !important; }
  html[data-theme] .nav-btn .nav-icon { width: 16px !important; height: 16px !important; opacity: .75; }
  html[data-theme] .nav-btn.active .nav-icon { opacity: 1; }
  html[data-theme] .sidebar-status { padding: 8px 10px 10px !important; border: 0 !important; background: transparent !important; font-size: 11px !important; color: #6b6b76 !important; gap: 7px !important; }
  html[data-theme] .sidebar-status .dot { width: 6px !important; height: 6px !important; }
  html[data-theme] .sidebar-settings { margin-top: 0 !important; }

  /* Main column */
  html[data-theme] .main-content {
    padding: 34px 44px 56px !important; height: 100vh !important;
    overflow-y: auto !important; background: transparent !important;
    scrollbar-color: #26262e transparent !important;
  }
  html[data-theme] .page-header {
    max-width: 1040px !important; margin: 0 auto 24px !important;
    min-height: 0 !important; padding: 0 0 20px !important;
    border-bottom: 1px solid #1a1a1f !important;
    align-items: center !important; display: flex !important;
  }
  html[data-theme] .page-header h1, html[data-theme] #page-heading {
    margin: 0 !important; font-size: 26px !important; line-height: 1.2 !important;
    font-weight: 650 !important; letter-spacing: -.03em !important; color: #fafafa !important;
    font-family: inherit !important;
  }
  html[data-theme] #page-description { margin: 5px 0 0 !important; font-size: 13px !important; color: #8a8a95 !important; line-height: 1.45 !important; }
  html[data-theme] .page-eyebrow { display: none !important; }
  html[data-theme] .page-content { max-width: 1040px !important; margin: 0 auto !important; width: 100% !important; }
  html[data-theme] .header-metric {
    display: inline-flex !important; align-items: center !important; gap: 6px !important;
    padding: 0 !important; background: transparent !important; border: 0 !important;
    box-shadow: none !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important;
    font-size: 12px !important; color: #8a8a95 !important;
  }
  html[data-theme] .header-metric strong { color: #e4e4e7 !important; font-weight: 600 !important; font-size: 12px !important; }
  html[data-theme] .header-metric .dot { width: 6px !important; height: 6px !important; background: #4ade80 !important; }

  /* Cards */
  html[data-theme] .card, html[data-theme] .settings-card, html[data-theme] .usage-stats-card {
    background: #101013 !important; background-image: none !important;
    border: 1px solid #1e1e24 !important; border-radius: 14px !important;
    box-shadow: none !important; backdrop-filter: none !important; -webkit-backdrop-filter: none !important;
    padding: 22px 24px !important; margin-bottom: 16px !important;
  }
  html[data-theme] .usage-page { display: none; }
  html[data-theme] .usage-page.active { display: flex; flex-direction: column; gap: 16px; }
  html[data-theme] .usage-page > .card { margin-bottom: 0 !important; }
  html[data-theme] .profiles-page, html[data-theme] .dashboard-page { display: none; }
  html[data-theme] .profiles-page.active, html[data-theme] .dashboard-page.active { display: block; }
  html[data-theme] .settings-page { display: none; }
  html[data-theme] .settings-page.active { display: block; }
  html[data-theme] .card-head { display: flex !important; align-items: flex-start !important; justify-content: space-between !important; gap: 16px !important; margin: 0 0 18px !important; padding: 0 !important; border: 0 !important; }
  html[data-theme] .card-title { font-size: 15px !important; font-weight: 600 !important; letter-spacing: -.01em !important; color: #f4f4f5 !important; }
  html[data-theme] .card-sub { margin-top: 3px !important; font-size: 12.5px !important; color: #7c7c87 !important; line-height: 1.45 !important; }

  /* Typography */
  html[data-theme] .label, html[data-theme] .field .label, html[data-theme] .field > label.label {
    font-family: inherit !important; font-size: 12px !important; font-weight: 500 !important;
    letter-spacing: 0 !important; text-transform: none !important; color: #8a8a95 !important;
    display: flex !important; align-items: center !important; gap: 8px !important; line-height: 1.3 !important;
  }
  html[data-theme] .hint-small, html[data-theme] .model-note, html[data-theme] .field-error { font-size: 11.5px !important; color: #6f6f7a !important; line-height: 1.45 !important; }
  html[data-theme] .field-error:not(:empty) { color: #f87171 !important; }
  html[data-theme] .styles-head { font-size: 13px !important; font-weight: 600 !important; color: #f4f4f5 !important; }

  /* Forms */
  html[data-theme] .page-content .input, html[data-theme] .page-content .search-input, html[data-theme] .page-content select.input {
    background: #0b0b0e !important; color: #ececef !important;
    border: 1px solid #24242b !important; border-radius: 9px !important;
    min-height: 40px !important; height: 40px !important; padding: 0 12px !important;
    font-family: inherit !important; font-size: 13px !important;
    box-shadow: none !important; outline: none !important;
  }
  html[data-theme] .page-content .input::placeholder { color: #55555f !important; }
  html[data-theme] .page-content .input:hover, html[data-theme] .page-content select.input:hover { border-color: #2e2e37 !important; }
  html[data-theme] .page-content .input:focus, html[data-theme] .page-content select.input:focus, html[data-theme] .page-content .search-input:focus {
    border-color: #4a4a55 !important; box-shadow: 0 0 0 3px rgba(255,255,255,.05) !important;
  }
  html[data-theme] .page-content select.input, html[data-theme] .page-content select {
    appearance: none !important; -webkit-appearance: none !important;
    padding-right: 32px !important; cursor: pointer !important;
    background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%238a8a95' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E") !important;
    background-repeat: no-repeat !important; background-position: right 11px center !important;
  }
  html[data-theme] .page-content .input[readonly] { color: #c4c4cc !important; }
  html[data-theme] .page-content .form-grid { display: grid !important; grid-template-columns: repeat(2, minmax(0,1fr)) !important; gap: 16px 18px !important; }
  html[data-theme] .page-content .form-grid .span-2 { grid-column: 1 / -1 !important; }
  html[data-theme] .page-content .field { gap: 7px !important; }
  html[data-theme] .page-content .input-wrap { position: relative !important; display: block !important; width: 100% !important; }
  html[data-theme] .page-content .input-wrap.has-actions .input { padding-right: 112px !important; width: 100% !important; }
  html[data-theme] .page-content .input-actions { position: absolute !important; top: 50% !important; right: 5px !important; transform: translateY(-50%) !important; display: flex !important; gap: 2px !important; background: transparent !important; border: 0 !important; padding: 0 !important; }
  html[data-theme] .page-content .input-action-btn {
    height: 30px !important; min-height: 30px !important; padding: 0 8px !important;
    background: transparent !important; border: 0 !important; border-radius: 6px !important;
    color: #9b9ba6 !important; font-size: 12px !important; font-weight: 500 !important; box-shadow: none !important;
  }
  html[data-theme] .page-content .input-action-btn:hover { background: #1c1c22 !important; color: #fafafa !important; }
  html[data-theme] .page-content .input-action-danger { color: #f87171 !important; }
  html[data-theme] .page-content .sec-badge {
    display: inline-flex !important; align-items: center !important;
    background: #17171c !important; color: #8a8a95 !important; border: 1px solid #24242b !important;
    border-radius: 999px !important; font-size: 10.5px !important; font-weight: 500 !important;
    letter-spacing: 0 !important; text-transform: none !important; padding: 2px 8px !important; white-space: nowrap;
  }

  /* Buttons */
  html[data-theme] .btn-pill {
    display: inline-flex !important; align-items: center !important; justify-content: center !important; gap: 7px !important;
    height: 36px !important; min-height: 36px !important; padding: 0 14px !important;
    border-radius: 9px !important; font-family: inherit !important; font-size: 12.5px !important; font-weight: 550 !important;
    line-height: 1 !important; white-space: nowrap !important; box-shadow: none !important; transform: none !important;
    transition: background-color .14s ease, border-color .14s ease, color .14s ease !important;
  }
  html[data-theme] .btn-pill:hover { transform: none !important; filter: none !important; }
  html[data-theme] .btn-pill.btn-dark, html[data-theme] .btn-dark {
    background: #fafafa !important; color: #0a0a0c !important; border: 1px solid #fafafa !important;
  }
  html[data-theme] .btn-pill.btn-dark:hover, html[data-theme] .btn-dark:hover { background: #e4e4e7 !important; border-color: #e4e4e7 !important; }
  html[data-theme] .btn-pill.btn-soft, html[data-theme] .btn-soft {
    background: transparent !important; color: #d4d4d8 !important; border: 1px solid #2a2a32 !important;
  }
  html[data-theme] .btn-pill.btn-soft:hover, html[data-theme] .btn-soft:hover { background: #17171c !important; border-color: #3a3a45 !important; color: #fafafa !important; }
  html[data-theme] .btn-pill.btn-danger, html[data-theme] .btn-danger,
  html[data-theme] .btn-pill.btn-danger-outline, html[data-theme] .btn-danger-outline {
    background: transparent !important; color: #f87171 !important; border: 1px solid rgba(248,113,113,.28) !important;
  }
  html[data-theme] .btn-pill.btn-danger:hover, html[data-theme] .btn-danger:hover,
  html[data-theme] .btn-pill.btn-danger-outline:hover, html[data-theme] .btn-danger-outline:hover { background: rgba(248,113,113,.08) !important; border-color: rgba(248,113,113,.45) !important; }
  html[data-theme] .btn-pill.btn-solid-danger { background: #ef4444 !important; color: #fff !important; border: 1px solid #ef4444 !important; }
  html[data-theme] .btn-pill.btn-solid-danger:hover { background: #dc2626 !important; border-color: #dc2626 !important; }
  html[data-theme] .btn-pill:disabled, html[data-theme] .btn-launch:disabled { opacity: .4 !important; cursor: not-allowed !important; }
  html[data-theme] .btn-launch {
    display: inline-flex !important; align-items: center !important; justify-content: center !important; gap: 8px !important;
    height: 40px !important; min-height: 40px !important; padding: 0 18px !important;
    border-radius: 10px !important; background: #fafafa !important; color: #0a0a0c !important;
    border: 1px solid #fafafa !important; font-family: inherit !important; font-size: 13px !important; font-weight: 600 !important;
    box-shadow: none !important; white-space: nowrap !important;
  }
  html[data-theme] .btn-launch:hover { background: #e4e4e7 !important; border-color: #e4e4e7 !important; filter: none !important; }
  html[data-theme] .btn-launch .icon-mask, html[data-theme] .btn-dark .icon-mask { color: currentColor !important; --icon-color: currentColor !important; }
  html[data-theme] .btn-launch .launch-arrow { opacity: .7; }
  html[data-theme] .close-btn {
    width: 32px !important; height: 32px !important; min-width: 32px !important;
    display: inline-flex !important; align-items: center !important; justify-content: center !important;
    background: transparent !important; color: #8a8a95 !important;
    border: 1px solid transparent !important; border-radius: 8px !important;
    font-size: 18px !important; line-height: 1 !important; box-shadow: none !important;
  }
  html[data-theme] .close-btn:hover { background: #17171c !important; color: #fafafa !important; border-color: #24242b !important; }

  /* Dashboard */
  html[data-theme] #recent-activity-wrap { margin: 0 0 18px !important; padding: 0 !important; }
  html[data-theme] #recent-activity-wrap .card-head { margin-bottom: 10px !important; }
  html[data-theme] #recent-activity-wrap .card-title { font-size: 12px !important; font-weight: 500 !important; color: #8a8a95 !important; }
  html[data-theme] .activity-row { display: flex !important; gap: 8px !important; padding: 0 0 2px !important; overflow-x: auto !important; }
  html[data-theme] .activity-card {
    padding: 9px 12px !important; border-radius: 9px !important;
    background: #101013 !important; border: 1px solid #1e1e24 !important;
    color: #c4c4cc !important; box-shadow: none !important; backdrop-filter: none !important;
    transform: none !important; white-space: nowrap !important;
  }
  html[data-theme] .activity-card:hover { border-color: #34343e !important; background: #121216 !important; transform: none !important; }
  html[data-theme] .activity-card span { color: #a1a1aa !important; font-size: 11.5px !important; }
  html[data-theme] .activity-empty { padding: 4px 0 !important; font-size: 12px !important; color: #6f6f7a !important; }
  html[data-theme] .session-card { padding-bottom: 20px !important; }
  html[data-theme] .profile-current-field { display: flex !important; align-items: center !important; gap: 8px !important; }
  html[data-theme] .profile-current-avatar { width: 40px !important; height: 40px !important; border-radius: 9px !important; background: #17171c !important; color: #e4e4e7 !important; border: 1px solid #24242b !important; font-size: 11px !important; font-weight: 600 !important; }
  html[data-theme] .key-status-box {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important;
    width: 100% !important; min-height: 40px !important; padding: 0 12px !important;
    background: #0b0b0e !important; border: 1px solid #24242b !important; border-radius: 9px !important;
    color: #d4d4d8 !important; box-shadow: none !important; cursor: pointer !important;
  }
  html[data-theme] .key-status-box:hover { border-color: #34343e !important; background: #0e0e12 !important; }
  html[data-theme] .key-status-left { display: inline-flex !important; align-items: center !important; gap: 8px !important; font-size: 13px !important; }
  html[data-theme] .key-status-left .dot, html[data-theme] .dot { width: 7px !important; height: 7px !important; border-radius: 50% !important; display: inline-block !important; }
  html[data-theme] .key-status-action { font-size: 12px !important; font-weight: 500 !important; color: #8a8a95 !important; }
  html[data-theme] .key-status-box:hover .key-status-action { color: #fafafa !important; }
  html[data-theme] .sub-grid {
    display: grid !important; grid-template-columns: minmax(0,1fr) minmax(0,1fr) !important; gap: 32px !important;
    margin-top: 22px !important; padding-top: 20px !important; border-top: 1px solid #1a1a1f !important;
  }
  html[data-theme] .styles-box, html[data-theme] .session-box {
    display: block !important; padding: 0 !important; background: transparent !important; border: 0 !important;
    border-radius: 0 !important; box-shadow: none !important; backdrop-filter: none !important; min-width: 0 !important;
  }
  html[data-theme] .session-box { display: flex !important; flex-direction: column !important; gap: 0 !important; }
  html[data-theme] .dashboard-ai-top { display: flex !important; align-items: flex-start !important; justify-content: space-between !important; gap: 12px !important; }
  html[data-theme] .dashboard-ai-provider { margin-top: 3px !important; font-size: 11.5px !important; color: #6f6f7a !important; }
  html[data-theme] .dashboard-ai-model { margin-top: 14px !important; font-size: 16px !important; font-weight: 600 !important; color: #f4f4f5 !important; letter-spacing: -.01em !important; }
  html[data-theme] .dashboard-ai-models { display: flex !important; flex-wrap: wrap !important; gap: 6px !important; margin-top: 10px !important; }
  html[data-theme] .dashboard-ai-manage {
    margin-top: 14px !important; padding: 0 !important; background: transparent !important; border: 0 !important;
    color: #a1a1aa !important; font-size: 12.5px !important; font-weight: 500 !important; cursor: pointer !important;
    display: inline-flex !important; align-items: center !important; gap: 5px !important;
  }
  html[data-theme] .dashboard-ai-manage:hover { color: #fafafa !important; }
  html[data-theme] .status-chip {
    display: inline-flex !important; align-items: center !important; gap: 5px !important;
    padding: 3px 8px !important; border-radius: 999px !important;
    font-family: inherit !important; font-size: 11px !important; font-weight: 500 !important;
    letter-spacing: 0 !important; text-transform: none !important; white-space: nowrap !important;
  }
  html[data-theme] .status-chip.status-on { background: rgba(74,222,128,.06) !important; border: 1px solid rgba(74,222,128,.24) !important; color: #86efac !important; }
  html[data-theme] .status-chip.status-on::before { display: none !important; content: none !important; }
  html[data-theme] .status-chip.status-off { background: #141418 !important; border: 1px solid #26262e !important; color: #8a8a95 !important; }
  html[data-theme] .toggle-row {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 16px !important;
    min-height: 56px !important; padding: 12px 0 !important;
    background: transparent !important; border: 0 !important; border-bottom: 1px solid #1a1a1f !important;
    border-radius: 0 !important; box-shadow: none !important; cursor: pointer !important;
  }
  html[data-theme] .toggle-row:last-child { border-bottom: 0 !important; }
  html[data-theme] .toggle-title { font-size: 13px !important; font-weight: 500 !important; color: #e4e4e7 !important; }
  html[data-theme] #resume-sub, html[data-theme] #bookwork-sub, html[data-theme] .toggle-row .model-note { margin-top: 3px !important; font-size: 11.5px !important; color: #6f6f7a !important; }
  html[data-theme] .switch {
    position: relative !important; flex: none !important;
    width: 38px !important; height: 22px !important; min-width: 38px !important;
    border-radius: 999px !important; background: #23232a !important;
    border: 1px solid #2f2f38 !important; box-shadow: none !important;
    transition: background-color .15s ease, border-color .15s ease !important;
  }
  html[data-theme] .switch::after {
    content: "" !important; position: absolute !important; top: 50% !important; left: 3px !important;
    width: 14px !important; height: 14px !important; border-radius: 50% !important;
    background: #a1a1aa !important; box-shadow: none !important;
    transform: translateY(-50%) !important; transition: left .15s ease, background-color .15s ease !important;
  }
  html[data-theme] .switch.on { background: #fafafa !important; border-color: #fafafa !important; }
  html[data-theme] .switch.on::after { left: 19px !important; background: #0a0a0c !important; transform: translateY(-50%) !important; }
  html[data-theme] .footer-bar {
    margin-top: 22px !important; padding-top: 18px !important;
    border-top: 1px solid #1a1a1f !important;
    display: flex !important; align-items: center !important; justify-content: space-between !important;
    gap: 12px !important; flex-wrap: wrap !important;
  }
  html[data-theme] .footer-actions { display: flex !important; align-items: center !important; gap: 12px !important; flex-wrap: wrap !important; }
  html[data-theme] .validation-hint { font-size: 12px !important; color: #86efac !important; }
  html[data-theme] .toast { font-size: 12px !important; color: #86efac !important; }
  html[data-theme] .toast.is-error, html[data-theme] .toast.error { color: #f87171 !important; }

  /* Profiles */
  html[data-theme] .profiles-card { padding-bottom: 14px !important; }
  html[data-theme] .profiles-page .card-head { margin-bottom: 16px !important; }
  html[data-theme] .profile-create-panel {
    margin: 0 0 16px !important; padding: 16px !important;
    background: #0c0c0f !important; border: 1px solid #24242b !important; border-radius: 12px !important;
  }
  html[data-theme] .profile-create-grid { display: grid !important; grid-template-columns: repeat(2, minmax(0,1fr)) !important; gap: 14px 16px !important; margin: 14px 0 !important; }
  html[data-theme] .profile-create-footer { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; }
  html[data-theme] .profile-active-card {
    margin: 0 0 4px !important; padding: 14px 16px !important;
    background: #0c0c0f !important; border: 1px solid #1e1e24 !important; border-radius: 12px !important;
  }
  html[data-theme] .profile-active-head { margin-bottom: 10px !important; }
  html[data-theme] .profile-active-kicker { font-size: 11px !important; font-weight: 500 !important; color: #6f6f7a !important; text-transform: none !important; letter-spacing: 0 !important; display: inline-flex !important; align-items: center !important; gap: 6px !important; }
  html[data-theme] .profile-selected-strip { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 16px !important; flex-wrap: wrap !important; }
  html[data-theme] .profile-selected-main { display: flex !important; align-items: center !important; gap: 12px !important; min-width: 0 !important; }
  html[data-theme] .profile-selected-avatar { width: 38px !important; height: 38px !important; border-radius: 9px !important; background: #17171c !important; border: 1px solid #24242b !important; color: #c4c4cc !important; }
  html[data-theme] .profile-selected-title { font-size: 14px !important; font-weight: 600 !important; color: #f4f4f5 !important; }
  html[data-theme] .profile-selected-meta { margin-top: 3px !important; font-size: 12px !important; color: #7c7c87 !important; }
  html[data-theme] .profile-selected-actions { display: flex !important; gap: 8px !important; }
  html[data-theme] .profile-list-head { display: flex !important; align-items: center !important; justify-content: space-between !important; margin: 16px 0 8px !important; font-size: 12px !important; color: #8a8a95 !important; }
  html[data-theme] .profile-list { display: flex !important; flex-direction: column !important; gap: 6px !important; }
  html[data-theme] .profile-item {
    background: transparent !important; border: 1px solid transparent !important; border-radius: 10px !important;
    padding: 10px 12px !important; color: #d4d4d8 !important; box-shadow: none !important;
  }
  html[data-theme] .profile-item:hover { background: #141418 !important; border-color: #22222a !important; }
  html[data-theme] .profile-item.active { background: #17171c !important; border-color: #26262e !important; color: #fafafa !important; }

  /* Usage page */
  html[data-theme] .usage-stats-card { padding: 0 !important; overflow: hidden !important; }
  html[data-theme] .usage-stats-card .usage-grid { display: grid !important; grid-template-columns: repeat(4, minmax(0,1fr)) !important; gap: 0 !important; }
  html[data-theme] .usage-stats-card .usage-stat { padding: 18px 20px !important; background: transparent !important; border: 0 !important; border-right: 1px solid #1a1a1f !important; border-radius: 0 !important; box-shadow: none !important; }
  html[data-theme] .usage-stats-card .usage-stat:last-child { border-right: 0 !important; }
  html[data-theme] .usage-lbl { font-size: 11.5px !important; color: #7c7c87 !important; }
  html[data-theme] .usage-val { margin-top: 6px !important; font-size: 22px !important; font-weight: 600 !important; letter-spacing: -.02em !important; color: #fafafa !important; }
  html[data-theme] .usage-sub { margin-top: 3px !important; font-size: 11.5px !important; color: #6f6f7a !important; }

  /* Settings shell */
  html[data-theme] .settings-card { padding: 0 !important; overflow: hidden !important; }
  html[data-theme] .settings-topbar {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 16px !important;
    padding: 12px 14px 12px 20px !important; border-bottom: 1px solid #1a1a1f !important;
  }
  html[data-theme] .settings-topbar .tab-bar {
    display: flex !important; align-items: center !important; gap: 2px !important;
    width: auto !important; max-width: none !important; padding: 0 !important; margin: 0 !important;
    background: transparent !important; border: 0 !important; border-radius: 0 !important;
    overflow: visible !important; align-self: center !important;
  }
  html[data-theme] .settings-topbar .tab-btn {
    position: static !important; display: inline-flex !important; align-items: center !important; justify-content: center !important;
    height: 34px !important; min-height: 34px !important; padding: 0 12px !important;
    background: transparent !important; border: 0 !important; border-radius: 8px !important;
    color: #8a8a95 !important; font-family: inherit !important; font-size: 13px !important; font-weight: 500 !important;
    letter-spacing: 0 !important; text-transform: none !important; box-shadow: none !important; cursor: pointer !important;
  }
  html[data-theme] .settings-topbar .tab-btn::before, html[data-theme] .settings-topbar .tab-btn::after { display: none !important; content: none !important; }
  html[data-theme] .settings-topbar .tab-btn:hover { background: #17171c !important; color: #e4e4e7 !important; }
  html[data-theme] .settings-topbar .tab-btn.active { background: #1c1c22 !important; color: #fafafa !important; }
  html[data-theme] .settings-card .tab-pane { display: none !important; padding: 4px 22px 6px !important; }
  html[data-theme] .settings-card .tab-pane.active { display: block !important; }
  html[data-theme] .settings-card .settings-section {
    display: flex !important; flex-direction: column !important; gap: 14px !important;
    padding: 20px 0 !important; border: 0 !important; border-bottom: 1px solid #1a1a1f !important;
  }
  html[data-theme] .settings-card .settings-section:last-child { border-bottom: 0 !important; padding-bottom: 14px !important; }
  html[data-theme] .settings-card .section-heading { display: block !important; }
  html[data-theme] .settings-card .section-title { font-size: 14px !important; font-weight: 600 !important; color: #f4f4f5 !important; }
  html[data-theme] .settings-card .section-desc { margin-top: 3px !important; font-size: 12.5px !important; color: #7c7c87 !important; line-height: 1.45 !important; }
  html[data-theme] .settings-card .provider-grid { display: grid !important; grid-template-columns: minmax(180px, 240px) minmax(0,1fr) !important; gap: 14px !important; align-items: start !important; }
  html[data-theme] .settings-card .verify-row { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; }
  html[data-theme] .settings-card .model-manager-panel {
    display: flex !important; flex-direction: column !important; gap: 12px !important;
    padding: 14px !important; background: #0c0c0f !important;
    border: 1px solid #1c1c22 !important; border-radius: 12px !important; box-shadow: none !important;
  }
  html[data-theme] .settings-card .model-manager-heading { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; flex-wrap: wrap !important; }
  html[data-theme] .settings-card .model-manager-heading .search-input { height: 34px !important; min-height: 34px !important; width: 200px !important; max-width: 100% !important; }
  html[data-theme] .settings-card .model-manager-controls { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 10px !important; flex-wrap: wrap !important; }
  html[data-theme] .settings-card .model-filter-row { display: inline-flex !important; gap: 2px !important; padding: 3px !important; background: #101013 !important; border: 1px solid #1e1e24 !important; border-radius: 8px !important; }
  html[data-theme] .settings-card .model-filter {
    height: 26px !important; min-height: 26px !important; padding: 0 10px !important;
    background: transparent !important; border: 0 !important; border-radius: 6px !important;
    color: #8a8a95 !important; font-size: 11.5px !important; font-weight: 500 !important; box-shadow: none !important;
  }
  html[data-theme] .settings-card .model-filter.active { background: #22222a !important; color: #fafafa !important; }
  html[data-theme] .settings-card .model-list { display: flex !important; flex-direction: column !important; gap: 4px !important; max-height: 236px !important; overflow-y: auto !important; padding: 0 2px 0 0 !important; }
  html[data-theme] .settings-card .model-opt {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important;
    padding: 9px 11px !important; background: transparent !important;
    border: 1px solid transparent !important; border-radius: 9px !important; box-shadow: none !important;
  }
  html[data-theme] .settings-card .model-opt:hover { background: #121216 !important; border-color: #1e1e24 !important; }
  html[data-theme] .settings-card .model-opt.selected { background: #141418 !important; border-color: #2e2e37 !important; }
  html[data-theme] .settings-card .model-opt.drag-over { outline: 1px dashed #52525b !important; }
  html[data-theme] .settings-card .cap-presets { display: flex !important; gap: 6px !important; flex-wrap: wrap !important; }
  html[data-theme] .settings-card .chip-btn {
    height: 26px !important; min-height: 26px !important; padding: 0 9px !important;
    background: transparent !important; border: 1px solid #24242b !important; border-radius: 7px !important;
    color: #9b9ba6 !important; font-family: inherit !important; font-size: 11.5px !important; font-weight: 500 !important;
    box-shadow: none !important;
  }
  html[data-theme] .settings-card .chip-btn:hover { background: #17171c !important; color: #fafafa !important; }
  html[data-theme] .settings-card .cap-action-field { max-width: 320px !important; }
  html[data-theme] .settings-card .browser-support-grid { display: flex !important; flex-wrap: wrap !important; gap: 6px !important; }
  html[data-theme] .settings-card .browser-support-option {
    display: inline-flex !important; align-items: center !important; gap: 7px !important;
    height: 36px !important; padding: 0 11px !important; background: #0b0b0e !important;
    border: 1px solid #24242b !important; border-radius: 9px !important;
    color: #c4c4cc !important; font-size: 12.5px !important; cursor: pointer !important;
  }
  html[data-theme] .settings-card .browser-support-option:has(input:checked) { border-color: #4a4a55 !important; background: #141418 !important; color: #fafafa !important; }
  html[data-theme] .settings-card input[type="checkbox"] { accent-color: #fafafa !important; width: 15px !important; height: 15px !important; box-shadow: none !important; }
  html[data-theme] .settings-card .toggle-input-row {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 16px !important;
    background: transparent !important; border: 0 !important; border-radius: 0 !important; padding: 0 !important;
  }
  html[data-theme] .settings-card .toggle-input-row b { font-size: 13px !important; font-weight: 500 !important; color: #e4e4e7 !important; }
  html[data-theme] .settings-card .usage-panel {
    display: flex !important; flex-direction: column !important; gap: 14px !important;
    padding: 16px !important; background: #0c0c0f !important;
    border: 1px solid #1c1c22 !important; border-radius: 12px !important; box-shadow: none !important;
  }
  html[data-theme] .settings-card .usage-panel-head { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; flex-wrap: wrap !important; }
  html[data-theme] .settings-card .usage-panel-title { font-size: 13px !important; font-weight: 600 !important; color: #f4f4f5 !important; }
  html[data-theme] .settings-card .usage-panel-sub { margin-top: 2px !important; font-size: 11.5px !important; color: #6f6f7a !important; }
  html[data-theme] .settings-card .usage-panel-actions { display: flex !important; gap: 6px !important; }
  html[data-theme] .settings-card .usage-grid { display: grid !important; grid-template-columns: repeat(4, minmax(0,1fr)) !important; gap: 12px !important; }
  html[data-theme] .settings-card .usage-stat { padding: 0 !important; background: transparent !important; border: 0 !important; border-radius: 0 !important; box-shadow: none !important; backdrop-filter: none !important; }
  html[data-theme] .settings-card .usage-panel .usage-val { font-size: 18px !important; }
  html[data-theme] .cap-progress-labels { display: flex !important; justify-content: space-between !important; font-size: 11.5px !important; color: #8a8a95 !important; margin-bottom: 6px !important; }
  html[data-theme] .cap-bar-track { height: 5px !important; border-radius: 999px !important; background: #1c1c22 !important; overflow: hidden !important; }
  html[data-theme] .cap-bar-fill { height: 100% !important; border-radius: 999px !important; background: #fafafa !important; }

  /* Storage tab */
  html[data-theme] .settings-card .storage-panel { display: flex !important; flex-direction: column !important; gap: 0 !important; }
  html[data-theme] .settings-card .storage-head { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 16px !important; padding: 20px 0 !important; border-bottom: 1px solid #1a1a1f !important; }
  html[data-theme] .settings-card .storage-label { font-size: 14px !important; font-weight: 600 !important; color: #f4f4f5 !important; }
  html[data-theme] .settings-card .storage-total { margin-top: 4px !important; font-size: 12.5px !important; color: #8a8a95 !important; }
  html[data-theme] .settings-card .storage-total b { color: #fafafa !important; font-weight: 600 !important; }
  html[data-theme] .settings-card .storage-sub { margin-top: 2px !important; font-size: 11.5px !important; color: #6f6f7a !important; }
  html[data-theme] .settings-card .storage-details { padding: 14px 0 !important; border-bottom: 1px solid #1a1a1f !important; }
  html[data-theme] .settings-card .storage-details summary { font-size: 12.5px !important; font-weight: 500 !important; color: #a1a1aa !important; cursor: pointer !important; }
  html[data-theme] .settings-card .storage-details-body { margin-top: 12px !important; display: grid !important; grid-template-columns: repeat(2, minmax(0,1fr)) !important; gap: 18px !important; }
  html[data-theme] .settings-card .storage-section-label, html[data-theme] .settings-card .maint-section-label { font-size: 11px !important; font-weight: 500 !important; color: #6f6f7a !important; text-transform: none !important; letter-spacing: 0 !important; margin: 14px 0 6px !important; }
  html[data-theme] .settings-card .storage-section-label { margin-top: 0 !important; }
  html[data-theme] .settings-card .storage-list { display: flex !important; flex-direction: column !important; gap: 5px !important; font-size: 12px !important; }
  html[data-theme] .settings-card .maint-card {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 18px !important;
    padding: 14px 0 !important; background: transparent !important;
    border: 0 !important; border-bottom: 1px solid #1a1a1f !important; border-radius: 0 !important; box-shadow: none !important;
  }
  html[data-theme] .settings-card .maint-card:last-child { border-bottom: 0 !important; padding-bottom: 18px !important; }
  html[data-theme] .settings-card .maint-title { font-size: 13px !important; font-weight: 500 !important; color: #e4e4e7 !important; }
  html[data-theme] .settings-card .maint-card.is-danger .maint-title { color: #f87171 !important; }
  html[data-theme] .settings-card .maint-desc { margin-top: 3px !important; font-size: 12px !important; color: #7c7c87 !important; line-height: 1.5 !important; max-width: 62ch !important; }
  html[data-theme] .settings-card .modal-footer {
    display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 12px !important; flex-wrap: wrap !important;
    margin: 0 !important; padding: 13px 22px !important;
    background: #0c0c0f !important; border: 0 !important; border-top: 1px solid #1a1a1f !important;
  }
  html[data-theme] .settings-card .modal-footer-actions { display: flex !important; gap: 8px !important; margin-left: auto !important; }

  /* Dialogs & modals */
  html[data-theme] .activity-dialog, html[data-theme] .secret-dialog, html[data-theme] .maint-dialog {
    background: #101013 !important; border: 1px solid #26262e !important; border-radius: 14px !important;
    box-shadow: 0 24px 80px rgba(0,0,0,.6) !important; color: #ececef !important;
  }
  html[data-theme] .activity-detail-list { font-family: ui-monospace, "Cascadia Mono", Consolas, monospace !important; font-size: 12px !important; line-height: 1.6 !important; color: #c4c4cc !important; }
  html[data-theme] .setup-window { border-radius: 14px !important; border: 1px solid #26262e !important; box-shadow: 0 24px 80px rgba(0,0,0,.6) !important; background: #101013 !important; }

  /* Numerals & model badges */
  html[data-theme] .usage-val, html[data-theme] .usage-stat .usage-val, html[data-theme] #storage-total-size,
  html[data-theme] .page-content input[type="number"] { font-family: inherit !important; font-variant-numeric: tabular-nums; }
  html[data-theme] .model-selected-badge {
    background: #1c1c22 !important; color: #fafafa !important; border: 1px solid #2e2e37 !important;
    border-radius: 999px !important; font-size: 10.5px !important; font-weight: 500 !important; padding: 2px 8px !important;
  }
  html[data-theme] .model-tag, html[data-theme] .model-tier {
    border-radius: 999px !important; font-size: 10px !important; font-weight: 500 !important;
    padding: 1px 7px !important; border: 1px solid #26262e !important; background: #141418 !important; color: #a1a1aa !important;
  }

  /* Responsive */
  @media (max-width: 980px) {
    html[data-theme] .app-shell { grid-template-columns: 200px minmax(0,1fr) !important; }
    html[data-theme] .main-content { padding: 24px 24px 48px !important; }
    html[data-theme] .page-content .form-grid, html[data-theme] .settings-card .provider-grid,
    html[data-theme] .settings-card .usage-grid, html[data-theme] .usage-stats-card .usage-grid { grid-template-columns: repeat(2, minmax(0,1fr)) !important; }
    html[data-theme] .usage-stats-card .usage-stat:nth-child(2) { border-right: 0 !important; }
  }
  @media (max-width: 760px) {
    html[data-theme] .app-shell { display: block !important; height: auto !important; overflow: visible !important; }
    html[data-theme] .main-content { height: auto !important; overflow: visible !important; padding: 18px 14px 40px !important; }
    html[data-theme] .sub-grid, html[data-theme] .page-content .form-grid, html[data-theme] .profile-create-grid,
    html[data-theme] .settings-card .provider-grid, html[data-theme] .settings-card .usage-grid,
    html[data-theme] .usage-stats-card .usage-grid, html[data-theme] .settings-card .storage-details-body { grid-template-columns: 1fr !important; }
    html[data-theme] .settings-card .maint-card { flex-direction: column !important; align-items: flex-start !important; }
  }

</style>
</head>
<body>
  <canvas id="bg-ascii-canvas"></canvas>

  <div class="app-shell">
    <aside class="sidebar" aria-label="Primary navigation">
      <div class="sidebar-brand">
        <img id="brand-img" class="brand-icon" alt="TurboSparx" style="display:none;" onload="this.style.display='block';document.getElementById('brand-icon-fallback').style.display='none';var f=document.getElementById('app-favicon');if(f)f.href='/image.png';" onerror="this.style.display='none';document.getElementById('brand-icon-fallback').style.display='block';" />
        <span id="brand-icon-fallback" class="brand-icon icon-mask icon-brand" aria-hidden="true"></span>
        <div class="sidebar-brand-copy">
          <div class="brand-title">TurboSparx</div>
          <div class="brand-sub">Study workspace</div>
        </div>
      </div>

      <nav class="sidebar-nav" aria-label="Workspace">
        <button id="btn-dashboard" class="nav-btn nav-dashboard active" type="button">
          <span class="icon-mask nav-icon icon-dashboard" aria-hidden="true"></span>
          <span>Dashboard</span>
        </button>
        <button id="btn-profiles-page" class="nav-btn nav-profiles" type="button">
          <span class="icon-mask nav-icon icon-profiles" aria-hidden="true"></span>
          <span>Profiles</span>
        </button>
        <button id="btn-usage-page" class="nav-btn nav-usage" type="button">
          <span class="icon-mask nav-icon icon-usage" aria-hidden="true"></span>
          <span>Usage</span>
        </button>
      </nav>

      <div class="sidebar-spacer"></div>
      <div class="sidebar-status">
        <span class="dot"></span>
        <span>Saved on this PC</span>
      </div>
      <button id="btn-settings" class="nav-btn nav-settings sidebar-settings" type="button">
        <span class="icon-mask nav-icon icon-settings" aria-hidden="true"></span>
        <span>Settings</span>
      </button>
    </aside>

    <main class="main-content">
      <header class="page-header">
        <div class="page-heading-group">
          <div class="page-eyebrow" hidden></div>
          <h1 id="page-heading">Dashboard</h1>
          <p id="page-description">Manage profiles, connect a model and start a study session.</p>
        </div>
        <div class="page-header-actions">
          <div id="top-credits-pill" class="header-metric" title="Credits used this session">
            <span class="dot"></span>
            <strong id="top-credits-text">0.0 cr</strong>
            <small>this session</small>
          </div>
        </div>
      </header>

      <div class="page-content">
        <section id="dashboard-page" class="dashboard-page active">
          <div id="recent-activity-wrap">
            <div class="card-head">
              <div class="card-title">Recent sessions</div>
            </div>
            <div id="recent-activity-row" class="activity-row"><div class="activity-empty">Your recent sessions will appear here.</div></div>
          </div>

          <div class="card session-card">
            <div class="card-head">
              <div>
                <div class="card-title">Session setup</div>
                <div class="card-sub">Choose a profile and check your Sparx details before you start.</div>
              </div>
            </div>

            <div class="form-grid">
              <div class="field span-2">
                <label class="label" for="f-profile-name">Active profile</label>
                <div class="profile-current-field">
                  <span id="f-profile-avatar" class="profile-current-avatar" aria-hidden="true"><span class="icon-mask icon-profile-title"></span><span id="f-profile-avatar-text"></span></span>
                  <input id="f-profile-name" class="input" type="text" placeholder="No active profile" readonly aria-readonly="true" />
                  <button id="btn-dashboard-manage-profiles" class="btn-pill btn-soft" type="button">Manage profiles</button>
                </div>
              </div>

              <div class="field">
                <label class="label" for="f-school">School</label>
                <input id="f-school" class="input" type="text" placeholder="e.g. Tauheedul Islam Boys" autocomplete="organization" />
                <div class="field-error" id="err-school"></div>
              </div>

              <div class="field">
                <label class="label" for="f-username">Sparx username</label>
                <input id="f-username" class="input" type="text" placeholder="Username" autocomplete="username" />
                <div class="field-error" id="err-username"></div>
              </div>

              <div class="field">
                <label class="label" for="f-password">Sparx password</label>
                <div class="input-wrap has-actions">
                  <input id="f-password" class="input" type="password" placeholder="Password" autocomplete="current-password" />
                  <div class="input-actions">
                    <button id="btn-toggle-pass" class="input-action-btn" type="button">Show</button>
                  </div>
                </div>
                <div class="field-error" id="err-password"></div>
              </div>

              <div class="field">
                <label class="label" for="f-delay">Answer delay (seconds)</label>
                <input id="f-delay" class="input" type="number" min="0" max="60" step="1" value="2" />
                <div class="field-error" id="err-delay"></div>
              </div>

              <div class="field span-2">
                <span class="label">AI provider</span>
                <button id="btn-open-key-settings" class="key-status-box" type="button">
                  <span class="key-status-left">
                    <span id="key-dot" class="dot" style="background: var(--coral);"></span>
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
              </div>

              <div class="session-box">
                <div class="styles-head">Session options</div>
                <div id="resume-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Resume previous</div>
                    <div id="resume-sub">0 solved</div>
                  </div>
                  <div id="resume-switch" class="switch"></div>
                </div>
                <div id="bookwork-row" class="toggle-row">
                  <div>
                    <div class="toggle-title">Track bookwork codes</div>
                    <div id="bookwork-sub">Save answers and download a text file</div>
                  </div>
                  <div id="bookwork-switch" class="switch on"></div>
                </div>
              </div>
            </div>

            <div class="footer-bar">
              <div class="footer-actions">
                <button id="btn-save-profile" class="btn-pill btn-soft" type="button" disabled>Save changes</button>
                <button id="btn-manage-profiles" class="btn-pill btn-dark" type="button" hidden>Profiles</button>
                <span id="toast" class="toast"></span>
              </div>
              <span id="dashboard-validation-hint" class="validation-hint" role="status"></span>
              <button id="btn-launch" class="btn-launch" type="button" disabled><span class="icon-mask button-icon icon-launch" aria-hidden="true"></span><span>Start session</span><span class="launch-arrow" aria-hidden="true">&rarr;</span></button>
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
                <div class="field"><label class="label" for="new-profile-username">Sparx username</label><input id="new-profile-username" class="input" type="text" placeholder="Username" autocomplete="username" required /><div class="field-error" id="err-new-profile-username"></div></div>
                <div class="field"><label class="label" for="new-profile-password">Sparx password</label><input id="new-profile-password" class="input" type="password" placeholder="Password" autocomplete="new-password" required /><div class="field-error" id="err-new-profile-password"></div></div>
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
            <div class="card-head"><div class="card-title">Daily token usage</div></div>
            <div id="usage-chart" class="usage-chart"><div class="usage-empty">Usage history will appear after your first request.</div></div>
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
        <div id="settings-page" class="settings-page" aria-label="Settings">
          <div class="card settings-card">
            <div class="settings-topbar">
              <div class="tab-bar" role="tablist" aria-label="Settings sections">
                <button id="tab-btn-api" class="tab-btn active" type="button" data-tab="api" role="tab" aria-selected="true">AI</button>
                <button id="tab-btn-limits" class="tab-btn" type="button" data-tab="limits" role="tab" aria-selected="false">Limits</button>
                <button id="tab-btn-app" class="tab-btn" type="button" data-tab="app" role="tab" aria-selected="false">Browser &amp; HUD</button>
                <button id="tab-btn-storage" class="tab-btn" type="button" data-tab="storage" role="tab" aria-selected="false">Storage</button>
              </div>
              <button id="btn-close-settings" class="close-btn" type="button" aria-label="Return to dashboard">&times;</button>
            </div>

            <div id="tab-pane-api" class="tab-pane active">
              <section class="settings-section"><div class="section-heading">
                                <div class="section-title">AI provider</div>
                                <div class="section-desc">Choose a provider and connect its API key. Keys are stored locally in encrypted form.</div>
                              </div>
                              <div class="provider-grid">
                                <div class="field">
                                  <label class="label" for="f-provider">Provider</label>
                                  <select id="f-provider" class="input"><option value="gemini">Google Gemini</option><option value="openai">OpenAI API</option><option value="deepseek">DeepSeek</option></select>
                                </div>
                                <div class="field">
                                  <label class="label" for="f-apikey">API key <span id="key-storage-badge" class="sec-badge">Stored securely</span></label>
                                  <div class="input-wrap has-actions">
                                    <input id="f-apikey" class="input" type="password" placeholder="Paste your provider API key..." />
                                    <div class="input-actions">
                                      <button id="btn-toggle-key" class="input-action-btn" type="button">Show</button>
                                      <button id="btn-clear-key" class="input-action-btn input-action-danger" type="button">Clear</button>
                                    </div>
                                  </div>
                                  <div id="key-masked-hint" class="hint-small">This is separate from a ChatGPT or Gemini app subscription.</div>
                                </div>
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
                                  <span class="model-manager-hint">Sorted automatically: free, vision, newest</span>
                                </div>
                                <div class="model-list" id="model-list">
                                  <div class="model-note model-empty">Connect a provider key to see its models.</div>
                                </div>
                              </section>
                            </section>
            </div>

            <div id="tab-pane-limits" class="tab-pane">
              <section class="settings-section"><div class="section-heading">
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
                              </div>
                              <div class="field cap-action-field">
                                <label class="label" for="f-cap-action">When a cap is reached</label>
                                <select id="f-cap-action" class="input">
                                  <option value="pause">Pause the session</option>
                                  <option value="stop">Stop the session</option>
                                </select>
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
            </div>

            <div id="tab-pane-app" class="tab-pane">
              <section class="settings-section"><div class="section-heading">
                                <div class="section-title">Browser</div>
                                <div class="section-desc">The browser Sparx opens in. Microsoft Edge works out of the box.</div>
                              </div>
                              <div class="form-grid">
                                <div class="field">
                                  <label class="label" for="f-browser">Preferred browser</label>
                                  <select id="f-browser" class="input">
                                    <option value="auto">Automatic (recommended)</option><option value="brave">Brave</option><option value="edge">Microsoft Edge</option>
                                    <option value="chrome">Google Chrome</option><option value="firefox">Mozilla Firefox</option><option value="chromium">Playwright Chromium</option>
                                  </select>
                                  <div class="hint-small">Automatic uses the first usable browser you enable below.</div>
                                </div>
                                <div class="field">
                                  <label class="label">Browser support</label>
                                  <div class="browser-support-grid">
                                    <label class="browser-support-option"><input id="support-edge" type="checkbox" checked /><span>Microsoft Edge</span></label>
                                    <label class="browser-support-option"><input id="support-chrome" type="checkbox" /><span>Google Chrome</span></label>
                                    <label class="browser-support-option"><input id="support-firefox" type="checkbox" /><span>Firefox</span></label>
                                    <label class="browser-support-option"><input id="support-brave" type="checkbox" /><span>Brave</span></label>
                                  </div>
                                  <div class="hint-small">Only tick another browser if you want TurboSparx to download and use it.</div>
                                </div>
                              </div>
                            </section>
              <section class="settings-section"><div class="section-heading">
                                <div class="section-title">Question HUD</div>
                                <div class="section-desc">The small progress panel shown on screen while a session is running.</div>
                              </div>
                              <div class="form-grid">
                                <div class="field">
                                  <label class="label" for="f-layout">Position</label>
                                  <select id="f-layout" class="input"><option value="top-wide">Top - Long</option><option value="side">Side panel</option><option value="corner">Corner</option><option value="island">Floating island</option></select>
                                  <div class="hint-small">Applies when the next session starts.</div>
                                </div>
                                <div class="toggle-input-row">
                                  <div>
                                    <b>Smart Save</b>
                                    <div class="model-note">Uses the fastest suitable text model for written questions and a vision model when an image is detected.</div>
                                  </div>
                                  <input id="f-smart-save" type="checkbox" checked />
                                </div>
                              </div>
                            </section>
            </div>

            <div id="tab-pane-storage" class="tab-pane">

                            <div class="storage-panel">
                              <div class="storage-head">
                                <div>
                                  <div class="storage-label">Downloads &amp; cache</div>
                                  <div class="storage-total"><b id="storage-total-size">--</b> can be freed</div>
                                  <div class="storage-sub">TurboSparx downloads, browser data and cached AI answers.</div>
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

                              <div class="maint-section-label">Maintenance</div>
                              <div class="maint-card">
                                <div class="maint-copy">
                                  <div class="maint-title">Clear downloads &amp; cache</div>
                                  <div class="maint-desc">Frees space by removing downloads, browser data and cached answers. TurboSparx restarts and downloads fresh copies. Profiles, keys and usage history stay.</div>
                                </div>
                                <button id="btn-clear-cache" class="btn-pill btn-danger-outline" type="button">Clear &amp; re-download</button>
                              </div>
                              <div class="maint-card">
                                <div class="maint-copy">
                                  <div class="maint-title">Setup wizard</div>
                                  <div class="maint-desc">Walk through appearance, AI provider and browser choice again. Your profiles, keys and history stay.</div>
                                </div>
                                <button id="btn-rerun-wizard" class="btn-pill btn-soft" type="button">Run setup again</button>
                              </div>
                              <div class="maint-card is-danger">
                                <div class="maint-copy">
                                  <div class="maint-title">Uninstall TurboSparx</div>
                                  <div class="maint-desc">Closes TurboSparx and permanently deletes the whole app folder, including profiles, API keys, history and downloads. This cannot be undone.</div>
                                </div>
                                <button id="btn-uninstall-app" class="btn-pill btn-solid-danger" type="button">Uninstall</button>
                              </div>
                            </div>
                          </div>
            </div>

            <div class="modal-footer">
              <span id="settings-toast" class="toast"></span>
              <div class="modal-footer-actions">
                <button id="btn-cancel-settings" class="btn-pill btn-soft" type="button">Close</button>
                <button id="btn-save-settings" class="btn-pill btn-dark" type="button">Save changes</button>
              </div>
            </div>
          </div>
        </div>
      </div><!-- /.page-content -->
    </main>
  </div><!-- /.app-shell -->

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
      <pre id="activity-modal-detail" class="activity-detail-list"></pre>
    </div>
  </div>

  <div id="secret-accent-modal" role="dialog" aria-modal="true" aria-labelledby="secret-accent-title">
    <div class="secret-dialog">
      <div class="card-head">
        <div><div id="secret-accent-title" class="card-title">Hidden colour lab</div><div class="card-sub">Choose a custom accent colour.</div></div>
        <button id="secret-close" class="close-btn" type="button" aria-label="Close colour lab">&times;</button>
      </div>
      <div id="hsv-sv" class="hsv-sv"><div id="hsv-cursor" class="hsv-cursor" style="left:100%;top:0;"></div></div>
      <label class="label" for="hsv-hue" style="display:block;margin-top:12px;">Hue</label>
      <input id="hsv-hue" type="range" min="0" max="360" value="0" style="width:100%;" />
      <div class="secret-input-row"><input id="secret-hex" class="input" value="#ffffff" aria-label="Hex colour" placeholder="#RRGGBB" /><input id="secret-rgb" class="input" value="rgb(255, 255, 255)" aria-label="RGB colour" placeholder="RGB" /></div>
      <div class="secret-actions"><button id="secret-reset" class="btn-pill btn-soft" type="button">Reset</button><div class="secret-action-group"><button id="secret-rainbow" class="btn-pill btn-soft" type="button">Rainbow</button><button id="secret-apply" class="btn-pill btn-dark" type="button">Apply</button></div></div>
    </div>
  </div>

  <!-- First-time setup wizard: same 624 x 388 frame as the installer splash -->
  <div id="setup-wizard" class="setup-backdrop" role="dialog" aria-modal="true" aria-labelledby="setup-wizard-title">
    <div class="setup-window" id="setup-window">
      <div class="setup-head">
        <div class="setup-brand">
          <span class="setup-brand-tile" aria-hidden="true"><span class="icon-mask icon-brand"></span></span>
          <div>
            <div class="setup-kicker">Quick setup</div>
            <div class="setup-brand-name" id="setup-wizard-title">TurboSparx</div>
          </div>
        </div>
        <div class="setup-step-count">Step <b id="setup-step-now">1</b> of <span id="setup-step-total">5</span></div>
      </div>
      <div class="setup-pips" id="setup-pips" aria-hidden="true"></div>
      <div class="setup-body" id="setup-body">

        <section class="setup-step active" data-setup-step="welcome">
          <h2 class="setup-title">Welcome to TurboSparx</h2>
          <p class="setup-lede">Set up your study workspace in about a minute. Skip anything you like and change it later in Settings.</p>
          <div class="setup-tiles">
            <div class="setup-tile"><div class="setup-tile-k">01</div><div class="setup-tile-t">HUD style</div><div class="setup-tile-d">Choose how the question panel looks and where it sits.</div></div>
            <div class="setup-tile"><div class="setup-tile-k">02</div><div class="setup-tile-t">AI provider</div><div class="setup-tile-d">Connect a key for Google Gemini, OpenAI or DeepSeek.</div></div>
            <div class="setup-tile"><div class="setup-tile-k">03</div><div class="setup-tile-t">Browser</div><div class="setup-tile-d">Edge works out of the box. Add another if you prefer.</div></div>
          </div>
          <p class="setup-privacy">Everything stays on this PC. API keys are stored locally in encrypted form.</p>
        </section>

        <section class="setup-step" data-setup-step="theme">
          <h2 class="setup-title">Appearance</h2>
          <p class="setup-lede">Choose how the question HUD looks during a study session.</p>
          <div class="setup-cols">
            <div class="setup-stack">
              <div class="setup-field">
                <label for="setup-theme">HUD style</label>
                <select id="setup-theme" class="setup-select">
                  <option value="opencode-dark">X3 Carbon (recommended)</option>
                  <option value="pitch">Pitch</option>
                  <option value="dark">OKLCH Dark</option>
                  <option value="light">OKLCH Light</option>
                  <option value="bw-ascii">Dynamic ASCII</option>
                  <option value="bw-ascii-inverted">Dynamic ASCII Inverted</option>
                  <option value="cyber-mint">Cyber Mint</option>
                </select>
              </div>
              <div class="setup-field">
                <div class="setup-field-label">Position</div>
                <div class="setup-layout-grid" id="setup-layout-grid" role="group" aria-label="Question HUD position">
                  <button class="setup-layout-btn" type="button" data-layout="top-wide"><span class="setup-layout-glyph"></span>Top - Long</button>
                  <button class="setup-layout-btn" type="button" data-layout="side"><span class="setup-layout-glyph"></span>Side panel</button>
                  <button class="setup-layout-btn" type="button" data-layout="corner"><span class="setup-layout-glyph"></span>Corner</button>
                  <button class="setup-layout-btn" type="button" data-layout="island"><span class="setup-layout-glyph"></span>Floating island</button>
                </div>
              </div>
            </div>
            <div class="setup-hud-preview" id="setup-hud-preview" data-layout="corner" aria-label="Question HUD preview">
              <div class="setup-hud-card" id="setup-hud-card">
                <div class="setup-hud-top"><span class="setup-hud-dot" id="setup-hud-dot"></span><span class="setup-hud-title" id="setup-hud-title">Solving question 3</span></div>
                <div class="setup-hud-sub" id="setup-hud-sub">gemini-3.8-flash · 42 tokens</div>
                <div class="setup-hud-bar"><span id="setup-hud-bar-fill"></span></div>
                <div class="setup-hud-actions">
                  <span class="setup-hud-btn" id="setup-hud-pause">Pause</span>
                  <span class="setup-hud-btn" id="setup-hud-stop">Stop</span>
                </div>
              </div>
              <div class="setup-hud-caption">Live preview</div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="provider">
          <div class="setup-provider-tabs" role="tablist" aria-label="AI provider">
            <button class="setup-provider-btn active" type="button" data-setup-provider="gemini">Google Gemini <small>Recommended</small></button>
            <button class="setup-provider-btn" type="button" data-setup-provider="openai">OpenAI API</button>
            <button class="setup-provider-btn" type="button" data-setup-provider="deepseek">DeepSeek</button>
          </div>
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
              <label for="setup-apikey" id="setup-key-label">API key</label>
              <div class="setup-key-row">
                <input id="setup-apikey" class="setup-input" type="password" placeholder="Paste your API key..." autocomplete="off" spellcheck="false" />
                <button id="setup-key-toggle" class="setup-eye" type="button">Show</button>
              </div>
              <div id="setup-key-status" class="setup-status">Keys are stored locally in encrypted form on this Windows account.</div>
              <div id="setup-key-saved" class="setup-saved-note"></div>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="browser">
          <h2 class="setup-title">Browser</h2>
          <p class="setup-lede">Sparx opens in a browser window that TurboSparx controls.</p>
          <div class="setup-cols">
            <div class="setup-field">
              <label for="setup-browser">Preferred browser</label>
              <select id="setup-browser" class="setup-select">
                <option value="auto">Automatic (recommended)</option>
                <option value="edge">Microsoft Edge</option>
                <option value="chrome">Google Chrome</option>
                <option value="firefox">Mozilla Firefox</option>
                <option value="brave">Brave</option>
                <option value="chromium">Playwright Chromium</option>
              </select>
              <p class="setup-note">Automatic uses the first usable browser you enable. Edge is already installed on most Windows PCs.</p>
            </div>
            <div class="setup-field">
              <div class="setup-field-label">Enabled browsers</div>
              <div class="setup-support-grid">
                <label class="setup-support"><input id="setup-support-edge" type="checkbox" checked /><span>Microsoft Edge</span></label>
                <label class="setup-support"><input id="setup-support-chrome" type="checkbox" /><span>Google Chrome</span></label>
                <label class="setup-support"><input id="setup-support-firefox" type="checkbox" /><span>Mozilla Firefox</span></label>
                <label class="setup-support"><input id="setup-support-brave" type="checkbox" /><span>Brave</span></label>
              </div>
              <p class="setup-note">Extra browsers download the next time setup runs.</p>
            </div>
          </div>
        </section>

        <section class="setup-step" data-setup-step="done">
          <h2 class="setup-title">You're all set</h2>
          <p class="setup-lede">Review your choices, then finish and create your first Sparx profile.</p>
          <div class="setup-summary" id="setup-summary"></div>
          <p class="setup-note">You can change any of this later in Settings.</p>
        </section>
      </div>
      <div class="setup-foot">
        <button id="setup-skip" class="setup-link" type="button">Skip setup</button>
        <span id="setup-foot-note" class="setup-foot-note"></span>
        <div class="setup-foot-actions">
          <button id="setup-back" class="btn-pill btn-soft" type="button">Back</button>
          <button id="setup-next" class="btn-pill btn-dark" type="button">Get started</button>
        </div>
      </div>
    </div>
  </div>

  <!-- Maintenance confirmation dialog (Clear downloads & cache / Uninstall) -->
  <div id="maint-modal" class="maint-backdrop" role="dialog" aria-modal="true" aria-labelledby="maint-title">
    <div class="maint-dialog">
      <div class="setup-kicker" id="maint-kicker">Confirm action</div>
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
  const ASCII_LIGHT_SVG    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='90' height='56'%3E%3Crect width='90' height='56' fill='%23f7f7f7'/%3E%3Ctext x='4' y='15' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.34'%3E.%20:%20+%20*%20#%20%25%20@%3C/text%3E%3Ctext x='6' y='32' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.26'%3E/%20-%20%3D%20:%20.%20+%20*%3C/text%3E%3Ctext x='2' y='49' font-family='monospace' font-size='11' fill='%23181818' fill-opacity='0.32'%3E%23%20*%20.%20%5C%20:%20%25%20+%3C/text%3E%3C/svg%3E")`;
  const ASCII_DARK_SVG     = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='90' height='56'%3E%3Crect width='90' height='56' fill='%23141414'/%3E%3Ctext x='4' y='15' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.36'%3E.%20:%20+%20*%20#%20%25%20@%3C/text%3E%3Ctext x='6' y='32' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.26'%3E/%20-%20%3D%20:%20.%20+%20*%3C/text%3E%3Ctext x='2' y='49' font-family='monospace' font-size='11' fill='%23f5f5f5' fill-opacity='0.34'%3E%23%20*%20.%20%5C%20:%20%25%20+%3C/text%3E%3C/svg%3E")`;
  const GRAPHITE_LIGHT_SVG = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.18'/%3E%3Ccircle cx='18' cy='22' r='1.3' fill='%23111' opacity='0.35'/%3E%3Ccircle cx='58' cy='46' r='1.0' fill='%23111' opacity='0.28'/%3E%3Ccircle cx='95' cy='25' r='1.4' fill='%23111' opacity='0.32'/%3E%3Ccircle cx='38' cy='92' r='1.2' fill='%23111' opacity='0.30'/%3E%3Ccircle cx='88' cy='88' r='1.1' fill='%23111' opacity='0.35'/%3E%3C/svg%3E")`;
  const GRAPHITE_DARK_SVG  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.22'/%3E%3Ccircle cx='18' cy='22' r='1.3' fill='%23fff' opacity='0.34'/%3E%3Ccircle cx='58' cy='46' r='1.0' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='95' cy='25' r='1.4' fill='%23fff' opacity='0.30'/%3E%3Ccircle cx='38' cy='92' r='1.2' fill='%23fff' opacity='0.28'/%3E%3Ccircle cx='88' cy='88' r='1.1' fill='%23fff' opacity='0.34'/%3E%3C/svg%3E")`;
  const GRAIN_SVG          = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.95' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23n)' opacity='0.24'/%3E%3C/svg%3E")`;
  const CONTOUR_LIGHT_SVG  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23111' stroke-opacity='0.24' stroke-width='1.2'/%3E%3Cpath d='M-10 52 C 25 32, 68 72, 112 45 C 132 34, 145 43, 155 52' stroke='%23111' stroke-opacity='0.20' stroke-width='1.1'/%3E%3Cpath d='M-10 78 C 28 60, 70 92, 115 70 C 134 62, 145 70, 155 78' stroke='%23111' stroke-opacity='0.24' stroke-width='1.2'/%3E%3Cellipse cx='44' cy='32' rx='18' ry='10' stroke='%23111' stroke-opacity='0.22' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const CONTOUR_DARK_SVG   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23fff' stroke-opacity='0.25' stroke-width='1.2'/%3E%3Cpath d='M-10 52 C 25 32, 68 72, 112 45 C 132 34, 145 43, 155 52' stroke='%23fff' stroke-opacity='0.20' stroke-width='1.1'/%3E%3Cpath d='M-10 78 C 28 60, 70 92, 115 70 C 134 62, 145 70, 155 78' stroke='%23fff' stroke-opacity='0.25' stroke-width='1.2'/%3E%3Cellipse cx='44' cy='32' rx='18' ry='10' stroke='%23fff' stroke-opacity='0.22' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const SQGRID_LIGHT_SVG   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.4' height='2.4' fill='%23111' fill-opacity='0.28'/%3E%3C/svg%3E")`;
  const SQGRID_DARK_SVG    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.4' height='2.4' fill='%23fff' fill-opacity='0.28'/%3E%3C/svg%3E")`;

  const THEME_PRESETS = [
    {
      id: 'bw-ascii', group: 'bw', name: 'Dynamic ASCII', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.975 0 0)', bgImg: ASCII_LIGHT_SVG, bgSize: '90px 56px',
      text: 'oklch(0.14 0 0)', pillBg: 'oklch(0.99 0 0 / 0.80)',
      dots: ['oklch(0.14 0 0)', 'oklch(0.45 0 0)', 'oklch(0.70 0 0)']
    },
    {
      id: 'bw-ascii-inverted', group: 'bw', name: 'Dynamic ASCII Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.11 0 0)', bgImg: ASCII_DARK_SVG, bgSize: '90px 56px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.68 0 0)', 'oklch(0.42 0 0)']
    },
    {
      id: 'bw-graphite', group: 'bw', name: 'Speckled Graphite', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.94 0 0)', bgImg: GRAPHITE_LIGHT_SVG + ', linear-gradient(135deg in oklch, oklch(0.97 0 0), oklch(0.90 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.16 0 0)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.18 0 0)', 'oklch(0.42 0 0)', 'oklch(0.68 0 0)']
    },
    {
      id: 'bw-graphite-inverted', group: 'bw', name: 'Speckled Graphite Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.145 0 0)', bgImg: GRAPHITE_DARK_SVG + ', linear-gradient(135deg in oklch, oklch(0.18 0 0), oklch(0.11 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.80)',
      dots: ['oklch(0.95 0 0)', 'oklch(0.66 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'bw-grainy-gradient', group: 'bw', name: 'Grainy Gradients', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.93 0 0)', bgImg: GRAIN_SVG + ', radial-gradient(120% 100% at 15% 15% in oklch, oklch(0.99 0 0), oklch(0.82 0 0), oklch(0.95 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.16 0 0)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.16 0 0)', 'oklch(0.46 0 0)', 'oklch(0.75 0 0)']
    },
    {
      id: 'bw-grainy-gradient-inverted', group: 'bw', name: 'Grainy Gradients Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.13 0 0)', bgImg: GRAIN_SVG + ', radial-gradient(120% 100% at 85% 15% in oklch, oklch(0.32 0 0), oklch(0.10 0 0), oklch(0.20 0 0))', bgSize: '120px 120px, 100% 100%',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.80)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.64 0 0)', 'oklch(0.35 0 0)']
    },
    {
      id: 'bw-contours', group: 'bw', name: 'Contour Lines', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.98 0 0)', bgImg: CONTOUR_LIGHT_SVG, bgSize: '140px 90px',
      text: 'oklch(0.15 0 0)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.15 0 0)', 'oklch(0.45 0 0)', 'oklch(0.72 0 0)']
    },
    {
      id: 'bw-contours-inverted', group: 'bw', name: 'Contour Lines Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.125 0 0)', bgImg: CONTOUR_DARK_SVG, bgSize: '140px 90px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.65 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'bw-square-grid', group: 'bw', name: 'Square Dot Grids', mode: 'B&W Light', isDark: false,
      bg: 'oklch(0.98 0 0)', bgImg: SQGRID_LIGHT_SVG, bgSize: '14px 14px',
      text: 'oklch(0.15 0 0)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.15 0 0)', 'oklch(0.45 0 0)', 'oklch(0.72 0 0)']
    },
    {
      id: 'bw-square-grid-inverted', group: 'bw', name: 'Square Dot Grids Inverted', mode: 'B&W Dark', isDark: true,
      bg: 'oklch(0.125 0 0)', bgImg: SQGRID_DARK_SVG, bgSize: '14px 14px',
      text: 'oklch(0.96 0 0)', pillBg: 'oklch(0.14 0 0 / 0.82)',
      dots: ['oklch(0.96 0 0)', 'oklch(0.65 0 0)', 'oklch(0.38 0 0)']
    },
    {
      id: 'mini-dots', group: 'color', name: 'Mini Dots', mode: 'Light', isDark: false,
      bg: 'oklch(0.968 0.008 265)', bgImg: 'radial-gradient(oklch(0.20 0.025 272 / 0.14) 1.25px, transparent 1.25px)', bgSize: '12px 12px',
      text: 'oklch(0.20 0.025 272)', pillBg: 'oklch(0.99 0 0 / 0.82)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'mini-dots-inverted', group: 'color', name: 'Mini Dots Inverted', mode: 'Dark', isDark: true,
      bg: 'oklch(0.14 0.018 272)', bgImg: 'radial-gradient(oklch(0.98 0 0 / 0.15) 1.25px, transparent 1.25px)', bgSize: '12px 12px',
      text: 'oklch(0.96 0.006 270)', pillBg: 'oklch(0.18 0.02 272 / 0.84)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'light', group: 'color', name: 'OKLCH Light', mode: 'Light', isDark: false,
      bg: 'oklch(0.985 0.006 265)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 265), oklch(0.945 0.016 250))', bgSize: '100% 100%',
      text: 'oklch(0.20 0.025 272)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'dark', group: 'color', name: 'OKLCH Dark', mode: 'Dark', isDark: true,
      bg: 'oklch(0.15 0.02 272)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.13 0.02 272), oklch(0.20 0.03 268))', bgSize: '100% 100%',
      text: 'oklch(0.96 0.006 270)', pillBg: 'oklch(0.18 0.02 272 / 0.80)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.62 0.21 275)', 'oklch(0.77 0.16 168)']
    },
    {
      id: 'midnight-indigo', group: 'color', name: 'Midnight Indigo', mode: 'Dark', isDark: true,
      bg: 'oklch(0.15 0.045 268)', bgImg: 'radial-gradient(oklch(0.70 0.16 272 / 0.18) 1.2px, transparent 1.2px), linear-gradient(135deg in oklch, oklch(0.23 0.08 272), oklch(0.13 0.04 266))', bgSize: '14px 14px, 100% 100%',
      text: 'oklch(0.955 0.02 268)', pillBg: 'oklch(0.16 0.04 268 / 0.80)',
      dots: ['oklch(0.70 0.19 12)', 'oklch(0.69 0.18 275)', 'oklch(0.79 0.14 180)']
    },
    {
      id: 'nordic-frost', group: 'color', name: 'Nordic Frost', mode: 'Light', isDark: false,
      bg: 'oklch(0.95 0.015 245)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.98 0.01 245), oklch(0.91 0.03 235))', bgSize: '100% 100%',
      text: 'oklch(0.24 0.05 248)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.65 0.21 15)', 'oklch(0.62 0.18 255)', 'oklch(0.70 0.14 182)']
    },
    {
      id: 'matcha-cream', group: 'color', name: 'Matcha Cream', mode: 'Light', isDark: false,
      bg: 'oklch(0.96 0.014 130)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.98 0.01 125), oklch(0.92 0.028 140))', bgSize: '100% 100%',
      text: 'oklch(0.25 0.045 148)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.70 0.18 14)', 'oklch(0.68 0.16 158)', 'oklch(0.72 0.18 148)']
    },
    {
      id: 'cyber-mint', group: 'color', name: 'Cyber Mint', mode: 'Dark', isDark: true,
      bg: 'oklch(0.14 0.025 185)', bgImg: 'radial-gradient(oklch(0.78 0.16 168 / 0.18) 1.2px, transparent 1.2px), linear-gradient(135deg in oklch, oklch(0.20 0.045 178), oklch(0.12 0.022 188))', bgSize: '14px 14px, 100% 100%',
      text: 'oklch(0.96 0.025 178)', pillBg: 'oklch(0.14 0.025 185 / 0.80)',
      dots: ['oklch(0.68 0.20 22)', 'oklch(0.78 0.13 205)', 'oklch(0.78 0.16 168)']
    },
    {
      id: 'rose-quartz', group: 'color', name: 'Rose Quartz', mode: 'Light', isDark: false,
      bg: 'oklch(0.96 0.014 350)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.985 0.01 350), oklch(0.925 0.028 338))', bgSize: '100% 100%',
      text: 'oklch(0.25 0.045 338)', pillBg: 'oklch(0.99 0 0 / 0.78)',
      dots: ['oklch(0.65 0.21 15)', 'oklch(0.64 0.22 308)', 'oklch(0.70 0.15 162)']
    },
    {
      id: 'sunset-ember', group: 'color', name: 'Sunset Ember', mode: 'Dark', isDark: true,
      bg: 'oklch(0.16 0.022 15)', bgImg: 'linear-gradient(135deg in oklch, oklch(0.26 0.07 35), oklch(0.14 0.02 15))', bgSize: '100% 100%',
      text: 'oklch(0.96 0.015 48)', pillBg: 'oklch(0.16 0.022 15 / 0.80)',
      dots: ['oklch(0.68 0.21 16)', 'oklch(0.74 0.17 45)', 'oklch(0.84 0.16 84)']
    }
  ];
  const ALLOWED_THEME_IDS = new Set(['dark','light','bw-ascii','bw-ascii-inverted','cyber-mint','opencode-dark']);
  const retainedThemes = THEME_PRESETS.filter(theme => ALLOWED_THEME_IDS.has(theme.id));
  retainedThemes.push({ id:'pitch', group:'color', name:'Pitch', mode:'Dark · Flat', isDark:true,
    bg:'oklch(0.105 0 0)', bgImg:'none', bgSize:'100% 100%', text:'oklch(0.96 0 0)', pillBg:'oklch(0.17 0 0 / .9)',
    dots:['oklch(.96 0 0)','oklch(.65 0 0)','oklch(.30 0 0)'] });
  retainedThemes.push({ id:'opencode-dark', group:'color', name:'OpenCode Dark', mode:'Dark', isDark:true,
    bg:'#161616', bgImg:'linear-gradient(160deg, #1e1e1e 0%, #161616 46%, #0f0f0f 100%)', bgSize:'100% 100%',
    text:'#ededed', pillBg:'#1c1c1cd9', dots:['#637ef8','#7698fd','#6bd586'] });
  THEME_PRESETS.splice(0, THEME_PRESETS.length, ...retainedThemes);

  let state = {
    theme: 'opencode-dark',
    active_profile: '',
    profiles: {},
    firstRunProfileRequired: false,
    onboardingComplete: true,
    sessions: { default: { questions_solved: 0 }, profiles: {} },
    selectedModel: '',
    modelTierFilter: 'all',
    modelSearch: '',
    preferredBrowser: 'auto',
    browserSupport: ['edge'],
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
    launchCancelled: false
  };

  const asciiEngine = (() => {
    const canvas = document.getElementById('bg-ascii-canvas');
    const ctx = canvas ? canvas.getContext('2d') : null;
    const glyphs = [' ', '.', '·', ':', '-', '+', '*', '%', '#', '@', '/'];
    let rafId = null;
    let running = false;
    let inverted = false;
    let lastDraw = 0;

    function resize() {
      if (!canvas) return;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function draw(ts) {
      if (!running || !ctx || !canvas) return;
      rafId = requestAnimationFrame(draw);
      if (ts - lastDraw < 65) return;
      lastDraw = ts;

      const w = window.innerWidth;
      const h = window.innerHeight;
      ctx.clearRect(0, 0, w, h);

      const cellW = 16;
      const cellH = 20;
      const cols = Math.ceil(w / cellW) + 1;
      const rows = Math.ceil(h / cellH) + 1;
      const t = ts * 0.00055;

      ctx.font = '12px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace';
      ctx.textBaseline = 'top';

      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const v = (
            Math.sin(c * 0.16 + t * 1.3) +
            Math.cos(r * 0.21 - t * 0.9) +
            Math.sin((c + r) * 0.11 + t * 0.7)
          ) * 0.333;
          const norm = (v + 1) * 0.5;
          if (norm < 0.28) continue;
          const idx = Math.min(glyphs.length - 1, Math.floor(norm * glyphs.length));
          const ch = glyphs[idx];
          if (ch === ' ') continue;
          const alpha = (0.06 + norm * 0.18).toFixed(3);
          ctx.fillStyle = inverted ? `rgba(255,255,255,${alpha})` : `rgba(18,18,18,${alpha})`;
          ctx.fillText(ch, c * cellW, r * cellH);
        }
      }
    }

    window.addEventListener('resize', () => { if (running) resize(); });

    return {
      start(isInverted) {
        inverted = Boolean(isInverted);
        if (!canvas || !ctx) return;
        canvas.classList.add('active');
        if (!running) {
          running = true;
          resize();
          rafId = requestAnimationFrame(draw);
        }
      },
      stop() {
        running = false;
        if (rafId) cancelAnimationFrame(rafId);
        rafId = null;
        if (canvas) canvas.classList.remove('active');
      }
    };
  })();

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

  (function bindBrandImgCleaner() {
    const brandImg = document.getElementById('brand-img');
    if (brandImg) {
      if (brandImg.complete && brandImg.naturalWidth > 0) cleanBrandLogo(brandImg);
      else brandImg.addEventListener('load', () => cleanBrandLogo(brandImg));
    }
  })();

  function setToast(msg, isErr) {
    const el = document.getElementById('toast');
    el.innerText = msg || '';
    el.className = 'toast' + (isErr ? ' err' : '');
  }

  function setSettingsToast(msg, isErr) {
    const el = document.getElementById('settings-toast');
    el.innerText = msg || '';
    el.className = 'toast' + (isErr ? ' err' : '');
  }

  function refreshApiKeyBadge() {
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasKey = Object.values(providers).some(p => p && p.has_key) || Boolean((state.savedApiKey || '').trim());
    const names = Object.entries(providers).filter(([k,v]) => v && v.has_key).map(([k]) => k.toUpperCase());
    document.getElementById('key-dot').style.background = hasKey ? 'var(--mint)' : 'var(--coral)';
    document.getElementById('key-status-text').innerText = hasKey ? ('Connected: ' + names.join(', ')) : 'No provider configured';
    const badge = document.getElementById('key-storage-badge');
    if (badge) badge.innerText = hasKey ? 'Encrypted locally' : 'Not configured';
    const hint = document.getElementById('key-masked-hint');
    if (hint) hint.innerText = hasKey ? 'Provider keys are stored encrypted on this computer.' : 'Add a provider key and use Verify & load to fetch available models.';
    const provider = document.getElementById('f-provider')?.value || 'gemini';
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
    if (providerEl) providerEl.textContent = labels[provider] || provider;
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

    document.getElementById('top-credits-text').innerText = credits.toFixed(1) + ' cr';
    document.getElementById('u-credits').innerText = credits.toFixed(2) + ' cr';
    document.getElementById('u-calls').innerText = calls + ' API call' + (calls === 1 ? '' : 's');
    document.getElementById('u-tokens').innerText = totalTok.toLocaleString();
    document.getElementById('u-inout').innerText = inTok.toLocaleString() + ' in / ' + outTok.toLocaleString() + ' out';
    document.getElementById('u-cost').innerText = '$' + costUsd.toFixed(4);
    document.getElementById('u-lifetime').innerText = 'Lifetime: $' + ltCost.toFixed(4);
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
      capParts.push(`$${costUsd.toFixed(4)} / $${usdCap.toFixed(2)}`);
    }
    document.getElementById('u-cap-label').innerText = capParts.length ? capParts.join(' • ') : 'No cap configured (unlimited)';
    document.getElementById('u-cap-pct').innerText = Math.round(pct) + '%';
    document.getElementById('u-cap-fill').style.width = Math.min(100, Math.max(0, pct)).toFixed(1) + '%';
  }

  function makeThemeButton(p) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'theme-card' + (state.theme === p.id ? ' active' : '');
    btn.setAttribute('data-theme-id', p.id);

    btn.style.backgroundColor = p.bg;
    if (p.bgImg) btn.style.backgroundImage = p.bgImg;
    if (p.bgSize) btn.style.backgroundSize = p.bgSize;
    btn.style.color = p.text;

    const top = document.createElement('span');
    top.className = 'theme-card-top';

    const swatch = document.createElement('span');
    swatch.className = 'theme-swatch-dots';
    swatch.style.background = p.pillBg;
    p.dots.forEach(col => {
      const d = document.createElement('span');
      d.className = 'sw-dot';
      d.style.background = col;
      swatch.appendChild(d);
    });

    const badge = document.createElement('span');
    badge.className = 'theme-badge';
    badge.style.background = p.pillBg;
    badge.style.color = p.text;
    badge.innerText = p.mode;

    top.appendChild(swatch);
    top.appendChild(badge);

    const nameEl = document.createElement('span');
    nameEl.className = 'theme-card-name';
    nameEl.style.background = p.pillBg;
    nameEl.style.color = p.text;
    nameEl.innerText = p.name;

    btn.appendChild(top);
    btn.appendChild(nameEl);
    btn.addEventListener('click', () => setThemeFromSettings(p.id));
    return btn;
  }

  function renderThemeGrid() {
    const bwGrid = document.getElementById('theme-grid-bw');
    const colGrid = document.getElementById('theme-grid-color');
    if (bwGrid) bwGrid.innerHTML = '';
    if (colGrid) colGrid.innerHTML = '';
    THEME_PRESETS.forEach(p => {
      const btn = makeThemeButton(p);
      if (p.group === 'bw' && bwGrid) bwGrid.appendChild(btn);
      else if (colGrid) colGrid.appendChild(btn);
    });
  }

  function applyTheme(theme) {
    const valid = THEME_PRESETS.some(p => p.id === theme);
    state.theme = valid ? theme : 'opencode-dark';
    document.documentElement.setAttribute('data-theme', state.theme);
    document.querySelectorAll('.theme-card').forEach(el => {
      el.classList.toggle('active', el.getAttribute('data-theme-id') === state.theme);
    });
    if (state.theme === 'bw-ascii') asciiEngine.start(false);
    else if (state.theme === 'bw-ascii-inverted') asciiEngine.start(true);
    else asciiEngine.stop();
    if (state.theme === 'bw-ascii-inverted') applySavedAccent();
    else stopRainbowAccent();
  }

  function switchSettingsTab(tabName) {
    const tabs = ['api', 'limits', 'app', 'storage'];
    const active = tabs.includes(tabName) ? tabName : 'api';
    tabs.forEach(name => {
      const btn = document.getElementById('tab-btn-' + name);
      const pane = document.getElementById('tab-pane-' + name);
      if (btn) { btn.classList.toggle('active', name === active); btn.setAttribute('aria-selected', name === active ? 'true' : 'false'); }
      if (pane) pane.classList.toggle('active', name === active);
    });
    if (active === 'storage') loadStorageInfo();
    const saveBtn = document.getElementById('btn-save-settings');
    if (saveBtn) saveBtn.hidden = active === 'storage';
  }

  function openSettingsModal(msg, isErr, tabName) {
    const selectedProvider = state.selectedModel.includes(':') ? state.selectedModel.split(':')[0] : '';
    const providerSelect = document.getElementById('f-provider');
    if (selectedProvider && providerSelect && Array.from(providerSelect.options).some(option => option.value === selectedProvider)) {
      providerSelect.value = selectedProvider;
    }
    const activeProvider = providerSelect.value || 'gemini';
    const providerInfo = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[activeProvider]) || {};
    document.getElementById('f-apikey').value = '';
    const modelSearch = document.getElementById('model-search'); if (modelSearch) modelSearch.value = '';
    state.modelSearch = '';
    document.getElementById('f-apikey').placeholder = providerInfo.has_key ? 'Enter a new key to replace the saved key' : 'Paste your provider API key...';
    renderModelOrder();
    refreshApiKeyBadge();
    document.getElementById('f-smart-save').checked = !state.aiConfig || state.aiConfig.smart_save !== false;
    document.getElementById('f-layout').value = (state.aiConfig && state.aiConfig.layout) || 'corner';
    document.getElementById('f-browser').value = state.preferredBrowser || 'auto';
    const enabledBrowsers = new Set(state.browserSupport || ['edge']);
    ['brave','chrome','firefox','edge'].forEach(id => {
      const checkbox = document.getElementById('support-' + id);
      if (checkbox) checkbox.checked = enabledBrowsers.has(id);
    });
    const u = state.usage || {};
    document.getElementById('f-token-cap').value = u.token_cap || 0;
    document.getElementById('f-spend-cap').value = u.spending_cap_usd || 0;
    document.getElementById('f-cap-action').value = u.cap_action || 'pause';
    refreshUsageUI();
    switchSettingsTab(tabName || 'api');
    showPage('settings');
    setSettingsToast(msg || '', isErr);
  }

  function closeSettingsModal() {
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
    if (entry.tier) return entry.tier;
    const lower = String(entry.model || '').toLowerCase();
    return (entry.provider === 'gemini' && MODEL_FREE_ORDER.includes(lower)) ? 'free' : 'paid';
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

  function renderModelOrder() {
    const list = document.getElementById('model-list');
    if (!list) return;
    list.innerHTML = '';
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const provider = document.getElementById('f-provider')?.value || 'gemini';
    const providerLabels = {gemini:'Google Gemini', openai:'OpenAI', deepseek:'DeepSeek'};
    const providerCaption = document.getElementById('model-provider-caption');
    const providerEntries = sortModelEntries(order.filter(entry => entry.provider === provider));
    if (providerCaption) {
      providerCaption.textContent = 'Showing ' + (providerLabels[provider] || provider) + ' models only'
        + (providerEntries.length ? ' · ' + providerEntries.length + ' ranked automatically' : ' · none loaded');
    }
    const tierFilter = state.modelTierFilter || 'all';
    const searchText = (document.getElementById('model-search')?.value || '').trim().toLowerCase();
    state.modelSearch = searchText;
    document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
      button.classList.toggle('active', button.dataset.modelTierFilter === tierFilter);
      button.setAttribute('aria-pressed', button.dataset.modelTierFilter === tierFilter ? 'true' : 'false');
    });
    const visibleEntries = providerEntries.filter(entry => {
      const tier = modelTier(entry);
      const searchMatch = !searchText || (String(entry.name || '') + ' ' + String(entry.model || '')).toLowerCase().includes(searchText);
      return (tierFilter === 'all' || tier === tierFilter) && searchMatch;
    });
    if (!providerEntries.length) {
      list.innerHTML = '<div class="model-note model-empty">No ' + provider.toUpperCase() + ' models loaded. Add its API key, then choose <b>Verify &amp; load</b>.</div>';
      refreshDashboardAiSummary();
      return;
    }
    if (!visibleEntries.length) {
      const reason = searchText ? 'No models match that search.' : ('No ' + (tierFilter === 'all' ? '' : tierFilter + ' ') + 'models for ' + provider.toUpperCase() + '. Choose another filter.');
      list.innerHTML = '<div class="model-note model-empty">' + reason + '</div>';
      refreshDashboardAiSummary();
      return;
    }
    visibleEntries.forEach((entry, providerRankIndex) => {
      const tier = modelTier(entry);
      const row = document.createElement('button');
      row.type = 'button';
      row.className = 'model-opt';
      row.dataset.model = entry.provider + ':' + entry.model;
      row.title = 'Click to use this model. Priority is sorted automatically.';
      row.innerHTML = `<span class="model-order-num"></span><div class="model-copy"><div class="model-name"></div><div class="model-meta"><span class="model-tag"></span><span class="model-tier"></span></div></div><span class="model-selected-badge">In use</span>`;
      row.querySelector('.model-order-num').textContent = String(providerRankIndex + 1).padStart(2, '0');
      row.querySelector('.model-name').textContent = entry.name || entry.model;
      const tagEl = row.querySelector('.model-tag');
      tagEl.textContent = entry.vision ? 'Vision' : 'Text only';
      if (entry.vision) tagEl.classList.add('tag-vision');
      const tierEl = row.querySelector('.model-tier');
      tierEl.textContent = tier === 'free' ? 'Free' : 'Paid';
      tierEl.classList.add(tier === 'free' ? 'tier-free' : 'tier-paid');
      row.addEventListener('click', () => {
        state.selectedModel = entry.provider + ':' + entry.model;
        list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
      });
      list.appendChild(row);
    });
    const selectedStillAvailable = providerEntries.some(entry => (entry.provider + ':' + entry.model) === state.selectedModel);
    if (!selectedStillAvailable && providerEntries.length) state.selectedModel = providerEntries[0].provider + ':' + providerEntries[0].model;
    list.querySelectorAll('.model-opt').forEach(el => el.classList.toggle('selected', el.dataset.model === state.selectedModel));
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
      const dot = document.createElement('i');
      name.appendChild(dot);
      name.appendChild(document.createTextNode(labels[key] || p.label || key));
      const meta = document.createElement('span');
      meta.className = 'provider-status-meta';
      const count = (p.models || []).length;
      meta.textContent = 'Connected' + (count ? ' · ' + count + (count === 1 ? ' model' : ' models') : '');
      row.append(name, meta);
      el.appendChild(row);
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
    const chart=document.getElementById('usage-chart');
    if(chart){
      const hist=(u.history||[]).slice(-7); const max=Math.max(1,...hist.map(x=>Number(x.tokens||0)));
      chart.innerHTML='';
      if(!hist.length){chart.innerHTML='<div class="model-note">Usage history will appear after your first API request.</div>';}
      hist.forEach(item=>{
        const col=document.createElement('div'); col.className='usage-chart-col';
        const bar=document.createElement('div'); bar.className='usage-chart-bar';
        const amount=Number(item.tokens||0); bar.style.height=Math.max(2,(amount/max)*125)+'px'; bar.title=amount.toLocaleString()+' tokens';
        const lbl=document.createElement('div'); lbl.className='usage-chart-label'; lbl.textContent=(item.date||'').slice(5);
        col.appendChild(bar); col.appendChild(lbl); chart.appendChild(col);
      });
    }
    renderProviderStatus();
  }

  function showPage(page) {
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
    const dashboard = !usage && !settings && !profiles;
    document.getElementById('dashboard-page').classList.toggle('active', dashboard);
    document.getElementById('profiles-page').classList.toggle('active', profiles);
    document.getElementById('usage-page').classList.toggle('active', usage);
    document.getElementById('settings-page').classList.toggle('active', settings);
    document.getElementById('btn-dashboard').classList.toggle('active', dashboard);
    document.getElementById('btn-profiles-page').classList.toggle('active', profiles);
    document.getElementById('btn-usage-page').classList.toggle('active', usage);
    document.getElementById('btn-settings').classList.toggle('active', settings);
    const heading = document.getElementById('page-heading');
    const description = document.getElementById('page-description');
    if (heading) heading.textContent = settings ? 'Settings' : usage ? 'Usage' : profiles ? 'Profiles' : 'Dashboard';
    if (description) description.textContent = settings ? 'Providers, usage limits, browser and storage.' : usage ? 'A clear view of API activity, cache savings and provider status.' : profiles ? (state.firstRunProfileRequired ? 'Create your first profile to unlock your study dashboard.' : 'Create, select and manage your saved study profiles.') : 'Your study workspace and session controls.';
    const eyebrow = document.querySelector('.page-eyebrow');
    if (eyebrow) eyebrow.textContent = settings ? 'PREFERENCES' : usage ? 'ACTIVITY' : profiles ? 'SAVED PROFILES' : 'YOUR WORKSPACE';
    if (usage) renderUsagePage();
    if (profiles) renderProfilesPage();
  }

  function setResumeToggle(enabled) {
    state.resume = Boolean(enabled);
    document.getElementById('resume-switch').classList.toggle('on', state.resume);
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
    document.getElementById('bookwork-switch').classList.toggle('on', state.trackBookwork);
    document.getElementById('bookwork-sub').innerText = state.trackBookwork
      ? 'Save answers & download .txt'
      : 'Off: solve checks from the live question';
  }

  function refreshDashboardValidation() {
    const name = state.active_profile;
    const profile = name && state.profiles ? state.profiles[name] : null;
    const fieldDefs = [
      { id:'f-school', err:'err-school', msg:'School name is required.' },
      { id:'f-username', err:'err-username', msg:'Sparx username is required.' },
      { id:'f-password', err:'err-password', msg:'Sparx password is required.' }
    ];
    let formValid = Boolean(profile);
    fieldDefs.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      let msg = '';
      if (profile && !input.value.trim()) msg = field.msg;
      if (msg) formValid = false;
      errEl.textContent = msg;
      input.classList.toggle('invalid', Boolean(msg));
      input.setAttribute('aria-invalid', msg ? 'true' : 'false');
    });
    const delayInput = document.getElementById('f-delay');
    const delayErr = document.getElementById('err-delay');
    let delayMsg = '';
    if (profile && delayInput) {
      const raw = delayInput.value.trim();
      const val = Number(raw);
      if (raw === '' || !Number.isInteger(val) || val < 0 || val > 60) {
        delayMsg = 'Enter a whole number from 0 to 60.';
        formValid = false;
      }
      if (delayErr) delayErr.textContent = delayMsg;
      delayInput.classList.toggle('invalid', Boolean(delayMsg));
      delayInput.setAttribute('aria-invalid', delayMsg ? 'true' : 'false');
    } else if (delayErr) {
      delayErr.textContent = '';
      if (delayInput) { delayInput.classList.remove('invalid'); delayInput.setAttribute('aria-invalid', 'false'); }
    }
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    const order = (state.aiConfig && state.aiConfig.model_order) || [];
    const aiReady = hasProviderKey && order.length > 0 && Boolean(state.selectedModel);
    const saveBtn = document.getElementById('btn-save-profile');
    const launchBtn = document.getElementById('btn-launch');
    const hint = document.getElementById('dashboard-validation-hint');
    if (saveBtn) saveBtn.disabled = !formValid;
    if (launchBtn) launchBtn.disabled = !(formValid && aiReady);
    if (hint) {
      if (!profile) {
        hint.textContent = 'Create or select a profile on the Profiles page to continue.';
        hint.className = 'validation-hint is-error';
      } else if (!formValid) {
        hint.textContent = 'Complete the highlighted fields to enable Save and Start Session.';
        hint.className = 'validation-hint is-error';
      } else if (!aiReady) {
        hint.textContent = 'Add a provider API key and load a model in Settings to start a session.';
        hint.className = 'validation-hint is-error';
      } else {
        hint.textContent = 'Ready to start a session.';
        hint.className = 'validation-hint is-ready';
      }
    }
    return formValid;
  }

  function loadFormFromProfile(name) {
    const p = state.profiles[name];
    if (!p) return;
    state.active_profile = name;
    document.getElementById('f-profile-name').value = name;
    document.getElementById('f-school').value = p.school || '';
    document.getElementById('f-username').value = p.username || '';
    document.getElementById('f-password').value = p.password || '';
    document.getElementById('f-delay').value = (p.delay_sec !== undefined ? p.delay_sec : 2);
    selectModel(p.model || ((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || ''));
    renderModelOrder();
    setResumeToggle(Boolean(p.resume));
    refreshResumeSub(name);
    setBookworkToggle(p.track_bookwork !== undefined ? Boolean(p.track_bookwork) : true);
    renderProfiles();
    refreshDashboardValidation();
  }

  function clearForm() {
    state.active_profile = '';
    document.getElementById('f-profile-name').value = '';
    document.getElementById('f-school').value = '';
    document.getElementById('f-username').value = '';
    document.getElementById('f-password').value = '';
    document.getElementById('f-delay').value = 2;
    selectModel((state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '');
    renderModelOrder();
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

  // Deterministic X3 accent per profile name: same profile always keeps the same colour.
  const PROFILE_ACCENTS = [
    ['#0c1a1e', '#22d3ee'], ['#0c1726', '#60a5fa'], ['#0c1c13', '#4ade80'],
    ['#1c1212', '#f87171'], ['#14142a', '#818cf8'], ['#1c1710', '#fbbf24'],
    ['#10181a', '#2dd4bf'], ['#17131d', '#c084fc'], ['#1a1410', '#fb923c'],
    ['#111318', '#a1a1aa']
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
    meta.textContent = (profile.school || 'No school set') + ' · ' + (profile.username || 'No username saved') + ' · ' + solved + ' solved';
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
      item.querySelector('.profile-sub').textContent = [profile.school || 'No school set', profile.username || 'No username'].join(' · ');
      item.querySelector('.profile-solved strong').textContent = String(getSolvedForProfile(name));
      item.addEventListener('click', () => {
        loadFormFromProfile(name);
        setToast('Switched to "' + name + '"');
      });
      list.appendChild(item);
    });
    renderSelectedProfileSummary();
    const activeExists = Boolean(activeName);
    const deleteButton = document.getElementById('btn-delete-profile-page');
    const configureButton = document.getElementById('btn-open-dashboard-profile');
    if (deleteButton) deleteButton.disabled = !activeExists;
    if (configureButton) configureButton.disabled = !activeExists;
    refreshDashboardValidation();
  }

  const CREATE_PROFILE_FIELDS = [
    { id:'new-profile-name', err:'err-new-profile-name', msg:'Enter a profile name.' },
    { id:'new-profile-school', err:'err-new-profile-school', msg:'Enter your school name.' },
    { id:'new-profile-username', err:'err-new-profile-username', msg:'Enter your Sparx username.' },
    { id:'new-profile-password', err:'err-new-profile-password', msg:'Enter your Sparx password.' }
  ];

  function getCreateProfileErrors() {
    const errors = {};
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const value = input ? input.value.trim() : '';
      if (!value) errors[field.id] = field.msg;
    });
    const nameInput = document.getElementById('new-profile-name');
    const name = nameInput ? nameInput.value.trim() : '';
    if (name && Object.keys(state.profiles || {}).some(item => item.toLowerCase() === name.toLowerCase())) {
      errors['new-profile-name'] = 'A profile with that name already exists.';
    }
    return errors;
  }

  function refreshCreateValidation(showAll = false) {
    const errors = getCreateProfileErrors();
    const touched = state.createTouched || {};
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      const errEl = document.getElementById(field.err);
      if (!input || !errEl) return;
      const visible = Boolean(errors[field.id]) && (showAll || touched[field.id]);
      errEl.textContent = visible ? errors[field.id] : '';
      input.classList.toggle('invalid', visible);
      input.setAttribute('aria-invalid', visible ? 'true' : 'false');
    });
    const button = document.getElementById('btn-create-profile');
    if (button) button.disabled = Boolean(state.createProfileBusy) || Object.keys(errors).length > 0;
    return errors;
  }

  function openProfileCreate(firstRun = false) {
    const panel = document.getElementById('profile-create-panel');
    if (!panel) return;
    state.firstRunProfileRequired = Boolean(firstRun || !Object.keys(state.profiles || {}).length);
    state.createTouched = {};
    state.createProfileBusy = false;
    panel.hidden = false;
    document.getElementById('profile-create-title').innerHTML = state.firstRunProfileRequired
      ? '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create your first profile'
      : '<span class="icon-mask section-icon icon-new-profile" aria-hidden="true"></span>Create a profile';
    document.getElementById('profile-create-hint').textContent = state.firstRunProfileRequired
      ? 'All fields are required. Create a profile, then configure the rest of your study session on the dashboard.'
      : 'All fields are required. Create a separate saved study profile; session options can be changed on the dashboard.';
    document.getElementById('btn-cancel-profile-create').hidden = state.firstRunProfileRequired;
    document.getElementById('btn-create-profile').innerHTML = '<span class="icon-mask button-icon icon-new-profile" aria-hidden="true"></span>' + (state.firstRunProfileRequired ? 'Create profile &amp; continue' : 'Create profile');
    document.getElementById('profile-create-message').textContent = '';
    document.getElementById('profile-create-message').className = 'toast';
    CREATE_PROFILE_FIELDS.forEach(field => {
      const input = document.getElementById(field.id);
      if (input) { input.value = ''; input.classList.remove('invalid'); input.setAttribute('aria-invalid', 'false'); }
      const errEl = document.getElementById(field.err);
      if (errEl) errEl.textContent = '';
    });
    document.getElementById('new-profile-password').type = 'password';
    document.getElementById('btn-create-profile').disabled = true;
    document.getElementById('new-profile-name').focus();
  }

  function closeProfileCreate() {
    if (state.firstRunProfileRequired && !Object.keys(state.profiles || {}).length) return;
    document.getElementById('profile-create-panel').hidden = true;
    document.getElementById('profile-create-message').textContent = '';
  }

  async function createProfileFromPage() {
    const message = document.getElementById('profile-create-message');
    state.createTouched = {};
    CREATE_PROFILE_FIELDS.forEach(field => { state.createTouched[field.id] = true; });
    const errors = refreshCreateValidation(true);
    const firstInvalidId = Object.keys(errors)[0];
    if (firstInvalidId) {
      message.textContent = 'Complete all required fields to create the profile.';
      message.className = 'toast err';
      const input = document.getElementById(firstInvalidId);
      if (input) input.focus();
      return;
    }
    const name = document.getElementById('new-profile-name').value.trim();
    const firstRun = state.firstRunProfileRequired;
    const firstModel = (state.aiConfig.model_order[0] && state.aiConfig.model_order[0].provider + ':' + state.aiConfig.model_order[0].model) || '';
    const payload = {
      profile_name:name,
      school:document.getElementById('new-profile-school').value.trim(),
      username:document.getElementById('new-profile-username').value.trim(),
      password:document.getElementById('new-profile-password').value,
      delay_sec:2,
      model:state.selectedModel || firstModel,
      resume:false,
      track_bookwork:state.trackBookwork
    };
    state.createProfileBusy = true;
    refreshCreateValidation(true);
    message.textContent = 'Saving profile locally...';
    message.className = 'toast';
    try {
      const res = await fetch('/api/save_profile', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not create profile.');
      state.profiles = data.profiles || state.profiles;
      if (data.sessions) state.sessions = data.sessions;
      state.active_profile = name;
      state.firstRunProfileRequired = false;
      state.createProfileBusy = false;
      state.createTouched = {};
      loadFormFromProfile(name);
      document.getElementById('profile-create-panel').hidden = true;
      document.getElementById('new-profile-password').value = '';
      setToast('Created profile "' + name + '"');
      if (firstRun) showPage('dashboard');
      else { showPage('profiles'); renderProfilesPage(); }
    } catch (error) {
      message.textContent = error.message || 'Could not create profile.';
      message.className = 'toast err';
    } finally {
      state.createProfileBusy = false;
      refreshCreateValidation(true);
    }
  }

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

  function renderRecentActivity() {
    const row = document.getElementById('recent-activity-row');
    if (!row) return;
    row.innerHTML = '';
    const items = (state.recentActivity || []).slice().reverse();
    if (!items.length) { row.innerHTML = '<div class="activity-empty">No completed sessions yet.</div>'; return; }
    items.forEach(item => {
      const card = document.createElement('button'); card.type = 'button'; card.className = 'activity-card';
      const detail = document.createElement('span');
      const modelLabel = String(item.model || 'model unknown').split(':').slice(-1)[0];
      detail.textContent = `${item.profile || 'Default profile'}  •  ${item.solved || 0} solved  •  ${formatDuration(item.duration_sec)}  •  ${modelLabel}  •  ${relativeAge(item.created_at)}`;
      card.append(detail);
      card.addEventListener('click', () => openActivityDetails(item));
      row.appendChild(card);
    });
  }

  function openActivityDetails(item) {
    const title = document.getElementById('activity-modal-title');
    const sub = document.getElementById('activity-modal-sub');
    const detail = document.getElementById('activity-modal-detail');
    title.textContent = item.profile || 'Study session';
    const detailModel = String(item.model || 'Unknown model').split(':').slice(-1)[0];
    sub.textContent = `${item.solved || 0} solved · ${formatDuration(item.duration_sec)} · ${detailModel} · ${relativeAge(item.created_at)}`;
    const lines = [];
    lines.push('BOOKWORK / SESSION LOG');
    (item.bookwork || []).forEach(x => lines.push(`${x.code} = ${x.answer}`));
    if (!(item.bookwork || []).length) lines.push('No bookwork entries recorded for this session.');
    lines.push('', 'SESSION EVENTS');
    (item.logs || []).slice(-80).forEach(x => lines.push(`[${x.time || '--:--:--'}] ${x.message || ''}${x.latency_ms != null ? ` · ${x.latency_ms} ms` : ''}`));
    detail.textContent = lines.join('\n');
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
    setToast('Deleted "' + name + '"');
  }

  function gatherPayload() {
    const keyVal = (state.savedApiKey || '').trim();
    return {
      profile_name: state.active_profile || '',
      school: document.getElementById('f-school').value.trim(),
      username: document.getElementById('f-username').value.trim(),
      password: document.getElementById('f-password').value,
      api_key: keyVal,
      delay_sec: Math.max(0, parseInt(document.getElementById('f-delay').value || '2', 10) || 0),
      model: state.selectedModel,
      model_order: state.aiConfig.model_order,
      smart_save: state.aiConfig.smart_save,
      layout: state.aiConfig.layout,
      resume: state.resume,
      track_bookwork: state.trackBookwork,
      theme: state.theme
    };
  }

  document.getElementById('btn-settings').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-open-key-settings').addEventListener('click', () => {
    openSettingsModal('', false, 'api');
    setTimeout(() => document.getElementById('f-apikey').focus(), 40);
  });
  document.getElementById('btn-close-settings').addEventListener('click', closeSettingsModal);
  document.getElementById('btn-cancel-settings').addEventListener('click', closeSettingsModal);
  document.getElementById('tab-btn-api').addEventListener('click', () => switchSettingsTab('api'));
  document.getElementById('tab-btn-limits').addEventListener('click', () => switchSettingsTab('limits'));
  document.getElementById('tab-btn-app').addEventListener('click', () => switchSettingsTab('app'));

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

  document.getElementById('btn-clear-key').addEventListener('click', async () => {
    const provider = document.getElementById('f-provider').value || 'gemini';
    const res = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({provider,clear_key:true}) });
    const data = await res.json();
    if (data.ok) { state.aiConfig = data.ai_config || state.aiConfig; document.getElementById('f-apikey').value='';
      refreshApiKeyBadge(); renderModelOrder(); setSettingsToast(provider.toUpperCase() + ' key cleared'); }
    else setSettingsToast(data.error || 'Could not clear key', true);
  });

  document.getElementById('btn-reset-session-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'session' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('Session usage reset');
  });

  document.getElementById('btn-reset-all-usage').addEventListener('click', async () => {
    const res = await fetch('/api/reset_usage', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scope: 'all' })
    });
    const data = await res.json();
    if (data.usage) { state.usage = data.usage; refreshUsageUI(); }
    setSettingsToast('All usage statistics reset');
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

  async function setThemeFromSettings(next) {
    applyTheme(next);
    await fetch('/api/save_theme', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ theme: state.theme })
    });
  }

  document.getElementById('btn-save-settings').addEventListener('click', async () => {
    const tokenCap = Math.max(0, parseInt(document.getElementById('f-token-cap').value || '0', 10) || 0);
    const spendCap = Math.max(0, parseFloat(document.getElementById('f-spend-cap').value || '0') || 0);
    const capAction = document.getElementById('f-cap-action').value || 'pause';
    state.preferredBrowser = document.getElementById('f-browser').value || 'auto';
    const browserSupport = ['brave','chrome','firefox','edge'].filter(id => {
      const el = document.getElementById('support-' + id);
      return Boolean(el && el.checked);
    });
    if (['brave','chrome','firefox','edge'].includes(state.preferredBrowser) && !browserSupport.includes(state.preferredBrowser)) {
      browserSupport.push(state.preferredBrowser);
      document.getElementById('support-' + state.preferredBrowser).checked = true;
    }
    if (!browserSupport.length) {
      state.preferredBrowser = 'chromium';
      document.getElementById('f-browser').value = 'chromium';
    }
    state.browserSupport = browserSupport;
    const provider = document.getElementById('f-provider').value || 'gemini';
    const typedKey = document.getElementById('f-apikey').value.trim();
    const aiRes = await fetch('/api/save_ai_config', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ provider, api_key:typedKey, model_order:state.aiConfig.model_order,
        smart_save:document.getElementById('f-smart-save').checked, layout:document.getElementById('f-layout').value }) });
    const aiData = await aiRes.json();
    if (!aiData.ok) { setSettingsToast(aiData.error || 'Could not save provider settings', true); return; }
    if (aiData.ai_config) state.aiConfig = aiData.ai_config;
    const res = await fetch('/api/save_settings', { method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({ theme:state.theme, token_cap:tokenCap, spending_cap_usd:spendCap, cap_action:capAction,
        preferred_browser:state.preferredBrowser, browser_support:state.browserSupport }) });
    const data = await res.json();
    if (data.ok) {
      if (data.usage) state.usage = data.usage;
      renderModelOrder(); refreshApiKeyBadge(); refreshUsageUI();
      setSettingsToast('Settings saved'); setToast('Settings saved');
      document.getElementById('f-apikey').value = '';
    } else setSettingsToast(data.error || 'Could not save settings', true);
  });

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
        setSettingsToast(`Loaded ${data.models.length} models for ${provider}. Drag to set priority.`);
      }
    } catch (e) { setSettingsToast('Could not reach the provider. Check your connection and key.', true); }
    finally { btn.disabled = false; btn.innerText = 'Verify & load'; }
  });
  document.getElementById('model-search').addEventListener('input', () => renderModelOrder());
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
  });
  document.querySelectorAll('[data-model-tier-filter]').forEach(button => {
    button.addEventListener('click', () => {
      state.modelTierFilter = button.dataset.modelTierFilter || 'all';
      renderModelOrder();
    });
  });
  document.getElementById('btn-dashboard').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-profiles-page').addEventListener('click', () => showPage('profiles'));
  document.getElementById('btn-usage-page').addEventListener('click', () => showPage('usage'));
  document.getElementById('btn-open-settings-from-usage').addEventListener('click', () => openSettingsModal());
  document.getElementById('btn-dashboard-manage-profiles').addEventListener('click', () => showPage('profiles'));
  document.getElementById('btn-manage-profiles').addEventListener('click', () => showPage('profiles'));

  document.getElementById('profile-search-page').addEventListener('input', renderProfilesPage);
  document.getElementById('btn-new-profile-page').addEventListener('click', () => openProfileCreate(false));
  document.getElementById('btn-create-profile').addEventListener('click', createProfileFromPage);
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
  ['f-school', 'f-username', 'f-password', 'f-delay'].forEach(id => {
    const input = document.getElementById(id);
    if (input) input.addEventListener('input', () => refreshDashboardValidation());
  });
  document.getElementById('f-layout').addEventListener('change', async () => {
    const layout = document.getElementById('f-layout').value || 'corner';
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
  document.getElementById('btn-cancel-profile-create').addEventListener('click', closeProfileCreate);
  document.getElementById('btn-open-dashboard-profile').addEventListener('click', () => showPage('dashboard'));
  document.getElementById('btn-delete-profile-page').addEventListener('click', async () => {
    const name = state.active_profile;
    if (!name || !state.profiles[name]) return;
    if (!window.confirm('Delete profile "' + name + '" and its saved session count?')) return;
    await deleteProfileByName(name);
  });
  document.getElementById('activity-modal-close').addEventListener('click', () => document.getElementById('activity-modal').classList.remove('open'));
  document.getElementById('activity-modal').addEventListener('click', e => { if (e.target.id === 'activity-modal') e.currentTarget.classList.remove('open'); });


  document.getElementById('resume-row').addEventListener('click', () => setResumeToggle(!state.resume));
  document.getElementById('bookwork-row').addEventListener('click', () => setBookworkToggle(!state.trackBookwork));

  document.getElementById('btn-toggle-pass').addEventListener('click', () => {
    const inp = document.getElementById('f-password');
    const btn = document.getElementById('btn-toggle-pass');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.innerText = inp.type === 'password' ? 'Show' : 'Hide';
  });

  document.getElementById('btn-toggle-key').addEventListener('click', () => {
    const inp = document.getElementById('f-apikey');
    const btn = document.getElementById('btn-toggle-key');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.innerText = inp.type === 'password' ? 'Show' : 'Hide';
  });

  document.getElementById('btn-save-profile').addEventListener('click', async () => {
    const name = state.active_profile;
    if (!name || !state.profiles[name]) {
      setToast('Create or select a profile on the Profiles page first.', true);
      showPage('profiles');
      if (!Object.keys(state.profiles || {}).length) openProfileCreate(true);
      return;
    }
    if (!refreshDashboardValidation()) {
      setToast('Complete all required fields before saving.', true);
      return;
    }
    const payload = gatherPayload();
    payload.profile_name = name;
    const button = document.getElementById('btn-save-profile');
    button.disabled = true;
    try {
      const res = await fetch('/api/save_profile', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!data.ok) throw new Error(data.error || 'Could not save profile changes.');
      state.profiles = data.profiles || state.profiles;
      if (data.sessions) state.sessions = data.sessions;
      refreshResumeSub(name);
      renderProfilesPage();
      setToast('Saved changes to "' + name + '"');
    } catch (error) {
      setToast(error.message || 'Could not save profile changes.', true);
    } finally {
      refreshDashboardValidation();
    }
  });

  function cancelLaunchAnimation() {
    state.launchCancelled = true;
    document.getElementById('launch-ai-overlay').classList.remove('open');
    setToast('Launch interrupted');
  }
  document.getElementById('btn-cancel-launch').addEventListener('click', cancelLaunchAnimation);

  document.getElementById('btn-launch').addEventListener('click', async () => {
    if (!state.active_profile || !state.profiles[state.active_profile]) {
      setToast('Create or select a profile before starting a session.', true);
      showPage('profiles');
      if (!Object.keys(state.profiles || {}).length) openProfileCreate(true);
      return;
    }
    const payload = gatherPayload();
    const providers = (state.aiConfig && state.aiConfig.providers) || {};
    const hasProviderKey = Object.values(providers).some(p => p && p.has_key);
    if (!hasProviderKey || !payload.model_order.length || !state.selectedModel) {
      openSettingsModal('Add a provider key and load at least one model first', true, 'api');
      setTimeout(() => document.getElementById('f-apikey').focus(), 40);
      return;
    }
    state.launchCancelled = false;
    document.getElementById('launch-ai-overlay').classList.add('open');
    await new Promise(r => setTimeout(r, 420));
    if (state.launchCancelled) return;

    const res = await fetch('/api/launch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!data.ok) {
      document.getElementById('launch-ai-overlay').classList.remove('open');
      setToast(data.error || 'Could not launch', true);
    }
  });

  // ---------- First-time setup wizard (624 x 388) ----------
  const SETUP_STEPS = ['welcome', 'theme', 'provider', 'browser', 'done'];
  const SETUP_PIP_LABELS = ['Welcome', 'Appearance', 'Provider', 'Browser', 'Finish'];
  const SETUP_LAYOUT_LABELS = { 'top-wide': 'Top - Long', 'side': 'Side panel', 'corner': 'Corner', 'island': 'Floating island' };
  const SETUP_FOOT_NOTES = {
    welcome: 'Takes about a minute',
    theme: 'You can change this later in Settings',
    provider: 'Leave blank to skip for now',
    browser: 'You can change this later in Settings',
    done: ''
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
      note: 'Gemini is recommended because it has a free tier and understands image questions. Keys start with "AIza".'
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
    'opencode-dark': { name: 'X3 Carbon', bg: '#0b0b0d', border: '#2e2e34', text: '#f4f4f5', muted: '#a1a1aa', dot: '#4ade80', accent: '#60a5fa', track: '#1e1e22', pauseBg: 'rgba(34,211,238,.08)', pauseBorder: 'rgba(34,211,238,.4)', pauseText: '#22d3ee', stopBg: 'rgba(248,113,113,.08)', stopBorder: 'rgba(248,113,113,.4)', stopText: '#f87171' },
    'pitch': { name: 'Pitch', bg: '#0a0a0a', border: 'rgba(255,255,255,.18)', text: '#f5f5f5', muted: '#a3a3a3', dot: '#f5f5f5', accent: '#e5e5e5', track: 'rgba(255,255,255,.14)', pauseBg: 'rgba(255,255,255,.10)', pauseBorder: 'rgba(255,255,255,.28)', pauseText: '#f5f5f5', stopBg: '#f5f5f5', stopBorder: '#f5f5f5', stopText: '#0a0a0a' },
    'dark': { name: 'OKLCH Dark', bg: '#23243a', border: 'rgba(255,255,255,.14)', text: '#f0f0fa', muted: '#a9abc4', dot: '#6fe3c8', accent: '#8f86ff', track: 'rgba(255,255,255,.12)', pauseBg: 'rgba(120,110,255,.18)', pauseBorder: 'rgba(120,110,255,.4)', pauseText: '#b7b0ff', stopBg: 'rgba(255,110,110,.16)', stopBorder: 'rgba(255,110,110,.4)', stopText: '#ff9a9a' },
    'light': { name: 'OKLCH Light', bg: '#f7f7fb', border: 'rgba(30,30,60,.16)', text: '#1f2038', muted: '#62647d', dot: '#0f9f8a', accent: '#5b55d6', track: 'rgba(30,30,60,.12)', pauseBg: 'rgba(90,80,220,.10)', pauseBorder: 'rgba(90,80,220,.3)', pauseText: '#3f3ab0', stopBg: 'rgba(220,70,70,.10)', stopBorder: 'rgba(220,70,70,.3)', stopText: '#b83a3a' },
    'bw-ascii': { name: 'Dynamic ASCII', bg: '#f8f8f8', border: 'rgba(20,20,20,.18)', text: '#1a1a1a', muted: '#555555', dot: '#1a1a1a', accent: '#3a3a3a', track: 'rgba(20,20,20,.12)', pauseBg: 'rgba(20,20,20,.08)', pauseBorder: 'rgba(20,20,20,.25)', pauseText: '#1a1a1a', stopBg: '#1a1a1a', stopBorder: '#1a1a1a', stopText: '#ffffff' },
    'bw-ascii-inverted': { name: 'Dynamic ASCII Inverted', bg: '#171717', border: 'rgba(255,255,255,.2)', text: '#f5f5f5', muted: '#aaaaaa', dot: '#f5f5f5', accent: '#d4d4d4', track: 'rgba(255,255,255,.14)', pauseBg: 'rgba(255,255,255,.10)', pauseBorder: 'rgba(255,255,255,.28)', pauseText: '#f5f5f5', stopBg: '#f5f5f5', stopBorder: '#f5f5f5', stopText: '#111111' },
    'cyber-mint': { name: 'Cyber Mint', bg: '#12262a', border: 'rgba(120,240,200,.24)', text: '#e6fff8', muted: '#9cc9c0', dot: '#6ff0c8', accent: '#6fd8e8', track: 'rgba(120,240,210,.14)', pauseBg: 'rgba(110,215,235,.14)', pauseBorder: 'rgba(110,215,235,.4)', pauseText: '#9fe8f5', stopBg: 'rgba(255,120,110,.15)', stopBorder: 'rgba(255,120,110,.4)', stopText: '#ff9f96' }
  };
  const setupState = { step: 0, provider: 'gemini', theme: 'opencode-dark', layout: 'corner', providerStatus: {}, busy: false };

  function setupRenderPips() {
    const pips = document.getElementById('setup-pips');
    if (!pips) return;
    pips.innerHTML = SETUP_PIP_LABELS.map(label => '<span class="setup-pip"><i></i>' + label + '</span>').join('');
  }
  function setupNextLabel() {
    const key = SETUP_STEPS[setupState.step];
    if (key === 'welcome') return 'Get started';
    if (key === 'provider') {
      const inp = document.getElementById('setup-apikey');
      return inp && inp.value.trim() ? 'Verify & continue' : 'Continue';
    }
    if (key === 'done') return 'Finish setup';
    return 'Continue';
  }
  function setupSetBusy(busy) {
    setupState.busy = Boolean(busy);
    ['setup-next', 'setup-back', 'setup-skip'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.disabled = Boolean(busy);
    });
  }
  function setupRenderLayoutButtons() {
    document.querySelectorAll('.setup-layout-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-layout') === setupState.layout);
    });
  }
  function setupRenderHudPreview() {
    const t = SETUP_HUD_THEMES[setupState.theme] || SETUP_HUD_THEMES['opencode-dark'];
    const card = document.getElementById('setup-hud-card');
    const preview = document.getElementById('setup-hud-preview');
    if (!card || !preview) return;
    preview.setAttribute('data-layout', setupState.layout || 'corner');
    card.style.background = t.bg; card.style.borderColor = t.border; card.style.color = t.text;
    document.getElementById('setup-hud-dot').style.background = t.dot;
    document.getElementById('setup-hud-title').style.color = t.text;
    document.getElementById('setup-hud-sub').style.color = t.muted;
    const bar = document.getElementById('setup-hud-bar-fill');
    bar.style.background = t.accent; bar.parentElement.style.background = t.track;
    const pause = document.getElementById('setup-hud-pause');
    pause.style.background = t.pauseBg; pause.style.borderColor = t.pauseBorder; pause.style.color = t.pauseText;
    const stop = document.getElementById('setup-hud-stop');
    stop.style.background = t.stopBg; stop.style.borderColor = t.stopBorder; stop.style.color = t.stopText;
  }
  function setupRefreshProviderSaved() {
    const provider = setupState.provider;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const note = document.getElementById('setup-key-saved');
    if (!note) return;
    if (info.has_key) {
      const count = (info.models || []).length;
      note.innerHTML = '<b>Saved</b> ' + (info.masked || '') + (count ? ' - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded' : '') + '. Leave the field blank to keep this key.';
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
      const status = document.getElementById('setup-key-status');
      if (status) { status.className = 'setup-status'; status.textContent = 'Keys are stored locally in encrypted form on this Windows account.'; }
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
    const skip = document.getElementById('setup-skip'); if (skip) skip.hidden = key === 'done';
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES[key] || '';
  }
  function setupRenderSummary() {
    const wrap = document.getElementById('setup-summary');
    if (!wrap) return;
    const themeSel = document.getElementById('setup-theme');
    const themeLabel = themeSel && themeSel.selectedOptions.length ? themeSel.selectedOptions[0].textContent : 'X3 Carbon';
    const layoutLabel = SETUP_LAYOUT_LABELS[setupState.layout] || 'Corner';
    const provider = setupState.provider;
    const info = (state.aiConfig && state.aiConfig.providers && state.aiConfig.providers[provider]) || {};
    const models = (info.models || []).length;
    let provLine = SETUP_PROVIDERS[provider].name;
    let provSub = 'No key added yet - you can add one later in Settings';
    if (info.has_key) {
      provLine = SETUP_PROVIDERS[provider].name + ' connected';
      provSub = models ? (models + ' model' + (models === 1 ? '' : 's') + ' loaded, priority ranked automatically') : 'API key saved';
    }
    const browserSel = document.getElementById('setup-browser');
    const preferred = browserSel && browserSel.selectedOptions.length ? browserSel.selectedOptions[0].textContent : 'Automatic';
    const enabled = ['edge', 'chrome', 'firefox', 'brave'].filter(id => {
      const el = document.getElementById('setup-support-' + id); return el && el.checked;
    }).map(id => ({ edge: 'Edge', chrome: 'Chrome', firefox: 'Firefox', brave: 'Brave' }[id]));
    const browserSub = enabled.length ? ('Enabled: ' + enabled.join(', ')) : 'No extra browser enabled - Chromium backup will be downloaded';
    wrap.innerHTML =
      '<div class="setup-summary-row"><div class="setup-summary-k">Appearance</div><div class="setup-summary-v">' + themeLabel + ' HUD - ' + layoutLabel + '<small>Workspace stays X3 Carbon</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">AI provider</div><div class="setup-summary-v">' + provLine + '<small>' + provSub + '</small></div></div>' +
      '<div class="setup-summary-row"><div class="setup-summary-k">Browser</div><div class="setup-summary-v">' + preferred + '<small>' + browserSub + '</small></div></div>';
  }
  function setupGo(step) {
    const max = SETUP_STEPS.length - 1;
    setupState.step = Math.max(0, Math.min(max, Number(step) || 0));
    const key = SETUP_STEPS[setupState.step];
    document.querySelectorAll('.setup-step').forEach(el => el.classList.toggle('active', el.getAttribute('data-setup-step') === key));
    if (key === 'theme') {
      setupState.theme = document.getElementById('setup-theme').value || 'opencode-dark';
      applyTheme(setupState.theme);
      setupRenderLayoutButtons();
      setupRenderHudPreview();
    }
    if (key === 'provider') setupRefreshProviderSaved();
    if (key === 'done') setupRenderSummary();
    setupRenderChrome();
    const body = document.getElementById('setup-body'); if (body) body.scrollTop = 0;
    if (key === 'provider') { setTimeout(() => { try { document.getElementById('setup-apikey').focus({ preventScroll: true }); } catch (e) {} }, 50); }
  }
  function setupOpen() {
    setupState.step = 0;
    setupState.providerStatus = {};
    setupState.busy = false;
    const savedProvider = Object.keys(state.aiConfig.providers || {}).find(name => state.aiConfig.providers[name] && state.aiConfig.providers[name].has_key);
    setupState.provider = savedProvider || 'gemini';
    setupState.theme = SETUP_HUD_THEMES[state.theme] ? state.theme : 'opencode-dark';
    setupState.layout = (state.aiConfig && SETUP_LAYOUT_LABELS[state.aiConfig.layout]) ? state.aiConfig.layout : 'corner';
    document.getElementById('setup-theme').value = setupState.theme;
    const keyInput = document.getElementById('setup-apikey');
    keyInput.value = ''; keyInput.type = 'password';
    document.getElementById('setup-key-toggle').textContent = 'Show';
    document.getElementById('setup-browser').value = state.preferredBrowser || 'auto';
    const enabled = new Set(Array.isArray(state.browserSupport) && state.browserSupport.length ? state.browserSupport : ['edge']);
    ['edge', 'chrome', 'firefox', 'brave'].forEach(id => {
      const el = document.getElementById('setup-support-' + id); if (el) el.checked = enabled.has(id);
    });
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
    if (!key) { if (advance) setupGo(setupState.step + 1); return; }
    const status = document.getElementById('setup-key-status');
    setupSetBusy(true);
    status.className = 'setup-status pending';
    status.textContent = 'Checking the key with ' + SETUP_PROVIDERS[provider].name + '...';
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
        document.getElementById('setup-key-toggle').textContent = 'Show';
        status.className = 'setup-status ok';
        status.textContent = 'Connected - ' + count + ' model' + (count === 1 ? '' : 's') + ' loaded. Priority is ranked automatically.';
        refreshApiKeyBadge(); renderModelOrder();
        setupSetBusy(false);
        setupRefreshProviderSaved();
        if (advance) setupGo(setupState.step + 1);
        return;
      }
      setupState.providerStatus[provider] = { ok: false, error: (data && data.error) || 'Could not verify this key.' };
      status.className = 'setup-status err';
      status.textContent = setupState.providerStatus[provider].error;
    } catch (e) {
      status.className = 'setup-status err';
      status.textContent = 'Could not reach the provider. Check your connection, then try again or leave the key blank.';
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
    if (key === 'theme') {
      setupState.theme = document.getElementById('setup-theme').value || 'opencode-dark';
      if (!SETUP_HUD_THEMES[setupState.theme]) setupState.theme = 'opencode-dark';
    }
    if (key === 'done') { await setupComplete(false); return; }
    setupGo(setupState.step + 1);
  }
  async function setupComplete(skipped) {
    const theme = skipped ? (state.theme || 'opencode-dark') : (document.getElementById('setup-theme').value || 'opencode-dark');
    const provider = setupState.provider || 'gemini';
    const layout = setupState.layout || 'corner';
    const preferred = document.getElementById('setup-browser').value || 'auto';
    let support = ['brave', 'chrome', 'firefox', 'edge'].filter(id => {
      const el = document.getElementById('setup-support-' + id); return el && el.checked;
    });
    if (['brave', 'chrome', 'firefox', 'edge'].includes(preferred) && !support.includes(preferred)) support.push(preferred);
    if (!support.length) { support = []; }
    state.theme = theme;
    state.preferredBrowser = support.length ? preferred : 'chromium';
    state.browserSupport = support;
    if (!state.aiConfig) state.aiConfig = { providers: {}, model_order: [], smart_save: true, layout: 'corner' };
    if (!skipped) state.aiConfig.layout = layout;
    applyTheme(state.theme);
    if (!skipped) {
      const jobs = [
        fetch('/api/save_ai_config', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ provider, model_order: state.aiConfig.model_order || [], smart_save: state.aiConfig.smart_save !== false, layout })
        }).catch(() => null),
        fetch('/api/save_settings', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ theme: state.theme, preferred_browser: state.preferredBrowser, browser_support: state.browserSupport })
        }).catch(() => null)
      ];
      await Promise.all(jobs);
    }
    try {
      await fetch('/api/onboarding/complete', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
    } catch (e) {}
    state.onboardingComplete = true;
    document.getElementById('setup-wizard').classList.remove('open');
    document.body.classList.remove('onboarding-open');
    refreshApiKeyBadge(); renderModelOrder(); refreshUsageUI();
    if (skipped) setToast('Setup skipped - finish it any time in Settings');
    else setToast('Setup complete');
    enterWorkspace();
  }
  async function setupSkip() {
    if (setupState.busy) return;
    setupSetBusy(true);
    await setupComplete(true);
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
  document.querySelectorAll('.setup-provider-btn').forEach(btn => {
    btn.addEventListener('click', () => setupSelectProvider(btn.getAttribute('data-setup-provider')));
  });
  document.querySelectorAll('.setup-layout-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      setupState.layout = btn.getAttribute('data-layout') || 'corner';
      setupRenderLayoutButtons(); setupRenderHudPreview();
    });
  });
  document.getElementById('setup-theme').addEventListener('change', (e) => {
    setupState.theme = e.target.value || 'opencode-dark';
    applyTheme(setupState.theme);
    setupRenderHudPreview();
  });
  document.getElementById('setup-apikey').addEventListener('input', () => {
    const next = document.getElementById('setup-next'); if (next) next.textContent = setupNextLabel();
    const status = document.getElementById('setup-key-status');
    if (status && status.classList.contains('err')) {
      status.className = 'setup-status'; status.textContent = 'Keys are stored locally in encrypted form on this Windows account.';
    }
    const note = document.getElementById('setup-foot-note'); if (note) note.textContent = SETUP_FOOT_NOTES.provider || '';
  });
  document.getElementById('setup-apikey').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); setupNext(); }
  });
  document.getElementById('setup-key-toggle').addEventListener('click', () => {
    const inp = document.getElementById('setup-apikey'); const btn = document.getElementById('setup-key-toggle');
    inp.type = inp.type === 'password' ? 'text' : 'password';
    btn.textContent = inp.type === 'password' ? 'Show' : 'Hide';
  });
  document.getElementById('setup-wizard').addEventListener('keydown', (e) => {
    if (e.key !== 'Enter') return;
    const t = e.target;
    if (!t || ['BUTTON', 'A', 'INPUT', 'SELECT'].includes(t.tagName)) return;
    e.preventDefault(); setupNext();
  });

  // ---------- Settings: Storage tab & maintenance confirmation ----------
  const MAINT_ACTIONS = {
    'clear-cache': {
      kicker: 'Clear downloads & cache',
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
      kicker: 'Uninstall',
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
    if (list) list.innerHTML = '<div class="model-note" style="padding:12px;">Calculating sizes...</div>';
    if (kept) kept.innerHTML = '';
    if (total) total.textContent = '--';
    try {
      const res = await fetch('/api/storage');
      const data = await res.json();
      if (!data || !data.ok || !Array.isArray(data.items)) throw new Error('Storage information is unavailable.');
      const removable = data.items.filter(item => !item.kept);
      const keptItems = data.items.filter(item => item.kept);
      if (total) total.textContent = formatStorageBytes(data.removable_total || 0);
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
    document.getElementById('maint-kicker').textContent = cfg.kicker;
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
      const res = await fetch(maintState.kind === 'uninstall' ? '/api/uninstall' : '/api/clear_cache', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ confirm: cfg.requireText ? (input.value || '').trim().toUpperCase() : '' })
      });
      const data = await res.json();
      if (!res.ok || !data || !data.ok) throw new Error((data && data.error) || 'The action could not be started.');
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
      document.getElementById('maint-error').textContent = (e && e.message) ? e.message : 'Could not start this action.';
    }
  }
  document.getElementById('tab-btn-storage').addEventListener('click', () => switchSettingsTab('storage'));
  document.getElementById('btn-refresh-storage').addEventListener('click', loadStorageInfo);
  document.getElementById('btn-clear-cache').addEventListener('click', () => openMaintenanceModal('clear-cache'));
  document.getElementById('btn-rerun-wizard').addEventListener('click', () => {
    document.getElementById('maint-modal').classList.remove('open');
    ['activity-modal', 'secret-accent-modal', 'launch-ai-overlay'].forEach(id => {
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

  async function init() {
    const res = await fetch('/api/state');
    const data = await res.json();
    if (data.has_app_image) document.getElementById('brand-img').src = '/image.png';
    state.profiles = data.profiles || {};
    state.active_profile = data.active_profile || '';
    state.firstRunProfileRequired = !Object.keys(state.profiles).length;
    state.onboardingComplete = data.onboarding_complete !== false;
    state.recentActivity = data.recent_activity || [];
    state.preferredBrowser = data.preferred_browser || 'auto';
    state.browserSupport = Array.isArray(data.browser_support) ? data.browser_support : ['edge'];
    state.sessions = data.sessions || { default: { questions_solved: 0 }, profiles: {} };
    renderRecentActivity();
    renderProfilesPage();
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
    renderThemeGrid();
    applyTheme(data.theme || 'opencode-dark');
    refreshApiKeyBadge();
    renderModelOrder();
    refreshUsageUI();

    document.getElementById('f-apikey').value = '';

    if (!state.onboardingComplete) {
      // Fresh install: run the first-time setup wizard before the profile form opens.
      document.body.classList.add('onboarding-open');
      setupOpen();
      return;
    }
    enterWorkspace();
  }


  // Secret accent controls: available only while Dynamic ASCII Inverted is equipped.
  let secretHue = 0, secretSat = 1, secretVal = 1, secretRainbowTimer = null;
  let zCount = 0, zLast = 0;
  function hsvToHex(h,s,v) {
    const c=v*s, x=c*(1-Math.abs((h/60)%2-1)), m=v-c; let a=[0,0,0];
    if(h<60)a=[c,x,0]; else if(h<120)a=[x,c,0]; else if(h<180)a=[0,c,x]; else if(h<240)a=[0,x,c]; else if(h<300)a=[x,0,c]; else a=[c,0,x];
    return '#'+a.map(n=>Math.round((n+m)*255).toString(16).padStart(2,'0')).join('');
  }
  function hexRgb(hex) { const h=hex.replace('#',''); const n=parseInt(h,16); return [(n>>16)&255,(n>>8)&255,n&255]; }
  function rgbHsv(r,g,b) { r/=255;g/=255;b/=255; const mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn; let h=0;
    if(d){if(mx===r)h=60*(((g-b)/d)%6);else if(mx===g)h=60*((b-r)/d+2);else h=60*((r-g)/d+4);} if(h<0)h+=360; return [h,mx===0?0:d/mx,mx]; }
  function applyAccent(hex) {
    if(!/^#[0-9a-f]{6}$/i.test(hex)) return;
    stopRainbowAccent(); document.documentElement.style.setProperty('--indigo', hex);
    document.documentElement.style.setProperty('--mint', hex); document.documentElement.style.setProperty('--ui-accent',hex);
    localStorage.setItem('turbosparx_secret_accent',hex);
    fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:hex})}).catch(()=>{});
    document.getElementById('secret-hex')?.setAttribute('value',hex);
  }
  function applySavedAccent() { const c=localStorage.getItem('turbosparx_secret_accent'); if(c) { document.documentElement.style.setProperty('--indigo',c);document.documentElement.style.setProperty('--mint',c);document.documentElement.style.setProperty('--ui-accent',c);fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:c})}).catch(()=>{}); } }
  function stopRainbowAccent() { if(secretRainbowTimer){clearInterval(secretRainbowTimer);secretRainbowTimer=null;} document.documentElement.classList.remove('ts-rainbow-accent'); }
  function startRainbowAccent() { stopRainbowAccent(); let h=0; secretRainbowTimer=setInterval(()=>{h=(h+1.4)%360;const c=hsvToHex(h,0.72,1);document.documentElement.style.setProperty('--indigo',c);document.documentElement.style.setProperty('--mint',c);document.documentElement.style.setProperty('--ui-accent',c);},35); }
  function updateHsvPicker() {
    const panel=document.getElementById('hsv-sv'); if(panel) panel.style.background=`linear-gradient(to top,#000,transparent),linear-gradient(to right,#fff,hsl(${secretHue} 100% 50%))`;
    const cur=document.getElementById('hsv-cursor'); if(cur){cur.style.left=(secretSat*100)+'%';cur.style.top=((1-secretVal)*100)+'%';}
    const hex=hsvToHex(secretHue,secretSat,secretVal); const rgb=hexRgb(hex);
    document.getElementById('secret-hex').value=hex; document.getElementById('secret-rgb').value=`rgb(${rgb.join(', ')})`;
  }
  function openSecretAccent() { updateHsvPicker();document.getElementById('secret-accent-modal').classList.add('open'); }
  document.addEventListener('keydown', e => {
    if (state.theme !== 'bw-ascii-inverted' || e.ctrlKey || e.altKey || e.metaKey) { zCount=0; return; }
    if (e.key.toLowerCase() !== 'z') { if(Date.now()-zLast>850)zCount=0; return; }
    const now=Date.now(); zCount=(now-zLast<850)?zCount+1:1; zLast=now;
    if(zCount>=3){zCount=0;openSecretAccent();}
  });
  document.getElementById('secret-close').addEventListener('click',()=>document.getElementById('secret-accent-modal').classList.remove('open'));
  document.getElementById('secret-accent-modal').addEventListener('click',e=>{if(e.target.id==='secret-accent-modal')e.currentTarget.classList.remove('open');});
  document.getElementById('hsv-hue').addEventListener('input',e=>{secretHue=Number(e.target.value);updateHsvPicker();});
  const hsvPanel=document.getElementById('hsv-sv'); let hsvDown=false;
  function updateSvFromPointer(e){const r=hsvPanel.getBoundingClientRect();secretSat=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));secretVal=1-Math.max(0,Math.min(1,(e.clientY-r.top)/r.height));updateHsvPicker();}
  hsvPanel.addEventListener('pointerdown',e=>{hsvDown=true;hsvPanel.setPointerCapture(e.pointerId);updateSvFromPointer(e);});
  hsvPanel.addEventListener('pointermove',e=>{if(hsvDown)updateSvFromPointer(e);});
  hsvPanel.addEventListener('pointerup',()=>hsvDown=false); hsvPanel.addEventListener('pointercancel',()=>hsvDown=false);
  document.getElementById('secret-hex').addEventListener('change',e=>{const v=e.target.value.trim();if(/^#[0-9a-f]{6}$/i.test(v)){[secretHue,secretSat,secretVal]=rgbHsv(...hexRgb(v));document.getElementById('hsv-hue').value=secretHue;updateHsvPicker();}});
  document.getElementById('secret-rgb').addEventListener('change',e=>{const m=e.target.value.match(/^(?:rgb\()?\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)?$/i);if(m){const a=m.slice(1).map(Number);if(a.every(x=>x<=255)){[secretHue,secretSat,secretVal]=rgbHsv(...a);document.getElementById('hsv-hue').value=secretHue;updateHsvPicker();}}});
  document.getElementById('secret-apply').addEventListener('click',()=>{applyAccent(document.getElementById('secret-hex').value.trim());document.getElementById('secret-accent-modal').classList.remove('open');});
  document.getElementById('secret-rainbow').addEventListener('click',()=>{startRainbowAccent();document.getElementById('secret-accent-modal').classList.remove('open');});
  document.getElementById('secret-reset').addEventListener('click',()=>{stopRainbowAccent();localStorage.removeItem('turbosparx_secret_accent');document.documentElement.style.removeProperty('--indigo');document.documentElement.style.removeProperty('--mint');document.documentElement.style.removeProperty('--ui-accent');fetch('/api/save_accent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({accent_color:''})}).catch(()=>{});});

  document.querySelectorAll('[data-tip]').forEach(el => { el.setAttribute('aria-label', el.getAttribute('data-tip')); el.setAttribute('title', el.getAttribute('data-tip')); });
  init();
</script>
</body>
</html>
"""
