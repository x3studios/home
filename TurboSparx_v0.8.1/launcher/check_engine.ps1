param(
    [Parameter(Mandatory=$true)][string]$BrowserRoot,
    [ValidateSet('chromium','firefox')][string]$Engine
)
$ErrorActionPreference = 'SilentlyContinue'
try {
    if (-not [System.IO.Directory]::Exists($BrowserRoot)) { '0'; exit 0 }
    $folders = @(Get-ChildItem -LiteralPath $BrowserRoot -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name.StartsWith(($Engine + '-'), [System.StringComparison]::OrdinalIgnoreCase) })
    $exeName = if ($Engine -eq 'firefox') { 'firefox.exe' } else { 'chrome.exe' }
    foreach ($folder in $folders) {
        if ([System.IO.File]::Exists((Join-Path $folder.FullName 'INSTALLATION_COMPLETE'))) { '1'; exit 0 }
        $foundExe = Get-ChildItem -LiteralPath $folder.FullName -Filter $exeName -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($foundExe) { '1'; exit 0 }
    }
    '0'
} catch { '0' }
