param(
    [string]$Suite = '',
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
$env:PYTHONIOENCODING = 'utf-8'
if (-not $Suite) { $Suite = Read-Host 'Paste the collected evidence suite folder (contains quality_review.csv)' }
$suitePath = (Resolve-Path -LiteralPath $Suite).Path
if (-not (Test-Path -LiteralPath (Join-Path $suitePath 'campus_context.json'))) {
    throw 'Choose the evidence suite itself, not its parent results folder.'
}
$runner = Join-Path $PSScriptRoot 'source\DuoVoice\campus_8550\evidence.py'
if (-not (Test-Path -LiteralPath $runner)) { $runner = Join-Path $PSScriptRoot 'evidence.py' }
if (-not (Test-Path -LiteralPath $runner)) { throw 'Restore the complete source package.' }
& $Python -X utf8 $runner export --suite $suitePath
if ($LASTEXITCODE -ne 0) { throw 'Export failed. Keep raw evidence and correct the reported issue.' }
& $Python -X utf8 $runner verify-checksums --suite $suitePath
if ($LASTEXITCODE -ne 0) { throw 'Evidence checksum verification failed.' }
Write-Host "Benchmark report: $suitePath\BENCHMARK.md"
