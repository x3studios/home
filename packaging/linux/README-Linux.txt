TurboSparx for Linux
====================

QUICK START
1. Extract TurboSparx-v1.6.3-05-linux.tar.gz to a writable folder:
   tar -xzf TurboSparx-v1.6.3-05-linux.tar.gz
   cd TurboSparx
2. Start TurboSparx:
   ./start-turbosparx.sh
3. Optional: add TurboSparx to your app menu and Desktop:
   ./install.sh
   Then open TurboSparx from your app launcher or Desktop.

FIRST RUN
- The launcher needs Python 3.11+ with venv support. On Debian or Ubuntu:
  sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip
- It creates runtime/venv locally, installs google-genai==3.12.0 and
  playwright==1.66.1, and downloads Chromium into runtime/browsers.
- If Chromium cannot start, install its system libraries with:
  sudo runtime/venv/bin/python -m playwright install-deps chromium

WHAT WORKS
- The full TurboSparx dashboard, AI providers (Gemini, OpenAI, DeepSeek),
  saved profiles, queue mode, bookwork tracking and history.
- Browser discovery for Chrome, Chromium, Brave, Edge and Firefox on Linux,
  with the local Playwright Chromium engine as the safe fallback.
- Scheduled runs through your user crontab. The scheduler reports a clear
  message if cron is unavailable.
- In-app automatic updates apply to the Windows package only. On Linux,
  download the newest Linux package from GitHub Releases and extract it over
  the old folder; profiles, keys and bookwork stay in place.

LINKS
- GitHub: https://github.com/x3studios/home
- Releases: https://github.com/x3studios/home/releases/latest
- Issues: https://github.com/x3studios/home/issues
