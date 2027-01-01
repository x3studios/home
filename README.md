> **v1.7.1** — Windows EXE and winget downloads are on hold pending review of a reported detection. Do not override security warnings. Android and iOS support experimental single numeric answers after sign-in and task selection. Keep the app in the foreground. Queues, advanced question types and full desktop automation still require pairing. The mobile app sends question text to configured AI providers and may incur charges.

<div align="center">

  # TurboSparx

  **An automatic Sparx Maths homework assistant with AI — free, open source, local-first, and built for Windows, macOS, ChromeOS, Linux, Android and iOS.**

  [Live website](https://x3studios.github.io/home/) &nbsp;·&nbsp;
  [Repository](https://github.com/x3studios/home) &nbsp;·&nbsp;
  [Releases](https://github.com/x3studios/home/releases) &nbsp;·&nbsp;
  [Issues](https://github.com/x3studios/home/issues)

  ![Release date](https://img.shields.io/badge/Release-Jan%209%2C%202027%2015%3A00%20GMT-f87171?style=flat-square&labelColor=0b0b0d)
  ![Target OS](https://img.shields.io/badge/OS-Windows%20%7C%20macOS%20%7C%20ChromeOS%20%7C%20Linux%20%7C%20Android%20%7C%20iOS-60a5fa?style=flat-square&labelColor=0b0b0d)
  ![Package](https://img.shields.io/badge/Package-EXE%20%7C%20ZIP%20%7C%20macOS%20%7C%20ChromeOS%20%7C%20Linux%20%7C%20APK%20%7C%20IPA-22d3ee?style=flat-square&labelColor=0b0b0d)
  ![AI providers](https://img.shields.io/badge/AI-Gemini%20%2F%20OpenAI%20%2F%20DeepSeek-a78bfa?style=flat-square&labelColor=0b0b0d)

</div>

## What is TurboSparx?

TurboSparx is a desktop assistant that reads Sparx Maths questions in a real browser and solves them with an AI model of your choice. You bring your own API key; the app is free, the source is public, and nothing is sent anywhere except your AI provider and Sparx itself.

TurboSparx launches on **Saturday 9th January 2027 at 15:00 GMT** with downloads for Windows (`.exe` and `.zip`), macOS, ChromeOS, Linux, Android (`.apk`) and iOS (`.ipa`). The desktop packages (Windows, macOS, ChromeOS and Linux) run the full study workflow; the Android and iOS packages are full standalone TurboSparx mobile apps for phones and tablets with a bundled dashboard, profiles, API key and model setup, usage, queue, history, schedules and local state, so no PC is needed. An optional companion pairing feature connects the phone or tablet to the TurboSparx PC app using a 6-character pairing code over home Wi-Fi to run sessions remotely on the go at home. This repository holds both the landing page and the complete application source.

## Features

| | |
| --- | --- |
| **Multi-provider AI** | Gemini, OpenAI and DeepSeek with your own key, model discovery, drag-ordered fallback and Smart Save routing. Provider selectors show each provider's full-colour logo (Google Gemini, OpenAI, DeepSeek), and stale monochrome provider icons refresh automatically on launch. Claude and Grok are planned. |
| **Sparx workflow** | Processes the latest homework dropdown in order, including revision questions, times tables, flashcards, interactive questions and Bookwork Checks. Each profile chooses its login method: Sparx username and password, or Microsoft sign in. Password profiles accept the cookie banner, pick the real school result, wait for the password form, type with real key events and submit with the Log in button (or Enter); they never click a Microsoft button. Microsoft profiles click Sign in with Microsoft and wait for you to finish sign-in; they never type a saved Sparx password. Slow Wi-Fi and slow PCs are handled with adaptive waits: timeouts scale with observed page latency, slow page loads retry with backoff, and in-flight navigation/loading pages are waited out instead of triggering duplicate clicks or premature logins. Every login and homework action is checkpointed, so if the flow is interrupted the last button/step is redone instead of being skipped. |
| **Bookwork tracking** | Records each question's bookwork code locally and auto-fills checks when they appear. Download each session's saved bookwork as a `.txt` file from the History page, or export it at the end of a session. |
| **Natural pacing** | Configurable delays and human-like input timing instead of instant-submitting answers. |
| **Configurable HUD** | Four monochrome question HUD positions — full-height left or right sidebar (with live token-activity graph and session info), a top bar or a compact corner panel — plus a single compact bottom HUD setting for Android and iOS that you can drag to move, targeted screenshots and helper tooltips while the solver runs. |
| **Single clean theme** | Dynamic ASCII Inverted everywhere: near-black surfaces over a drifting monochrome ASCII glyph field, white/gray text and hairline borders, with no theme picker. The top bar uses the same theme colours, sits above the content and blends with the cards. The animation runs at 60 FPS by default; Settings offers 30 FPS, 15 FPS or Off, and it pauses when the window is hidden or unfocused. |
| **Notifications** | Every message after a button click or action appears as a notification. Success, in-progress and error notifications stack upwards so several messages can be read at once, with a close button, shake on errors and a countdown timer bar. The Save homework picker button stays in place without jumping when clicked. |
| **Window title bar** | The native Windows title bar is disabled, so the in-app top bar is the only title bar. Dashboard, Profiles, Queue, History and Usage sit on the left, while the update notice, Settings, minimize, maximize and close sit on the right; the close button touches the right edge and the update notice never goes offscreen. |
| **Window layout** | The launcher dashboard opens as a centered, resizable 16:9 window. The Sparx Maths browser opens maximized as a normal OS window at 75% page zoom (title bar and taskbar stay visible, never borderless fullscreen) on Edge, Chrome, Firefox, Brave and bundled Chromium. Clicking the TurboSparx logo or name in the top-left corner opens https://x3studios.github.io/home. |
| **Browser-close recovery** | When the study browser closes (finished normally or closed by you), TurboSparx reopens the dashboard right away without rerunning setup or showing the installer splash. Between finished queue profiles it shows the queue handoff, signs out, and starts the next profile automatically; closing the browser partway leaves the queue ready to resume. The setup splash itself appears only when `run.bat` actually has to install, repair or download something; launches with a ready runtime and valid icons go straight to the dashboard. |
| **Usage controls** | Provider-reported token tracking, session and lifetime usage, plus token and spending caps with pause or stop actions. Empty usage history shows one first-request hint instead of duplicate lines. |
| **Profiles** | Multiple Sparx logins per PC with per-profile session progress. Create, edit (rename, school, username, password, answer delay) and delete profiles on the Profiles page, and choose Sparx username/password or Microsoft sign in for each profile; the dashboard shows the active profile read-only so all profile editing lives in one place. |
| **Queue mode** | Order saved profiles and run them one after another; TurboSparx signs out between runs and signs in fresh with the next profile, without per-session download popups blocking the queue. The dashboard and Profiles queue switches both persist immediately and stay in sync, with the whole switch row as the click target. A completed queue run is grouped into one History card showing each profile's queue position, solved count, time taken, saved bookwork preview and an Export .txt button. |
| **Standalone mobile apps** | Full standalone TurboSparx mobile apps for Android and iOS phones and tablets with a bundled dashboard, profiles, API key and model setup, usage, queue, history, schedules and local state — no PC needed. An optional companion pairing feature connects the phone or tablet to the TurboSparx PC app using a 6-character pairing code over home Wi-Fi to run sessions remotely on the go at home. Pairing lasts until you disconnect. The mobile HUD has one setting: a small compact HUD at the bottom of the screen that you can drag to move. |
| **Built-in updater** | After the initial `.zip` install, TurboSparx checks GitHub Releases once at startup and then every 30 minutes while the dashboard is open using a lightweight release-redirect probe (no GitHub API quota while already up to date) and considers the latest published **stable** release only (never prereleases or drafts). **Automatic updates** is chosen in the setup wizard (on by default) and can be changed in Settings. TurboSparx never closes, restarts or installs by itself: a yellow prompt in the header (left of Settings) asks you to click. With Automatic updates on, a newer release found at launch is downloaded and staged automatically while showing exact download and staging percentages, then the yellow prompt changes to **click to restart & install**. An update that arrives while the app is already open is only reported as available: click once to download/stage it (with exact percentages), then click again to restart and install. With Automatic updates off, the yellow prompt asks you to click to download, then click again to restart and install. Installing applies every payload change (including replacing and removing renamed files), renames a version-named install folder (for example `TurboSparx-v0.9.7.4` to `TurboSparx-v1.7.1`), updates shortcuts and `venv` paths, and reopens the app. If the staged update cannot start, it stays ready for another manual restart. If an older update left a version-named folder stale, launching `run.bat` catches it up through `launcher/ensure_folder_name.ps1`, which renames the folder, refreshes shortcuts and `venv` paths, and relaunches from the new location; custom folder names such as `TurboSparx` are untouched and an existing target folder is skipped safely. Three- and four-part stable versions are supported (for example `v1.7.1`). When a check confirms the installed release is the latest and nothing is pending, the header shows a subtle grey, non-clickable **Up to date · vX** label (for example `Up to date · v1.7.1`) directly left of Settings. Manual Check for updates and Update now controls live in Settings. |
| **Changelog after updates** | After an in-app update installs and the new version opens, a small changelog modal appears over a blurred backdrop (matching the setup installer) describing what changed, and closes from its button, backdrop click or Escape. In Settings, click the grey version label or View changelog to reopen it, and use the Version dropdown in the modal to read older release notes. It is never shown on a fresh install; the last-seen version marker lives in `runtime/last_version.txt`. |
| **Feedback** | Small shakes and red outlines flag invalid form fields while inline errors stay until fixed; warnings and guidance fade out after a few seconds and return to normal. |
| **Error screen & support** | Setup failures open a small themed error screen showing copyable error output and the last 8000 characters of the startup log, a `TS-xxxx` error code, whether it is fixable locally with numbered fix steps, and a square Discord-logo button to report it. The website header includes a Join Discord button. The Discord invite is https://discord.gg/zY4wkTTwsG. |
| **Settings & maintenance** | Scheduled runs use a Usage-style dark panel with large times, day chips, an inline summary and a footer save; the Time control opens a custom dark themed picker with preset times and Hour/Minute buttons instead of the white native dropdown, and checkboxes and radios are sharp monochrome squares. Check for updates has a yellow outline and yellow text, and when there is nothing to install the header shows a subtle grey, non-clickable Up to date label with the installed version. Storage & Reset shows the total size across all tracked files, an approximate freed size next to Clear downloads & cache, a red-outlined dark Uninstall button whose confirm button turns red until `UNINSTALL` is typed, and maintenance dialogs without a duplicate Uninstall kicker. Every dropdown arrow uses a wider chevron that turns smoothly when the menu opens or closes, including when you close a dropdown by clicking it again. |
| **Landing page** | The Download Installer and View on GitHub buttons stay greyed out and non-functional until the countdown reaches the release time; the hidden fireworks test shortcut and the current clock never unlock them, and once released they enable normally. Fireworks burst exactly at release time and when the page is opened or refreshed during the three days after release; outside that window the countdown and page stay calm. The full-screen confetti show is built for every aspect ratio and screen size: upward cannons span the whole bottom edge, left and right side cannons fire inward and upward from staggered heights, repeated bottom fountains climb the screen and fall back down, and firework shells burst in a grid across the viewport so pieces rise and fall in every region. It never follows the cursor, and reduced motion keeps a calm still frame. |
| **Local-first** | No telemetry. Profiles, bookwork codes, usage stats and cached answers stay on your machine. |

## Platforms & AI providers

| | Now | Planned |
| --- | --- | --- |
| **Operating systems (desktop)** | Windows 10 / 11 (x86 / x64), macOS (universal app), ChromeOS (Linux container), Linux (x64) | — |
| **Standalone mobile apps** | Android 7.0+ (`.apk`), iOS 15.0+ (`.ipa`) — full standalone TurboSparx mobile apps for phones and tablets with a bundled dashboard, profiles, API key and model setup, usage, queue, history, schedules and local state (no PC needed); optional companion pairing connects to the TurboSparx PC app by 6-character code over home Wi-Fi to run sessions remotely on the go at home | — |
| **AI providers** | Gemini, OpenAI, DeepSeek | Claude, Grok |
| **Browsers driven** | One browser choice: Automatic follows the system default browser (Edge when unknown on Windows); you can also pin Edge, Chrome, Firefox, Brave, Safari (macOS and iOS) or the bundled Chromium fallback | — |

## Downloads

Every release attaches the files in this order on [Releases](https://github.com/x3studios/home/releases): Windows installer `.exe`, Windows `.zip`, macOS `.zip`, ChromeOS `.zip`, Linux `.tar.gz`, Android `.apk`, iOS `.ipa`, then the checksum, manifests and source archives. The numbered `01`–`07` filename prefixes make GitHub list these files in that exact order; the checksum, manifests, YAML/JSON files and GitHub source archives follow at the bottom.

| Platform | File | What it is |
| --- | --- | --- |
| Windows | `TurboSparx-v<version>-01-windows.exe` | Portable launcher that installs and starts the Windows app |
| Windows | `TurboSparx-v<version>-02-windows.zip` | Full Windows package (`run.bat`, `app/`, `launcher/`) |
| macOS | `TurboSparx-v<version>-03-macos.zip` | Universal `TurboSparx.app` bundle with the Python bootstrap launcher |
| ChromeOS | `TurboSparx-v<version>-04-chromeos.zip` | Linux-container package with `install.sh` and `start-turbosparx.sh` |
| Linux | `TurboSparx-v<version>-05-linux.tar.gz` | Desktop package with `install.sh` and `start-turbosparx.sh` |
| Android | `TurboSparx-v<version>-06-android.apk` | Full standalone mobile app for Android phones and tablets with local state; optional PC pairing by 6-character code over home Wi-Fi |
| iOS | `TurboSparx-v<version>-07-ios.ipa` | Full standalone mobile app for iOS phones and tablets with local state (ad-hoc signed; sideload with AltStore/Sideloadly); optional PC pairing by 6-character code over home Wi-Fi |

## Getting started (Windows)

1. **Download** `TurboSparx-v<version>-01-windows.exe` (portable installer) or `TurboSparx-v<version>-02-windows.zip` from [Releases](https://github.com/x3studios/home/releases) or with the website's Download Installer button once the countdown reaches the release time. The first release goes live on Saturday 9th January 2027 at 15:00 GMT; until then the Download Installer and View on GitHub buttons stay greyed out and inactive, and neither the current clock nor the hidden fireworks test shortcut can unlock them. Once released they enable normally.
2. **Extract** the whole archive into a writable folder (for example `Documents\TurboSparx`). Do not run it from inside the ZIP or from `Program Files`.
3. **Run `run.bat`** from the extracted folder. On first launch it prepares a private runtime inside `runtime\`:
   - installs Python 3.13.17 from python.org when no compatible Python is available (SHA-256 and Authenticode verified);
   - bootstraps pip from a commit-pinned `get-pip.py` whose SHA-256 is verified;
   - installs the pinned packages directly (`google-genai==3.12.0`, `playwright==1.66.1`) and the optional `keyboard` shortcut package;
   - downloads the interface's SVG icons from GitHub into `icons/` (the provider logos are validated as full-colour artwork, so stale monochrome icons are detected and refreshed at setup) and downloads only the browser you chose in Settings; Automatic follows the Windows default browser (Edge when unknown), and other browsers are fetched only when selected.

   The setup splash window appears only when these steps actually need to run; repeat launches with a ready runtime and valid icons go straight to the dashboard. Opening TurboSparx no longer pauses for a separate startup file check: missing installation files are reported just before launch with a TS-1012 error screen.
4. **Finish the setup wizard.** On first launch TurboSparx walks you through connecting a provider API key (Google Gemini, OpenAI or DeepSeek, with each provider's logo, step-by-step help and a **Skip for now** option), creating your first Sparx profile (school, username and password, stored only on this PC), choosing the preferred browser, picking the question HUD position with a live preview, and choosing whether **Automatic updates** is on (default) or off in the final summary. Finishing opens the dashboard; saved profiles are created, edited, renamed and queued on the **Profiles** page (the dashboard shows the active profile read-only), you can change provider and app settings later in **Settings → AI & Usage**, and re-run the wizard from **Settings → Storage & Reset**.
5. **Keep it updated.** After the first install, TurboSparx checks GitHub Releases once at startup and then every 30 minutes while the dashboard is open. It never closes, restarts or installs on its own. A yellow prompt appears in the header directly left of Settings whenever there is an update to act on, showing exact download and staging percentages. With **Automatic updates** on (the default, set in the setup wizard or Settings), a newer stable release found when TurboSparx opens is downloaded, validated and staged automatically in the background, and the prompt then asks you to click to restart and install. An update that arrives while TurboSparx is already open is only reported as available, so you click once to download it and again to restart and install. With Automatic updates off, TurboSparx never downloads by itself: click the yellow prompt to download/stage the update, then click it again to restart and install. When no update is pending, the header shows a subtle grey, non-clickable `Up to date · v<version>` label (for example `Up to date · v1.7.1`) directly left of Settings. The first launch after an in-app update shows a small changelog modal over a blurred backdrop; a fresh install never shows it. If a version-named folder is still stale at launch, `run.bat` catches it up before starting: `launcher/ensure_folder_name.ps1` hands off to a detached helper that renames the folder, updates shortcuts and `venv` path references, and relaunches from the renamed folder once; custom folder names and existing target folders are left alone.

**Fast startup:** `run.bat` writes a `runtime/setup_ready.txt` stamp (including an `icons-v2` marker) once setup has succeeded. Later launches verify the stamp, Python, the payload files and all interface icons quickly, skip the progress animation and package checks, and jump straight to the dashboard; an older stamp without `icons-v2` triggers one normal setup pass so stale monochrome provider icons are replaced, and any failed check removes the stamp so the next launch repairs the runtime. Provider SVGs are also served with `Cache-Control: no-store` and a `?v=2` asset URL so the dashboard never keeps the old black logos.

The installer layout is described in [TurboSparx/launcher/INSTALLER_FILES.txt](TurboSparx/launcher/INSTALLER_FILES.txt): the extracted Windows release ZIP contains only `run.bat`, `image.png`, `README.md`, `launcher/` and `app/` at its top level. The packaged `README.md` is a short plain-text Quick Start copied from `TurboSparx/README.txt`, kept separate from this GitHub `README.md` so it opens cleanly in Notepad without Markdown or HTML syntax. Interface icons are not bundled in the Windows ZIP; setup downloads them from this repository. There is no `requirements.txt` in the package (or the repository).

## Getting started (macOS, ChromeOS and Linux)

All three desktop packages use the same POSIX payload in `launcher/unix/`: `start-turbosparx.sh` starts `launcher/unix/bootstrap.py`, which creates a local `runtime/venv`, installs the pinned packages (`google-genai==3.12.0`, `playwright==1.66.1`) and downloads Playwright Chromium into `runtime/browsers`. Later launches reuse the runtime and open the dashboard immediately.

- **macOS:** extract `TurboSparx-v<version>-03-macos.zip`, then right-click `TurboSparx.app` and choose **Open** the first time (the app is not signed with a paid Apple Developer ID). The launcher copies its payload to `~/Library/Application Support/TurboSparx/TurboSparx` and starts from there, keeping saved data across updates. It needs Python 3.11+ with venv support (install Apple's command line tools with `xcode-select --install` if needed). See `README-macOS.txt` in the package.
- **Linux:** extract `TurboSparx-v<version>-05-linux.tar.gz`, run `./start-turbosparx.sh`, or run `./install.sh` to add TurboSparx to your app menu and Desktop. See `README-Linux.txt` in the package.
- **ChromeOS:** turn on Settings → About ChromeOS → Developers → Linux development environment, extract `TurboSparx-v<version>-04-chromeos.zip` inside Linux files, then run `bash install.sh` in the extracted folder from the Linux terminal and open TurboSparx from the ChromeOS launcher. See `Install-on-ChromeOS.txt` in the package.
- **Android and iOS:** install `TurboSparx-v<version>-06-android.apk` (allow install unknown apps) or sideload `TurboSparx-v<version>-07-ios.ipa` with AltStore, SideStore or Sideloadly. Both packages are full standalone TurboSparx mobile apps for phones and tablets with a bundled dashboard, profiles, API key and model setup, usage, queue, history, schedules and local state, so no PC is needed. An optional companion pairing feature connects the phone or tablet to the TurboSparx PC app using a 6-character pairing code over home Wi-Fi to run sessions remotely on the go at home.

Automatic in-app updates apply to the Windows package. On macOS, ChromeOS and Linux, download the latest package from Releases and replace the old app folder; profiles, API keys and bookwork stay in place.

## Security & privacy

- **Your keys stay local.** API keys are stored encrypted in `TurboSparx/app/apikey.enc` (Windows DPAPI, with a local HMAC-encrypted fallback on other systems). A legacy plaintext `apikey.txt` is migrated automatically on first load and replaced with a placeholder note. The `GEMINI_API_KEY` environment variable is still read as a fallback when no stored key exists.
- **Locked-down local dashboard.** The dashboard server listens on `127.0.0.1` only. Every `/api/*` request must carry the random per-launch token (`X-App-Token`), and state-changing `POST` requests must also present a same-origin `Origin` header. Request bodies are capped at 1 MiB.
- **Deliberate uninstall.** `POST /api/uninstall` requires the body `{"confirm": "UNINSTALL"}` (the typed confirmation from the Settings → Storage tab is checked on the server, not just in the UI).
- **Verified downloads.** The Python installer is checked against its SHA-256 and Authenticode signer; `get-pip.py` comes from a pinned commit and is checked against its SHA-256; the Brave standalone installer is Authenticode-checked before it runs.
- **No telemetry.** The only network calls are to the AI provider you configure, Sparx Maths, GitHub Releases for updates, and the download hosts used during setup.

## Repository contents

```text
home/
|-- index.html                  # Landing page: countdown, FAQ tabs, features, download button (inline favicon)
|-- README.md                   # GitHub repository documentation (Markdown, not shipped in the ZIP)
|-- pyproject.toml              # Project metadata, pytest and ruff configuration
|-- .editorconfig
|-- .gitignore                  # Keeps keys, profiles, logs and runtime state out of git
|-- packaging/                  # Android, iOS, macOS, Linux, ChromeOS, winget and Scoop packaging sources
|-- .github/
|   `-- workflows/
|       |-- ci.yml              # Tests, lint, PowerShell parse check and link check
|       `-- release.yml         # Builds every platform package and attaches them to the GitHub Release in download order
|-- scripts/
|   |-- build_platform_packages.py # Builds the macOS, ChromeOS and Linux release packages
|   |-- build_android_apk.sh    # Builds and signs the standalone Android APK
|   |-- build_ios_ipa.sh        # Builds and ad-hoc signs the standalone iOS IPA on macOS
|   |-- check_links.py          # Offline/online check of index.html and README.md
|   |-- build_manifests.ps1     # Fills the winget and Scoop manifest templates
|   |-- build_winget_launcher.py # Builds the Windows portable .exe launcher
|   `-- sign_release.ps1        # Optional Authenticode signing for Windows release files
|-- tests/
|   |-- conftest.py
|   |-- test_extract.py         # Answer extraction and pricing helpers
|   |-- test_http_server.py     # Dashboard HTTP hardening, update and queue API tests
|   `-- test_static.py          # Landing page, README, launcher and release payload invariants
`-- TurboSparx/                 # Application source; release ZIP stages run.bat, image.png, README.md, launcher/ and app/
    |-- run.bat                 # Only root-level launcher; bootstraps the runtime and starts the app
    |-- image.png               # App logo served by the dashboard
    |-- README.txt              # Short plain-text Quick Start staged as README.md inside the release ZIP
    |-- app/
    |   |-- turbosparx_bot.py   # Dashboard server, solver workflow, browser control, updater and queue backend
    |   |-- launcher_ui.py      # Self-contained dashboard HTML/CSS/JS
    |   |-- hud_script.py       # In-page question HUD overlay script
    |   |-- maintenance_script.py # Detached post-exit clear-cache / uninstall helper
    |   |-- pricing.py          # Model pricing table and cost/credit helper
    |   `-- theme_data.py       # Single theme constants and modal palette
    |-- icons/                  # Source Lucide interface and Simple Icons provider SVGs (downloaded during Windows setup; bundled in macOS/ChromeOS/Linux packages)
    `-- launcher/               # PowerShell/VBS setup helpers plus unix/ launchers (bootstrap.py, start.sh, install.sh)
        |-- INSTALLER_FILES.txt
        |-- README.txt
        `-- unix/                 # macOS, ChromeOS and Linux Python bootstrap launcher and installer
```

The favicon is an inline SVG data URI inside `index.html`; there is no separate icon file at the repository root. Images such as `TurboSparx/image.png` are not used by the landing page.

## Development & testing

Requirements: Python 3.11 or newer (CI runs 3.12 and 3.13; the Windows launcher provisions Python 3.13.17). Tests never launch a browser, call an AI provider or touch a real Sparx account.

```powershell
git clone https://github.com/x3studios/home.git
cd home
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pytest -q
ruff check scripts tests
python scripts/check_links.py
```

- **`pytest`** covers answer extraction (`tests/test_extract.py`), the dashboard HTTP server's token/origin/confirmation/body-limit rules (`tests/test_http_server.py`) and static invariants of the landing page, README, launcher and packaging manifest (`tests/test_static.py`). Server tests bind an ephemeral port on `127.0.0.1` and redirect all state files into a temporary directory.
- **`ruff check scripts tests`** lints the tooling and tests. The application bundle under `TurboSparx/` is excluded from ruff in [pyproject.toml](pyproject.toml) because it contains large embedded HTML/JS assets and legacy formatting.
- **`python scripts/check_links.py`** validates meta/Open Graph tags, the inline favicon, the download URL, the Buy Me a Coffee placeholder, the accessible countdown markup, local file references and external URL allowlist. Add `--online` to also request every external URL.
- **PowerShell syntax check** (same as CI, run from the repository root):

  ```powershell
  Get-ChildItem TurboSparx/launcher -Filter *.ps1 | ForEach-Object {
      $tokens = $null; $errors = $null
      [void][System.Management.Automation.Language.Parser]::ParseFile($_.FullName, [ref]$tokens, [ref]$errors)
      if ($errors.Count) { $errors | ForEach-Object { Write-Error $_.Message } }
  }
  ```

`app/launcher_ui.py`, `app/hud_script.py` and `app/maintenance_script.py` hold large embedded HTML/JS strings; treat them as generated assets. When changing the dashboard markup, keep the `__APP_TOKEN__` meta placeholder intact — `make_app_handler()` replaces it per launch and the page's fetch wrapper sends it as `X-App-Token` on every `/api/*` call.

### Releasing

Release ZIPs include signed PowerShell, VBScript and PE files when the optional Authenticode secrets are set. Add `WINDOWS_PFX_BASE64` (base64 PFX) and `WINDOWS_PFX_PASSWORD` under repository Secrets to sign every `.ps1`, `.psm1`, `.psd1`, `.vbs`, `.exe` and `.dll` file in the staged payload before zipping. Batch (`.bat`, `.cmd`) and Python (`.py`) files do not support Authenticode signatures and stay unsigned. Without the secrets the workflow prints a skip notice and builds the unsigned ZIP. The workflow also writes `TurboSparx-v<version>.sha256`, builds the standalone portable launcher `TurboSparx-v<version>-01-windows.exe` (a Go self-extracting wrapper around the release ZIP that unpacks to `%LOCALAPPDATA%\TurboSparx`), and fills the [winget](packaging/winget/) and [Scoop](packaging/scoop/turbosparx.json) manifest templates with the release version, download URLs and the `.exe`/ZIP SHA-256 hashes, then attaches the ZIP, `.exe`, checksum, manifests and a `TurboSparx-v<version>-manifests.zip` bundle to the GitHub Release. Winget uses `InstallerType: portable` with the `.exe` because winget-pkgs rejects `.bat` script installers. Submit the generated winget manifest folder to `microsoft/winget-pkgs` and copy `turbosparx.json` into a Scoop bucket to make the release installable with `winget install x3studios.TurboSparx` and `scoop install turbosparx`; this submission is a manual step.

Pushing a tag such as `v1.7.1` or updating the version in `pyproject.toml` on `main` runs `.github/workflows/release.yml`. The workflow checks that the package and app versions match, runs the full test suite, and builds every platform file: the Windows `.exe` and `.zip` (staged only from `TurboSparx/app`, `TurboSparx/launcher`, `TurboSparx/run.bat`, `TurboSparx/image.png` and `TurboSparx/README.txt`, renamed to `README.md` in the ZIP, with the top level asserted as exactly `app`, `image.png`, `launcher`, `README.md` and `run.bat`), the macOS `.zip` app bundle, the ChromeOS `.zip`, the Linux `.tar.gz`, the Android `.apk` and the iOS `.ipa`. The macOS, ChromeOS and Linux packages, the Android APK and the iOS IPA use the numbered `03`–`07` filename prefixes shown in the Downloads table, and the Windows files use `01` and `02`, so GitHub lists the release assets in the fixed order Windows EXE, Windows ZIP, macOS, ChromeOS, Linux, Android, iOS, with the checksum, manifests, YAML/JSON files and source archives at the bottom. Because `index.html` points at the latest stable GitHub release and the in-app updater ignores prereleases and drafts, the newest published stable release becomes the download automatically. See [TurboSparx/launcher/INSTALLER_FILES.txt](TurboSparx/launcher/INSTALLER_FILES.txt) for the payload manifest.

## FAQ

<details>
<summary><strong>Is TurboSparx free?</strong></summary>
<br />
Yes. The app is open source and free to use. You only pay your AI provider for usage if you choose a paid model; Gemini has a free tier and the dashboard tracks token and spending caps for you.
</details>

<details>
<summary><strong>Where is my data stored?</strong></summary>
<br />
Everything machine-local lives under <code>TurboSparx/app/</code>: encrypted keys in <code>apikey.enc</code>, provider settings and model order in <code>ai_config.json</code>, Sparx profiles in <code>profiles.json</code>, bookwork codes in <code>bookwork_codes.txt</code>, usage stats in <code>usage.json</code>, progress in <code>session.json</code>, and the answer cache in <code>response_cache.json</code>. Baseline names are in <code>.gitignore</code> so they are never committed. The Settings → Storage tab shows exactly what "Clear &amp; re-download" removes and what it keeps.
</details>

<details>
<summary><strong>What happens when I uninstall from the app?</strong></summary>
<br />
Settings → Storage → Uninstall asks you to type <code>UNINSTALL</code>. The browser sends that text to <code>/api/uninstall</code>, which rejects any request without the exact confirmation, a valid per-launch token and a same-origin <code>Origin</code>. A detached helper then waits for TurboSparx to exit and removes the install folder.
</details>

<details>
<summary><strong>How is the browser chosen?</strong></summary>
<br />
Settings has a single Browser choice. <strong>Automatic</strong> follows your Windows default browser (Microsoft Edge when it cannot be detected). You can also pin Edge, Chrome, Firefox, Brave or the built-in Chromium backup. Only the chosen browser is downloaded during setup, and if it is missing at launch TurboSparx safely falls back to the Windows default, then Edge, Chrome, Brave, or the Chromium backup instead of failing.
</details>

<details>
<summary><strong>Can I use it on macOS, ChromeOS, Linux, Android or iOS?</strong></summary>
<br />
Yes. macOS, ChromeOS and Linux have full desktop packages with the Python bootstrap launcher. Android and iOS have full standalone mobile apps (`.apk` and `.ipa`) for phones and tablets with a bundled dashboard, profiles, API key and model setup, usage, queue, history, schedules and local state, so no PC is needed; an optional companion pairing feature connects them to the TurboSparx PC app using a 6-character pairing code over home Wi-Fi to run sessions remotely on the go at home. Windows also includes the `.exe` portable launcher and the `.zip` package.
</details>

<details>
<summary><strong>What if setup fails?</strong></summary>
<br />
Setup failures open a themed error screen with the exact error code, local-fix steps and copyable details that include the last 8000 characters of <code>runtime\startup.log</code>. Use its Discord-logo button or the <a href="https://discord.gg/zY4wkTTwsG">TurboSparx Discord</a> to report the problem, or open an issue at <a href="https://github.com/x3studios/home/issues">github.com/x3studios/home/issues</a> with the relevant log lines (never include API keys or passwords).
</details>

---

TurboSparx automates Sparx Maths homework. Use it responsibly and in line with your school's rules.
