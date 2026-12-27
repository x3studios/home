[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Root,
    [string]$PfxBase64 = $env:WINDOWS_PFX_BASE64,
    [string]$PfxPassword = $env:WINDOWS_PFX_PASSWORD,
    [string]$TimestampServer = 'http://timestamp.digicert.com'
)

# Signs every PowerShell, VBScript and PE file in the staged release with the
# Authenticode certificate from WINDOWS_PFX_BASE64. Batch, command and Python
# files cannot carry Authenticode signatures and are left unchanged. The
# workflow only calls this script when the signing secrets are configured.

$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($PfxBase64)) {
    Write-Host 'Code signing skipped: WINDOWS_PFX_BASE64 is not set.'
    exit 0
}
if ([string]::IsNullOrWhiteSpace($PfxPassword)) {
    throw 'WINDOWS_PFX_PASSWORD is required when WINDOWS_PFX_BASE64 is set.'
}
if (-not (Test-Path -LiteralPath $Root)) {
    throw "Signing root does not exist: $Root"
}

$tempDir = Join-Path $env:RUNNER_TEMP ('ts-sign-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
$pfxPath = Join-Path $tempDir 'codesign.pfx'
try {
    [System.IO.File]::WriteAllBytes($pfxPath, [Convert]::FromBase64String($PfxBase64))
    $flags = [System.Security.Cryptography.X509Certificates.X509KeyStorageFlags]::EphemeralKeySet
    $cert = New-Object System.Security.Cryptography.X509Certificates.X509Certificate2($pfxPath, $PfxPassword, $flags)
    $extensions = @('.ps1', '.psm1', '.psd1', '.vbs', '.exe', '.dll')
    $files = Get-ChildItem -LiteralPath $Root -Recurse -File | Where-Object { $extensions -contains $_.Extension.ToLowerInvariant() }
    $signed = 0
    foreach ($file in $files) {
        $signature = Set-AuthenticodeSignature -FilePath $file.FullName -Certificate $cert -HashAlgorithm SHA256 -TimestampServer $TimestampServer
        if ($signature.Status -ne 'Valid') {
            throw "Code signing failed for $($file.FullName): $($signature.Status) $($signature.StatusMessage)"
        }
        $signed++
    }
    if ($signed -eq 0) {
        throw "No signable files were found under $Root."
    }
    Write-Host "Signed $signed release files with $($cert.Subject). Batch, command and Python files are not signable with Authenticode."
} finally {
    Remove-Item -LiteralPath $tempDir -Recurse -Force -ErrorAction SilentlyContinue
}
