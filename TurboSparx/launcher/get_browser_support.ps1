param(
    [Parameter(Mandatory=$true)][string]$ProfilesFile,
    [ValidateSet('enabled','installed','native','firefox','selected')][string]$Mode = 'selected',
    [ValidateSet('brave','chrome','firefox','edge')][string]$Browser = 'brave'
)
$ErrorActionPreference = 'Stop'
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
    if (@('brave','chrome','firefox','edge') -contains $Preference) { return @($Preference) }
    if ($Preference -eq 'chromium') { return @() }
    $detected = Get-WindowsDefaultBrowser
    if ($detected -and (@('brave','chrome','firefox','edge') -contains $detected)) { return @($detected) }
    return @('edge')
}
try {
    $supported = @('edge')
    if ([System.IO.File]::Exists($ProfilesFile)) {
        try {
            $config = Get-Content -LiteralPath $ProfilesFile -Raw -ErrorAction Stop | ConvertFrom-Json
            if ($null -ne $config) {
                if ($null -ne $config.PSObject.Properties['preferred_browser']) {
                    $pref = ([string]$config.preferred_browser).Trim().ToLowerInvariant()
                    if (@('auto','brave','chrome','firefox','edge','chromium') -notcontains $pref) { $pref = 'auto' }
                    $supported = @(Get-EnabledForPreference $pref)
                } elseif ($null -ne $config.PSObject.Properties['browser_support']) {
                    $supported = @($config.browser_support | ForEach-Object { ([string]$_).ToLowerInvariant() } |
                        Where-Object { $_ -in @('brave','chrome','firefox','edge') } | Select-Object -Unique)
                }
            }
        } catch { }
    }
    $local = [Environment]::GetFolderPath('LocalApplicationData')
    $programFiles = [Environment]::GetFolderPath('ProgramFiles')
    $programFilesX86 = [Environment]::GetFolderPath('ProgramFilesX86')
    $paths = @{
        brave = @((Join-Path $local 'BraveSoftware\Brave-Browser\Application\brave.exe'),(Join-Path $programFiles 'BraveSoftware\Brave-Browser\Application\brave.exe'),(Join-Path $programFilesX86 'BraveSoftware\Brave-Browser\Application\brave.exe'))
        chrome = @((Join-Path $local 'Google\Chrome\Application\chrome.exe'),(Join-Path $programFiles 'Google\Chrome\Application\chrome.exe'),(Join-Path $programFilesX86 'Google\Chrome\Application\chrome.exe'))
        edge = @((Join-Path $programFilesX86 'Microsoft\Edge\Application\msedge.exe'),(Join-Path $programFiles 'Microsoft\Edge\Application\msedge.exe'),(Join-Path $local 'Microsoft\Edge\Application\msedge.exe'))
        firefox = @((Join-Path $programFiles 'Mozilla Firefox\firefox.exe'),(Join-Path $programFilesX86 'Mozilla Firefox\firefox.exe'),(Join-Path $local 'Programs\Mozilla Firefox\firefox.exe'))
    }
    $nativeFound = $false
    foreach ($candidate in $paths[$Browser]) { if ([System.IO.File]::Exists($candidate)) { $nativeFound = $true; break } }
    if (-not $nativeFound) {
        $exeNames = @{brave='brave.exe';chrome='chrome.exe';edge='msedge.exe';firefox='firefox.exe'}
        foreach ($hive in @('HKCU:','HKLM:')) {
            foreach ($view in @('SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\','SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\')) {
                try {
                    $key = Join-Path $hive ($view + $exeNames[$Browser])
                    $value = (Get-Item -LiteralPath $key -ErrorAction Stop).GetValue('')
                    if ($value -and [System.IO.File]::Exists([string]$value)) { $nativeFound = $true; break }
                } catch { }
            }
            if ($nativeFound) { break }
        }
    }
    if (-not $nativeFound) {
        $cmdNames = @{brave='brave.exe';chrome='chrome.exe';edge='msedge.exe';firefox='firefox.exe'}
        if (Get-Command $cmdNames[$Browser] -ErrorAction SilentlyContinue) { $nativeFound = $true }
    }
    if ($Mode -eq 'enabled' -or $Mode -eq 'firefox') {
        if ($supported -contains $Browser -and ($Mode -ne 'firefox' -or $Browser -eq 'firefox')) { '1' } else { '0' }
        exit 0
    }
    if ($Mode -eq 'installed') {
        if ($Browser -eq 'brave') { if ($nativeFound) { '1' } else { '0' }; exit 0 }
        if ($Browser -eq 'chrome' -or $Browser -eq 'edge') {
            # Playwright installs branded Chrome/Edge into their normal Windows
            # install locations; PLAYWRIGHT_BROWSERS_PATH does not relocate them.
            if ($nativeFound) { '1' } else { '0' }
            exit 0
        }
        $browserRoot = $env:PLAYWRIGHT_BROWSERS_PATH
        if ([string]::IsNullOrWhiteSpace($browserRoot)) { $browserRoot = Join-Path $env:LOCALAPPDATA 'ms-playwright' }
        $engineScript = Join-Path $PSScriptRoot 'check_engine.ps1'
        if ([System.IO.File]::Exists($engineScript)) {
            $result = & $engineScript -BrowserRoot $browserRoot -Engine 'firefox'
            if ([string]$result -eq '1') { '1'; exit 0 }
        }
        '0'; exit 0
    }
    if ($Mode -eq 'native') {
        foreach ($browserId in @('brave','chrome','firefox','edge')) {
            if ($supported -contains $browserId) {
                foreach ($candidate in $paths[$browserId]) { if ([System.IO.File]::Exists($candidate)) { '1'; exit 0 } }
            }
        }
        '0'; exit 0
    }
    if ($Mode -eq 'selected') { ($supported -join ','); exit 0 }
} catch { '0'; exit 0 }
