[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$StatusFile,
    [Parameter(Mandatory=$true)][string]$ControlFile,
    [Parameter(Mandatory=$true)][string]$RootPath
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try {
    $splash = Join-Path $PSScriptRoot 'startup_splash.ps1'
    if (-not [System.IO.File]::Exists($splash)) { throw "Startup splash is missing: $splash" }
    & $splash -StatusFile $StatusFile -ControlFile $ControlFile -RootPath $RootPath
    exit 0
} catch {
    try {
        $dir = [System.IO.Path]::GetDirectoryName($StatusFile)
        if ($dir) { [void][System.IO.Directory]::CreateDirectory($dir) }
        [System.IO.File]::WriteAllText($StatusFile, ('FAILED|' + ($_.Exception.Message -replace '[|\r\n]',' ')), [System.Text.Encoding]::UTF8)
    } catch { }
    exit 1
}
