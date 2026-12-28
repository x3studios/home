"""Detached post-exit maintenance helper (PowerShell) for cache clearing and uninstall."""

_POST_EXIT_MAINTENANCE_SCRIPT = r"""param(
    [Parameter(Mandatory=$true)][ValidateSet('clear-cache','uninstall')][string]$Action,
    [Parameter(Mandatory=$true)][int]$WaitPid,
    [Parameter(Mandatory=$true)][string]$Root
)
$ErrorActionPreference = 'SilentlyContinue'
$logFile = Join-Path $env:TEMP 'turbosparx_maintenance.log'
$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
$rootPrefix = $Root + '\'
function Write-MaintLog([string]$message) {
    try { Add-Content -LiteralPath $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8 } catch {}
}
function Wait-TurboSparxExit {
    $deadline = (Get-Date).AddSeconds(60)
    while ((Get-Date) -lt $deadline) {
        if (-not (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { return }
        Start-Sleep -Milliseconds 250
    }
    Write-MaintLog ("TurboSparx process {0} did not exit in time; stopping it." -f $WaitPid)
    try { Stop-Process -Id $WaitPid -Force -ErrorAction SilentlyContinue } catch { }
    Start-Sleep -Milliseconds 800
}
function Stop-RootProcesses {
    # Close anything still tied to this install: the command window that
    # launched it, a leftover Playwright driver, or a browser using the
    # workspace profile. Only processes whose path/command line names the
    # install folder are touched, and this helper never targets itself.
    for ($round = 0; $round -lt 5; $round++) {
        $found = $false
        try {
            $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
                if (-not $_ -or $_.ProcessId -eq $PID) { return $false }
                if ($_.Name -match '^(explorer|winlogon|csrss|wininit|services|lsass|smss|System|Idle|dwm|sihost|taskhostw|fontdrvhost)\.exe$') { return $false }
                $exe = [string]$_.ExecutablePath
                $cmd = [string]$_.CommandLine
                if ($exe -and $exe.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
                if ($cmd -and $cmd.IndexOf($Root, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -and $cmd.IndexOf('turbosparx_maintenance', [System.StringComparison]::OrdinalIgnoreCase) -lt 0) { return $true }
                return $false
            }
            foreach ($proc in @($procs)) {
                $found = $true
                try {
                    Write-MaintLog ("Stopping leftover process {0} ({1})." -f $proc.Name, $proc.ProcessId)
                    # Kill the whole child tree (worker cmd -> python -> browser
                    # or Playwright driver) so no grandchild keeps the folder open.
                    & "$env:SystemRoot\System32\taskkill.exe" /PID $proc.ProcessId /T /F 2>$null | Out-Null
                    if (Get-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue) {
                        Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
                    }
                } catch { }
            }
        } catch { }
        Start-Sleep -Milliseconds 450
        if (-not $found) { return }
    }
}
function Clear-TreeAttributes([string]$target) {
    try {
        if (Test-Path -LiteralPath $target -PathType Leaf) {
            $item = Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
            if ($item) { $item.Attributes = 'Normal' }
            return
        }
        Get-ChildItem -LiteralPath $target -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
            try { $_.Attributes = 'Normal' } catch { }
        }
    } catch { }
}
function Remove-TreeWithRetry([string]$target) {
    if (-not (Test-Path -LiteralPath $target)) { return $true }
    for ($i = 0; $i -lt 90; $i++) {
        try {
            Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction Stop
            if (-not (Test-Path -LiteralPath $target)) { return $true }
        } catch { }
        if (($i % 6) -eq 0) {
            Stop-RootProcesses
            Clear-TreeAttributes $target
        }
        if (($i % 10) -eq 9) {
            # A second removal engine sometimes succeeds where the provider
            # still has a stale directory handle open.
            & $env:ComSpec /d /c ('rmdir /s /q "' + $target + '" >nul 2>&1') | Out-Null
            if (-not (Test-Path -LiteralPath $target)) { return $true }
        }
        Start-Sleep -Milliseconds 500
    }
    return (-not (Test-Path -LiteralPath $target))
}

Wait-TurboSparxExit
# The worker command window can outlive Python by a moment. Give it a beat,
# then close anything still holding the install folder before deleting.
Start-Sleep -Milliseconds 900
Stop-RootProcesses
Write-MaintLog ("action={0} pid={1} root={2}" -f $Action, $WaitPid, $Root)

if ($Action -eq 'clear-cache') {
    $runtime = Join-Path $Root 'runtime'
    $cacheFile = Join-Path $Root 'response_cache.json'
    $okCache = Remove-TreeWithRetry $cacheFile
    $okRuntime = Remove-TreeWithRetry $runtime
    Write-MaintLog ("clear-cache runtimeRemoved={0} cacheRemoved={1}" -f $okRuntime, $okCache)
    $launcher = Join-Path $Root 'run.bat'
    if ($okRuntime -and $okCache -and (Test-Path -LiteralPath $launcher)) {
        Start-Sleep -Milliseconds 500
        try {
            Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c call "' + $launcher + '"') -WorkingDirectory $env:TEMP -WindowStyle Hidden
            Write-MaintLog 'Reloaded run.bat'
        } catch { Write-MaintLog ("Failed to reload run.bat: " + $_.Exception.Message) }
    } elseif (-not $okRuntime -or -not $okCache) {
        Write-MaintLog 'Clear-cache incomplete: some downloaded files could not be removed, so run.bat was not restarted.'
    } else {
        Write-MaintLog 'Clear-cache skipped relaunch: run.bat was not found.'
    }
} elseif ($Action -eq 'uninstall') {
    $marker = Join-Path $Root 'app\turbosparx_bot.py'
    $launcher = Join-Path $Root 'run.bat'
    if ($Root.Length -lt 8 -or $Root -match '^[A-Za-z]:\\?$' -or (-not (Test-Path -LiteralPath $marker)) -or (-not (Test-Path -LiteralPath $launcher))) {
        Write-MaintLog 'Uninstall refused: folder guard did not match.'
    } else {
        $ok = Remove-TreeWithRetry $Root
        if (-not $ok) {
            Stop-RootProcesses
            $ok = Remove-TreeWithRetry $Root
        }
        Write-MaintLog ("uninstall removed={0}" -f $ok)
    }
}
try { Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue } catch {}
"""

_POSIX_POST_EXIT_MAINTENANCE_SCRIPT = r"""#!/bin/sh
action="$1"
wait_pid="$2"
root="$3"
log="${TMPDIR:-/tmp}/turbosparx_maintenance.log"
say() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S' 2>/dev/null || true)" "$1" >> "$log" 2>/dev/null || true; }
i=0
while kill -0 "$wait_pid" 2>/dev/null && [ "$i" -lt 60 ]; do
  sleep 1
  i=$((i + 1))
done
if kill -0 "$wait_pid" 2>/dev/null; then
  kill -9 "$wait_pid" 2>/dev/null || true
  sleep 1
fi
sleep 1
say "action=$action pid=$wait_pid root=$root"
case "$action" in
  clear-cache)
    rm -rf "$root/runtime" "$root/response_cache.json"
    if [ -f "$root/launcher/unix/start.sh" ]; then
      (cd "$root" && nohup /bin/bash "$root/launcher/unix/start.sh" >/dev/null 2>&1 &)
      say "clear-cache complete; relaunched TurboSparx"
    else
      say "clear-cache complete; launcher missing"
    fi
    ;;
  uninstall)
    if [ "${#root}" -ge 8 ] && [ -f "$root/app/turbosparx_bot.py" ] && [ -f "$root/launcher/unix/start.sh" ]; then
      cd /
      rm -rf "$root"
      rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/applications/turbosparx.desktop" "$HOME/Desktop/turbosparx.desktop" "$HOME/Desktop/TurboSparx.desktop" "$HOME/Desktop/TurboSparx.command"
      rm -rf "$HOME/Applications/TurboSparx.app"
      say "uninstall removed $root"
    else
      say "uninstall refused: folder guard did not match"
    fi
    ;;
esac
rm -f "$0"
"""
