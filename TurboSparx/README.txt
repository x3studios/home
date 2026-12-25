TurboSparx [v1.1.0] - Quick Start
===================================

HOW TO RUN
1. Extract the whole ZIP into a normal, writable folder such as
   Documents\TurboSparx (never run from inside the ZIP or Program Files).
2. Keep these items together in the same folder:
   run.bat, image.png, README.md, app\, launcher\
3. Double-click run.bat.
4. The first launch sets up Python, the required packages and the browser
   automatically; keep an internet connection available. Later launches reuse
   what was downloaded. The splash appears only when setup must install,
   repair or download something.
5. Finish the first-time setup wizard, then start a session from the dashboard.

WHAT YOU GET
- Automatic Sparx Maths answering with Gemini, OpenAI or DeepSeek using your
  API key.
- Saved profiles and queue mode: create, edit and queue them on the Profiles
  page; the dashboard shows the active profile read-only.
- Built-in stable updates from GitHub Releases: with Automatic updates on
  (chosen in the wizard or Settings) the latest stable ZIP is staged and
  installed automatically when TurboSparx opens. Turn it off to only see the
  update notice and restart manually. Version-named install folders (such as
  TurboSparx-v1.1.0) are renamed to match, shortcuts update, and older ones
  catch up on launch.
- Closing the Sparx browser while it is working stops that session cleanly and
  reopens the dashboard without setup or the splash.
- Red outlines and shakes flag invalid fields; warnings and guidance fade out
  while inline errors stay until fixed. The Sparx browser opens maximized at
  75% zoom as a normal window (title bar and taskbar visible, not fullscreen);
  it accepts the cookie banner, picks your school, signs in and redoes
  interrupted clicks.
- Slow Wi-Fi and older PCs are handled automatically: waits stretch, loads
  retry with backoff, and still-loading pages never count as failed clicks or
  logins.
- Saved profiles can be queued (2+ profiles) with resume-after-stop,
  session history with per-session bookwork .txt downloads,
  click-to-record hotkeys and Task Scheduler runs with a Windows notification
  when finished.

GOOD TO KNOW
- Windows 10/11 only. macOS, Android and iOS are planned later.
- Icons and requirements are fetched by run.bat during setup; there is no
  requirements.txt and no bundled icons folder.
- If startup fails, check runtime\startup.log, then run run.bat again.
- Settings > Storage & Reset shows total tracked size, approximate freed size
  beside Clear downloads & cache, a dark Usage-style schedule panel, square
  checkboxes and a red-outlined Uninstall.
- launcher\README.txt: full setup, queue, update and troubleshooting notes.
- launcher\INSTALLER_FILES.txt: what is inside this package.
- GitHub: https://github.com/x3studios/home
- Issues: https://github.com/x3studios/home/issues

Use TurboSparx responsibly and follow your school's rules.
