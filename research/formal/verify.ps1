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
$trackedChanges = & git -C $mathlibPath status --porcelain --untracked-files=no
if ($trackedChanges) { throw 'Mathlib tracked source differs from pinned revision' }
$lock = Join-Path $PSScriptRoot 'mathlib-lake-manifest.json'
if ((Get-FileHash -LiteralPath $lock).Hash -ne (Get-FileHash -LiteralPath (Join-Path $mathlibPath 'lake-manifest.json')).Hash) { throw 'Mathlib dependency lock differs' }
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
    $theorems = [regex]::Matches($source, '(?m)^theorem\s+(\w+)') | ForEach-Object { $_.Groups[1].Value }
    foreach ($name in $theorems) {
        if (-not $log.Contains("'LeadGuard.$name' depends on axioms:")) { throw "Missing axiom audit: $name" }
    }
    $receipt = [ordered]@{
        checked_at_utc = [DateTime]::UtcNow.ToString('o')
        result = 'passed'
        exit_code = 0
        lean_version = $leanVersion
        lean_executable_sha256 = (Get-FileHash -LiteralPath (Join-Path $leanPath 'lean.exe')).Hash.ToLower()
        mathlib_commit = $actualCommit
        mathlib_tracked_worktree_clean = $true
        dependency_lock_sha256 = (Get-FileHash -LiteralPath $lock).Hash.ToLower()
        source_sha256 = (Get-FileHash -LiteralPath $proof).Hash.ToLower()
        verifier_sha256 = (Get-FileHash -LiteralPath $PSCommandPath).Hash.ToLower()
        proof_log_sha256 = (Get-FileHash -LiteralPath (Join-Path $build 'proof-check.log')).Hash.ToLower()
        olean_sha256 = (Get-FileHash -LiteralPath (Join-Path $build 'Foundations.olean')).Hash.ToLower()
        theorems_checked = @($theorems).Count
        theorem_names = @($theorems)
        custom_axioms = $false
        admitted_proofs = $false
    }
    $receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $build 'verification.json') -Encoding utf8
} finally {
    Pop-Location
}
Write-Output "Lean verification succeeded: $leanVersion"
