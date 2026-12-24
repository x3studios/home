TurboSparx 4.0 — Windows package
================================

INSTALL / START
1. Extract the entire ZIP to a normal writable folder, for example Documents\TurboSparx.
2. Keep the folder structure intact. Do not run app\turbosparx_bot.py directly.
3. Double-click run.bat.
4. The first launch installs the required Python, AI and browser components. Later launches reuse the runtime folder.
5. On the very first app launch, TurboSparx opens a short first-time setup wizard in the same 624 x 388 frame as the installer splash. It walks through the question HUD style and position (with a live preview), connecting a provider API key with step-by-step help for Google Gemini, OpenAI and DeepSeek, and choosing the preferred browser and enabled browsers. Skipping is allowed; the wizard only appears once and can be re-run from Settings > Storage & Reset.
6. After the wizard, create your Sparx profile, then launch the browser session. API keys and models can also be changed later in Settings > AI & Usage.

SETUP AND THEME
- An optional `image.png` beside `run.bat` becomes the dashboard logo, browser favicon, native app icon and the large square image in the installer splash. If it is absent or invalid, the app and splash use their bundled icon fallback. The installer does not require the image file.
- Setup always shows a numeric overall progress percentage. A second per-item download bar appears only while real download activity is reported, so repeat launches that just verify components keep one clean overall bar. That download line is split into adjacent segments for actual download parts: completed parts retain their own colour, the active part fills in its colour, and skipped parts are omitted. Python is cyan, pip green, Playwright indigo, Google GenAI blue, and browser parts have separate amber/teal/coral/pink accents. The overall setup bar stays neutral; Pause/Resume is the white primary action and Cancel is red.
- Pause is acknowledged only after the active process tree is suspended; Resume is acknowledged after it is running again. Cancel stops the active process tree and cleans up this installer's matching BITS job. The cancelled state stays visible until you close it.
- The UI uses a small local set of Lucide SVG icons with distinct semantic colours (blue dashboard, cyan profiles, green usage, muted settings); no icon font or remote runtime asset is required. Attribution and license are in icons/LICENSE.txt.
- On the first app run, create a profile on the Profiles page before the dashboard is unlocked. The active profile is shown separately above the list, and the list holds the other saved profiles. New profiles are created and deleted on the Profiles page, not on the dashboard. All profile fields are required with inline validation and disabled buttons until valid. Profiles keep deterministic dark/cyan-style accents, and AI model priority is sorted automatically (free first, then vision-capable, then newest).
- Fresh installs support Microsoft Edge only. Edge is already present on Windows, so setup normally skips all browser downloads. Enable Brave, Chrome or Firefox in Settings if you want setup to download and support them too.
- The Playwright Chromium engine is kept as an automatic fallback and is downloaded only when no enabled browser is usable (or when Chromium is the preferred browser).
- Setup and the app use the X3 Carbon theme (#070708 background, #0b0b0d surfaces, #1e1e22 borders, #f4f4f5 text, cyan #22d3ee / blue #60a5fa / green #4ade80 / red #f87171 accents) with sharp corners, calm sentence-case sans-serif labels and monospaced numbers. Cards use fine hairline borders, inputs and buttons have clear borders and focus rings, and the workspace avoids nested boxes and uppercase label noise. The Appearance tab documents the palette, and the question HUD follows the same styling in all four layouts.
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
- profiles.json: saved theme/browser preferences and profiles
- ai_config.json: provider/model configuration (API keys stored encrypted locally on Windows)
- usage.json: token and cost tracking
- bookwork_codes.txt: locally saved accepted Bookwork answers

If startup fails, close the window, keep the runtime\startup.log file, and relaunch run.bat. Do not delete the whole runtime folder unless you intend to reinstall Python and browser engines.
