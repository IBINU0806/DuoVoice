param(
    [string]$Suite = '',
    [string]$Python = 'python',
    [string]$VideoFile = '',
    [double]$NetworkSeconds = -1,
    [double]$DemoSeconds = -1,
    [switch]$ConfirmUncut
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
if ($VideoFile) {
    if (-not $ConfirmUncut -or $NetworkSeconds -lt 0 -or $DemoSeconds -lt $NetworkSeconds -or
        [double]::IsNaN($NetworkSeconds) -or [double]::IsInfinity($NetworkSeconds) -or
        [double]::IsNaN($DemoSeconds) -or [double]::IsInfinity($DemoSeconds)) {
        throw 'Supply observed network/demo seconds and -ConfirmUncut for the actual continuous recording.'
    }
    $videoPath = (Resolve-Path -LiteralPath $VideoFile).Path
    & $Python -X utf8 $runner video --suite $suitePath --file $videoPath --network-seconds $NetworkSeconds --demo-seconds $DemoSeconds --confirm-uncut
} else {
    & $Python -X utf8 $runner export --suite $suitePath
}
if ($LASTEXITCODE -ne 0) { throw 'Export failed. Keep raw evidence and correct the reported issue.' }
& $Python -X utf8 $runner verify-checksums --suite $suitePath
if ($LASTEXITCODE -ne 0) { throw 'Evidence checksum verification failed.' }
Write-Host "Reports and sections 1-4 draft: $suitePath"
Write-Host 'Review SUBMISSION_DRAFT.md and evidence_status.json. Complete bilingual quality review, actual conditions and judge-accessible links.'
