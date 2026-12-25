TurboSparx local icon assets
=============================

The interface SVGs are selected icons from the Lucide icon set:
https://github.com/lucide-icons/lucide
Downloaded from the Lucide repository's icons/ directory. The complete upstream
license is included in LICENSE.txt (Lucide icons are ISC-licensed; listed legacy
Feather-derived icons retain their MIT license as noted upstream).

The three provider marks (provider-gemini.svg, provider-openai.svg and
provider-deepseek.svg) are from the Simple Icons project:
https://github.com/simple-icons/simple-icons
Simple Icons is released under CC0 1.0; the marks identify their respective
AI providers in the launcher interface.

The app serves these local files from /icons/ and uses them as CSS masks so each
icon can receive a distinct semantic accent colour without loading a web font,
remote stylesheet or runtime dependency.
