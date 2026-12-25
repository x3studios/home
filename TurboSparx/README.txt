TurboSparx [v1.0.0] - Quick Start
===================================

HOW TO RUN
1. Extract the whole ZIP into a normal, writable folder such as
   Documents\TurboSparx. Do not run it from inside the ZIP or from Program Files.
2. Keep these items together in the same folder:
   run.bat, image.png, README.md, app\, launcher\
3. Double-click run.bat.
4. The first launch sets up Python, the required packages and the browser
   automatically. Keep an internet connection available; later launches reuse
   what was downloaded.
5. Finish the first-time setup wizard, then start a session from the dashboard.

WHAT YOU GET
- Automatic Sparx Maths answering with Gemini, OpenAI or DeepSeek using your
  own API key.
- Saved profiles and queue mode: create, edit and queue them on the Profiles
  page; the dashboard shows the active profile read-only.
- Built-in stable updates from GitHub Releases: with Automatic updates on
  (chosen in the setup wizard or Settings) the latest stable ZIP is staged
  and installed automatically when TurboSparx opens. Turn it off to only
  see the yellow update notice and restart manually. A version-named install
  folder (for example TurboSparx-v1.0.0) is renamed to match, shortcuts
  are updated, and older version-named folders catch up on launch. Profiles,
  keys, usage and bookwork codes stay only on this PC.
- A Sound on/off toggle with quiet, soft synthesized feedback tones, red
  validation shakes, and warnings/guidance that fade out and return to normal.
  The Sparx browser opens maximized as a normal window at 75% zoom (title bar
  and taskbar visible, never borderless fullscreen). It accepts the login
  cookie banner, picks your school, signs in, and redoes the last step if a
  login or homework click is interrupted.
- Slow Wi-Fi and older PCs are handled automatically: waits stretch with the
  observed connection speed, page loads retry with backoff, and a page that is
  still loading is never mistaken for a failed click or a rejected login.
- Profiles can be queued and reordered (2+ profiles) with resume-after-stop,
  searchable history, per-profile bookwork downloads (HTML or Markdown),
  click-to-record hotkeys and Task Scheduler runs with a Windows notification
  when finished.

GOOD TO KNOW
- Windows 10/11 only for now. macOS, Android and iOS are planned later.
- Interface icons and requirements are fetched by run.bat during setup.
  There is no requirements.txt and no bundled icons folder.
- If startup fails, check runtime\startup.log, then run run.bat again.
- Settings > Storage & Reset has repair and uninstall options.

MORE HELP
- launcher\README.txt: full setup, queue, update and troubleshooting notes.
- launcher\INSTALLER_FILES.txt: what is inside this package.
- GitHub: https://github.com/x3studios/home
- Issues: https://github.com/x3studios/home/issues

Use TurboSparx responsibly and follow your school's rules.
