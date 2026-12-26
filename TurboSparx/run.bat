@echo off
setlocal EnableExtensions
set "ROOT=%~dp0"
for %%I in ("%ROOT%.") do set "ROOT_NOSLASH=%%~fI"
cd /d "%TEMP%"
set "TURBOSPARX_SCHEDULED="
if /i "%~1"=="--scheduled" set "TURBOSPARX_SCHEDULED=1"
if /i "%~2"=="--scheduled" set "TURBOSPARX_SCHEDULED=1"

rem Rename a version-named install folder (TurboSparx-vX.Y.Z) to match this
rem release before starting. ensure_folder_name.ps1 hands off to a detached
rem helper, which renames the folder, refreshes shortcuts and relaunches.
if defined TURBOSPARX_FOLDER_SKIP goto :folder_name_ready
if not exist "%ROOT%launcher\ensure_folder_name.ps1" goto :folder_name_ready
if not exist "%ROOT%app\turbosparx_bot.py" goto :folder_name_ready
set "APP_VERSION="
for /f "usebackq tokens=2 delims==" %%A in (`findstr /b /c:"APP_VERSION = " "%ROOT%app\turbosparx_bot.py" 2^>nul`) do set "APP_VERSION=%%A"
set "APP_VERSION=%APP_VERSION: =%"
set "APP_VERSION=%APP_VERSION:"=%"
if not defined APP_VERSION goto :folder_name_ready
for %%I in ("%ROOT_NOSLASH%") do set "INSTALL_LEAF=%%~nxI"
if /i "%INSTALL_LEAF%"=="TurboSparx-v%APP_VERSION%" goto :folder_name_ready
if /i "%INSTALL_LEAF%"=="TurboSparx-%APP_VERSION%" goto :folder_name_ready
if /i not "%INSTALL_LEAF:~0,11%"=="TurboSparx-" goto :folder_name_ready
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%ROOT%launcher\ensure_folder_name.ps1" -Root "%ROOT_NOSLASH%"
if errorlevel 42 exit /b 0
:folder_name_ready

rem The visible bootstrap hands straight off to the hidden worker without a
rem file preflight so opening TurboSparx is instant. Missing installation files
rem are reported later, just before launch, with a clear error screen.
if /i not "%~1"=="--worker" (
    if defined TURBOSPARX_SCHEDULED (
        wscript.exe "%ROOT%launcher\run_hidden.vbs" "%ROOT%run.bat" --scheduled
    ) else (
        wscript.exe "%ROOT%launcher\run_hidden.vbs" "%ROOT%run.bat"
    )
    if errorlevel 1 (
        echo Could not start the hidden TurboSparx launcher.
        pause
        exit /b 1
    )
    exit /b 0
)

setlocal EnableDelayedExpansion
title TurboSparx
cd /d "%TEMP%"
set "RUNTIME=%ROOT%runtime"
set "PYDIR=%RUNTIME%\python"
set "VENV=%RUNTIME%\venv"
set "PLAYWRIGHT_BROWSERS_PATH=%RUNTIME%\browsers"
set "STARTUP_LOG=%RUNTIME%\startup.log"
set "STATUS_FILE=%RUNTIME%\startup_status.txt"
set "READY_STAMP=%RUNTIME%\setup_ready.txt"
set "CONTROL_FILE=%RUNTIME%\setup_control.txt"
set "PIP_NO_CACHE_DIR=1"
set "PIP_DISABLE_PIP_VERSION_CHECK=1"
set "PIP_DEFAULT_TIMEOUT=180"
set "PIP_RETRIES=3"
set "PIP_PROGRESS_BAR=raw"
set "PIP_NO_INPUT=1"
set "PLAYWRIGHT_DOWNLOAD_CONNECTION_TIMEOUT=180000"
set "PLAYWRIGHT_SKIP_BROWSER_GC=1"
set "PYTHONDONTWRITEBYTECODE=1"
rem Keep Windows PowerShell 5.1 module discovery intact even when run.bat was
rem started from a terminal that exports PowerShell 7 module paths.
set "PSModulePath=%SystemRoot%\System32\WindowsPowerShell\v1.0\Modules"
set "TASK_RC=0"
set "TASK_KIND="
set "TASK_TARGET="
set "TASK_EXE="
set "TASK_LABEL="
set "BS_PREFERRED=auto"
set "BS_ENABLED=edge"
set "BS_USABLE=0"
set "BS_NEEDCHROMIUM=0"
set "BS_CHROMIUM=0"
set "SPLASH_STARTED="

if not exist "%RUNTIME%" mkdir "%RUNTIME%"
if exist "%STARTUP_LOG%" copy /y "%STARTUP_LOG%" "%RUNTIME%\startup.previous.log" >nul 2>&1
> "%STARTUP_LOG%" echo [TurboSparx setup] New launch: %DATE% %TIME%
del "%CONTROL_FILE%" >nul 2>&1
del "%STATUS_FILE%" >nul 2>&1

rem Fast launch: when setup has already completed for this runtime, verify the
rem ready stamp and local payload files in batch (no PowerShell, no pip probes)
rem and start the dashboard immediately.
if not exist "%READY_STAMP%" goto :normal_setup
findstr /c:"icons-v2" "%READY_STAMP%" >nul 2>&1
if errorlevel 1 goto :normal_setup
if not exist "%PYDIR%\python.exe" goto :normal_setup
for %%F in (app\turbosparx_bot.py app\launcher_ui.py app\hud_script.py app\maintenance_script.py app\pricing.py app\pricing.json app\theme_data.py launcher\startup.ps1 launcher\startup_splash.ps1 launcher\run_task.ps1 launcher\download_file.ps1 launcher\download_icons.ps1 launcher\browser_state.ps1 launcher\restore_update_backup.ps1 launcher\notify_done.ps1) do (
    if not exist "%ROOT%%%F" goto :normal_setup
)
for %%F in (book-open-check.svg bot.svg chart-no-axes-column-increasing.svg circle-check.svg external-link.svg folder-plus.svg key-round.svg layers-2.svg layout-dashboard.svg play.svg provider-claude.svg provider-deepseek.svg provider-gemini.svg provider-openai.svg search.svg settings-2.svg shield-check.svg sparkles.svg timer.svg triangle.svg users-round.svg wand-sparkles.svg LICENSE.txt README.txt) do (
    if not exist "%ROOT%icons\%%F" goto :normal_setup
)
set "PYTHON=%PYDIR%\python.exe"
"%PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if (u.find_spec('playwright') and u.find_spec('google.genai')) else 1)" >nul 2>&1
if errorlevel 1 goto :normal_setup
>>"%STARTUP_LOG%" echo [TurboSparx setup] Fast launch: runtime and files already ready.
goto :run_app

:normal_setup
del "%READY_STAMP%" >nul 2>&1
call :progress 0 "Starting the TurboSparx setup engine..."
rem The splash is started lazily by :ensure_splash only when this launch
rem actually has to install, repair or download something. Normal launches go
rem straight from Python discovery to the dashboard with no splash window.

rem The outer run.bat preflight has already checked every required package file.
rem Do not perform a second filesystem scan in the worker: on synced/network
rem folders it could leave the visible splash apparently frozen at 4 percent.
call :progress 4 "Setup files verified. Starting Python discovery..."
>>"%STARTUP_LOG%" echo [TurboSparx setup] Package preflight completed by the outer launcher.
call :progress 6 "Checking for an existing Python installation..."
>>"%STARTUP_LOG%" echo [TurboSparx setup] Stage 6: checking Python runtimes.
set "PYTHON="
set "USE_VENV=0"
rem Replace the older embeddable Python runtime used by previous TurboSparx builds.
rem It can run python.exe but has no bundled pip/ensurepip, which caused setup loops.
if exist "%PYDIR%\python312._pth" (
    call :ensure_splash
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Legacy embedded Python detected; replacing it with the signed full Python installer.
    rmdir /s /q "%PYDIR%" >nul 2>&1
    rmdir /s /q "%VENV%" >nul 2>&1
)
if exist "%PYDIR%\python.exe" (
    "%PYDIR%\python.exe" --version >nul 2>&1
    if not errorlevel 1 (
        set "PYTHON=%PYDIR%\python.exe"
        goto :ensure_pip
    )
    call :ensure_splash
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Existing private Python runtime is incomplete; rebuilding it.
    rmdir /s /q "%PYDIR%" >nul 2>&1
    rmdir /s /q "%VENV%" >nul 2>&1
)
for %%P in (python py) do call :check_py "%%~P"
if defined LOCALAPPDATA (
    for %%P in ("%LOCALAPPDATA%\Programs\Python\Python313\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%LOCALAPPDATA%\Programs\Python\Python311\python.exe") do if exist "%%~P" call :check_py "%%~P"
)
if defined PYTHON goto :ensure_pip

call :ensure_splash
set "PYTHON_DOWNLOAD_OK=0"
for /l %%R in (1,1,3) do (
    if "!PYTHON_DOWNLOAD_OK!"=="0" (
        call :progress 10 "Downloading official Python 3.13.17 installer (attempt %%R of 3)..."
        set "TASK_KIND=download-file"
        set "TASK_TARGET=python"
        set "TASK_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
        call :managed_task "Downloading official Python 3.13.17 installer..." 10 1500 90 15
        if not errorlevel 1 set "PYTHON_DOWNLOAD_OK=1"
        if "!TASK_RC!"=="1223" goto :cancelled
    )
)
if "!PYTHON_DOWNLOAD_OK!"=="0" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Direct Python download failed after three full transfer cycles. Trying Windows Package Manager fallback.
    call :progress 22 "Trying Windows Package Manager for Python..."
    set "TASK_KIND=winget-install"
    set "TASK_TARGET=Python.Python.3.13"
    set "TASK_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
    call :managed_task "Installing Python through Windows Package Manager..." 22 900 0 5
    if "!TASK_RC!"=="1223" goto :cancelled
    if not errorlevel 1 (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Windows Package Manager reported Python installation complete; locating Python 3.13.
        for %%P in (python py) do call :check_py "%%~P"
        if defined LOCALAPPDATA (
            for %%P in ("%LOCALAPPDATA%\Programs\Python\Python313\python.exe" "%LOCALAPPDATA%\Programs\Python\Python312\python.exe") do if exist "%%~P" call :check_py "%%~P"
        )
    ) else (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Windows Package Manager Python fallback failed with code !TASK_RC!.
    )
    if defined PYTHON goto :ensure_pip
    >>"%STARTUP_LOG%" echo [TurboSparx setup] No usable Python runtime was installed. Check transfer diagnostics, TLS and Windows Package Manager availability.
    call :failed "TS-1001" "Python setup failed. Check runtime\startup.log for the exact download or installer error."
    exit /b 1
)
call :progress 27 "Installing Python 3.13.17 into the TurboSparx runtime..."
set "TASK_KIND=python-installer"
set "TASK_TARGET=none"
set "TASK_EXE=%RUNTIME%\python-installer.exe"
call :managed_task "Installing Python 3.13.17..." 27 600 0 8
if "!TASK_RC!"=="1223" goto :cancelled
    if errorlevel 1 (
    call :failed "TS-1002" "The Python installer could not complete. See runtime\startup.log."
    exit /b 1
)
set "PYTHON=%PYDIR%\python.exe"
if not exist "%PYTHON%" (
    call :failed "TS-1003" "Python setup finished but runtime\python\python.exe is missing. See runtime\startup.log."
    exit /b 1
)
"%PYTHON%" --version >> "%STARTUP_LOG%" 2>&1
if errorlevel 1 (
    call :failed "TS-1003" "The installed Python runtime could not start. See runtime\startup.log."
    exit /b 1
)
del "%RUNTIME%\python-installer.exe" >nul 2>&1

:ensure_pip
if "%USE_VENV%"=="1" (
    if exist "%VENV%\Scripts\python.exe" (
        "%VENV%\Scripts\python.exe" --version >nul 2>&1
        if errorlevel 1 (
            call :ensure_splash
            rmdir /s /q "%VENV%" >nul 2>&1
        )
    )
    if not exist "%VENV%\Scripts\python.exe" (
        call :ensure_splash
        call :progress 40 "Creating an isolated Python environment..."
        "%PYTHON%" -m venv "%VENV%" >> "%STARTUP_LOG%" 2>&1
    )
    if not exist "%VENV%\Scripts\python.exe" (
        call :failed "TS-1004" "Could not create the isolated Python environment. See runtime\startup.log."
        exit /b 1
    )
    "%VENV%\Scripts\python.exe" --version >nul 2>&1
    if errorlevel 1 (
        call :failed "TS-1005" "The isolated Python environment could not start. Delete runtime\venv and retry."
        exit /b 1
    )
    set "PYTHON=%VENV%\Scripts\python.exe"
)
"%PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if u.find_spec('pip') else 1)" >nul 2>&1
if errorlevel 1 (
    call :ensure_splash
    call :progress 42 "Repairing Python's pip installation..."
    "%PYTHON%" -m ensurepip --upgrade >> "%STARTUP_LOG%" 2>&1
)
"%PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if u.find_spec('pip') else 1)" >nul 2>&1
if errorlevel 1 (
    call :ensure_splash
    set "PIP_DOWNLOAD_OK=0"
    for /l %%R in (1,1,3) do (
        if "!PIP_DOWNLOAD_OK!"=="0" (
            call :progress 44 "Downloading pip installer (attempt %%R of 3)..."
            set "TASK_KIND=download-file"
            set "TASK_TARGET=pip"
            set "TASK_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
            call :managed_task "Downloading pip installer..." 44 600 90 4
            if not errorlevel 1 set "PIP_DOWNLOAD_OK=1"
            if "!TASK_RC!"=="1223" goto :cancelled
        )
    )
    if "!PIP_DOWNLOAD_OK!"=="0" (
        call :failed "TS-1006" "Could not download pip after 3 attempts. Check runtime\startup.log."
        exit /b 1
    )
    set "TASK_KIND=pip-bootstrap"
    set "TASK_TARGET="
    set "TASK_EXE=!PYTHON!"
    call :managed_task "Installing pip into the Python runtime..." 49 600 150 10
    if "!TASK_RC!"=="1223" goto :cancelled
    if errorlevel 1 (
        call :failed "TS-1007" "Could not install pip. See runtime\startup.log."
        exit /b 1
    )
    del "%RUNTIME%\get-pip.py" >nul 2>&1
)

:py_found
if exist "%PYDIR%\Scripts" set "PATH=%PYDIR%\Scripts;%PATH%"
set "TASK_PYTHON=!PYTHON!"

call :progress 64 "Checking required AI and browser components..."
set "REQS_MISSING=0"
rem One lightweight interpreter check reads installed package metadata without
rem starting pip or an interpreter per package (keeps launches fast).
"%PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if (u.find_spec('playwright') and u.find_spec('google.genai')) else 1)" >nul 2>&1
if errorlevel 1 set "REQS_MISSING=1"
if "!REQS_MISSING!"=="1" (
    call :ensure_splash
    call :progress 68 "Installing required Python packages..."
    set "TASK_KIND=pip-install-reqs"
    set "TASK_TARGET=requirements"
    set "TASK_EXE=!PYTHON!"
    call :managed_task "Installing required Python packages..." 68 1800 150 7
    if "!TASK_RC!"=="1223" goto :cancelled
    if errorlevel 1 (
        call :failed "TS-1008" "Could not install the Python requirements. See runtime\startup.log."
        exit /b 1
    )
)

"%PYTHON%" -c "import importlib.util as u, sys; sys.exit(0 if u.find_spec('keyboard') else 1)" >nul 2>&1
if errorlevel 1 (
    call :ensure_splash
    call :progress 82 "Installing optional keyboard shortcuts..."
    set "TASK_KIND=pip-install"
    set "TASK_TARGET=keyboard"
    set "TASK_EXE=!PYTHON!"
    call :managed_task "Installing optional keyboard shortcuts..." 82 600 120 1
    if "!TASK_RC!"=="1223" goto :cancelled
    if errorlevel 1 >>"%STARTUP_LOG%" echo [TurboSparx setup] Optional keyboard package failed; keyboard shortcuts may be unavailable.
)

rem Install only the browser chosen in Settings. Automatic follows the Windows
rem default browser (Edge when unknown), so typical setups skip browser downloads.
call :progress 84 "Checking browser downloads..."
call :refresh_browser_state
set "NEED_BROWSER_WORK=0"
for %%B in (brave chrome firefox edge) do (
    if "!BS_ENABLED_%%B!"=="1" if "!BS_INSTALLED_%%B!"=="0" set "NEED_BROWSER_WORK=1"
)
if "!NEED_BROWSER_WORK!"=="0" >>"%STARTUP_LOG%" echo [TurboSparx setup] Chosen browser is already available; no browser downloads needed.
call :ensure_browser brave "Brave" "Brave.Brave" "brave" 85
if "!TASK_RC!"=="1223" goto :cancelled
call :ensure_browser chrome "Google Chrome" "Google.Chrome" "chrome" 88
if "!TASK_RC!"=="1223" goto :cancelled
call :ensure_browser firefox "Mozilla Firefox" "Mozilla.Firefox" "firefox" 90
if "!TASK_RC!"=="1223" goto :cancelled
call :ensure_browser edge "Microsoft Edge" "Microsoft.Edge" "msedge" 91
if "!TASK_RC!"=="1223" goto :cancelled

rem Download the managed Chromium backup engine only when the chosen browser is
rem not usable or when Chromium is explicitly selected; otherwise it is skipped.
if not exist "%PLAYWRIGHT_BROWSERS_PATH%" mkdir "%PLAYWRIGHT_BROWSERS_PATH%"
if "!BS_NEEDCHROMIUM!"=="1" (
    call :ensure_splash
    set "CHROMIUM_OK=0"
    for /l %%R in (1,1,3) do (
        if "!CHROMIUM_OK!"=="0" (
            call :progress 94 "Downloading Chromium backup engine (attempt %%R of 3)..."
            set "TASK_KIND=playwright-install"
            set "TASK_TARGET=chromium"
            set "TASK_EXE=!PYTHON!"
            call :managed_task "Downloading Chromium backup browser engine..." 94 2400 150 3
            if not errorlevel 1 set "CHROMIUM_OK=1"
            if "!TASK_RC!"=="1223" goto :cancelled
            if "!CHROMIUM_OK!"=="0" if %%R LSS 3 >>"%STARTUP_LOG%" echo [TurboSparx setup] Chromium download failed; retrying.
        )
    )
    call :refresh_browser_state
    if "!BS_CHROMIUM!"=="1" (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Chromium backup engine installed successfully.
    ) else (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Chromium backup could not be installed.
    )
) else (
    if "!BS_USABLE!"=="1" >>"%STARTUP_LOG%" echo [TurboSparx setup] Chosen browser is usable; skipping optional Chromium backup download.
)

set "CAN_LAUNCH_BROWSER=0"
if "!BS_USABLE!"=="1" set "CAN_LAUNCH_BROWSER=1"
if not "!CAN_LAUNCH_BROWSER!"=="1" (
    call :failed "TS-1009" "No usable browser could be prepared. Check runtime\startup.log and choose a different browser in Settings."
    exit /b 1
)

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%ROOT%launcher\download_icons.ps1" -TargetDir "%ROOT%icons" -CheckOnly >>"%STARTUP_LOG%" 2>&1
if errorlevel 1 (
    call :ensure_splash
    call :progress 96 "Downloading interface icons from GitHub..."
    set "TASK_KIND=icons-download"
    set "TASK_TARGET=icons"
    set "TASK_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
    call :managed_task "Downloading interface icons from GitHub..." 96 420 120 1
    if "!TASK_RC!"=="1223" goto :cancelled
    if errorlevel 1 (
        call :failed "TS-1010" "Could not download the TurboSparx interface icons from GitHub. Check your connection and runtime\startup.log."
        exit /b 1
    )
) else (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Interface icons are already present; skipping download.
)

call :progress 98 "Launching your TurboSparx workspace..."
set "PAYLOAD_MISSING="
for %%F in (app\turbosparx_bot.py app\launcher_ui.py app\hud_script.py app\maintenance_script.py app\pricing.py app\pricing.json app\theme_data.py launcher\startup.ps1 launcher\startup_splash.ps1 launcher\run_task.ps1 launcher\download_file.ps1 launcher\download_icons.ps1 launcher\browser_state.ps1 launcher\restore_update_backup.ps1 launcher\notify_done.ps1) do (
    if not exist "%ROOT%%%F" (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Missing installation file: %%F
        set "PAYLOAD_MISSING=1"
    )
)
if defined PAYLOAD_MISSING (
    call :failed "TS-1012" "TurboSparx installation files are incomplete. Re-extract the full ZIP and relaunch run.bat."
    exit /b 1
)
> "%READY_STAMP%" echo ready icons-v2
:run_app
set "SPARX_ROOT=%ROOT%"
"%PYTHON%" -W ignore::SyntaxWarning "%ROOT%app\turbosparx_bot.py" >> "%STARTUP_LOG%" 2>&1
if errorlevel 1 (
    if exist "%ROOT%runtime\update_pending.json" if exist "%ROOT%launcher\restore_update_backup.ps1" (
        >>"%STARTUP_LOG%" echo [TurboSparx setup] Updated payload failed to start; restoring previous snapshot.
        powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%ROOT%launcher\restore_update_backup.ps1" -Root "%ROOT_NOSLASH%"
        if not errorlevel 1 (
            >>"%STARTUP_LOG%" echo [TurboSparx setup] Previous snapshot restored and relaunched.
            exit /b 0
        ) else (
            call :failed "TS-1013" "The previous TurboSparx version could not be restored after the update failed to start. Re-extract the full ZIP and relaunch run.bat."
            exit /b 1
        )
    )
    call :failed "TS-1011" "TurboSparx stopped unexpectedly. Check runtime\startup.log."
    exit /b 1
)
exit /b 0

:check_py
if defined PYTHON goto :eof
if "%~1"=="" goto :eof
>>"%STARTUP_LOG%" echo [TurboSparx setup] Checking Python candidate: %~1
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%ROOT%launcher\check_python.ps1" -Python "%~1" >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=%~1"
    set "USE_VENV=1"
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Accepted Python candidate: %~1
) else (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Python candidate not usable or check timed out: %~1
)
goto :eof

:ensure_splash
rem Start the setup splash once, and only when real setup work is needed.
if defined SPLASH_STARTED exit /b 0
set "SPLASH_STARTED=1"
start /b powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%ROOT%launcher\startup.ps1" -StatusFile "%STATUS_FILE%" -ControlFile "%CONTROL_FILE%" -RootPath "%ROOT_NOSLASH%"
exit /b 0

:refresh_browser_state
rem One PowerShell call inspects profiles.json and every browser engine once.
set "BS_PREFERRED=auto"
set "BS_ENABLED=edge"
set "BS_ENABLED_BRAVE=0"
set "BS_ENABLED_CHROME=0"
set "BS_ENABLED_FIREFOX=0"
set "BS_ENABLED_EDGE=1"
set "BS_INSTALLED_BRAVE=0"
set "BS_INSTALLED_CHROME=0"
set "BS_INSTALLED_FIREFOX=0"
set "BS_INSTALLED_EDGE=0"
set "BS_CHROMIUM=0"
set "BS_USABLE=0"
set "BS_NEEDCHROMIUM=0"
for /f "usebackq tokens=1,* delims==" %%A in (`powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%ROOT%launcher\browser_state.ps1" -ProfilesFile "%ROOT%profiles.json" -BrowserRoot "%PLAYWRIGHT_BROWSERS_PATH%"`) do set "BS_%%A=%%B"
exit /b 0

:ensure_browser
rem %1 browser id, %2 label, %3 winget id, %4 playwright engine, %5 base percent
set "TASK_RC=0"
set "BROWSER_ID=%~1"
set "BROWSER_LABEL=%~2"
set "BROWSER_WINGET_ID=%~3"
set "BROWSER_PLAYWRIGHT_ID=%~4"
set "BROWSER_BASE=%~5"
set "BROWSER_ENABLED=0"
set "BROWSER_INSTALLED=0"
if /i "!BROWSER_ID!"=="brave" (
    set "BROWSER_ENABLED=!BS_ENABLED_BRAVE!"
    set "BROWSER_INSTALLED=!BS_INSTALLED_BRAVE!"
) else if /i "!BROWSER_ID!"=="chrome" (
    set "BROWSER_ENABLED=!BS_ENABLED_CHROME!"
    set "BROWSER_INSTALLED=!BS_INSTALLED_CHROME!"
) else if /i "!BROWSER_ID!"=="firefox" (
    set "BROWSER_ENABLED=!BS_ENABLED_FIREFOX!"
    set "BROWSER_INSTALLED=!BS_INSTALLED_FIREFOX!"
) else if /i "!BROWSER_ID!"=="edge" (
    set "BROWSER_ENABLED=!BS_ENABLED_EDGE!"
    set "BROWSER_INSTALLED=!BS_INSTALLED_EDGE!"
)
if not "!BROWSER_ENABLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! is not needed by the current browser choice; skipping.
    exit /b 0
)
if "!BROWSER_INSTALLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! is already installed and ready.
    exit /b 0
)
call :ensure_splash
if /i "!BROWSER_ID!"=="brave" goto :install_brave

rem Chrome, Edge and Firefox use their matching Playwright-managed engines.
set "BROWSER_INSTALL_OK=0"
for /l %%R in (1,1,3) do (
    if "!BROWSER_INSTALL_OK!"=="0" (
        call :progress !BROWSER_BASE! "Downloading !BROWSER_LABEL! support (attempt %%R of 3)..."
        set "TASK_KIND=playwright-install"
        set "TASK_TARGET=!BROWSER_PLAYWRIGHT_ID!"
        set "TASK_EXE=!PYTHON!"
        call :managed_task "Downloading and installing !BROWSER_LABEL! browser support..." !BROWSER_BASE! 2400 150 1
        if not errorlevel 1 set "BROWSER_INSTALL_OK=1"
        if "!TASK_RC!"=="1223" exit /b 1223
        if "!BROWSER_INSTALL_OK!"=="0" if %%R LSS 3 >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! download failed; retrying.
    )
)
call :refresh_browser_state
if /i "!BROWSER_ID!"=="chrome" set "BROWSER_INSTALLED=!BS_INSTALLED_CHROME!"
if /i "!BROWSER_ID!"=="firefox" set "BROWSER_INSTALLED=!BS_INSTALLED_FIREFOX!"
if /i "!BROWSER_ID!"=="edge" set "BROWSER_INSTALLED=!BS_INSTALLED_EDGE!"
if "!BROWSER_INSTALLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! installed successfully.
    exit /b 0
)

rem Firefox has no separate fallback installer: the Windows default or Chromium backup covers it.
if /i "!BROWSER_ID!"=="firefox" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! could not be installed. The Windows default or Chromium backup will be used.
    exit /b 0
)

rem Winget is a secondary route for Chrome and Edge when the Playwright channel installer fails.
set /a BROWSER_PCT=BROWSER_BASE+1
:winget_fallback
call :progress !BROWSER_PCT! "Trying Windows Package Manager for !BROWSER_LABEL!..."
set "TASK_KIND=winget-install"
set "TASK_TARGET=!BROWSER_WINGET_ID!"
set "TASK_EXE=winget.exe"
call :managed_task "Installing !BROWSER_LABEL! with Windows Package Manager..." !BROWSER_PCT! 360 0 1
if "!TASK_RC!"=="1223" exit /b 1223
call :refresh_browser_state
if /i "!BROWSER_ID!"=="brave" set "BROWSER_INSTALLED=!BS_INSTALLED_BRAVE!"
if /i "!BROWSER_ID!"=="chrome" set "BROWSER_INSTALLED=!BS_INSTALLED_CHROME!"
if /i "!BROWSER_ID!"=="edge" set "BROWSER_INSTALLED=!BS_INSTALLED_EDGE!"
if "!BROWSER_INSTALLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! installed successfully through Windows Package Manager.
    exit /b 0
)
>>"%STARTUP_LOG%" echo [TurboSparx setup] !BROWSER_LABEL! could not be installed by Windows Package Manager. The Windows default or Chromium backup will be used.
exit /b 0

:install_brave
call :progress !BROWSER_BASE! "Installing Brave with Windows Package Manager..."
set "TASK_KIND=winget-install"
set "TASK_TARGET=Brave.Brave"
set "TASK_EXE=winget.exe"
call :managed_task "Installing Brave Browser with Windows Package Manager..." !BROWSER_BASE! 360 0 1
if "!TASK_RC!"=="1223" exit /b 1223
call :refresh_browser_state
set "BROWSER_INSTALLED=!BS_INSTALLED_BRAVE!"
if "!BROWSER_INSTALLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Brave installed successfully through Windows Package Manager.
    exit /b 0
)

rem If WinGet is unavailable or fails, download Brave's official silent installer
rem and verify its Authenticode signature before running it.
set /a BROWSER_PCT=BROWSER_BASE+1
call :progress !BROWSER_PCT! "Downloading the official Brave installer..."
set "TASK_KIND=download-file"
set "TASK_TARGET=brave"
set "TASK_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
call :managed_task "Downloading official Brave Browser installer..." !BROWSER_PCT! 900 90 1
if "!TASK_RC!"=="1223" exit /b 1223
if errorlevel 1 (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] The official Brave installer download failed.
    exit /b 0
)
set /a BROWSER_PCT=BROWSER_BASE+2
set "TASK_KIND=brave-installer"
set "TASK_TARGET=none"
set "TASK_EXE=%RUNTIME%\BraveBrowserStandaloneSilentSetup.exe"
call :managed_task "Installing signed Brave Browser..." !BROWSER_PCT! 420 0 1
if "!TASK_RC!"=="1223" exit /b 1223
call :refresh_browser_state
set "BROWSER_INSTALLED=!BS_INSTALLED_BRAVE!"
if "!BROWSER_INSTALLED!"=="1" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Brave installed successfully through the signed standalone installer.
) else (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Brave could not be installed by either method. The Windows default or Chromium backup will be used.
)
exit /b 0

:managed_task
set "TASK_LABEL=%~1"
set "TASK_PERCENT=%~2"
set "TASK_TIMEOUT=%~3"
set "TASK_IDLE_TIMEOUT=%~4"
set "TASK_PROGRESS_SPAN=%~5"
set "TASK_RC=0"
set "TASK_PYTHON=!PYTHON!"
if /i "!TASK_KIND!"=="pip-install" set "TASK_EXE=!TASK_PYTHON!"
if /i "!TASK_KIND!"=="pip-bootstrap" set "TASK_EXE=!TASK_PYTHON!"
if /i "!TASK_KIND!"=="playwright-install" set "TASK_EXE=!TASK_PYTHON!"
if not defined TASK_KIND (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Internal error: task kind missing for !TASK_LABEL!.
    set "TASK_RC=1"
    exit /b 1
)
if not defined TASK_EXE (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] Internal error: executable missing for !TASK_LABEL! kind=!TASK_KIND! python=!TASK_PYTHON! target=!TASK_TARGET!.
    set "TASK_RC=1"
    exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%ROOT%launcher\run_task.ps1" -StatusFile "%STATUS_FILE%" -ControlFile "%CONTROL_FILE%" -LogFile "%STARTUP_LOG%" -Percent !TASK_PERCENT! -ProgressSpan !TASK_PROGRESS_SPAN! -TimeoutSeconds !TASK_TIMEOUT! -IdleTimeoutSeconds !TASK_IDLE_TIMEOUT! -Label "!TASK_LABEL!"
set "TASK_RC=!ERRORLEVEL!"
if "!TASK_RC!"=="1223" exit /b 1223
if not "!TASK_RC!"=="0" >>"%STARTUP_LOG%" echo [TurboSparx setup] Task !TASK_KIND! target=!TASK_TARGET! exited with code !TASK_RC!.
exit /b !TASK_RC!

:progress
set "CURRENT_CONTROL="
if exist "%CONTROL_FILE%" for /f "usebackq delims=" %%C in ("%CONTROL_FILE%") do set "CURRENT_CONTROL=%%C"
if /i "!CURRENT_CONTROL!"=="CANCEL" goto :cancelled
if /i "!CURRENT_CONTROL!"=="PAUSE" (
    set "STATUS_TMP=%STATUS_FILE%.!RANDOM!.tmp"
    > "!STATUS_TMP!" echo PAUSED^|%~2
    move /y "!STATUS_TMP!" "%STATUS_FILE%" >nul 2>&1
    call :wait_for_resume
)
set "STATUS_TMP=%STATUS_FILE%.!RANDOM!.tmp"
> "!STATUS_TMP!" echo PCT^|%~1^|%~2
move /y "!STATUS_TMP!" "%STATUS_FILE%" >nul 2>&1
if exist "!STATUS_TMP!" (
    >>"%STARTUP_LOG%" echo [TurboSparx setup] WARNING: Could not publish progress update: %~1%% - %~2
    > "%STATUS_FILE%" echo PCT^|%~1^|%~2
    del "!STATUS_TMP!" >nul 2>&1
)
exit /b 0

:wait_for_resume
:wait_resume_loop
timeout /t 1 /nobreak >nul
set "CURRENT_CONTROL="
if exist "%CONTROL_FILE%" for /f "usebackq delims=" %%C in ("%CONTROL_FILE%") do set "CURRENT_CONTROL=%%C"
if /i "!CURRENT_CONTROL!"=="CANCEL" goto :cancelled
if /i "!CURRENT_CONTROL!"=="PAUSE" goto :wait_resume_loop
del "%CONTROL_FILE%" >nul 2>&1
exit /b 0

:cancelled
>>"%STARTUP_LOG%" echo [TurboSparx setup] Cancellation acknowledged by launcher.
set "STATUS_TMP=%STATUS_FILE%.!RANDOM!.tmp"
> "!STATUS_TMP!" echo CANCELLED^|Setup cancelled by user
move /y "!STATUS_TMP!" "%STATUS_FILE%" >nul 2>&1
if exist "!STATUS_TMP!" ( > "%STATUS_FILE%" echo CANCELLED^|Setup cancelled by user & del "!STATUS_TMP!" >nul 2>&1 )
del "%RUNTIME%\python.zip" "%RUNTIME%\python.zip.part" "%RUNTIME%\python-installer.exe" "%RUNTIME%\python-installer.exe.part" "%RUNTIME%\python-installer.verify.exe" "%RUNTIME%\BraveBrowserStandaloneSilentSetup.verify.exe" "%RUNTIME%\get-pip.py" "%RUNTIME%\get-pip.py.part" >nul 2>&1
rem This label can be reached from inside :progress/:wait_for_resume. Exit the hidden
rem worker command processor itself so cancellation cannot return to setup code.
exit 1223

:failed
rem %1 = error code (TS-xxxx), %2 = message. Legacy single-argument calls map to TS-1099.
set "FAIL_CODE=%~1"
set "FAIL_MSG=%~2"
if not defined FAIL_MSG (
    set "FAIL_MSG=%~1"
    set "FAIL_CODE=TS-1099"
)
if not defined FAIL_CODE set "FAIL_CODE=TS-1099"
if not defined FAIL_MSG set "FAIL_MSG=TurboSparx stopped unexpectedly. Check runtime\startup.log."
>>"%STARTUP_LOG%" echo [TurboSparx setup] FAILED: %FAIL_CODE% - %FAIL_MSG%
set "ERROR_FILE=%RUNTIME%\startup_error.txt"
set "ERROR_TMP=%ERROR_FILE%.!RANDOM!.tmp"
> "!ERROR_TMP!" echo %FAIL_CODE%
>>"!ERROR_TMP!" echo %FAIL_MSG%
move /y "!ERROR_TMP!" "%ERROR_FILE%" >nul 2>&1
if exist "!ERROR_TMP!" (
    > "%ERROR_FILE%" echo %FAIL_CODE%
    >>"%ERROR_FILE%" echo %FAIL_MSG%
    del "!ERROR_TMP!" >nul 2>&1
)
set "STATUS_TMP=%STATUS_FILE%.!RANDOM!.tmp"
> "!STATUS_TMP!" echo FAILED^|%FAIL_CODE%^|%FAIL_MSG%
move /y "!STATUS_TMP!" "%STATUS_FILE%" >nul 2>&1
if exist "!STATUS_TMP!" (
    > "%STATUS_FILE%" echo FAILED^|%FAIL_CODE%^|%FAIL_MSG%
    del "!STATUS_TMP!" >nul 2>&1
)
ping -n 2 127.0.0.1 >nul
if exist "%ROOT%launcher\error_screen.ps1" start "" powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -File "%ROOT%launcher\error_screen.ps1" -RootPath "%ROOT_NOSLASH%" -ErrorFile "%ERROR_FILE%" -LogFile "%STARTUP_LOG%"
exit /b 0
