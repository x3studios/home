param(
    [Parameter(Mandatory=$true)][string]$Root,
    [int]$WaitPid = 0,
    [string[]]$ShortcutRoot = @()
)
$ErrorActionPreference = 'SilentlyContinue'
$logFile = Join-Path $env:TEMP 'turbosparx_folder_rename.log'

function Write-FolderLog([string]$message) {
    try { Add-Content -LiteralPath $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8 } catch {}
}
function Replace-RootPath([string]$text, [string]$oldRoot, [string]$newRoot) {
    if (-not $text) { return $text }
    $pattern = [regex]::Escape($oldRoot)
    $replacement = $newRoot.Replace('$', '$$')
    return [regex]::Replace($text, $pattern, $replacement, [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
}
function Get-InstallVersion([string]$rootPath) {
    $botPath = Join-Path $rootPath 'app\turbosparx_bot.py'
    if (-not (Test-Path -LiteralPath $botPath -PathType Leaf)) { return '' }
    try {
        $text = [System.IO.File]::ReadAllText($botPath)
        $match = [regex]::Match($text, '(?m)^APP_VERSION\s*=\s*"([^"]+)"')
        if ($match.Success) {
            $value = ([string]$match.Groups[1].Value).Trim() -replace '^[vV]', ''
            if ($value -match '^\d+(\.\d+){1,3}$') { return $value }
        }
    } catch { }
    return ''
}
function Get-RenameTarget([string]$currentRoot, [string]$version) {
    if (-not $version) { return '' }
    $leaf = Split-Path -Leaf $currentRoot
    $match = [regex]::Match($leaf, '^(?i)(TurboSparx-)(v?)(\d+(?:\.\d+){1,3})$')
    if (-not $match.Success) { return '' }
    $newLeaf = $match.Groups[1].Value + $match.Groups[2].Value + $version
    if ($newLeaf -ieq $leaf) { return '' }
    $parent = Split-Path -Parent $currentRoot
    if (-not $parent) { return '' }
    return (Join-Path $parent $newLeaf)
}
function Update-ShortcutFiles([string]$oldRoot, [string]$newRoot, [string[]]$roots) {
    $seen = @{}
    $dirs = New-Object System.Collections.Generic.List[string]
    foreach ($dir in @($roots)) {
        if (-not $dir) { continue }
        try { $clean = [System.IO.Path]::GetFullPath([string]$dir).TrimEnd('\') } catch { continue }
        if (-not (Test-Path -LiteralPath $clean -PathType Container)) { continue }
        $key = $clean.ToLowerInvariant()
        if ($seen.ContainsKey($key)) { continue }
        $seen[$key] = $true
        $dirs.Add($clean)
    }
    if ($dirs.Count -eq 0) { return }
    $shell = $null
    try { $shell = New-Object -ComObject WScript.Shell } catch { return }
    $updated = 0
    foreach ($dir in $dirs) {
        $links = @(Get-ChildItem -LiteralPath $dir -Recurse -File -Force -Filter '*.lnk' -ErrorAction SilentlyContinue)
        foreach ($link in $links) {
            try {
                $shortcut = $shell.CreateShortcut($link.FullName)
                $changed = $false
                $targetPath = [string]$shortcut.TargetPath
                $replaced = Replace-RootPath $targetPath $oldRoot $newRoot
                if ($replaced -ne $targetPath) { $shortcut.TargetPath = $replaced; $changed = $true }
                $arguments = [string]$shortcut.Arguments
                $replaced = Replace-RootPath $arguments $oldRoot $newRoot
                if ($replaced -ne $arguments) { $shortcut.Arguments = $replaced; $changed = $true }
                $workingDir = [string]$shortcut.WorkingDirectory
                $replaced = Replace-RootPath $workingDir $oldRoot $newRoot
                if ($replaced -ne $workingDir) { $shortcut.WorkingDirectory = $replaced; $changed = $true }
                $iconLocation = [string]$shortcut.IconLocation
                $replaced = Replace-RootPath $iconLocation $oldRoot $newRoot
                if ($replaced -ne $iconLocation) { $shortcut.IconLocation = $replaced; $changed = $true }
                if ($changed) { $shortcut.Save(); $updated++ }
            } catch { }
        }
    }
    if ($updated -gt 0) { Write-FolderLog ("updated shortcuts: " + $updated) }
}
function Get-ShortcutRoots([string[]]$customRoots) {
    if ($customRoots -and $customRoots.Count -gt 0) { return @($customRoots) }
    $list = New-Object System.Collections.Generic.List[string]
    foreach ($id in @('Desktop', 'Programs', 'Startup', 'CommonDesktopDirectory', 'CommonPrograms', 'CommonStartup')) {
        try {
            $path = [Environment]::GetFolderPath($id)
            if ($path) { $list.Add($path) }
        } catch { }
    }
    if ($env:USERPROFILE) { $list.Add((Join-Path $env:USERPROFILE 'Desktop')) }
    if ($env:PUBLIC) {
        $list.Add((Join-Path $env:PUBLIC 'Desktop'))
        $list.Add((Join-Path $env:PUBLIC 'Start Menu\Programs'))
        $list.Add((Join-Path $env:PUBLIC 'Start Menu\Startup'))
    }
    if ($env:APPDATA) {
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Startup'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch'))
        $list.Add((Join-Path $env:APPDATA 'Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar'))
    }
    if ($env:ProgramData) {
        $list.Add((Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Programs'))
        $list.Add((Join-Path $env:ProgramData 'Microsoft\Windows\Start Menu\Startup'))
    }
    return $list.ToArray()
}
function Update-VenvConfig([string]$newRoot, [string]$oldRoot) {
    foreach ($relative in @(
        'runtime\venv\pyvenv.cfg',
        'runtime\venv\Scripts\activate',
        'runtime\venv\Scripts\activate.bat',
        'runtime\venv\Scripts\Activate.ps1',
        'runtime\venv\Scripts\deactivate.bat'
    )) {
        $target = Join-Path $newRoot $relative
        if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { continue }
        try {
            $text = [System.IO.File]::ReadAllText($target)
            $updated = Replace-RootPath $text $oldRoot $newRoot
            if ($updated -ne $text) { [System.IO.File]::WriteAllText($target, $updated) }
        } catch { }
    }
}

$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')

if ($WaitPid -le 0) {
    $target = Get-RenameTarget $Root (Get-InstallVersion $Root)
    if (-not $target) { exit 0 }
    if (Test-Path -LiteralPath $target) {
        Write-FolderLog ("rename skipped; target exists: " + $target)
        exit 0
    }
    $parentPid = 0
    try {
        $self = Get-CimInstance Win32_Process -Filter ("ProcessId=" + $PID) -ErrorAction Stop
        if ($self) { $parentPid = [int]$self.ParentProcessId }
    } catch { }
    if ($parentPid -le 0) { exit 0 }
    $tempScript = Join-Path $env:TEMP ("turbosparx_folder_rename_" + $PID + ".ps1")
    try {
        Copy-Item -LiteralPath $PSCommandPath -Destination $tempScript -Force -ErrorAction Stop
        Start-Process -FilePath 'powershell.exe' -ArgumentList @(
            '-NoLogo', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-WindowStyle', 'Hidden',
            '-File', ('"' + $tempScript + '"'), '-Root', ('"' + $Root + '"'), '-WaitPid', ([string]$parentPid)
        ) -WindowStyle Hidden -ErrorAction Stop | Out-Null
        Write-FolderLog ("handed off folder rename to " + $target)
        exit 42
    } catch {
        Write-FolderLog ("handoff failed: " + $_.Exception.Message)
        exit 0
    }
}

# Detached helper: wait briefly for the old run.bat shell to exit, then rename
# the install folder, refresh shortcuts/venv paths and relaunch from the new path.
$waitDeadline = (Get-Date).AddSeconds(5)
while ((Get-Date) -lt $waitDeadline) {
    if (-not (Get-Process -Id $WaitPid -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Milliseconds 150
}
Start-Sleep -Milliseconds 500

$oldRoot = $Root
$target = Get-RenameTarget $Root (Get-InstallVersion $Root)
$finalRoot = $Root
if ($target -and -not (Test-Path -LiteralPath $target)) {
    for ($i = 0; $i -lt 20; $i++) {
        try {
            Move-Item -LiteralPath $Root -Destination $target -ErrorAction Stop
            if ((Test-Path -LiteralPath $target -PathType Container) -and (-not (Test-Path -LiteralPath $Root))) {
                $finalRoot = $target
                Write-FolderLog ("renamed install folder to " + $target)
                break
            }
        } catch { }
        Start-Sleep -Milliseconds 300
    }
    if ($finalRoot -eq $oldRoot) {
        Write-FolderLog ("install folder rename failed: " + $oldRoot + " -> " + $target)
    }
} elseif ($target) {
    Write-FolderLog ("install folder rename skipped; target exists: " + $target)
}
if ($finalRoot -ne $oldRoot) {
    Update-ShortcutFiles $oldRoot $finalRoot (Get-ShortcutRoots $ShortcutRoot)
    Update-VenvConfig $finalRoot $oldRoot
}

$launcher = Join-Path $finalRoot 'run.bat'
if (Test-Path -LiteralPath $launcher -PathType Leaf) {
    try {
        Start-Sleep -Milliseconds 400
        $command = 'set "TURBOSPARX_FOLDER_SKIP=1" && call "' + $launcher + '"'
        Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c ' + $command) -WorkingDirectory $env:TEMP -WindowStyle Hidden
        Write-FolderLog ("relaunched run.bat from " + $finalRoot)
    } catch {
        Write-FolderLog ("failed to relaunch run.bat: " + $_.Exception.Message)
    }
}
if ((Split-Path -Leaf $PSCommandPath) -like 'turbosparx_folder_rename_*.ps1') {
    try { Remove-Item -LiteralPath $PSCommandPath -Force -ErrorAction SilentlyContinue } catch { }
}
exit 0
