"""Supported workspace theme identifiers and modal preview palettes.

TurboSparx ships a single visual identity: the dynamic ASCII inverted theme.
Legacy theme ids saved by older versions are normalised to it on load.
"""

SINGLE_THEME = 'bw-ascii-inverted'

VALID_THEMES = (SINGLE_THEME,)

THEME_MODAL_PALETTES = {
    SINGLE_THEME: {
        'bg': 'oklch(0.15 0 0)',
        'text': 'oklch(0.96 0 0)',
        'muted': 'oklch(0.68 0 0)',
        'surface': 'oklch(0.22 0 0)',
        'border': 'oklch(0.96 0 0 / 0.12)',
        'btnBg': 'oklch(0.96 0 0)',
        'btnText': 'oklch(0.15 0 0)',
        'accent': 'oklch(0.86 0 0)',
    },
}
