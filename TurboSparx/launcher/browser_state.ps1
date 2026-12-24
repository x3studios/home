[CmdletBinding()]
param(
    [string]$ProfilesFile = '',
    [string]$BrowserRoot = ''
)
# Single-pass browser state probe used by run.bat.
# Emits KEY=VALUE lines so the launcher can avoid repeated PowerShell probes.
# Enabled browsers follow the single preferred_browser choice:
#   auto     -> the Windows default browser (Edge when unknown)
#   edge/chrome/firefox/brave -> that one browser
#   chromium -> none (the built-in Chromium backup is downloaded instead)
# Legacy stores with only browser_support are still honoured.
$ErrorActionPreference = 'SilentlyContinue'

$validBrowsers = @('brave','chrome','firefox','edge')
$validPreferences = @('auto','brave','chrome','firefox','edge','chromium')
$preferred = 'auto'
$hasPreference = $false
$enabled = @('edge')

function Get-WindowsDefaultBrowser {
    try {
        $key = 'HKCU:\Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https\UserChoice'
        $item = Get-Item -LiteralPath $key -ErrorAction Stop
        $progId = ([string]$item.GetValue('ProgId')).Trim().ToLowerInvariant()
    } catch { return '' }
    if ($progId -eq 'msedgehtm' -or $progId.StartsWith('msedge')) { return 'edge' }
    if ($progId -eq 'chromehtml' -or $progId.StartsWith('chrome')) { return 'chrome' }
    if ($progId -eq 'firefoxurl' -or $progId.StartsWith('firefoxurl')) { return 'firefox' }
    if ($progId -eq 'bravehtml' -or $progId.StartsWith('brave')) { return 'brave' }
    return ''
}

function Get-EnabledForPreference([string]$Preference) {
    if ($validBrowsers -contains $Preference) { return @($Preference) }
    if ($Preference -eq 'chromium') { return @() }
    $detected = Get-WindowsDefaultBrowser
    if ($detected -and ($validBrowsers -contains $detected)) { return @($detected) }
    return @('edge')
}

try {
    if (-not [string]::IsNullOrWhiteSpace($ProfilesFile) -and [System.IO.File]::Exists($ProfilesFile)) {
        try {
            $config = Get-Content -LiteralPath $ProfilesFile -Raw -ErrorAction Stop | ConvertFrom-Json
            if ($null -ne $config) {
                if ($null -ne $config.PSObject.Properties['preferred_browser']) {
                    $hasPreference = $true
                    $p = ([string]$config.preferred_browser).Trim().ToLowerInvariant()
                    if ($validPreferences -contains $p) { $preferred = $p } else { $preferred = 'auto' }
                    $enabled = @(Get-EnabledForPreference $preferred)
                } elseif ($null -ne $config.PSObject.Properties['browser_support']) {
                    $raw = @($config.browser_support)
                    $enabled = @($raw | ForEach-Object { ([string]$_).Trim().ToLowerInvariant() } |
                        Where-Object { $validBrowsers -contains $_ } | Select-Object -Unique)
                }
            }
        } catch { }
    }
} catch { }

function Find-NativeBrowser([string]$Id) {
    $exeName = switch ($Id) {
        'brave'  { 'brave.exe' }
        'chrome' { 'chrome.exe' }
        'edge'   { 'msedge.exe' }
        default  { 'firefox.exe' }
    }
    try {
        $local = [Environment]::GetFolderPath('LocalApplicationData')
        $pf = [Environment]::GetFolderPath('ProgramFiles')
        $pf86 = [Environment]::GetFolderPath('ProgramFilesX86')
        $candidates = switch ($Id) {
            'brave'  { @((Join-Path $local 'BraveSoftware\Brave-Browser\Application\brave.exe'),(Join-Path $pf 'BraveSoftware\Brave-Browser\Application\brave.exe'),(Join-Path $pf86 'BraveSoftware\Brave-Browser\Application\brave.exe')) }
            'chrome' { @((Join-Path $local 'Google\Chrome\Application\chrome.exe'),(Join-Path $pf 'Google\Chrome\Application\chrome.exe'),(Join-Path $pf86 'Google\Chrome\Application\chrome.exe')) }
            'edge'   { @((Join-Path $pf86 'Microsoft\Edge\Application\msedge.exe'),(Join-Path $pf 'Microsoft\Edge\Application\msedge.exe'),(Join-Path $local 'Microsoft\Edge\Application\msedge.exe')) }
            default  { @((Join-Path $pf 'Mozilla Firefox\firefox.exe'),(Join-Path $pf86 'Mozilla Firefox\firefox.exe'),(Join-Path $local 'Programs\Mozilla Firefox\firefox.exe')) }
        }
        foreach ($candidate in $candidates) {
            if ($candidate -and [System.IO.File]::Exists($candidate)) { return $true }
        }
        foreach ($hive in @('HKCU:','HKLM:')) {
            foreach ($view in @('SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\','SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\')) {
                try {
                    $keyPath = Join-Path $hive ($view + $exeName)
                    $value = (Get-Item -LiteralPath $keyPath -ErrorAction Stop).GetValue('')
                    if ($value -and [System.IO.File]::Exists([string]$value)) { return $true }
                } catch { }
            }
        }
        if (Get-Command $exeName -ErrorAction SilentlyContinue) { return $true }
    } catch { }
    return $false
}

function Test-Engine([string]$Engine) {
    try {
        if ([string]::IsNullOrWhiteSpace($BrowserRoot) -or -not [System.IO.Directory]::Exists($BrowserRoot)) { return $false }
        $folders = @(Get-ChildItem -LiteralPath $BrowserRoot -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name.StartsWith(($Engine + '-'), [System.StringComparison]::OrdinalIgnoreCase) })
        $exeName = if ($Engine -eq 'firefox') { 'firefox.exe' } else { 'chrome.exe' }
        foreach ($folder in $folders) {
            if ([System.IO.File]::Exists((Join-Path $folder.FullName 'INSTALLATION_COMPLETE'))) { return $true }
            $found = Get-ChildItem -LiteralPath $folder.FullName -Filter $exeName -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($found) { return $true }
        }
    } catch { }
    return $false
}

if ([string]::IsNullOrWhiteSpace($BrowserRoot)) {
    if ($env:PLAYWRIGHT_BROWSERS_PATH) {
        $BrowserRoot = [string]$env:PLAYWRIGHT_BROWSERS_PATH
    } else {
        $rootDir = Split-Path -Parent $PSScriptRoot
        $BrowserRoot = Join-Path $rootDir 'runtime\browsers'
    }
}

$native = @{
    brave  = (Find-NativeBrowser 'brave')
    chrome = (Find-NativeBrowser 'chrome')
    edge   = (Find-NativeBrowser 'edge')
}
# Firefox support uses Playwright's patched runtime, not a stock Firefox install.
$installedFirefox = Test-Engine 'firefox'
$chromium = Test-Engine 'chromium'

$enabledUsable = $false
foreach ($b in $enabled) {
    if ($b -eq 'brave' -and $native.brave) { $enabledUsable = $true }
    elseif ($b -eq 'chrome' -and $native.chrome) { $enabledUsable = $true }
    elseif ($b -eq 'edge' -and $native.edge) { $enabledUsable = $true }
    elseif ($b -eq 'firefox' -and $installedFirefox) { $enabledUsable = $true }
}

$needChromium = $false
if (-not $chromium) {
    if (-not $enabledUsable -or $preferred -eq 'chromium') { $needChromium = $true }
}
$usable = ($enabledUsable -or $chromium)

Write-Output ("PREFERRED=" + $preferred)
Write-Output ("ENABLED=" + (@($enabled) -join ','))
foreach ($valid in $validBrowsers) {
    Write-Output ("ENABLED_" + $valid.ToUpperInvariant() + "=" + $(if ($enabled -contains $valid) { '1' } else { '0' }))
}
Write-Output ("INSTALLED_BRAVE=" + $(if ($native.brave) { '1' } else { '0' }))
Write-Output ("INSTALLED_CHROME=" + $(if ($native.chrome) { '1' } else { '0' }))
Write-Output ("INSTALLED_FIREFOX=" + $(if ($installedFirefox) { '1' } else { '0' }))
Write-Output ("INSTALLED_EDGE=" + $(if ($native.edge) { '1' } else { '0' }))
Write-Output ("CHROMIUM=" + $(if ($chromium) { '1' } else { '0' }))
Write-Output ("USABLE=" + $(if ($usable) { '1' } else { '0' }))
Write-Output ("NEEDCHROMIUM=" + $(if ($needChromium) { '1' } else { '0' }))
exit 0
