TurboSparx for macOS
====================

QUICK START
1. Download TurboSparx-v1.7.1-03-macos.zip and double-click it to extract
   TurboSparx.app.
2. Drag TurboSparx.app to Applications (optional).
3. First launch only: right-click (or Control-click) TurboSparx.app and choose
   Open, then confirm Open. The app is not signed with a paid Apple Developer
   ID, so macOS asks for this confirmation once.
4. The launcher copies the app payload to:
   ~/Library/Application Support/TurboSparx/TurboSparx
   and starts it from there. Your profiles, API keys and bookwork stay inside
   that folder.

FIRST RUN
- The launcher needs Python 3.11+ with venv support. Install Apple's command
  line tools once if Python 3 is not already present:
  xcode-select --install
  or install Python 3.11+ from https://www.python.org/downloads/macos/.
- The first start creates runtime/venv locally, installs
  google-genai==3.12.0 and playwright==1.66.1, and downloads Chromium into
  runtime/browsers. Internet access is needed for this setup.
- Later launches reuse the runtime and open the dashboard straight away.

WHAT WORKS
- The full TurboSparx dashboard, AI providers (Gemini, OpenAI, DeepSeek),
  saved profiles, queue mode, bookwork tracking and history.
- Browser discovery for Safari, Chrome, Brave, Edge and Firefox in /Applications
  and ~/Applications, with the local Playwright Chromium engine as the fallback.
  Safari opens home links. Controlled sessions use Chromium when Safari is selected.
- The home button opens the TurboSparx website in your preferred browser.
- Desktop shortcuts create a .command launcher on your Desktop; Start Menu
  shortcuts create a small app in ~/Applications.
- Scheduled runs use Windows Task Scheduler wording in the settings footer;
on macOS they are stored in your user crontab. macOS may ask for permission
the first time Terminal or TurboSparx wants to control crontab.
- Automatic in-app updates apply to the Windows package. On macOS, download
  the newest macOS package from GitHub Releases; your saved data in
  Application Support stays in place.

LINKS
- GitHub: https://github.com/x3studios/home
- Releases: https://github.com/x3studios/home/releases/latest
- Issues: https://github.com/x3studios/home/issues
