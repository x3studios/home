[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$StatusFile,
    [Parameter(Mandatory=$true)][string]$ControlFile,
    [Parameter(Mandatory=$true)][string]$LogFile,
    [int]$Percent = 0,
    [int]$ProgressSpan = 0,
    [int]$TimeoutSeconds = 1800,
    [int]$IdleTimeoutSeconds = 600,
    [string]$Label = ''
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$kind = [string]$env:TASK_KIND
$target = [string]$env:TASK_TARGET
$exe = [string]$env:TASK_EXE
$runtime = [string]$env:RUNTIME
$root = Split-Path -Parent $PSScriptRoot
if ([string]::IsNullOrWhiteSpace($runtime)) { $runtime = Join-Path $root 'runtime' }
if ([string]::IsNullOrWhiteSpace($Label) -and $env:TASK_LABEL) { $Label = [string]$env:TASK_LABEL }
if ([string]::IsNullOrWhiteSpace($kind)) { throw 'TASK_KIND was not provided by run.bat.' }
if ([string]::IsNullOrWhiteSpace($exe)) { throw "TASK_EXE was not provided for task '$kind'." }

$Percent = [Math]::Max(0, [Math]::Min(99, $Percent))
$ProgressSpan = [Math]::Max(0, [Math]::Min(99 - $Percent, $ProgressSpan))

function Write-Status([string]$Line) {
    try {
        $dir = [System.IO.Path]::GetDirectoryName($StatusFile)
        if ($dir -and -not [System.IO.Directory]::Exists($dir)) {
            [void][System.IO.Directory]::CreateDirectory($dir)
        }
        $tmp = $StatusFile + '.' + $PID + '.' + [Guid]::NewGuid().ToString('N') + '.task.tmp'
        [System.IO.File]::WriteAllText($tmp, $Line, [System.Text.Encoding]::UTF8)
        for ($retry = 0; $retry -lt 4; $retry++) {
            try {
                Move-Item -LiteralPath $tmp -Destination $StatusFile -Force -ErrorAction Stop
                break
            } catch {
                if ($retry -lt 3) { Start-Sleep -Milliseconds 20 }
            }
        }
        if ([System.IO.File]::Exists($tmp)) {
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        }
    } catch { }
}

function Write-Log([string]$Line) {
    try { Add-Content -LiteralPath $LogFile -Value $Line -Encoding UTF8 } catch { }
}

$script:suspendedProcessIds = New-Object 'System.Collections.Generic.List[int]'
$script:bitsDisplayName = 'TurboSparx setup [' + $runtime + ']'

function Get-TaskTreeIds([int]$RootProcessId) {
    $rows = @(Get-CimInstance -ClassName Win32_Process -ErrorAction Stop)
    $ids = New-Object 'System.Collections.Generic.List[int]'
    $queue = New-Object 'System.Collections.Generic.Queue[int]'
    $queue.Enqueue($RootProcessId)
    while ($queue.Count -gt 0) {
        $parentId = $queue.Dequeue()
        if (-not $ids.Contains($parentId)) { $ids.Add($parentId) }
        foreach ($row in $rows) {
            $childId = [int]$row.ProcessId
            if ([int]$row.ParentProcessId -eq $parentId -and -not $ids.Contains($childId)) {
                $queue.Enqueue($childId)
            }
        }
    }
    # Suspend leaf processes first and the task root last, preventing new child
    # processes from being spawned while the rest of the tree is being paused.
    $ordered = $ids.ToArray()
    [array]::Reverse($ordered)
    return $ordered
}

function Get-TurboSparxBitsJobs {
    if (-not (Get-Command 'Get-BitsTransfer' -ErrorAction SilentlyContinue)) { return @() }
    try {
        return @(Get-BitsTransfer -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -eq $script:bitsDisplayName })
    } catch { return @() }
}

function Set-TurboSparxBitsJobs([ValidateSet('Suspend','Resume','Remove')][string]$Action) {
    foreach ($job in (Get-TurboSparxBitsJobs)) {
        switch ($Action) {
            'Suspend' {
                if ([string]$job.JobState -in @('Transferring','Queued','Connecting','TransientError')) {
                    Suspend-BitsTransfer -BitsJob $job -Confirm:$false -ErrorAction Stop
                }
            }
            'Resume' {
                if ([string]$job.JobState -eq 'Suspended') {
                    Resume-BitsTransfer -BitsJob $job -Asynchronous -ErrorAction Stop
                }
            }
            'Remove' { Remove-BitsTransfer -BitsJob $job -Confirm:$false -ErrorAction SilentlyContinue }
        }
    }
}

function Stop-Tree([int]$ProcessId) {
    # A BITS transfer runs in the Windows service and survives killing its client;
    # remove only this installer's uniquely named job before stopping the process tree.
    try { Set-TurboSparxBitsJobs 'Remove' } catch { Write-Log ('[task] BITS cleanup warning: ' + $_.Exception.Message) }
    try {
        $taskkill = Join-Path $env:SystemRoot 'System32\taskkill.exe'
        if ([System.IO.File]::Exists($taskkill)) {
            $killer = Start-Process -FilePath $taskkill -ArgumentList @('/PID',[string]$ProcessId,'/T','/F') -PassThru -WindowStyle Hidden
            [void]$killer.WaitForExit(5000)
        }
    } catch { }
}

if (-not ('TurboSparxProcessControl' -as [type])) {
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class TurboSparxProcessControl {
    [DllImport("ntdll.dll", ExactSpelling=true)] public static extern int NtSuspendProcess(IntPtr processHandle);
    [DllImport("ntdll.dll", ExactSpelling=true)] public static extern int NtResumeProcess(IntPtr processHandle);
}
'@ -ErrorAction SilentlyContinue
}

function Set-TaskSuspended([int]$RootProcessId, [bool]$Suspend) {
    if (-not ('TurboSparxProcessControl' -as [type])) {
        throw 'Windows process pause support could not be initialized.'
    }
    if ($Suspend) {
        $ids = Get-TaskTreeIds $RootProcessId
        try {
            foreach ($id in $ids) {
                try { $target = [System.Diagnostics.Process]::GetProcessById([int]$id) } catch { continue }
                try {
                    if ($target.HasExited) { continue }
                    $status = [TurboSparxProcessControl]::NtSuspendProcess($target.Handle)
                    if ($status -ne 0) { throw ('NtSuspendProcess failed for PID ' + $id + ' (NTSTATUS 0x' + ([Convert]::ToString($status,16)) + ').') }
                    $script:suspendedProcessIds.Add([int]$id)
                } finally { $target.Dispose() }
            }
        } catch {
            try { Set-TaskSuspended $RootProcessId $false } catch { }
            throw
        }
        if ($script:suspendedProcessIds.Count -eq 0) { throw 'The setup task exited before it could be paused.' }
        return
    }

    # Resume in reverse order (root first), removing each acknowledged PID so a
    # retry never increments its process suspend count twice.
    foreach ($id in @($script:suspendedProcessIds.ToArray())) {
        try { $target = [System.Diagnostics.Process]::GetProcessById([int]$id) } catch {
            [void]$script:suspendedProcessIds.Remove([int]$id)
            continue
        }
        try {
            if ($target.HasExited) {
                [void]$script:suspendedProcessIds.Remove([int]$id)
                continue
            }
            $status = [TurboSparxProcessControl]::NtResumeProcess($target.Handle)
            if ($status -ne 0) { throw ('NtResumeProcess failed for PID ' + $id + ' (NTSTATUS 0x' + ([Convert]::ToString($status,16)) + ').') }
            [void]$script:suspendedProcessIds.Remove([int]$id)
        } finally { $target.Dispose() }
    }
}

function ConvertTo-Bytes([double]$Value, [string]$Unit) {
    switch ($Unit.ToUpperInvariant()) {
        'TIB' { return [long][Math]::Round($Value * 1099511627776.0) }
        'TB'  { return [long][Math]::Round($Value * 1000000000000.0) }
        'GIB' { return [long][Math]::Round($Value * 1073741824.0) }
        'GB'  { return [long][Math]::Round($Value * 1000000000.0) }
        'MIB' { return [long][Math]::Round($Value * 1048576.0) }
        'MB'  { return [long][Math]::Round($Value * 1000000.0) }
        'KIB' { return [long][Math]::Round($Value * 1024.0) }
        'KB'  { return [long][Math]::Round($Value * 1000.0) }
        default { return [long][Math]::Round($Value) }
    }
}

function Clean-Text([string]$Value) {
    return ([string]$Value -replace '[|\r\n]', ' ' -replace '\s+', ' ').Trim()
}

function Format-Command {
    switch ($kind.ToLowerInvariant()) {
        'download-file' {
            if ($target -notin @('python','pip','brave')) { throw "Unsupported download target '$target'." }
            $script = Join-Path $PSScriptRoot 'download_file.ps1'
            return @{
                FileName = (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe')
                Arguments = @('-NoLogo','-NoProfile','-ExecutionPolicy','Bypass','-File',$script,'-Kind',$target,'-StatusFile',$StatusFile,'-BasePercent',[string]$Percent,'-ProgressSpan',[string]$ProgressSpan)
            }
        }
        'icons-download' {
            $script = Join-Path $PSScriptRoot 'download_icons.ps1'
            if (-not [System.IO.File]::Exists($script)) { throw "Icon downloader is missing: $script" }
            $iconsDir = Join-Path $root 'icons'
            return @{
                FileName = (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe')
                Arguments = @('-NoLogo','-NoProfile','-ExecutionPolicy','Bypass','-File',$script,'-TargetDir',$iconsDir)
            }
        }
        'winget-install' {
            # Resolve winget once and fail this task cleanly (never the whole setup) if absent.
            $wingetCmd = Get-Command 'winget.exe' -ErrorAction SilentlyContinue
            if (-not $wingetCmd -or -not $wingetCmd.Source) {
                throw "Windows Package Manager (winget.exe) is not available on this PC."
            }
            return @{
                FileName = $wingetCmd.Source
                Arguments = @('install','--id',$target,'--exact','--silent','--accept-source-agreements','--accept-package-agreements','--disable-interactivity')
            }
        }
        'python-installer' {
            $dest = Join-Path $runtime 'python'
            return @{
                FileName = $exe
                Arguments = @('/quiet','InstallAllUsers=0',('TargetDir={0}' -f $dest),'Include_pip=1','Include_launcher=0','Include_test=0','PrependPath=0','Shortcuts=0','AssociateFiles=0')
            }
        }
        'pip-bootstrap' {
            $getPip = Join-Path $runtime 'get-pip.py'
            if (-not [System.IO.File]::Exists($getPip)) { throw "pip bootstrap script missing: $getPip" }
            return @{
                FileName = $exe
                Arguments = @($getPip,'--no-warn-script-location','--disable-pip-version-check')
            }
        }
        'pip-install' {
            if ([string]::IsNullOrWhiteSpace($target)) { throw 'pip-install requires TASK_TARGET.' }
            return @{
                FileName = $exe
                Arguments = @('-m','pip','install','--disable-pip-version-check','--no-warn-script-location','--retries','3','--timeout','90','--progress-bar','raw',$target)
            }
        }
        'pip-install-reqs' {
            # Dependencies are pinned here so the release ZIP does not need a
            # separate requirements file at its root.
            return @{
                FileName = $exe
                Arguments = @('-m','pip','install','--disable-pip-version-check','--no-warn-script-location','--retries','3','--timeout','90','--progress-bar','raw','google-genai==3.12.0','playwright==1.66.1')
            }
        }
        'playwright-install' {
            if ($target -notin @('chromium','firefox','webkit','chrome','msedge')) { throw "Unsupported Playwright engine '$target'." }
            return @{
                FileName = $exe
                Arguments = @('-m','playwright','install',$target)
            }
        }
        'brave-installer' {
            $brave = Join-Path $runtime 'BraveBrowserStandaloneSilentSetup.exe'
            if (-not [System.IO.File]::Exists($brave)) { throw "Signed Brave installer missing: $brave" }
            return @{
                FileName = $brave
                Arguments = @('--silent')
            }
        }
        default { throw "Unsupported setup task kind '$kind'." }
    }
}

$defaultLabel = switch ($kind.ToLowerInvariant()) {
    'pip-install'        { "Installing $target" }
    'pip-install-reqs'   { 'Installing required Python packages' }
    'playwright-install' { "Downloading $target browser" }
    'python-installer'   { 'Installing Python 3.13.17' }
    'pip-bootstrap'      { 'Installing pip' }
    'winget-install'     { "Installing $target" }
    'brave-installer'    { 'Installing Brave Browser' }
    'download-file'      { "Downloading $target" }
    'icons-download'     { 'Downloading interface icons' }
    default              { "Running $kind" }
}
if (-not [string]::IsNullOrWhiteSpace($Label)) { $defaultLabel = Clean-Text $Label }

# Expected phase duration (seconds) drives the smooth synthetic percentage used
# whenever a tool prints nothing numeric. Real parsed percentages always win.
$expectedByKind = @{
    'pip-install'        = 26.0
    'pip-install-reqs'   = 32.0
    'pip-bootstrap'      = 18.0
    'playwright-install' = 70.0
    'winget-install'     = 80.0
    'python-installer'   = 55.0
    'brave-installer'    = 40.0
    'icons-download'     = 8.0
}
$expectedPhase = 20.0
if ($expectedByKind.ContainsKey($kind.ToLowerInvariant())) { $expectedPhase = [double]$expectedByKind[$kind.ToLowerInvariant()] }

$script:phaseName = $defaultLabel
$script:itemName = $defaultLabel
$script:phaseExpected = $expectedPhase
$script:phaseClock = New-Object System.Diagnostics.Stopwatch
$script:phaseClock.Start()
$script:itemRealPct = -1.0
$script:received = 0L
$script:total = 0L
$script:overall = [double]$Percent
$script:lastPublish = [DateTime]::MinValue
$script:completed = $false

function Start-ProgressPhase([string]$Name, [double]$ExpectedSeconds, [bool]$ResetBytes = $true) {
    $clean = Clean-Text $Name
    if (-not $clean) { $clean = $defaultLabel }
    $script:phaseName = $clean
    $script:itemName = $clean
    if ($ExpectedSeconds -lt 3.0) { $ExpectedSeconds = 3.0 }
    $script:phaseExpected = $ExpectedSeconds
    $script:phaseClock = New-Object System.Diagnostics.Stopwatch
    $script:phaseClock.Start()
    $script:itemRealPct = -1.0
    if ($ResetBytes) {
        $script:received = 0L
        $script:total = 0L
    }
}

function Get-ItemPercent {
    if ($script:completed) { return 100 }
    $elapsed = $script:phaseClock.Elapsed.TotalSeconds
    # 1 - exp(-t/tau): rapid early movement, asymptotic approach to 96%.
    $synthetic = 100.0 * (1.0 - [Math]::Exp(-($elapsed / [Math]::Max(3.0, $script:phaseExpected))))
    if ($synthetic -gt 96.0) { $synthetic = 96.0 }
    $pct = $synthetic
    if ($script:itemRealPct -gt $pct) { $pct = $script:itemRealPct }
    if ($pct -gt 97.0) { $pct = 97.0 }
    $pct = [Math]::Floor([Math]::Max(0.0, [Math]::Min(97.0, $pct)))
    if ($pct -gt 99) { $pct = 99 }
    return [int]$pct
}

function Publish-Progress([switch]$Force) {
    if ($kind -eq 'download-file') { return }
    $now = [DateTime]::UtcNow
    if (-not $Force -and ($now - $script:lastPublish).TotalMilliseconds -lt 180) { return }
    $script:lastPublish = $now
    $itemPct = Get-ItemPercent
    $overallCalc = [double]$Percent + ($ProgressSpan * $itemPct / 100.0)
    if ($overallCalc -gt $script:overall) { $script:overall = $overallCalc }
    $overallOut = [int][Math]::Floor($script:overall)
    if ($script:completed) { $overallOut = [Math]::Min(100, $Percent + $ProgressSpan) }
    $overallOut = [Math]::Max(0, [Math]::Min(100, $overallOut))
    $nameOut = Clean-Text $script:itemName
    if (-not $nameOut) { $nameOut = $defaultLabel }
    Write-Status ("DL|{0}|{1}|{2}|{3}|{4}" -f $overallOut, $itemPct, $script:received, $script:total, $nameOut)
}

function Set-RealPercent([double]$Value) {
    if ($Value -lt 0 -or $Value -gt 100) { return }
    if ($Value -gt $script:itemRealPct) { $script:itemRealPct = $Value }
}

function Process-OutputSegment([string]$RawLine) {
    if ([string]::IsNullOrWhiteSpace($RawLine)) { return }
    $line = [regex]::Replace($RawLine, '\x1B\[[0-?]*[ -/]*[@-~]|[\x00-\x08\x0B\x0C\x0E-\x1F]', '')
    $line = $line.Trim()
    if (-not $line) { return }
    $script:lastActivity = [DateTime]::UtcNow
    $lowerKind = $kind.ToLowerInvariant()

    if ($lowerKind -eq 'pip-install' -or $lowerKind -eq 'pip-install-reqs' -or $lowerKind -eq 'pip-bootstrap') {
        if ($line -match '(?i)^Collecting\s+(.{2,90})') {
            $pkg = ($Matches[1] -replace '[^\p{L}\p{N} ._+()@=/-]','').Trim()
            Start-ProgressPhase "Collecting $pkg" 9.0 $true
            Write-Log $line
            return
        }
        if ($line -match '(?i)^(Downloading|Using cached)\s+(\S+)(?:\s+\(([\d.]+)\s*(B|kB|KB|MB|GB|KiB|MiB|GiB)\))?') {
            $verb = if ($Matches[1] -match '(?i)^Using') { 'Using cached' } else { 'Downloading' }
            if ($Matches[2] -match '(?i)\.metadata$') { Write-Log $line; return }
            $pkg = [System.IO.Path]::GetFileName(($Matches[2] -replace '[?#].*$',''))
            if (-not $pkg) { $pkg = $Matches[2] }
            $sizeVal = $Matches[3]
            $sizeUnit = $Matches[4]
            $bytes = 0L
            if ($sizeVal -and $sizeUnit) {
                $bytes = ConvertTo-Bytes ([double]::Parse($sizeVal,[Globalization.CultureInfo]::InvariantCulture)) $sizeUnit
            }
            Start-ProgressPhase "$verb $pkg" 24.0 $true
            if ($bytes -gt 0) { $script:total = $bytes }
            Write-Log $line
            return
        }
        if ($line -match '(?i)^Installing collected packages:?\s*(.{0,90})') {
            Start-ProgressPhase 'Installing collected packages' 16.0 $true
            Write-Log $line
            return
        }
        if ($line -match '(?i)^Successfully installed') {
            Start-ProgressPhase 'Finishing package installation' 3.0 $true
            $script:itemRealPct = 98.0
            Write-Log $line
            return
        }
    } elseif ($lowerKind -eq 'playwright-install') {
        if ($line -match '(?i)^(Downloading|Installing|Removing)\s+(.{2,90})') {
            $verb = $Matches[1]
            $what = ($Matches[2] -replace '[^\p{L}\p{N} ._+()@=/-]','').Trim()
            if ($what.Length -gt 60) { $what = $what.Substring(0, 60) }
            $exp = 55.0
            if ($verb -match '(?i)^Installing') { $exp = 14.0 }
            elseif ($verb -match '(?i)^Removing') { $exp = 8.0 }
            Start-ProgressPhase ("$verb $what") $exp $true
            Write-Log $line
            return
        }
    }

    Write-Log $line

    # Generic byte-ratio progress such as "12.4/45.6 MB" or "45% of 130.5 MiB".
    if ($line -match '(?i)(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*(B|kB|KB|MB|GB|KiB|MiB|GiB|TB|TiB)') {
        $recVal = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture)
        $totVal = [double]::Parse($Matches[2], [Globalization.CultureInfo]::InvariantCulture)
        $unit = $Matches[3]
        $recBytes = ConvertTo-Bytes $recVal $unit
        $totBytes = ConvertTo-Bytes $totVal $unit
        if ($totBytes -gt 0) {
            $script:received = $recBytes
            $script:total = $totBytes
            Set-RealPercent ([Math]::Max(0.0, [Math]::Min(99.0, ($recBytes * 100.0) / $totBytes)))
        }
    }

    # pip raw progress lines ("Progress 123 of 456") and Playwright/other percentages.
    $pctMatches = [regex]::Matches($line, '(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*%(?:\s+of\s+([\d.]+)\s*(B|kB|KB|MB|GB|KiB|MiB|GiB|TB|TiB))?')
    foreach ($m in $pctMatches) {
        $pctVal = [double]::Parse($m.Groups[1].Value, [Globalization.CultureInfo]::InvariantCulture)
        if ($pctVal -ge 0 -and $pctVal -le 100) {
            Set-RealPercent $pctVal
            if ($m.Groups.Count -ge 4 -and $m.Groups[2].Success) {
                $totBytes = ConvertTo-Bytes ([double]::Parse($m.Groups[2].Value,[Globalization.CultureInfo]::InvariantCulture)) $m.Groups[3].Value
                if ($totBytes -gt 0) {
                    $script:total = $totBytes
                    $script:received = [long][Math]::Round($totBytes * $pctVal / 100.0)
                }
            }
        }
    }
    if ($line -match '(?i)^Progress\s+(\d+)\s+of\s+(\d+)') {
        $rec = [long]$Matches[1]
        $tot = [long]$Matches[2]
        if ($tot -gt 0) {
            $script:received = $rec
            $script:total = $tot
            Set-RealPercent ([Math]::Max(0.0, [Math]::Min(99.0, ($rec * 100.0) / $tot)))
        }
    }
}

function Drain-StreamState($State) {
    if ($null -eq $State) { return }
    while ($null -ne $State.Task -and $State.Task.IsCompleted) {
        $count = 0
        try {
            $count = $State.Task.GetAwaiter().GetResult()
        } catch {
            $State.Done = $true
            $State.Task = $null
            break
        }
        if ($count -le 0) {
            $State.Done = $true
            $State.Task = $null
            if ($State.BufferText.Length -gt 0) {
                Process-OutputSegment $State.BufferText.ToString()
                [void]$State.BufferText.Clear()
            }
            break
        }
        $chunk = [System.Text.Encoding]::UTF8.GetString($State.Bytes, 0, $count)
        [void]$State.BufferText.Append($chunk)
        $text = $State.BufferText.ToString()
        $lastEnd = 0
        for ($i = 0; $i -lt $text.Length; $i++) {
            $ch = $text[$i]
            if ($ch -eq "`r" -or $ch -eq "`n") {
                if ($i -gt $lastEnd) {
                    $seg = $text.Substring($lastEnd, $i - $lastEnd)
                    Process-OutputSegment $seg
                }
                $lastEnd = $i + 1
            }
        }
        if ($lastEnd -gt 0) {
            [void]$State.BufferText.Remove(0, $lastEnd)
        }
        $State.Task = $State.Stream.ReadAsync($State.Bytes, 0, $State.Bytes.Length)
    }
}

$spec = $null
$process = $null
try {
    Write-Log ("[task] Starting kind=$kind target=$target exe=$exe base=$Percent span=$ProgressSpan timeout=${TimeoutSeconds}s idle=${IdleTimeoutSeconds}s")
    $spec = Format-Command
    $script:lastActivity = [DateTime]::UtcNow

    if ($kind -eq 'download-file') {
        $dlLabel = Clean-Text $defaultLabel
        Write-Status ("DL|{0}|0|0|0|{1}" -f $Percent, $dlLabel)
    } else {
        Publish-Progress -Force
    }

    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = [string]$spec.FileName
    $psi.Arguments = [string]::Join(' ', @($spec.Arguments | ForEach-Object {
        $s = [string]$_
        if ($s -match '[\s"]') { '"' + $s.Replace('"','\"') + '"' } else { $s }
    }))
    $psi.WorkingDirectory = $runtime
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [System.Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [System.Text.Encoding]::UTF8
    $psi.EnvironmentVariables['RUNTIME'] = $runtime
    $psi.EnvironmentVariables['PLAYWRIGHT_BROWSERS_PATH'] = [string]$env:PLAYWRIGHT_BROWSERS_PATH
    $psi.EnvironmentVariables['PIP_PROGRESS_BAR'] = 'raw'
    $psi.EnvironmentVariables['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    $psi.EnvironmentVariables['PIP_NO_INPUT'] = '1'
    $psi.EnvironmentVariables['PYTHONUNBUFFERED'] = '1'

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $psi
    if (-not $process.Start()) { throw "Could not start task process '$($spec.FileName)'." }

    $outState = [pscustomobject]@{
        Stream = $process.StandardOutput.BaseStream
        Bytes = (New-Object byte[] 4096)
        BufferText = (New-Object System.Text.StringBuilder)
        Task = $null
        Done = $false
    }
    $errState = [pscustomobject]@{
        Stream = $process.StandardError.BaseStream
        Bytes = (New-Object byte[] 4096)
        BufferText = (New-Object System.Text.StringBuilder)
        Task = $null
        Done = $false
    }
    $outState.Task = $outState.Stream.ReadAsync($outState.Bytes, 0, $outState.Bytes.Length)
    $errState.Task = $errState.Stream.ReadAsync($errState.Bytes, 0, $errState.Bytes.Length)

    $activeClock = [System.Diagnostics.Stopwatch]::StartNew()
    $paused = $false
    $stalledReason = $null

    while (-not $process.HasExited -or -not $outState.Done -or -not $errState.Done) {
        Drain-StreamState $outState
        Drain-StreamState $errState

        if ($process.HasExited -and $outState.Done -and $errState.Done) { break }

        if (-not $process.HasExited) {
            $control = ''
            try {
                if ([System.IO.File]::Exists($ControlFile)) {
                    $control = [System.IO.File]::ReadAllText($ControlFile).Trim()
                }
            } catch { }
            if ($control -eq 'CANCEL') {
                Write-Log '[task] Cancellation requested.'
                Stop-Tree $process.Id
                try { [void]$process.WaitForExit(2500) } catch { }
                Write-Status 'CANCELLED|Setup cancelled by user'
                exit 1223
            }
            if ($control -eq 'PAUSE' -and -not $paused) {
                try {
                    Set-TurboSparxBitsJobs 'Suspend'
                    Set-TaskSuspended $process.Id $true
                    $activeClock.Stop()
                    $script:phaseClock.Stop()
                    Write-Status 'PAUSED|Setup paused by user'
                    Write-Log ('[task] Paused process tree for task ' + $kind + '.')
                    $paused = $true
                } catch {
                    try { Set-TaskSuspended $process.Id $false } catch { }
                    try { Set-TurboSparxBitsJobs 'Resume' } catch { }
                    $message = Clean-Text $_.Exception.Message
                    Write-Log ('[task] Pause request could not be applied: ' + $message)
                    Write-Status ('CONTROL_ERROR|Pause could not be applied: ' + $message)
                    try { Remove-Item -LiteralPath $ControlFile -Force -ErrorAction SilentlyContinue } catch { }
                }
                Start-Sleep -Milliseconds 120
                continue
            } elseif ($control -eq 'RESUME' -and $paused) {
                try {
                    Set-TaskSuspended $process.Id $false
                    Set-TurboSparxBitsJobs 'Resume'
                    $paused = $false
                    $activeClock.Start()
                    $script:phaseClock.Start()
                    $script:lastActivity = [DateTime]::UtcNow
                    try { Remove-Item -LiteralPath $ControlFile -Force -ErrorAction SilentlyContinue } catch { }
                    Write-Log ('[task] Resumed process tree for task ' + $kind + '.')
                    Publish-Progress -Force
                } catch {
                    $message = Clean-Text $_.Exception.Message
                    Write-Log ('[task] Resume request could not be applied: ' + $message)
                    Write-Status 'PAUSED|Resume is retrying'
                    Start-Sleep -Milliseconds 250
                    continue
                }
            }

            if ($activeClock.Elapsed.TotalSeconds -gt $TimeoutSeconds) {
                $stalledReason = "Task '$kind' exceeded its $TimeoutSeconds second timeout."
                break
            }

            if ($IdleTimeoutSeconds -gt 0) {
                $lastSeen = $script:lastActivity
                if ($kind -eq 'download-file') {
                    try {
                        if ([System.IO.File]::Exists($StatusFile)) {
                            $statusMtime = [System.IO.File]::GetLastWriteTimeUtc($StatusFile)
                            if ($statusMtime -gt $lastSeen) { $lastSeen = $statusMtime }
                        }
                    } catch { }
                }
                if (([DateTime]::UtcNow - $lastSeen).TotalSeconds -gt $IdleTimeoutSeconds) {
                    $stalledReason = "Task '$kind' produced no output for $IdleTimeoutSeconds seconds."
                    break
                }
            }
        }

        Publish-Progress
        Start-Sleep -Milliseconds 70
    }

    if ($stalledReason) {
        Write-Log ("[task] Stopping stalled task: " + $stalledReason)
        try { if (-not $process.HasExited) { Stop-Tree $process.Id } } catch { }
        try { [void]$process.WaitForExit(3000) } catch { }
        exit 1
    }

    # Drain any trailing buffered output once the process has exited.
    $settle = [System.Diagnostics.Stopwatch]::StartNew()
    while ((-not $outState.Done -or -not $errState.Done) -and $settle.Elapsed.TotalSeconds -lt 5) {
        Drain-StreamState $outState
        Drain-StreamState $errState
        Start-Sleep -Milliseconds 40
    }

    try { [void]$process.WaitForExit(2000) } catch { }
    $exitCode = 0
    try { $exitCode = [int]$process.ExitCode } catch { $exitCode = 1 }
    if ($exitCode -ne 0) {
        Write-Log "[task] Task process exited with code $exitCode (task failure is handled by launcher)."
        exit $exitCode
    }
    Write-Log ("[task] Completed successfully in {0:N1}s." -f $activeClock.Elapsed.TotalSeconds)
    if ($kind -ne 'download-file') {
        $script:completed = $true
        Publish-Progress -Force
    }
    exit 0
} catch {
    $message = $_.Exception.Message
    Write-Log ("[task] ERROR: " + $message)
    try {
        if ($process -and -not $process.HasExited) {
            Stop-Tree $process.Id
            [void]$process.WaitForExit(2000)
        }
    } catch { }
    # Task failures never publish FAILED| - run.bat decides whether the setup
    # can continue, retry or genuinely fail.
    exit 1
} finally {
    if ($process) { try { $process.Dispose() } catch { } }
}
