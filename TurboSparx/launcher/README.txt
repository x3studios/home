TurboSparx [v0.9.4] - Windows package
=====================================

INSTALL / START
1. Extract the entire ZIP to a normal writable folder, for example Documents\TurboSparx. The extracted folder contains only run.bat, image.png, README.md, launcher/ and app/. The root README.md is a short plain-text Quick Start for Notepad; this launcher\README.txt file has the full notes.
2. Keep the folder structure intact. Do not run app\turbosparx_bot.py directly. There is no requirements.txt and no bundled icons folder.
3. Double-click run.bat.
4. The first launch prepares the runtime: installs Python and the pinned packages (google-genai==3.12.0, playwright==1.66.1) directly, downloads the interface SVG icons from GitHub into icons/, and downloads the browser engine you selected. Later launches reuse the runtime and existing icons.
5. On the very first app launch, TurboSparx opens a five-step first-time setup wizard (a 680 x 448 monochrome panel that fits and scrolls inside smaller windows). It walks through connecting a provider API key with step-by-step help for Google Gemini, OpenAI and DeepSeek (the API-key step has a "Skip for now" option), creating your first Sparx profile (all fields required, validated inline, stored only on this PC), choosing the preferred browser, and picking the question HUD position (Top bar, Left sidebar, Right sidebar or Corner) with a live preview, then shows a summary. The wizard appears once and can be re-run from Settings > Storage & Reset; re-running shows your saved profile card and an "Add another profile" button.
6. After the wizard, launch the browser session from the dashboard. API keys, models, browser preference and HUD position can also be changed later in Settings > AI & Usage. Profiles can be ordered into queue mode so saved logins run one after another.
7. Updates are staged from inside Settings and installed only when you choose to restart. TurboSparx checks GitHub Releases automatically (on by default) about every 30 seconds using a lightweight release-redirect HEAD probe that reads only the stable version tag, so the GitHub API quota is not touched while you are up to date. It only ever offers the latest published stable release, never a prerelease or draft, and runs the full lookup and download once per newer version. Once the ZIP is validated and staged, a yellow notice in the top-right header, directly left of Settings, reads "New update (vX.Y.Z). Restart to install"; clicking it, or pressing Restart to install in Settings, closes the app, applies every file change (including replacing and removing renamed files), and reopens run.bat. Auto-update never restarts TurboSparx on its own. Check for updates and Update now are also available manually.

SETUP AND THEME
- `image.png` beside `run.bat` is the dashboard logo, browser favicon, native app icon and the large square image in the installer splash. If it is absent or invalid, the app and splash fall back to the locally downloaded icon.
- Setup always shows a numeric overall progress percentage. A second per-item download bar appears only while real download activity is reported, so repeat launches that just verify components keep one clean overall bar. That download line is split into adjacent monochrome segments for actual download parts: completed parts stay bright, the active part fills in white, and skipped parts are omitted. The overall setup bar stays neutral; Pause/Resume is the white primary action and Cancel is a dark outlined button.
- Pause is acknowledged only after the active process tree is suspended; Resume is acknowledged after it is running again. Cancel stops the active process tree and cleans up this installer's matching BITS job. The cancelled state stays visible until you close it.
- The UI uses a small set of Lucide SVG icons rendered monochrome. They are downloaded once during setup by launcher\download_icons.ps1 from https://raw.githubusercontent.com/x3studios/home/main/TurboSparx/icons into icons/ (18 SVGs plus README.txt and LICENSE.txt); valid files are reused on later launches. No icon font is used. Attribution and license are in icons/LICENSE.txt.
- The first profile is created inside the first-run setup wizard. Afterwards profiles are created and deleted on the Profiles page, not on the dashboard, while the dashboard only configures the selected profile. The active profile is shown separately above the list, and the list holds the other saved profiles. All profile fields are required with inline validation and disabled buttons until valid. Invalid fields show a small red outline and briefly shake, with inline errors that stay until fixed. Fuller multi-layer synthesized WebAudio hover, click, toggle and validation tones play (no audio files), and the header Sound on/off toggle remembers your choice locally. Transient warnings, toasts and guiding text fade out after a few seconds and return to normal, while inline field errors remain. Profiles keep deterministic monochrome accents, and AI model priority is sorted automatically (free first, then vision-capable, then newest).
- Queue mode: add saved profiles to the queue on the Profiles page (or via the dashboard queue toggle), reorder/remove them there, and enable queue mode. The session-option switches (Resume previous, Run saved queue, Track bookwork codes) and the Profiles queue switch are real switch buttons with a centered knob and the full row as the click target; the two queue switches share one saved state, save immediately, and ignore repeat clicks while a save is in flight. When started, TurboSparx runs each queued profile in order, explicitly signs out between runs and signs in fresh with the next profile, and suppresses per-session download popups so they never block the queue.
- Browser choice is a single preference. Automatic follows the Windows default browser (Edge when it cannot be detected). Pinning Edge, Chrome, Firefox or Brave downloads only that browser during setup; choosing Chromium downloads the Playwright Chromium engine. If the chosen browser is missing at launch, TurboSparx falls back safely to the Windows default, then Edge, Chrome, Brave, and finally Chromium, so startup never breaks.
- The Playwright Chromium engine is kept as an automatic fallback and is downloaded only when no chosen browser is usable (or when Chromium is the preferred browser).
- Setup and the app use Dynamic ASCII Inverted, the only theme: near-black surfaces over a drifting monochrome ASCII glyph field, white/gray text and controls, sharp corners, calm sentence-case sans-serif labels and monospaced numbers. Cards use fine hairline borders, inputs and buttons have clear borders and focus rings, and the workspace avoids nested boxes and uppercase label noise. There is no theme picker; the installer splash uses the same monochrome palette. The only chromatic accents are the red validation outlines and the subtle validation tones.
- The question HUD follows the same monochrome styling in four layouts: Top bar, Left sidebar, Right sidebar and Corner. The left/right layouts are full-height sidebars attached to the edge of the browser window and also show a live token-activity graph plus session info (profile, model, elapsed time, solved count, daily tokens and session cost). Legacy "side" and "island" layout ids migrate automatically.
- The launcher uses a horizontal top navigation bar for Dashboard, Profiles, Usage and Settings, with the Settings button on the right and no status chip; below 820px the tabs wrap onto a second row while the brand stays visible. Page content fills the full window width with no centered max-width cap, and the layout adapts cleanly to small or minimized window sizes. The installer splash shows only the brand and "Preparing your study workspace" status (no X3 // 01 or DYNAMIC ASCII INVERTED // SETUP kickers).
- The launcher dashboard opens as a centered, resizable 16:9 window (about 1200 x 675 DIP, fitted to the Windows work area at the current DPI scale). The Sparx Maths browser opens fullscreen as a normal OS-maximized window with its title bar and taskbar visible, never borderless fullscreen, and can still be restored or resized.
- Settings > Storage & Reset shows how much disk space the downloaded components use and offers two maintenance actions. "Clear & re-download" closes TurboSparx, deletes runtime\python, runtime\venv, runtime\browsers, runtime\app_profile_*, setup logs and response_cache.json, then reopens run.bat so fresh copies are downloaded. Profiles, API keys, usage history and settings are kept. "Uninstall TurboSparx" closes the app and permanently deletes the whole TurboSparx folder, including profiles, API keys and every downloaded component.
- Both maintenance actions run from a detached helper in %TEMP% that waits for TurboSparx to exit before touching any files, because Windows cannot remove a folder that a running app still has open. Progress is logged to %TEMP%\turbosparx_maintenance.log. The in-app Setup wizard and the Storage & Reset tab share the `onboarding_complete` flag in profiles.json.

AUTOMATIC ANSWERING
TurboSparx is an autocompleter, not a hint-only tutor. During an active run it reads the current live Sparx Maths question, works out the answer, enters the answer into the page, selects units or answer cards where needed, submits/checks it, verifies the result state, and advances through the homework task. It continues retrying unresolved questions instead of counting them as complete after a fixed number of failed reads.

QUESTION READING
TurboSparx reads the live Sparx Maths page, not just a manually supplied prompt. One DOM pass extracts readable question text, TeX/MathML equations, tables, labels, options, live feedback, keypad/input order and diagram descriptions. The solver is text-first: normal questions are sent to the AI as extracted text with no screenshot attached, which enables text-only models and cuts image tokens. A focused screenshot is captured only when the DOM reports a real diagram/image/canvas or the extracted text is too thin, and the solver falls back to a full visual capture if the text pass cannot read the question. The same extraction is reused across retries within a solve. For diagrams, graphs, interactive answer areas and other visual tasks, the selected model must support image input.
- Answer parsing accepts "ANSWER:" / "FINAL ANSWER:" labels, inline "answer is ..." wording, JSON answers and boxed/final-line fallbacks.
- Multiple blanks are returned left-to-right/top-to-bottom separated by "|" and typed into the matching inputs.

SUPPORTED INTERACTIONS
- Number and text fields, including multiple blanks
- On-screen number keypads
- Multiple-choice buttons/cards
- Select dropdowns
- Unit tiles and drag/drop interactions
- Graph/diagram interactions handled through the visual mouse-action workflow
- Automatic answer entry, submission/checking and progression to the next question
- Quick times tables and flashcard reveal flow

RELIABILITY NOTES
- The app keeps unfinished questions queued for another attempt instead of permanently skipping them after two tries.
- Bookwork Checks use a previously verified answer for the exact code where possible; otherwise the live check is solved from the visible question and option list. It will not randomly guess an option.
- A model can still misread unusual diagrams or unsupported interactive components. TurboSparx checks the Sparx result state and retries an unconfirmed answer; no model can guarantee a correct answer for every possible question.
- Flashcard confidence/self-rating is intentionally left to the learner.

FILES / TROUBLESHOOTING
- runtime\startup.log: detailed installer output
- runtime\startup_status.txt: current setup status
- runtime\browsers: app-managed Playwright engines
- profiles.json: saved HUD position, browser choice and profiles
- ai_config.json: provider/model configuration (API keys stored encrypted locally on Windows)
- usage.json: token and cost tracking
- bookwork_codes.txt: locally saved accepted Bookwork answers

If startup fails, close the window, keep the runtime\startup.log file, and relaunch run.bat. Do not delete the whole runtime folder unless you intend to reinstall Python and browser engines.
