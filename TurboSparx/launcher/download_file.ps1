[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][ValidateSet('python','pip','brave')][string]$Kind,
    [Parameter(Mandatory=$true)][string]$StatusFile,
    [int]$BasePercent = 0,
    [int]$ProgressSpan = 0
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch { }
try { [Net.ServicePointManager]::Expect100Continue = $false } catch { }
[Net.ServicePointManager]::DefaultConnectionLimit = 8

$runtime = [string]$env:RUNTIME
if ([string]::IsNullOrWhiteSpace($runtime)) { throw 'RUNTIME environment variable is missing.' }
$bitsDisplayName = 'TurboSparx setup [' + $runtime + ']'
[void][System.IO.Directory]::CreateDirectory($runtime)

switch ($Kind) {
    'python' {
        $uri = 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-amd64.exe'
        $destination = Join-Path $runtime 'python-installer.exe'
        $description = 'python-3.13.17-amd64.exe'
    }
    'pip' {
        # Immutable, commit-pinned get-pip.py (pip 26.3.1). The download is
        # verified against its SHA-256 in Test-DownloadedFile before execution.
        $uri = 'https://raw.githubusercontent.com/pypa/get-pip/3897b07008457fda1295d51757966f9190d612b1/public/get-pip.py'
        $destination = Join-Path $runtime 'get-pip.py'
        $description = 'get-pip.py'
    }
    'brave' {
        $uri = 'https://github.com/brave/brave-browser/releases/latest/download/BraveBrowserStandaloneSilentSetup.exe'
        $destination = Join-Path $runtime 'BraveBrowserStandaloneSilentSetup.exe'
        $description = 'BraveBrowserStandaloneSilentSetup.exe'
    }
}

$partial = $destination + '.part'
$staged = $destination -replace '\.exe$','.verify.exe'
Remove-Item -LiteralPath $destination,$staged -Force -ErrorAction SilentlyContinue

# Progress model: every status update carries a real numeric 0-100 value for
# both overall and current-item progress. When the network tool cannot report
# exact bytes yet (HEAD, connect, retries, BITS) a time-based synthetic value
# keeps moving smoothly and is replaced by real byte percentages as soon as
# they are known.
$script:dlBase = [Math]::Max(0, [Math]::Min(99, $BasePercent))
$script:dlSpan = [Math]::Max(0, [Math]::Min(99 - $script:dlBase, $ProgressSpan))
$script:dlOverall = [double]$script:dlBase
$script:dlRealPct = -1.0
$script:dlExpected = 10.0
$script:dlPhaseClock = [System.Diagnostics.Stopwatch]::StartNew()
$script:dlPhaseName = ''

function Set-DownloadPhase([string]$Name, [double]$ExpectedSeconds) {
    $script:dlPhaseName = $Name
    if ($ExpectedSeconds -lt 2.0) { $ExpectedSeconds = 2.0 }
    if ($ExpectedSeconds -gt 240.0) { $ExpectedSeconds = 240.0 }
    $script:dlExpected = $ExpectedSeconds
    $script:dlRealPct = -1.0
    $script:dlPhaseClock = [System.Diagnostics.Stopwatch]::StartNew()
}

function Write-DownloadStatus([int]$ItemPercent, [long]$Received, [long]$Total, [string]$Name) {
    $pct = 0
    if ($ItemPercent -ge 100) {
        $pct = 100
    } else {
        $elapsed = $script:dlPhaseClock.Elapsed.TotalSeconds
        $synthetic = 100.0 * (1.0 - [Math]::Exp(-($elapsed / $script:dlExpected)))
        if ($synthetic -gt 96.0) { $synthetic = 96.0 }
        $real = if ($ItemPercent -ge 0) { [double]$ItemPercent } else { -1.0 }
        $value = [Math]::Max($synthetic, $real)
        $value = [Math]::Max(0.0, [Math]::Min(97.0, $value))
        $pct = [int][Math]::Floor($value)
    }
    $overallCalc = [double]$script:dlBase + ($script:dlSpan * $pct / 100.0)
    if ($pct -ge 100) {
        $overallCalc = [double]($script:dlBase + $script:dlSpan)
    } elseif ($overallCalc -gt 99.0) {
        $overallCalc = 99.0
    }
    if ($overallCalc -gt $script:dlOverall) { $script:dlOverall = $overallCalc }
    $overall = [int][Math]::Floor($script:dlOverall)
    $overall = [Math]::Max(0, [Math]::Min(100, $overall))
    $pct = [Math]::Max(0, [Math]::Min(100, $pct))
    $safeName = ([string]$Name -replace '[|\r\n]', ' ').Trim()
    $line = 'DL|{0}|{1}|{2}|{3}|{4}' -f $overall,$pct,$Received,$Total,$safeName
    try {
        $directory = [System.IO.Path]::GetDirectoryName($StatusFile)
        if ($directory -and -not [System.IO.Directory]::Exists($directory)) { [void][System.IO.Directory]::CreateDirectory($directory) }
        $temporary = $StatusFile + '.' + $PID + '.download.tmp'
        [System.IO.File]::WriteAllText($temporary, $line, [System.Text.Encoding]::UTF8)
        for ($retry = 0; $retry -lt 3; $retry++) {
            try {
                Move-Item -LiteralPath $temporary -Destination $StatusFile -Force -ErrorAction Stop
                break
            } catch {
                if ($retry -lt 2) { Start-Sleep -Milliseconds 30 }
            }
        }
        if ([System.IO.File]::Exists($temporary)) { Remove-Item -LiteralPath $temporary -Force -ErrorAction SilentlyContinue }
    } catch { }
}

function Get-RemoteContentLength {
    $request = $null
    $response = $null
    try {
        $request = [System.Net.HttpWebRequest]::Create($uri)
        $request.Method = 'HEAD'
        $request.AllowAutoRedirect = $true
        $request.MaximumAutomaticRedirections = 10
        $request.UserAgent = 'TurboSparx-Setup/3.1'
        $request.Timeout = 10000
        $request.ReadWriteTimeout = 10000
        $request.KeepAlive = $false
        try {
            $proxy = [System.Net.WebRequest]::DefaultWebProxy
            if ($proxy) {
                $proxy.Credentials = [System.Net.CredentialCache]::DefaultCredentials
                $request.Proxy = $proxy
            }
        } catch { }
        $response = [System.Net.HttpWebResponse]$request.GetResponse()
        if ($response.ContentLength -gt 0) { return [long]$response.ContentLength }
    } catch {
        [Console]::Out.WriteLine(("[download] HEAD size check unavailable; will use GET response metadata: " + $_.Exception.Message))
    } finally {
        if ($response) { try { $response.Dispose() } catch { } }
    }
    return 0L
}

Set-DownloadPhase ("$description - checking file size") 6
Write-DownloadStatus -ItemPercent -1 -Received 0 -Total 0 -Name ("$description - checking file size")
$knownRemoteLength = Get-RemoteContentLength

function Get-Sha256Hex([string]$Path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $hashStream = $null
    try {
        $hashStream = [System.IO.File]::OpenRead($Path)
        $hashBytes = $sha.ComputeHash($hashStream)
        return ([System.BitConverter]::ToString($hashBytes) -replace '-', '').ToLowerInvariant()
    } finally {
        if ($hashStream) { $hashStream.Dispose() }
        $sha.Dispose()
    }
}

function Test-DownloadedFile([string]$Path) {
    $file = Get-Item -LiteralPath $Path -ErrorAction Stop
    if ($file.Length -lt 1024) { throw "Downloaded file is too small ($($file.Length) bytes)." }
    if ($Kind -eq 'pip') {
        $expectedHash = '5e94c07a6edd97b0253953e677990add4f01a9ae5a56ee3ff00fbfa17156985f'
        # Hash with .NET directly so verification never depends on module autoloading.
        $actualHash = Get-Sha256Hex $Path
        if ($actualHash -ne $expectedHash) { throw "get-pip.py SHA-256 mismatch (received $actualHash)." }
        $text = [System.IO.File]::ReadAllText($Path)
        if ($text.Length -lt 1000 -or $text -notmatch 'pip') { throw 'Downloaded pip bootstrap is not a valid Python script.' }
        return
    }
    if ($Kind -eq 'python') {
        $expectedSigner = 'Python Software Foundation'
        $expectedHash = '5da012101ba2e17113a9a1cd901e9ce1441086f2b7ecb5de06ec94163899a190'
        # Hash with .NET directly so verification never depends on module autoloading.
        $actualHash = Get-Sha256Hex $Path
        if ($actualHash -ne $expectedHash) { throw "Python installer SHA-256 mismatch (received $actualHash)." }
    } else {
        $expectedSigner = 'Brave Software'
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $Path
    $subject = [string]$signature.SignerCertificate.Subject
    if ($signature.Status -ne 'Valid' -or $subject -notmatch [regex]::Escape($expectedSigner)) {
        throw "Authenticode check failed (status=$($signature.Status), signer='$subject')."
    }
}

function Invoke-HttpDownload([int]$Attempt) {
    $request = $null
    $response = $null
    $inputStream = $null
    $outputStream = $null
    try {
        $offset = 0L
        if ([System.IO.File]::Exists($partial)) { $offset = (Get-Item -LiteralPath $partial).Length }
        $request = [System.Net.HttpWebRequest]::Create($uri)
        $request.Method = 'GET'
        $request.AllowAutoRedirect = $true
        $request.MaximumAutomaticRedirections = 10
        $request.UserAgent = 'TurboSparx-Setup/3.1'
        $request.Accept = '*/*'
        $request.KeepAlive = $false
        $request.Timeout = 45000
        $request.ReadWriteTimeout = 45000
        $request.AutomaticDecompression = [System.Net.DecompressionMethods]::None
        try {
            $proxy = [System.Net.WebRequest]::DefaultWebProxy
            if ($proxy) {
                $proxy.Credentials = [System.Net.CredentialCache]::DefaultCredentials
                $request.Proxy = $proxy
            }
        } catch { }
        if ($offset -gt 0) { $request.AddRange($offset) }

        Set-DownloadPhase ("$description - connecting (attempt $Attempt/4)") 10
        $initialPercent = -1
        if ($knownRemoteLength -gt 0) {
            $initialPercent = [Math]::Max(0,[Math]::Min(99,[int][Math]::Floor(($offset * 100.0) / $knownRemoteLength)))
        }
        Write-DownloadStatus -ItemPercent $initialPercent -Received $offset -Total $knownRemoteLength -Name ("$description - connecting (attempt $Attempt/4)")
        try {
            $response = [System.Net.HttpWebResponse]$request.GetResponse()
        } catch [System.Net.WebException] {
            if ($offset -gt 0 -and $_.Exception.Response -and [int]$_.Exception.Response.StatusCode -eq 416) {
                Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue
                throw 'The server rejected the resume offset; the partial file was reset and will be retried from the beginning.'
            }
            throw
        }

        $statusCode = [int]$response.StatusCode
        $append = ($offset -gt 0 -and $statusCode -eq 206)
        if (-not $append) { $offset = 0L }

        $total = 0L
        $contentRange = [string]$response.Headers['Content-Range']
        if ($contentRange -match '/(\d+)$') {
            $total = [long]$Matches[1]
        } elseif ($response.ContentLength -gt 0) {
            $total = [long]$response.ContentLength + $offset
        } elseif ($knownRemoteLength -gt 0) {
            $total = [long]$knownRemoteLength
        }

        $inputStream = $response.GetResponseStream()
        if ($append) {
            $outputStream = [System.IO.FileStream]::new($partial,[System.IO.FileMode]::Append,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        } else {
            $outputStream = [System.IO.FileStream]::new($partial,[System.IO.FileMode]::Create,[System.IO.FileAccess]::Write,[System.IO.FileShare]::Read)
        }

        $received = $offset
        $buffer = New-Object byte[] (256 * 1024)
        # Estimate remaining transfer time so the synthetic percentage moves at a
        # realistic pace; real byte percentages override it on every update.
        $expectedSeconds = 30.0
        if ($total -gt 0) {
            $remaining = [Math]::Max(1.0, [double]($total - $offset))
            $expectedSeconds = [Math]::Max(4.0, [Math]::Min(180.0, ($remaining / 2097152.0)))
        }
        Set-DownloadPhase $description $expectedSeconds
        if ($offset -gt 0 -and $total -gt 0) {
            Write-DownloadStatus -ItemPercent ([int][Math]::Floor(($offset * 100.0) / $total)) -Received $received -Total $total -Name $description
        } else {
            Write-DownloadStatus -ItemPercent -1 -Received $received -Total $total -Name $description
        }
        $clock = [System.Diagnostics.Stopwatch]::StartNew()
        $lastPublish = -1000.0
        while ($true) {
            $read = $inputStream.Read($buffer,0,$buffer.Length)
            if ($read -le 0) { break }
            $outputStream.Write($buffer,0,$read)
            $received += $read
            if ($clock.Elapsed.TotalMilliseconds - $lastPublish -ge 150) {
                $itemPercent = -1
                if ($total -gt 0) { $itemPercent = [Math]::Max(0,[Math]::Min(99,[int][Math]::Floor(($received * 100.0) / $total))) }
                Write-DownloadStatus -ItemPercent $itemPercent -Received $received -Total $total -Name $description
                $lastPublish = $clock.Elapsed.TotalMilliseconds
            }
        }
        $outputStream.Flush()
        $outputStream.Dispose(); $outputStream = $null
        $inputStream.Dispose(); $inputStream = $null
        $response.Dispose(); $response = $null

        if (-not [System.IO.File]::Exists($partial)) { throw 'The server completed the request without creating a file.' }
        if ($total -gt 0 -and $received -lt $total) { throw "The connection ended early ($received of $total bytes)." }
        if ($total -gt 0 -and $received -gt $total) { throw "The response exceeded its announced size ($received of $total bytes)." }
        if ($total -le 0) { $total = $received }
        return [pscustomobject]@{ Received=[long]$received; Total=[long]$total }
    } finally {
        if ($outputStream) { try { $outputStream.Dispose() } catch { } }
        if ($inputStream) { try { $inputStream.Dispose() } catch { } }
        if ($response) { try { $response.Dispose() } catch { } }
    }
}

function Invoke-BitsFallback {
    if (-not (Get-Command 'Start-BitsTransfer' -ErrorAction SilentlyContinue)) {
        throw 'Windows Background Intelligent Transfer Service (BITS) is unavailable.'
    }
    Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue
    Set-DownloadPhase ("$description - Windows background transfer") 45
    Write-DownloadStatus -ItemPercent -1 -Received 0 -Total 0 -Name ("$description - switching to Windows background transfer")
    $job = Start-BitsTransfer -Source $uri -Destination $partial -Asynchronous -DisplayName $bitsDisplayName -Priority Foreground -RetryInterval 60 -RetryTimeout 900 -ErrorAction Stop
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        while ($true) {
            $current = Get-BitsTransfer -JobId $job.JobId -ErrorAction SilentlyContinue
            if (-not $current) { throw 'Windows BITS lost the download job.' }
            $received = [long]$current.BytesTransferred
            $total = [long]$current.BytesTotal
            $itemPercent = -1
            if ($total -gt 0) { $itemPercent = [Math]::Max(0,[Math]::Min(99,[int][Math]::Floor(($received * 100.0) / $total))) }
            $currentPhase = ("$description - Windows background transfer")
            if ($currentPhase -ne $script:dlPhaseName) { Set-DownloadPhase $currentPhase 45 }
            Write-DownloadStatus -ItemPercent $itemPercent -Received $received -Total $total -Name $currentPhase
            if ($current.JobState -eq 'Transferred') {
                [void](Complete-BitsTransfer -BitsJob $current -ErrorAction Stop)
                break
            }
            if ($current.JobState -eq 'Error') {
                throw "BITS reported an error: $([string]$current.ErrorDescription)"
            }
            if ($timer.Elapsed.TotalSeconds -gt 1800) { throw 'BITS download exceeded the 30-minute limit.' }
            Start-Sleep -Milliseconds 350
        }
    } catch {
        try {
            $failedJob = Get-BitsTransfer -JobId $job.JobId -ErrorAction SilentlyContinue
            if ($failedJob) { Remove-BitsTransfer -BitsJob $failedJob -Confirm:$false -ErrorAction SilentlyContinue }
        } catch { }
        throw
    }
    if (-not [System.IO.File]::Exists($partial)) { throw 'BITS completed without creating the download file.' }
    $length = [long](Get-Item -LiteralPath $partial).Length
    return [pscustomobject]@{ Received=$length; Total=$length }
}

function Publish-VerifiedDownload {
    if ($Kind -eq 'pip') {
        Test-DownloadedFile $partial
        Move-Item -LiteralPath $partial -Destination $destination -Force
    } else {
        Move-Item -LiteralPath $partial -Destination $staged -Force
        Test-DownloadedFile $staged
        Move-Item -LiteralPath $staged -Destination $destination -Force
    }
}

$lastError = $null
$verified = $false
for ($attempt = 1; $attempt -le 4 -and -not $verified; $attempt++) {
    $transferComplete = $false
    try {
        $result = Invoke-HttpDownload -Attempt $attempt
        $transferComplete = $true
        Publish-VerifiedDownload
        $verified = $true
    } catch {
        $lastError = $_.Exception.Message
        [Console]::Error.WriteLine("[download] HTTP transfer/verification attempt $attempt/4 failed: $lastError")
        if ($transferComplete) {
            # A complete but invalid file must never be appended to. Start the
            # next attempt cleanly instead of resuming a known-bad payload.
            Remove-Item -LiteralPath $partial,$staged,$destination -Force -ErrorAction SilentlyContinue
        }
        if ($attempt -lt 4) {
            $currentBytes = 0L
            if ([System.IO.File]::Exists($partial)) { $currentBytes = [long](Get-Item -LiteralPath $partial).Length }
            Set-DownloadPhase ("$description - retrying connection/verification ($($attempt + 1)/4)") 10
            Write-DownloadStatus -ItemPercent -1 -Received $currentBytes -Total 0 -Name ("$description - retrying connection/verification ($($attempt + 1)/4)")
            Start-Sleep -Seconds ([Math]::Min(8,2 * $attempt))
        }
    }
}

if (-not $verified) {
    try {
        [Console]::Error.WriteLine("[download] Direct transfer/verification retries exhausted. Trying Windows BITS. Last error: $lastError")
        Remove-Item -LiteralPath $partial,$staged -Force -ErrorAction SilentlyContinue
        $result = Invoke-BitsFallback
        Publish-VerifiedDownload
        $verified = $true
    } catch {
        $bitsError = $_.Exception.Message
        [Console]::Error.WriteLine("[download] BITS transfer/verification fallback failed: $bitsError")
        throw "Could not download or verify $description. Direct transfer: $lastError. BITS fallback: $bitsError"
    }
}

$finalLength = [long](Get-Item -LiteralPath $destination).Length
Write-DownloadStatus -ItemPercent 100 -Received $finalLength -Total $finalLength -Name $description
[Console]::Out.WriteLine(("Verified {0} ({1:N1} MB); download complete (100%)." -f $description,($finalLength / 1MB)))
exit 0
