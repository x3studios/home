[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$Version,
    [Parameter(Mandatory=$true)][string]$Tag,
    [Parameter(Mandatory=$true)][string]$Sha256,
    [Parameter(Mandatory=$true)][string]$OutputDir
)

# Fills the winget and Scoop manifest templates with the release version, tag,
# download URL and ZIP SHA-256. The release workflow attaches the result to the
# GitHub Release so the package manifests match the published ZIP byte for byte.

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$wingetDir = Join-Path $OutputDir (Join-Path 'winget' (Join-Path 'x' (Join-Path 'x3studios' (Join-Path 'TurboSparx' $Version))))
$scoopDir = Join-Path $OutputDir 'scoop'
New-Item -ItemType Directory -Path $wingetDir -Force | Out-Null
New-Item -ItemType Directory -Path $scoopDir -Force | Out-Null

function Expand-Manifest([string]$Source, [string]$Destination) {
    $text = Get-Content -LiteralPath $Source -Raw
    $text = $text.Replace('__VERSION__', $Version).Replace('__TAG__', $Tag).Replace('__SHA256__', $Sha256.ToLowerInvariant())
    Set-Content -LiteralPath $Destination -Value $text -Encoding utf8 -NoNewline
}

Get-ChildItem -LiteralPath (Join-Path $repoRoot 'packaging/winget') -Filter '*.yaml' | ForEach-Object {
    Expand-Manifest $_.FullName (Join-Path $wingetDir $_.Name)
}
Expand-Manifest (Join-Path $repoRoot 'packaging/scoop/turbosparx.json') (Join-Path $scoopDir 'turbosparx.json')
Write-Host "Wrote winget manifests to $wingetDir"
Write-Host "Wrote Scoop manifest to $scoopDir"
