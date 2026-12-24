[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Python
)

$ErrorActionPreference = 'Stop'
$pythonPath = [string]$Python
if ([string]::IsNullOrWhiteSpace($pythonPath)) { exit 2 }

$process = $null
try {
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = $pythonPath
    $startInfo.Arguments = '-c "import sys; raise SystemExit(0 if (3,10) <= sys.version_info < (3,14) else 1)"'
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $startInfo
    if (-not $process.Start()) { exit 3 }

    if (-not $process.WaitForExit(8000)) {
        try {
            $taskkill = Join-Path $env:SystemRoot 'System32\taskkill.exe'
            if ([System.IO.File]::Exists($taskkill)) {
                Start-Process -FilePath $taskkill -ArgumentList @('/PID', [string]$process.Id, '/T', '/F') -WindowStyle Hidden -Wait | Out-Null
            } else {
                $process.Kill()
            }
        } catch {
            try { $process.Kill() } catch { }
        }
        exit 124
    }

    $process.WaitForExit()
    exit [int]$process.ExitCode
} catch {
    exit 1
} finally {
    if ($process) { $process.Dispose() }
}
