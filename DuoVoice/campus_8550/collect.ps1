param(
    [Parameter(Mandatory=$true)][string]$DeviceHost,
    [Parameter(Mandatory=$true)][string]$DeviceUser,
    [string]$RemoteDirectory = '/data/duovoice_campus_8550',
    [Parameter(Mandatory=$true)][string]$Output
)
$ErrorActionPreference = 'Stop'
if ($DeviceHost -notmatch '^[A-Za-z0-9][A-Za-z0-9.-]*$') { throw 'Invalid device host' }
if ($DeviceUser -notmatch '^[a-z_][a-z0-9_-]*$') { throw 'Invalid device user' }
if ($RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$') { throw 'RemoteDirectory must be under /data/duovoice_NAME' }
if (Test-Path -LiteralPath $Output) { throw 'Use a new local output directory' }
$outputPath = (New-Item -ItemType Directory -Path $Output).FullName
$device = "${DeviceUser}@${DeviceHost}"
& scp -r "${device}:$RemoteDirectory/results" $outputPath
if ($LASTEXITCODE -ne 0) { throw 'Result collection failed; keep partial copy and retry to a new directory' }
& scp "${device}:$RemoteDirectory/manifest.json" $outputPath
if ($LASTEXITCODE -ne 0) { throw 'Manifest collection failed' }
Write-Output "Collected raw evidence in $outputPath. Open JSON/WAV files and check completeness before leaving."
