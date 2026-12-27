[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$TargetDir,
    [string]$BaseUrl = 'https://raw.githubusercontent.com/x3studios/home/main/TurboSparx/icons',
    [switch]$CheckOnly
)

# Downloads the small set of local Lucide SVG icons, the TurboSparx bolt mark,
# the four full-colour AI provider marks (plus attribution) during setup so the ZIP only
# contains run.bat, image.png, README.md, launcher/ and app/. Existing files
# are reused on later launches only when their contents still validate; the
# provider marks must carry their full-colour artwork so older monochrome SVGs
# are replaced.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
try { [Net.ServicePointManager]::Expect100Continue = $false } catch { }

$files = @(
    'bolt.svg',
    'bolt-mask.svg',
    'book-open-check.svg',
    'bot.svg',
    'chart-no-axes-column-increasing.svg',
    'circle-check.svg',
    'external-link.svg',
    'folder-plus.svg',
    'key-round.svg',
    'layers-2.svg',
    'layout-dashboard.svg',
    'play.svg',
    'provider-claude.svg',
    'provider-deepseek.svg',
    'provider-gemini.svg',
    'provider-openai.svg',
    'search.svg',
    'settings-2.svg',
    'shield-check.svg',
    'sparkles.svg',
    'timer.svg',
    'triangle.svg',
    'users-round.svg',
    'wand-sparkles.svg',
    'LICENSE.txt',
    'README.txt'
)

function Test-IconContent([string]$Name, [string]$Text) {
    if ($Text.Length -lt 40 -or $Text.Length -gt 65536) { return $false }
    if ($Name.EndsWith('.svg')) {
        if (-not ($Text -match '^\s*<svg\b' -and $Text -match '</svg>\s*$')) { return $false }
        # Provider marks must be the full-colour artwork, not the older flat
        # monochrome SVGs that would render black in the picker.
        switch ($Name) {
            'bolt.svg' { return ($Text -match '#0b0b0d' -and $Text -match '#ffffff') }
            'provider-gemini.svg' { return ($Text -match '#EA4335' -and $Text -match '#4285F4' -and $Text -match '#34A853' -and $Text -match '#FBBC05' -and $Text -match 'gradient') }
            'provider-openai.svg' { return ($Text -match 'fill="#FFFFFF"') }
            'provider-deepseek.svg' { return ($Text -match '#4D6BFE' -and $Text -match 'gradient') }
            'provider-claude.svg' { return ($Text -match '#D97757') }
        }
    }
    return $true
}

function Test-IconFile([string]$Path, [string]$Name) {
    try {
        if (-not [System.IO.File]::Exists($Path)) { return $false }
        $text = [System.IO.File]::ReadAllText($Path)
        return (Test-IconContent $Name $text)
    } catch {
        return $false
    }
}

if ($CheckOnly) {
    $missing = New-Object 'System.Collections.Generic.List[string]'
    foreach ($name in $files) {
        if (-not (Test-IconFile (Join-Path $TargetDir $name) $name)) { $missing.Add($name) }
    }
    if ($missing.Count -gt 0) {
        Write-Output ("[icons] Missing or invalid: " + ($missing -join ', '))
        exit 1
    }
    Write-Output "[icons] All $($files.Count) interface icon files are ready."
    exit 0
}

[void][System.IO.Directory]::CreateDirectory($TargetDir)
$BaseUrl = $BaseUrl.TrimEnd('/')
$failed = New-Object 'System.Collections.Generic.List[string]'

foreach ($name in $files) {
    $destination = Join-Path $TargetDir $name
    if (Test-IconFile $destination $name) {
        Write-Output "[icons] $name already present."
        continue
    }

    $ok = $false
    for ($attempt = 1; $attempt -le 3 -and -not $ok; $attempt++) {
        $partial = $destination + '.part'
        $response = $null
        $stream = $null
        $memory = $null
        try {
            $uri = "$BaseUrl/$name"
            $request = [System.Net.HttpWebRequest]::Create($uri)
            $request.Method = 'GET'
            $request.UserAgent = 'TurboSparx-Setup/1.5.3'
            $request.Timeout = 15000
            $request.ReadWriteTimeout = 15000
            $response = [System.Net.HttpWebResponse]$request.GetResponse()
            if ([int]$response.StatusCode -ne 200) { throw "Unexpected HTTP status $([int]$response.StatusCode)." }
            $stream = $response.GetResponseStream()
            $memory = New-Object System.IO.MemoryStream
            $buffer = New-Object byte[] 8192
            $total = 0
            while (($count = $stream.Read($buffer, 0, $buffer.Length)) -gt 0) {
                $total += $count
                if ($total -gt 65536) { throw "File is larger than expected." }
                $memory.Write($buffer, 0, $count)
            }
            $bytes = $memory.ToArray()
            $text = [System.Text.Encoding]::UTF8.GetString($bytes)
            $valid = ($bytes.Length -ge 40 -and $bytes.Length -le 65536) -and (Test-IconContent $name $text)
            if (-not $valid) { throw "Response was not a valid $name file." }
            [System.IO.File]::WriteAllBytes($partial, $bytes)
            Move-Item -LiteralPath $partial -Destination $destination -Force
            Write-Output "[icons] Downloaded $name ($($bytes.Length) bytes)."
            $ok = $true
        } catch {
            Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue
            Write-Output "[icons] Attempt $attempt failed for ${name}: $($_.Exception.Message)"
            if ($attempt -lt 3) { Start-Sleep -Milliseconds (350 * $attempt) }
        } finally {
            if ($memory) { $memory.Dispose() }
            if ($stream) { $stream.Dispose() }
            if ($response) { $response.Dispose() }
        }
    }

    if (-not $ok) { $failed.Add($name) }
}

if ($failed.Count -gt 0) {
    throw ("Could not download TurboSparx interface icons: " + ($failed -join ', '))
}
Write-Output "[icons] All $($files.Count) interface icon files are ready."
exit 0
