param(
    [Parameter(Mandatory=$true)][string]$Pack,
    [Parameter(Mandatory=$true)][string]$DeviceHost,
    [Parameter(Mandatory=$true)][string]$DeviceUser,
    [string]$RemoteDirectory = '/data/duovoice_campus_8550',
    [string]$Python = 'python'
)
$ErrorActionPreference = 'Stop'
if ($DeviceHost -notmatch '^[A-Za-z0-9][A-Za-z0-9.-]*$') { throw 'Invalid device host' }
if ($DeviceUser -notmatch '^[a-z_][a-z0-9_-]*$') { throw 'Invalid device user' }
if ($RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$') { throw 'RemoteDirectory must be under /data/duovoice_NAME' }
$packPath = (Resolve-Path -LiteralPath $Pack).Path
$cli = Join-Path $packPath 'source\DuoVoice\campus_8550\campus.py'
& $Python $cli verify --pack $packPath
if ($LASTEXITCODE -ne 0) { throw 'Pack verification failed' }
$device = "${DeviceUser}@${DeviceHost}"
# Create a new team directory; an existing destination is deliberately refused.
& ssh $device "test ! -e '$RemoteDirectory' && mkdir '$RemoteDirectory'"
if ($LASTEXITCODE -ne 0) { throw 'Cannot create a new remote directory; choose a new team path' }
foreach ($entry in Get-ChildItem -LiteralPath $packPath -Force) {
    & scp -r $entry.FullName "${device}:$RemoteDirectory/"
    if ($LASTEXITCODE -ne 0) { throw "Transfer failed: $($entry.Name). Keep partial files for diagnosis; do not rerun into this directory." }
}
Write-Output "Copied to ${device}:$RemoteDirectory. Verify the manifest on the box before setup."
