"""In-page question HUD overlay script injected into the Sparx browser page."""

HUD_SCRIPT = r"""
(function() {
  const GRAPHITE_L = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.14'/%3E%3Ccircle cx='20' cy='25' r='1.1' fill='%23111' opacity='0.26'/%3E%3Ccircle cx='85' cy='68' r='1.1' fill='%23111' opacity='0.26'/%3E%3C/svg%3E")`;
  const GRAPHITE_D = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='g'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='120' height='120' filter='url(%23g)' opacity='0.18'/%3E%3Ccircle cx='20' cy='25' r='1.1' fill='%23fff' opacity='0.26'/%3E%3Ccircle cx='85' cy='68' r='1.1' fill='%23fff' opacity='0.26'/%3E%3C/svg%3E")`;
  const CONTOUR_L  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23111' stroke-opacity='0.14' stroke-width='1.1'/%3E%3Cpath d='M-10 62 C 25 42, 68 82, 112 55 C 132 44, 145 53, 155 62' stroke='%23111' stroke-opacity='0.12' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const CONTOUR_D  = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='90' viewBox='0 0 140 90' fill='none'%3E%3Cpath d='M-10 25 C 25 5, 65 45, 110 18 C 130 8, 145 16, 155 25' stroke='%23fff' stroke-opacity='0.16' stroke-width='1.1'/%3E%3Cpath d='M-10 62 C 25 42, 68 82, 112 55 C 132 44, 145 53, 155 62' stroke='%23fff' stroke-opacity='0.13' stroke-width='1.1'/%3E%3C/svg%3E")`;
  const SQGRID_L   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.2' height='2.2' fill='%23111' fill-opacity='0.18'/%3E%3C/svg%3E")`;
  const SQGRID_D   = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='14' height='14'%3E%3Crect x='2' y='2' width='2.2' height='2.2' fill='%23fff' fill-opacity='0.20'/%3E%3C/svg%3E")`;
  const ASCII_L    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='88' height='52'%3E%3Ctext x='4' y='15' font-family='monospace' font-size='10' fill='%23111' fill-opacity='0.18'%3E. : + * # % @%3C/text%3E%3Ctext x='6' y='34' font-family='monospace' font-size='10' fill='%23111' fill-opacity='0.15'%3E/ - = : . + *%3C/text%3E%3C/svg%3E")`;
  const ASCII_D    = `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='88' height='52'%3E%3Ctext x='4' y='15' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.20'%3E. : + * # % @%3C/text%3E%3Ctext x='6' y='34' font-family='monospace' font-size='10' fill='%23fff' fill-opacity='0.16'%3E/ - = : . + *%3C/text%3E%3C/svg%3E")`;

  const THEMES = {
    'bw-ascii': {
      isDark: false, pair: 'bw-ascii-inverted',
      bg: 'oklch(0.985 0 0 / 0.95)', bgImage: ASCII_L, bgSize: '88px 52px',
      border: 'oklch(0.15 0 0 / 0.14)', shadow: '0 18px 45px oklch(0.10 0 0 / 0.14)',
      text: 'oklch(0.14 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.54 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.9)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.14 0 0)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.14 0 0 / 0.08)', pauseBorder: 'oklch(0.14 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.14 0 0)', stopBorder: 'oklch(0.14 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.16 0 0)', accent: 'oklch(0.25 0 0)'
    },
    'pitch': {
      isDark: true, pair: 'pitch', bg: 'oklch(0.105 0 0 / .96)', bgImage: 'none', bgSize: '100% 100%',
      border: 'oklch(0.96 0 0 / 0.12)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)', text: 'oklch(0.96 0 0)',
      muted: 'oklch(0.66 0 0)', subtle: 'oklch(0.56 0 0)', tileBg: 'oklch(0.17 0 0 / .9)',
      tileBorder: 'oklch(0.96 0 0 / 0.10)', divider: 'oklch(0.96 0 0 / 0.10)', toggleBg: 'oklch(0.96 0 0)',
      toggleText: 'oklch(0.105 0 0)', pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)',
      pauseText: 'oklch(0.95 0 0)', stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)',
      stopText: 'oklch(0.12 0 0)', dot: 'oklch(0.94 0 0)', accent: 'oklch(0.86 0 0)'
    },
    'bw-ascii-inverted': {
      isDark: true, pair: 'bw-ascii',
      bg: 'oklch(0.13 0 0 / 0.95)', bgImage: ASCII_D, bgSize: '88px 52px',
      border: 'oklch(0.96 0 0 / 0.15)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.9)', tileBorder: 'oklch(0.96 0 0 / 0.10)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.12 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.82 0 0)'
    },
    'bw-graphite': {
      isDark: false, pair: 'bw-graphite-inverted',
      bg: 'oklch(0.96 0 0 / 0.95)', bgImage: GRAPHITE_L, bgSize: '120px 120px',
      border: 'oklch(0.16 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.14)',
      text: 'oklch(0.16 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.92 0 0 / 0.88)', tileBorder: 'oklch(0.16 0 0 / 0.08)',
      divider: 'oklch(0.16 0 0 / 0.09)',
      toggleBg: 'oklch(0.16 0 0)', toggleText: 'oklch(0.98 0 0)',
      pauseBg: 'oklch(0.16 0 0 / 0.08)', pauseBorder: 'oklch(0.16 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.16 0 0)', stopBorder: 'oklch(0.16 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.20 0 0)', accent: 'oklch(0.35 0 0)'
    },
    'bw-graphite-inverted': {
      isDark: true, pair: 'bw-graphite',
      bg: 'oklch(0.15 0 0 / 0.95)', bgImage: GRAPHITE_D, bgSize: '120px 120px',
      border: 'oklch(0.95 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.95 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.22 0 0 / 0.88)', tileBorder: 'oklch(0.95 0 0 / 0.09)',
      divider: 'oklch(0.95 0 0 / 0.10)',
      toggleBg: 'oklch(0.95 0 0)', toggleText: 'oklch(0.14 0 0)',
      pauseBg: 'oklch(0.95 0 0 / 0.10)', pauseBorder: 'oklch(0.95 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.95 0 0)', stopBorder: 'oklch(0.95 0 0)', stopText: 'oklch(0.14 0 0)',
      dot: 'oklch(0.92 0 0)', accent: 'oklch(0.76 0 0)'
    },
    'bw-grainy-gradient': {
      isDark: false, pair: 'bw-grainy-gradient-inverted',
      bg: 'oklch(0.95 0 0 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.99 0 0 / 0.9), oklch(0.88 0 0 / 0.9))', bgSize: '100% 100%',
      border: 'oklch(0.16 0 0 / 0.12)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.14)',
      text: 'oklch(0.16 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.93 0 0 / 0.86)', tileBorder: 'oklch(0.16 0 0 / 0.08)',
      divider: 'oklch(0.16 0 0 / 0.09)',
      toggleBg: 'oklch(0.16 0 0)', toggleText: 'oklch(0.98 0 0)',
      pauseBg: 'oklch(0.16 0 0 / 0.08)', pauseBorder: 'oklch(0.16 0 0 / 0.18)', pauseText: 'oklch(0.16 0 0)',
      stopBg: 'oklch(0.16 0 0)', stopBorder: 'oklch(0.16 0 0)', stopText: 'oklch(0.98 0 0)',
      dot: 'oklch(0.20 0 0)', accent: 'oklch(0.35 0 0)'
    },
    'bw-grainy-gradient-inverted': {
      isDark: true, pair: 'bw-grainy-gradient',
      bg: 'oklch(0.14 0 0 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.24 0 0 / 0.92), oklch(0.11 0 0 / 0.95))', bgSize: '100% 100%',
      border: 'oklch(0.95 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.21 0 0 / 0.88)', tileBorder: 'oklch(0.95 0 0 / 0.09)',
      divider: 'oklch(0.95 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.78 0 0)'
    },
    'bw-contours': {
      isDark: false, pair: 'bw-contours-inverted',
      bg: 'oklch(0.985 0 0 / 0.96)', bgImage: CONTOUR_L, bgSize: '140px 90px',
      border: 'oklch(0.15 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.13)',
      text: 'oklch(0.15 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.90)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.15 0 0)', toggleText: 'oklch(0.985 0 0)',
      pauseBg: 'oklch(0.15 0 0 / 0.08)', pauseBorder: 'oklch(0.15 0 0 / 0.18)', pauseText: 'oklch(0.15 0 0)',
      stopBg: 'oklch(0.15 0 0)', stopBorder: 'oklch(0.15 0 0)', stopText: 'oklch(0.985 0 0)',
      dot: 'oklch(0.18 0 0)', accent: 'oklch(0.32 0 0)'
    },
    'bw-contours-inverted': {
      isDark: true, pair: 'bw-contours',
      bg: 'oklch(0.135 0 0 / 0.96)', bgImage: CONTOUR_D, bgSize: '140px 90px',
      border: 'oklch(0.96 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.90)', tileBorder: 'oklch(0.96 0 0 / 0.09)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.80 0 0)'
    },
    'bw-square-grid': {
      isDark: false, pair: 'bw-square-grid-inverted',
      bg: 'oklch(0.985 0 0 / 0.96)', bgImage: SQGRID_L, bgSize: '14px 14px',
      border: 'oklch(0.15 0 0 / 0.13)', shadow: '0 18px 45px oklch(0.12 0 0 / 0.13)',
      text: 'oklch(0.15 0 0)', muted: 'oklch(0.45 0 0)', subtle: 'oklch(0.55 0 0)',
      tileBg: 'oklch(0.94 0 0 / 0.90)', tileBorder: 'oklch(0.15 0 0 / 0.08)',
      divider: 'oklch(0.15 0 0 / 0.09)',
      toggleBg: 'oklch(0.15 0 0)', toggleText: 'oklch(0.985 0 0)',
      pauseBg: 'oklch(0.15 0 0 / 0.08)', pauseBorder: 'oklch(0.15 0 0 / 0.18)', pauseText: 'oklch(0.15 0 0)',
      stopBg: 'oklch(0.15 0 0)', stopBorder: 'oklch(0.15 0 0)', stopText: 'oklch(0.985 0 0)',
      dot: 'oklch(0.18 0 0)', accent: 'oklch(0.32 0 0)'
    },
    'bw-square-grid-inverted': {
      isDark: true, pair: 'bw-square-grid',
      bg: 'oklch(0.135 0 0 / 0.96)', bgImage: SQGRID_D, bgSize: '14px 14px',
      border: 'oklch(0.96 0 0 / 0.14)', shadow: '0 18px 45px oklch(0 0 0 / 0.55)',
      text: 'oklch(0.96 0 0)', muted: 'oklch(0.68 0 0)', subtle: 'oklch(0.56 0 0)',
      tileBg: 'oklch(0.20 0 0 / 0.90)', tileBorder: 'oklch(0.96 0 0 / 0.09)',
      divider: 'oklch(0.96 0 0 / 0.10)',
      toggleBg: 'oklch(0.96 0 0)', toggleText: 'oklch(0.13 0 0)',
      pauseBg: 'oklch(0.96 0 0 / 0.10)', pauseBorder: 'oklch(0.96 0 0 / 0.20)', pauseText: 'oklch(0.95 0 0)',
      stopBg: 'oklch(0.96 0 0)', stopBorder: 'oklch(0.96 0 0)', stopText: 'oklch(0.13 0 0)',
      dot: 'oklch(0.94 0 0)', accent: 'oklch(0.80 0 0)'
    },
    'mini-dots': {
      isDark: false, pair: 'mini-dots-inverted',
      bg: 'oklch(0.99 0.005 265 / 0.96)',
      bgImage: 'radial-gradient(oklch(0.20 0.025 272 / 0.10) 1px, transparent 1px)',
      bgSize: '14px 14px',
      border: 'oklch(0.20 0.025 272 / 0.08)', shadow: '0 18px 45px oklch(0.20 0.03 268 / 0.13)',
      text: 'oklch(0.20 0.025 272)', muted: 'oklch(0.54 0.03 272)', subtle: 'oklch(0.62 0.03 272)',
      tileBg: 'oklch(0.955 0.008 265)', tileBorder: 'oklch(0.20 0.025 272 / 0.05)',
      divider: 'oklch(0.20 0.025 272 / 0.07)',
      toggleBg: 'oklch(0.20 0.025 272)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.11)', pauseBorder: 'oklch(0.62 0.21 275 / 0.25)', pauseText: 'oklch(0.50 0.20 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.11)', stopBorder: 'oklch(0.68 0.20 22 / 0.25)', stopText: 'oklch(0.56 0.20 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.62 0.21 275)'
    },
    'mini-dots-inverted': {
      isDark: true, pair: 'mini-dots',
      bg: 'oklch(0.18 0.02 272 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.98 0 0 / 0.10) 1px, transparent 1px)',
      bgSize: '14px 14px',
      border: 'oklch(0.98 0 0 / 0.09)', shadow: '0 18px 45px oklch(0 0 0 / 0.52)',
      text: 'oklch(0.96 0.006 270)', muted: 'oklch(0.68 0.03 272)', subtle: 'oklch(0.56 0.03 272)',
      tileBg: 'oklch(0.23 0.024 272)', tileBorder: 'oklch(0.98 0 0 / 0.07)',
      divider: 'oklch(0.98 0 0 / 0.08)',
      toggleBg: 'oklch(0.98 0 0)', toggleText: 'oklch(0.18 0.02 272)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.18)', pauseBorder: 'oklch(0.62 0.21 275 / 0.32)', pauseText: 'oklch(0.80 0.14 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.30)', stopText: 'oklch(0.76 0.16 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.77 0.16 168)'
    },
    light: {
      isDark: false, pair: 'dark',
      bg: 'oklch(0.99 0.005 265 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 265), oklch(0.96 0.012 250))', bgSize: '100% 100%',
      border: 'oklch(0.20 0.025 272 / 0.08)', shadow: '0 18px 45px oklch(0.20 0.03 268 / 0.12)',
      text: 'oklch(0.20 0.025 272)', muted: 'oklch(0.54 0.03 272)', subtle: 'oklch(0.62 0.03 272)',
      tileBg: 'oklch(0.955 0.008 265)', tileBorder: 'oklch(0.20 0.025 272 / 0.05)',
      divider: 'oklch(0.20 0.025 272 / 0.07)',
      toggleBg: 'oklch(0.20 0.025 272)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.11)', pauseBorder: 'oklch(0.62 0.21 275 / 0.25)', pauseText: 'oklch(0.50 0.20 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.11)', stopBorder: 'oklch(0.68 0.20 22 / 0.25)', stopText: 'oklch(0.56 0.20 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.62 0.21 275)'
    },
    dark: {
      isDark: true, pair: 'light',
      bg: 'oklch(0.18 0.02 272 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.16 0.02 272), oklch(0.21 0.028 268))', bgSize: '100% 100%',
      border: 'oklch(0.98 0 0 / 0.09)', shadow: '0 18px 45px oklch(0 0 0 / 0.52)',
      text: 'oklch(0.96 0.006 270)', muted: 'oklch(0.68 0.03 272)', subtle: 'oklch(0.56 0.03 272)',
      tileBg: 'oklch(0.23 0.024 272)', tileBorder: 'oklch(0.98 0 0 / 0.07)',
      divider: 'oklch(0.98 0 0 / 0.08)',
      toggleBg: 'oklch(0.98 0 0)', toggleText: 'oklch(0.18 0.02 272)',
      pauseBg: 'oklch(0.62 0.21 275 / 0.18)', pauseBorder: 'oklch(0.62 0.21 275 / 0.32)', pauseText: 'oklch(0.80 0.14 275)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.30)', stopText: 'oklch(0.76 0.16 22)',
      dot: 'oklch(0.77 0.16 168)', accent: 'oklch(0.77 0.16 168)'
    },
    'midnight-indigo': {
      isDark: true, pair: 'nordic-frost',
      bg: 'oklch(0.19 0.045 268 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.70 0.16 272 / 0.14) 1px, transparent 1px), linear-gradient(135deg in oklch, oklch(0.22 0.06 272), oklch(0.15 0.04 266))',
      bgSize: '14px 14px, 100% 100%',
      border: 'oklch(0.70 0.15 272 / 0.18)', shadow: '0 18px 45px oklch(0.08 0.03 268 / 0.56)',
      text: 'oklch(0.955 0.02 268)', muted: 'oklch(0.69 0.055 268)', subtle: 'oklch(0.56 0.05 268)',
      tileBg: 'oklch(0.24 0.05 268)', tileBorder: 'oklch(0.70 0.15 272 / 0.12)',
      divider: 'oklch(0.70 0.15 272 / 0.12)',
      toggleBg: 'oklch(0.62 0.21 275)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.79 0.14 180 / 0.14)', pauseBorder: 'oklch(0.79 0.14 180 / 0.28)', pauseText: 'oklch(0.84 0.12 180)',
      stopBg: 'oklch(0.70 0.19 12 / 0.16)', stopBorder: 'oklch(0.70 0.19 12 / 0.28)', stopText: 'oklch(0.80 0.14 12)',
      dot: 'oklch(0.79 0.14 180)', accent: 'oklch(0.69 0.18 275)'
    },
    'nordic-frost': {
      isDark: false, pair: 'midnight-indigo',
      bg: 'oklch(0.99 0.005 245 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 245), oklch(0.945 0.02 238))', bgSize: '100% 100%',
      border: 'oklch(0.35 0.08 250 / 0.12)', shadow: '0 18px 45px oklch(0.25 0.05 248 / 0.13)',
      text: 'oklch(0.24 0.05 248)', muted: 'oklch(0.54 0.04 248)', subtle: 'oklch(0.62 0.04 248)',
      tileBg: 'oklch(0.95 0.014 245)', tileBorder: 'oklch(0.35 0.08 250 / 0.07)',
      divider: 'oklch(0.35 0.08 250 / 0.09)',
      toggleBg: 'oklch(0.35 0.085 250)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.62 0.18 255 / 0.12)', pauseBorder: 'oklch(0.62 0.18 255 / 0.25)', pauseText: 'oklch(0.45 0.15 255)',
      stopBg: 'oklch(0.65 0.21 15 / 0.11)', stopBorder: 'oklch(0.65 0.21 15 / 0.24)', stopText: 'oklch(0.54 0.20 15)',
      dot: 'oklch(0.70 0.14 182)', accent: 'oklch(0.62 0.18 255)'
    },
    'matcha-cream': {
      isDark: false, pair: 'cyber-mint',
      bg: 'oklch(0.99 0.006 130 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.005 125), oklch(0.95 0.018 138))', bgSize: '100% 100%',
      border: 'oklch(0.30 0.055 150 / 0.11)', shadow: '0 18px 45px oklch(0.25 0.04 148 / 0.11)',
      text: 'oklch(0.25 0.045 148)', muted: 'oklch(0.54 0.03 148)', subtle: 'oklch(0.62 0.03 148)',
      tileBg: 'oklch(0.95 0.014 130)', tileBorder: 'oklch(0.30 0.055 150 / 0.06)',
      divider: 'oklch(0.30 0.055 150 / 0.08)',
      toggleBg: 'oklch(0.33 0.065 150)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.68 0.16 158 / 0.14)', pauseBorder: 'oklch(0.68 0.16 158 / 0.28)', pauseText: 'oklch(0.42 0.12 152)',
      stopBg: 'oklch(0.70 0.18 14 / 0.12)', stopBorder: 'oklch(0.70 0.18 14 / 0.25)', stopText: 'oklch(0.54 0.18 14)',
      dot: 'oklch(0.72 0.18 148)', accent: 'oklch(0.68 0.16 158)'
    },
    'cyber-mint': {
      isDark: true, pair: 'matcha-cream',
      bg: 'oklch(0.18 0.028 185 / 0.95)',
      bgImage: 'radial-gradient(oklch(0.78 0.16 168 / 0.12) 1px, transparent 1px), linear-gradient(135deg in oklch, oklch(0.20 0.04 178), oklch(0.14 0.025 188))',
      bgSize: '14px 14px, 100% 100%',
      border: 'oklch(0.78 0.15 168 / 0.16)', shadow: '0 18px 45px oklch(0 0 0 / 0.56)',
      text: 'oklch(0.96 0.025 178)', muted: 'oklch(0.68 0.045 178)', subtle: 'oklch(0.56 0.04 178)',
      tileBg: 'oklch(0.23 0.032 185)', tileBorder: 'oklch(0.78 0.15 168 / 0.12)',
      divider: 'oklch(0.78 0.15 168 / 0.12)',
      toggleBg: 'oklch(0.78 0.16 168)', toggleText: 'oklch(0.16 0.03 175)',
      pauseBg: 'oklch(0.78 0.13 205 / 0.15)', pauseBorder: 'oklch(0.78 0.13 205 / 0.28)', pauseText: 'oklch(0.84 0.11 205)',
      stopBg: 'oklch(0.68 0.20 22 / 0.16)', stopBorder: 'oklch(0.68 0.20 22 / 0.28)', stopText: 'oklch(0.78 0.16 22)',
      dot: 'oklch(0.78 0.16 168)', accent: 'oklch(0.78 0.16 168)'
    },
    'rose-quartz': {
      isDark: false, pair: 'sunset-ember',
      bg: 'oklch(0.99 0.006 350 / 0.96)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.995 0.004 350), oklch(0.95 0.02 338))', bgSize: '100% 100%',
      border: 'oklch(0.32 0.06 335 / 0.10)', shadow: '0 18px 45px oklch(0.28 0.04 338 / 0.12)',
      text: 'oklch(0.25 0.045 338)', muted: 'oklch(0.55 0.04 338)', subtle: 'oklch(0.64 0.04 338)',
      tileBg: 'oklch(0.95 0.016 350)', tileBorder: 'oklch(0.32 0.06 335 / 0.06)',
      divider: 'oklch(0.32 0.06 335 / 0.08)',
      toggleBg: 'oklch(0.30 0.068 335)', toggleText: 'oklch(0.99 0 0)',
      pauseBg: 'oklch(0.64 0.22 308 / 0.12)', pauseBorder: 'oklch(0.64 0.22 308 / 0.24)', pauseText: 'oklch(0.48 0.19 308)',
      stopBg: 'oklch(0.65 0.21 15 / 0.12)', stopBorder: 'oklch(0.65 0.21 15 / 0.24)', stopText: 'oklch(0.54 0.20 15)',
      dot: 'oklch(0.70 0.15 162)', accent: 'oklch(0.64 0.22 308)'
    },
    'sunset-ember': {
      isDark: true, pair: 'rose-quartz',
      bg: 'oklch(0.20 0.025 15 / 0.95)', bgImage: 'linear-gradient(135deg in oklch, oklch(0.24 0.05 30), oklch(0.16 0.022 15))', bgSize: '100% 100%',
      border: 'oklch(0.74 0.16 48 / 0.16)', shadow: '0 18px 45px oklch(0 0 0 / 0.54)',
      text: 'oklch(0.96 0.015 48)', muted: 'oklch(0.67 0.03 25)', subtle: 'oklch(0.55 0.03 25)',
      tileBg: 'oklch(0.25 0.028 15)', tileBorder: 'oklch(0.74 0.16 48 / 0.11)',
      divider: 'oklch(0.74 0.16 48 / 0.12)',
      toggleBg: 'oklch(0.74 0.17 45)', toggleText: 'oklch(0.16 0.03 30)',
      pauseBg: 'oklch(0.84 0.16 84 / 0.14)', pauseBorder: 'oklch(0.84 0.16 84 / 0.28)', pauseText: 'oklch(0.86 0.14 84)',
      stopBg: 'oklch(0.68 0.21 16 / 0.16)', stopBorder: 'oklch(0.68 0.21 16 / 0.28)', stopText: 'oklch(0.78 0.17 16)',
      dot: 'oklch(0.84 0.16 84)', accent: 'oklch(0.74 0.17 45)'
    },
    'opencode-dark': {
      isDark: true, pair: 'light',
      bg: 'rgba(11,11,13,0.97)', bgImage: 'radial-gradient(rgba(244,244,245,0.045) 1px, transparent 1px)', bgSize: '18px 18px',
      border: '#2e2e34', shadow: '0 22px 60px rgba(0,0,0,0.62)',
      text: '#f4f4f5', muted: '#a1a1aa', subtle: '#71717a',
      tileBg: '#101013', tileBorder: '#1e1e22',
      divider: '#1e1e22',
      toggleBg: '#fafafa', toggleText: '#09090b',
      pauseBg: 'rgba(34,211,238,0.08)', pauseBorder: 'rgba(34,211,238,0.36)', pauseText: '#22d3ee',
      stopBg: 'rgba(248,113,113,0.08)', stopBorder: 'rgba(248,113,113,0.36)', stopText: '#f87171',
      dot: '#4ade80', accent: '#60a5fa'
    }
  };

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
      #turbosparx-hud[data-layout="top-wide"] #ts-cap-row { grid-column:2 / 4; margin:2px 0 0 !important; }
      #turbosparx-hud[data-layout="top-wide"] #ts-footer {
        grid-column:1 / -1; margin-top:5px; padding-top:9px; border-top:1px solid #1e1e22;
      }
      #turbosparx-hud[data-layout="side"] { width:278px !important; max-height:calc(100vh - 28px); padding:15px !important; border-radius:0 !important; }
      #turbosparx-hud[data-layout="side"] #ts-stat-grid { grid-template-columns:1fr 1fr !important; }
      #turbosparx-hud[data-layout="side"] #ts-tile-3 { grid-column:1 / -1; }
      #turbosparx-hud[data-layout="island"] { width:min(380px, calc(100vw - 30px)) !important; border-radius:0 !important; padding:16px 18px !important; }
      #turbosparx-hud[data-layout="island"] #ts-drag-header { padding-bottom:11px !important; }
      #turbosparx-hud[data-layout="island"] #ts-stat-grid { grid-template-columns:1fr 1fr 1.25fr !important; }
      #turbosparx-hud[data-layout="corner"] { width:306px !important; border-radius:0 !important; padding:14px 16px !important; }

      /* X3 HUD styling — sharp corners, mono labels, hairline details */
      #turbosparx-hud { -webkit-backdrop-filter:blur(10px) !important; backdrop-filter:blur(10px) !important; }
      #turbosparx-hud #ts-drag-header > div:first-child {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:11px !important; font-weight:600 !important; letter-spacing:.1em !important;
        text-transform:uppercase; gap:9px !important;
      }
      #turbosparx-hud #ts-status-dot { width:7px !important; height:7px !important; border-radius:0 !important; }
      #turbosparx-hud #ts-btn-interrupt, #turbosparx-hud #ts-btn-theme,
      #turbosparx-hud #ts-btn-pause, #turbosparx-hud #ts-btn-terminate {
        border-radius:0 !important; font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:9.5px !important; font-weight:500 !important; letter-spacing:.08em !important; text-transform:uppercase !important;
        padding:5px 10px !important; min-height:26px; line-height:1 !important; display:inline-flex; align-items:center; justify-content:center;
        box-shadow:none !important; transition:filter .15s ease, background-color .15s ease;
      }
      #turbosparx-hud #ts-btn-interrupt { border:1px solid rgba(248,113,113,.38) !important; background:rgba(248,113,113,.08) !important; color:#f87171 !important; }
      #turbosparx-hud #ts-action {
        font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important;
        font-size:10px !important; font-weight:400 !important; letter-spacing:.02em !important;
      }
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
      #turbosparx-hud #ts-footer { gap:10px !important; }
      #turbosparx-hud #ts-hint { font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; font-size:9px !important; letter-spacing:.02em; }
      #turbosparx-hud #ts-cap-row > div:first-child { font-family:"Cascadia Mono","SF Mono","Consolas",ui-monospace,monospace !important; letter-spacing:.04em; }
      #turbosparx-hud #ts-cap-row > div:last-child { border-radius:0 !important; background:#1e1e22 !important; }
      #turbosparx-hud #ts-cap-fill { border-radius:0 !important; background:linear-gradient(90deg,#22d3ee,#60a5fa) !important; }
      #turbosparx-hud .ts-skel-bar { border-radius:0 !important; }
      #turbosparx-hud .ts-wave-bars span { border-radius:0 !important; }
      @media (max-width:680px) {
        #turbosparx-hud[data-layout="top-wide"] { grid-template-columns:1fr; row-gap:8px; }
        #turbosparx-hud[data-layout="top-wide"] #ts-drag-header,
        #turbosparx-hud[data-layout="top-wide"] #ts-action,
        #turbosparx-hud[data-layout="top-wide"] #ts-stat-grid,
        #turbosparx-hud[data-layout="top-wide"] #ts-skel-wrap,
        #turbosparx-hud[data-layout="top-wide"] #ts-cap-row,
        #turbosparx-hud[data-layout="top-wide"] #ts-footer { grid-column:1; grid-row:auto; }
      }
    `;
    (document.head || document.documentElement).appendChild(style);
  }

  function getSavedTheme() {
    if (window.__turbosparx_theme && THEMES[window.__turbosparx_theme]) {
      return window.__turbosparx_theme;
    }
    try {
      const ls = localStorage.getItem('turbosparx_theme');
      if (ls && THEMES[ls]) return ls;
    } catch (e) {}
    return 'opencode-dark';
  }

  function applyTheme(mode) {
    const hud = document.getElementById('turbosparx-hud');
    if (!hud) return;
    const key = THEMES[mode] ? mode : 'opencode-dark';
    const t = THEMES[key];
    window.__turbosparx_theme = key;
    try { localStorage.setItem('turbosparx_theme', key); } catch (e) {}

    hud.style.backgroundColor = t.bg;
    hud.style.backgroundImage = t.bgImage || 'none';
    hud.style.backgroundSize = t.bgSize || 'auto';
    hud.style.border = '1px solid ' + t.border;
    hud.style.boxShadow = t.shadow;
    hud.style.color = t.text;

    const header = document.getElementById('ts-drag-header');
    if (header) header.style.borderBottom = '1px solid ' + t.divider;

    const dot = document.getElementById('ts-status-dot');
    if (dot && !window.__turbosparx_paused) dot.style.background = t.dot;

    const action = document.getElementById('ts-action');
    if (action) action.style.color = t.muted;

    ['ts-tile-1', 'ts-tile-2', 'ts-tile-3'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.style.background = t.tileBg;
        el.style.border = '1px solid ' + t.tileBorder;
      }
    });

    ['ts-lbl-1', 'ts-lbl-2', 'ts-lbl-3', 'ts-hint'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.style.color = t.subtle;
    });

    const toggle = document.getElementById('ts-btn-theme');
    if (toggle) {
      toggle.style.background = t.toggleBg;
      toggle.style.color = t.toggleText;
      toggle.innerText = t.isDark ? 'Light' : 'Dark';
    }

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

  function clearScanOverlay() {
    const ov = document.getElementById('ts-ai-scan-overlay');
    if (ov) ov.remove();
  }

  function setAiState(stateName, labelText, cropBox) {
    const wave = document.getElementById('ts-ai-wave');
    const skel = document.getElementById('ts-skel-wrap');
    const intBtn = document.getElementById('ts-btn-interrupt');
    const dot = document.getElementById('ts-status-dot');
    const pauseBtn = document.getElementById('ts-btn-pause');
    const curTheme = THEMES[window.__turbosparx_theme] || THEMES['opencode-dark'];

    if (labelText) {
      const act = document.getElementById('ts-action');
      if (act) act.innerText = labelText;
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
        ov.style.cssText = `position:fixed;left:${cropBox.x}px;top:${cropBox.y}px;width:${cropBox.width}px;height:${cropBox.height}px;border-radius:0;pointer-events:none;z-index:2147483645;border:1px solid #22d3ee;box-shadow:0 0 0 1px rgba(34,211,238,0.22), 0 18px 50px rgba(0,0,0,0.45);overflow:hidden;transition:opacity 0.2s ease;`;
        const beam = document.createElement('div');
        beam.style.cssText = 'position:absolute;left:0;right:0;top:0;height:28%;background:linear-gradient(180deg, transparent, rgba(34,211,238,0.16), transparent);animation:ts-scan-sweep 1.8s ease-in-out infinite;';
        const tag = document.createElement('div');
        tag.style.cssText = 'position:absolute;top:8px;left:8px;padding:4px 8px;border-radius:0;background:rgba(11,11,13,0.94);color:#f4f4f5;border:1px solid #2e2e34;font-size:9px;font-weight:500;font-family:"Cascadia Mono","SF Mono",Consolas,ui-monospace,monospace;letter-spacing:0.08em;text-transform:uppercase;';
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
        dot.style.background = 'oklch(0.78 0.16 75)';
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
    hud.style.borderRadius = '20px';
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
          <button id="ts-btn-interrupt" style="display:none; border:none; padding:4px 8px; border-radius:999px; font-size:10px; font-weight:700; cursor:pointer; background:oklch(0.68 0.20 22 / 0.18); color:oklch(0.62 0.20 22);">
            Interrupt
          </button>
          <button id="ts-btn-theme" style="border:none; padding:4px 10px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Dark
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
        <div id="ts-tile-1" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-1" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Solved</div>
          <div id="ts-solved" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">0</div>
        </div>
        <div id="ts-tile-2" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-2" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Code</div>
          <div id="ts-code" style="font-size:14px; font-weight:700; font-variant-numeric:tabular-nums;">--</div>
        </div>
        <div id="ts-tile-3" style="padding:7px 9px; border-radius:12px;">
          <div id="ts-lbl-3" style="font-size:9px; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; margin-bottom:2px;">Credits</div>
          <div id="ts-credits" style="font-size:13.5px; font-weight:700; font-variant-numeric:tabular-nums;">0.0 cr</div>
        </div>
      </div>

      <div id="ts-cap-row" style="display:none; margin-bottom:9px;">
        <div style="display:flex; justify-content:space-between; font-size:9.5px; opacity:0.75; margin-bottom:3px;">
          <span id="ts-tokens-lbl">0 tok</span>
          <span id="ts-cap-lbl">Cap 0%</span>
        </div>
        <div style="height:4px; border-radius:99px; background:rgba(128,128,128,0.18); overflow:hidden;">
          <div id="ts-cap-fill" style="height:100%; width:0%; border-radius:99px; background:linear-gradient(90deg in oklch, oklch(0.77 0.16 168), oklch(0.62 0.21 275), oklch(0.68 0.20 22)); transition:width 0.3s ease;"></div>
        </div>
      </div>

      <div id="ts-footer" style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <span id="ts-hint" style="font-size:10px;">Alt+H pause &bull; Ctrl+O stop</span>
        <div style="display:flex; gap:6px;">
          <button id="ts-btn-pause" style="padding:5px 10px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Pause
          </button>
          <button id="ts-btn-terminate" style="padding:5px 11px; border-radius:999px; font-size:10.5px; font-weight:600; cursor:pointer;">
            Stop
          </button>
        </div>
      </div>
    `;

    const allowedLayouts = ['top-wide', 'side', 'corner', 'island'];
    function applyLayout(requested) {
      const key = String(requested || 'corner').toLowerCase();
      const layout = allowedLayouts.includes(key) ? key : 'corner';
      window.__turbosparx_layout = layout;
      hud.dataset.layout = layout;
      hud.dataset.layoutApplied = '1';
      hud.style.position = 'fixed';
      hud.style.left = 'auto'; hud.style.right = 'auto'; hud.style.top = 'auto'; hud.style.bottom = 'auto';
      hud.style.transform = 'none';
      hud.style.width = '306px';
      hud.style.maxHeight = 'calc(100vh - 20px)';
      if (layout === 'top-wide') {
        hud.style.top='12px'; hud.style.left='50%'; hud.style.right='auto'; hud.style.bottom='auto';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(920px, calc(100vw - 28px))'; hud.style.maxHeight='calc(100vh - 24px)';
      } else if (layout === 'side') {
        hud.style.top='50%'; hud.style.right='14px'; hud.style.bottom='auto'; hud.style.left='auto';
        hud.style.transform='translateY(-50%)'; hud.style.width='278px'; hud.style.maxHeight='calc(100vh - 28px)';
      } else if (layout === 'island') {
        hud.style.bottom='20px'; hud.style.left='50%'; hud.style.right='auto'; hud.style.top='auto';
        hud.style.transform='translateX(-50%)'; hud.style.width='min(380px, calc(100vw - 30px))';
      } else {
        hud.style.bottom='20px'; hud.style.right='20px'; hud.style.left='auto'; hud.style.top='auto'; hud.style.width='306px';
      }
      hud.style.display = layout === 'top-wide' ? 'grid' : 'flex';
      return layout;
    }
    window.__turbosparx_apply_layout = applyLayout;
    document.body.appendChild(hud);
    applyLayout(window.__turbosparx_layout || 'corner');
    const consolePanel = document.createElement('div');
    consolePanel.id = 'ts-live-console';
    consolePanel.style.cssText = 'display:none;position:fixed;right:18px;top:18px;bottom:18px;width:min(520px,calc(100vw - 36px));z-index:2147483647;background:rgba(12,14,18,.94);color:#e9eef5;border:1px solid rgba(255,255,255,.16);border-radius:16px;box-shadow:0 20px 70px rgba(0,0,0,.45);backdrop-filter:blur(22px);font:11px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace;overflow:hidden;';
    consolePanel.innerHTML = '<div style="display:flex;justify-content:space-between;align-items:center;padding:13px 15px;border-bottom:1px solid rgba(255,255,255,.12);font:600 13px -apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;"><span>Live Console <small style="opacity:.55;font-weight:400;">Ctrl+Y</small></span><button id="ts-console-close" style="border:0;background:transparent;color:#fff;font-size:20px;cursor:pointer;">&times;</button></div><div id="ts-console-entries" style="height:calc(100% - 48px);overflow:auto;padding:12px 14px;"><div style="color:#93a1b2;">Waiting for session events…</div></div>';
    document.body.appendChild(consolePanel);
    const consoleEntries = consolePanel.querySelector('#ts-console-entries');
    window.__tsPushLiveLog = function(entry) {
      if (!entry || !consoleEntries) return;
      if (consoleEntries.children.length === 1 && consoleEntries.textContent.includes('Waiting for session events')) consoleEntries.innerHTML = '';
      const row = document.createElement('div'); row.style.cssText = 'display:grid;grid-template-columns:76px minmax(0,1fr) auto;gap:9px;padding:5px 0;border-bottom:1px solid rgba(255,255,255,.055);';
      const time = document.createElement('span'); time.style.color='#8b9bad'; time.textContent=entry.time || '';
      const msg = document.createElement('span'); msg.style.overflowWrap='anywhere'; msg.textContent=entry.message || '';
      if (entry.level === 'error') msg.style.color='#ff8e8e'; else if (entry.level === 'warning') msg.style.color='#ffd18b'; else if (entry.level === 'success') msg.style.color='#9de4bd';
      const latency = document.createElement('span'); latency.style.color='#9ba9b8'; latency.textContent=entry.latency_ms != null ? Math.round(entry.latency_ms)+' ms' : '';
      row.append(time,msg,latency); consoleEntries.appendChild(row); consoleEntries.scrollTop=consoleEntries.scrollHeight;
      while(consoleEntries.children.length>240) consoleEntries.firstChild.remove();
    };
    function toggleConsole(force) { consolePanel.style.display = force === undefined ? (consolePanel.style.display==='none'?'block':'none') : (force?'block':'none'); }
    window.__tsToggleLiveConsole = toggleConsole;
    consolePanel.querySelector('#ts-console-close').addEventListener('click',()=>toggleConsole(false));
    applyTheme(getSavedTheme());

    function triggerTerminate() {
      window.__turbosparx_terminated = true;
      cancelAiAnimation();
      hud.style.opacity = '0.55';
      const act = document.getElementById('ts-action');
      if (act) act.innerText = 'Stopping...';
    }

    function togglePauseFromUi(source) {
      if (source === 'key' && (Date.now() - (window.__ts_last_py_pause_ts || 0) < 450)) {
        return;
      }
      window.__turbosparx_pause_toggle_req = (window.__turbosparx_pause_toggle_req || 0) + 1;
      window.__turbosparx_paused = !window.__turbosparx_paused;
      if (window.__turbosparx_paused) {
        setAiState('paused', 'Paused (Alt+H to resume)');
      } else {
        setAiState('idle', 'Resuming...');
      }
    }

    document.getElementById('ts-btn-theme').addEventListener('mousedown', (e) => e.stopPropagation());
    document.getElementById('ts-btn-theme').addEventListener('click', (e) => {
      e.stopPropagation();
      const cur = THEMES[window.__turbosparx_theme] ? window.__turbosparx_theme : 'opencode-dark';
      const next = (THEMES[cur] && THEMES[cur].pair) ? THEMES[cur].pair : (THEMES[cur].isDark ? 'opencode-dark' : 'light');
      window.__turbosparx_theme_manual = true;
      applyTheme(next);
    });

    document.getElementById('ts-btn-interrupt').addEventListener('click', (e) => {
      e.stopPropagation();
      cancelAiAnimation();
    });

    document.getElementById('ts-btn-pause').addEventListener('click', (e) => {
      e.stopPropagation();
      togglePauseFromUi('btn');
    });

    document.getElementById('ts-btn-terminate').addEventListener('click', (e) => {
      e.stopPropagation();
      triggerTerminate();
    });

    if (!window.__turbosparx_key_bound) {
      window.__turbosparx_key_bound = true;
      window.addEventListener('keydown', function(e) {
        if (e.ctrlKey && (e.key === 'o' || e.key === 'O')) {
          e.preventDefault();
          triggerTerminate();
        } else if (e.altKey && (e.key === 'h' || e.key === 'H')) {
          e.preventDefault();
          togglePauseFromUi('key');
        } else if (e.ctrlKey && (e.key === 'y' || e.key === 'Y')) {
          e.preventDefault(); if (window.__tsToggleLiveConsole) window.__tsToggleLiveConsole();
        } else if (e.key === 'Escape' && window.__turbosparx_ai_anim_active) {
          cancelAiAnimation();
        }
      });
    }

    const header = document.getElementById('ts-drag-header');
    let isDown = false, offset = [0, 0];
    header.addEventListener('mousedown', function(e) {
      if (e.target && (e.target.id === 'ts-btn-theme' || e.target.id === 'ts-btn-interrupt')) return;
      const rect = hud.getBoundingClientRect();
      isDown = true;
      offset = [rect.left - e.clientX, rect.top - e.clientY];
      hud.style.transform = 'none';
      hud.style.left = rect.left + 'px';
      hud.style.top = rect.top + 'px';
      hud.style.right = 'auto';
      hud.style.bottom = 'auto';
    });
    document.addEventListener('mouseup', () => { isDown = false; });
    document.addEventListener('mousemove', function(e) {
      if (isDown) {
        hud.style.left = (e.clientX + offset[0]) + 'px';
        hud.style.top  = (e.clientY + offset[1]) + 'px';
        hud.style.right = 'auto';
        hud.style.bottom = 'auto';
      }
    });
  }

  if (document.body) mountHud();
  else document.addEventListener('DOMContentLoaded', mountHud);
})();
"""
