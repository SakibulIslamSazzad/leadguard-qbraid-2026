param(
    [Parameter(Mandatory = $true)][string]$MathlibRoot,
    [Parameter(Mandatory = $true)][string]$LeanBin
)
$ErrorActionPreference = 'Stop'
$mathlibPath = (Resolve-Path -LiteralPath $MathlibRoot).Path
$leanPath = (Resolve-Path -LiteralPath $LeanBin).Path
$foundation = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\formal')).Path
$archivedBase = Get-Content (Join-Path $foundation 'verification\verification.json') -Raw | ConvertFrom-Json
$baseReceipt = Get-Content (Join-Path $foundation 'build\verification.json') -Raw | ConvertFrom-Json
if ($baseReceipt.result -ne 'passed' -or $baseReceipt.theorems_checked -ne 36 -or $baseReceipt.source_sha256 -ne $archivedBase.source_sha256) { throw 'Verify the unchanged foundation locally first' }
if ((Get-FileHash (Join-Path $foundation 'Foundations.lean')).Hash.ToLower() -ne $archivedBase.source_sha256) { throw 'Foundation source mismatch' }
if ((Get-FileHash (Join-Path $foundation 'build\Foundations.olean')).Hash.ToLower() -ne $baseReceipt.olean_sha256) { throw 'Rebuild and verify unchanged Foundations first' }
$actualCommit = (& git -C $mathlibPath rev-parse HEAD).Trim()
if ($actualCommit -ne 'c44e0c8ee63ca166450922a373c7409c5d26b00b') { throw 'Wrong mathlib revision' }
if (& git -C $mathlibPath status --porcelain --untracked-files=no) { throw 'Modified mathlib source' }
if ((Get-FileHash (Join-Path $foundation 'mathlib-lake-manifest.json')).Hash -ne (Get-FileHash (Join-Path $mathlibPath 'lake-manifest.json')).Hash) { throw 'Dependency lock differs' }
$leanExe = Join-Path $leanPath 'lean.exe'
$version = & $leanExe --version
if ($version -notmatch 'version 4\.19\.0,') { throw 'Wrong Lean version' }
$sourcePath = Join-Path $PSScriptRoot 'ResidualBounds.lean'
$sourceHash = (Get-FileHash $sourcePath).Hash.ToLower()
$source = Get-Content $sourcePath -Raw -Encoding utf8
if ($source -match '\bsorry\b|\badmit\b|(?m)^\s*axiom\s') { throw 'Unfinished proof or custom axiom' }
$build = Join-Path $PSScriptRoot 'build'
New-Item -ItemType Directory -Path $build -Force | Out-Null
$paths = @((Join-Path $foundation 'build'), (Join-Path $mathlibPath '.lake\build\lib\lean'))
$paths += Get-ChildItem (Join-Path $mathlibPath '.lake\packages') -Directory | ForEach-Object { Join-Path $_.FullName '.lake\build\lib\lean' }
$previousLeanPath = $env:LEAN_PATH
$env:LEAN_PATH = $paths -join ';'
try {
    & $leanExe "--root=$PSScriptRoot" -o (Join-Path $build 'ResidualBounds.olean') $sourcePath 2>&1 | Tee-Object -FilePath (Join-Path $build 'proof-check.log')
    if ($LASTEXITCODE -ne 0) { throw 'Lean rejected residual module' }
} finally { $env:LEAN_PATH = $previousLeanPath }
if ((Get-FileHash $sourcePath).Hash.ToLower() -ne $sourceHash) { throw 'Source changed during verification' }
$log = Get-Content (Join-Path $build 'proof-check.log') -Raw
if ($log -match 'sorryAx|error:') { throw 'Invalid proof log' }
$theorems = [regex]::Matches($source, '(?m)^theorem\s+(\w+)') | ForEach-Object { $_.Groups[1].Value }
foreach ($name in $theorems) { if (-not $log.Contains("'LeadGuard.Residual.$name' depends on axioms:")) { throw "Missing audit: $name" } }
foreach ($entry in [regex]::Matches($log, 'depends on axioms: \[(.*?)\]')) {
    foreach ($axiomName in $entry.Groups[1].Value.Split(',')) {
        if ($axiomName.Trim() -notin @('propext','Classical.choice','Quot.sound','')) { throw 'Unexpected axiom' }
    }
}
$receipt = [ordered]@{
    result='passed'; exit_code=0; checked_at_utc=[DateTime]::UtcNow.ToString('o'); lean_version=$version
    mathlib_commit=$actualCommit; foundation_source_sha256=$baseReceipt.source_sha256
    foundation_olean_sha256=$baseReceipt.olean_sha256; source_sha256=$sourceHash
    verifier_sha256=(Get-FileHash $PSCommandPath).Hash.ToLower()
    proof_log_sha256=(Get-FileHash (Join-Path $build 'proof-check.log')).Hash.ToLower()
    olean_sha256=(Get-FileHash (Join-Path $build 'ResidualBounds.olean')).Hash.ToLower()
    theorem_names=@($theorems); theorems_checked=@($theorems).Count
    logical_dependencies=@('propext','Classical.choice','Quot.sound'); admitted_proofs=$false; custom_axioms=$false
}
$receipt | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $build 'verification.json') -Encoding utf8
Write-Output "Residual module verification passed: $(@($theorems).Count) theorems"
