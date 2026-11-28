param(
    [Parameter(Mandatory = $true)][string]$MathlibRoot,
    [Parameter(Mandatory = $true)][string]$LeanBin
)

$ErrorActionPreference = 'Stop'
$mathlibPath = (Resolve-Path -LiteralPath $MathlibRoot).Path
$leanPath = (Resolve-Path -LiteralPath $LeanBin).Path
$env:PATH = $leanPath + ';' + $env:PATH
$expectedCommit = 'c44e0c8ee63ca166450922a373c7409c5d26b00b'
$actualCommit = (& git -C $mathlibPath rev-parse HEAD).Trim()
if ($actualCommit -ne $expectedCommit) { throw 'Wrong mathlib revision' }
$leanVersion = & lean --version
if ($leanVersion -notmatch 'version 4\.19\.0,') { throw 'Wrong Lean version' }
$proof = Join-Path $PSScriptRoot 'Foundations.lean'
$source = Get-Content -LiteralPath $proof -Raw -Encoding utf8
if ($source -match '\bsorry\b|\badmit\b|(?m)^\s*axiom\s') { throw 'Unfinished proof or custom axiom declaration' }
$build = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Path $build -Force | Out-Null
Push-Location -LiteralPath $mathlibPath
try {
    & lake env lean "--root=$PSScriptRoot" -o (Join-Path $build 'Foundations.olean') $proof 2>&1 | Tee-Object -FilePath (Join-Path $build 'proof-check.log')
    if ($LASTEXITCODE -ne 0) { throw 'Lean rejected the module' }
    $log = Get-Content -LiteralPath (Join-Path $build 'proof-check.log') -Raw
    if ($log -match 'sorryAx') { throw 'Admitted theorem in axiom audit' }
} finally {
    Pop-Location
}
Write-Output "Lean verification succeeded: $leanVersion"
