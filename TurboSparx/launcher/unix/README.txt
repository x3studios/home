TurboSparx - macOS, Linux and ChromeOS package notes
====================================================

WHAT THIS PACKAGE IS
- The same TurboSparx desktop app and AI study workflow as the Windows ZIP.
- The macOS, Linux and ChromeOS downloads start the dashboard with a local
  Python environment and the Playwright Chromium browser engine.
- Android (.apk) and iOS (.ipa) are full standalone TurboSparx apps for phones
  and tablets with a bundled dashboard, profiles, API keys, usage and local
  state. They also offer optional PC pairing: open Settings > Phone & Tablet
  on this desktop app, generate a pairing code, and enter it with the PC
  address shown in the mobile app on the same home Wi-Fi to run sessions on
  the PC on the go at home.

FIRST START
1. Keep the whole extracted folder together (app/, launcher/, icons/,
   image.png, start-turbosparx.sh).
2. Run start-turbosparx.sh (macOS app users: open TurboSparx.app).
3. The first launch creates runtime/venv locally, installs the pinned packages
   google-genai==3.12.0 and playwright==1.66.1, and downloads the Chromium
   engine into runtime/browsers. Internet access is needed for this first run.
4. Later launches reuse runtime/ and open the dashboard straight away.

REQUIREMENTS
- Python 3.11 or newer with venv support (on Debian/Ubuntu/ChromeOS Linux:
  sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip).
- An internet connection for the first setup and for Sparx Maths.
- A desktop session. On Linux, missing Chromium system libraries can be
  installed with: sudo python3 -m playwright install-deps chromium (from the
  venv: runtime/venv/bin/python -m playwright install-deps chromium).

SCHEDULED RUNS
- On Windows, schedules use Task Scheduler.
- On macOS and Linux, schedules use the current user's crontab
  (crontab -l shows the TurboSparx block).
- ChromeOS Linux containers do not always run cron; scheduled runs are saved,
  and the app reports clearly when cron is unavailable.

UPDATES
- Automatic in-app updates apply to the Windows package.
- On macOS, Linux and ChromeOS, download the latest package from
  https://github.com/x3studios/home/releases/latest and extract it over the
  old folder (your profiles, API keys and bookwork files stay in place).

TROUBLESHOOTING
- Setup errors are saved in runtime/bootstrap_error.txt and runtime/startup.log.
- Runtime files, saved profiles, API keys and bookwork data stay inside the
  TurboSparx folder on your device.
