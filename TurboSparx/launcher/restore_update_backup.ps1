param(
    [Parameter(Mandatory=$true)][string]$Root,
    [switch]$NoRelaunch
)
$ErrorActionPreference = 'SilentlyContinue'
$logFile = Join-Path $env:TEMP 'turbosparx_restore.log'

function Write-RestoreLog([string]$message) {
    try { Add-Content -LiteralPath $logFile -Value ("[{0}] {1}" -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $message) -Encoding UTF8 } catch {}
}
function Copy-Tree([string]$source, [string]$target) {
    if (-not (Test-Path -LiteralPath $source -PathType Container)) { return }
    if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force -ErrorAction SilentlyContinue }
    for ($i = 0; $i -lt 15; $i++) {
        try {
            Copy-Item -LiteralPath $source -Destination $target -Recurse -Force -ErrorAction Stop
            if (Test-Path -LiteralPath $target -PathType Container) { return }
        } catch { }
        Start-Sleep -Milliseconds 250
    }
    throw ("Could not restore " + $target)
}

$Root = [System.IO.Path]::GetFullPath($Root).TrimEnd('\')
$runtimeDir = Join-Path $Root 'runtime'
$backupDir = Join-Path $runtimeDir 'backup'
$pendingMarker = Join-Path $runtimeDir 'update_pending.json'
if (-not (Test-Path -LiteralPath $backupDir -PathType Container)) {
    Write-RestoreLog ("No update backup found under " + $Root)
    exit 1
}
try {
    foreach ($dirName in @('app', 'launcher')) {
        Copy-Tree (Join-Path $backupDir $dirName) (Join-Path $Root $dirName)
    }
    foreach ($fileName in @('README.md', 'image.png', 'run.bat')) {
        $saved = Join-Path $backupDir $fileName
        if (Test-Path -LiteralPath $saved -PathType Leaf) {
            Copy-Item -LiteralPath $saved -Destination (Join-Path $Root $fileName) -Force -ErrorAction Stop
        }
    }
    if (Test-Path -LiteralPath $pendingMarker) { Remove-Item -LiteralPath $pendingMarker -Force -ErrorAction SilentlyContinue }
    Write-RestoreLog ("Restored previous payload in " + $Root)
} catch {
    Write-RestoreLog ("Restore failed: " + $_.Exception.Message)
    exit 2
}

$launcher = Join-Path $Root 'run.bat'
if (-not $NoRelaunch -and (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    try {
        $command = 'set "TURBOSPARX_FOLDER_SKIP=1" && call "' + $launcher + '"'
        Start-Process -FilePath $env:ComSpec -ArgumentList ('/d /c ' + $command) -WorkingDirectory $env:TEMP -WindowStyle Hidden
        Write-RestoreLog ("Relaunched previous payload from " + $Root)
    } catch {
        Write-RestoreLog ("Failed to relaunch restored payload: " + $_.Exception.Message)
    }
}
exit 0
