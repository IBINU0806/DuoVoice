param(
    [ValidateSet('Menu','Prepare','Benchmark','Demo','Components','Export','Collect')][string]$Action = 'Menu',
    [string]$Pack = $PSScriptRoot,
    [ValidateSet('adb','ssh')][string]$Transport = 'adb',
    [string]$Serial = '',
    [string]$DeviceHost = '',
    [string]$DeviceUser = 'root',
    [string]$RemoteDirectory = '',
    [string]$Python = 'python',
    [int]$Runs = 3,
    [int]$Limit = 10,
    [int]$Mic = -1,
    [int]$Speaker = -1
)
$ErrorActionPreference = 'Stop'
if ($Serial -and $Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Invalid ADB serial' }
if ($DeviceHost -and $DeviceHost -notmatch '^[A-Za-z0-9][A-Za-z0-9.-]*$') { throw 'Invalid device host' }
if ($DeviceUser -notmatch '^[a-z_][a-z0-9_-]*$') { throw 'Invalid device user' }
if ($RemoteDirectory -and $RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$') { throw 'Invalid remote directory' }
if ($Runs -lt 1 -or $Limit -lt 1 -or $Mic -lt -1 -or $Speaker -lt -1) { throw 'Invalid benchmark/audio settings' }
$utf8 = New-Object System.Text.UTF8Encoding $false
$OutputEncoding = $utf8
try { [Console]::InputEncoding = $utf8; [Console]::OutputEncoding = $utf8 } catch { Write-Verbose 'Console encoding is managed by the calling terminal.' }
$packPath = (Resolve-Path -LiteralPath $Pack).Path
$statePath = Join-Path $packPath 'results\operator_connection.json'
$saved = $null
if (Test-Path -LiteralPath $statePath) {
    $saved = Get-Content -Raw -Encoding utf8 -LiteralPath $statePath | ConvertFrom-Json
    if (-not $RemoteDirectory) { $RemoteDirectory = $saved.remote_directory }
    if (-not $Serial -and $Transport -eq 'adb') { $Serial = $saved.serial }
}
if (-not $RemoteDirectory) { $RemoteDirectory = '/data/duovoice_' + (Get-Date -Format 'yyyyMMdd_HHmmss') }
if ($RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$') { throw 'Invalid saved remote directory' }
if ($Serial -and $Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Invalid ADB serial' }
$suite = if ($saved -and $saved.suite) { $saved.suite } else { '' }
if ($suite -and $suite -notmatch '^results/evidence_[0-9_]+$') { throw 'Invalid saved suite path' }
$adb = $null

function Save-Connection {
    New-Item -ItemType Directory -Force (Split-Path $statePath) | Out-Null
    @{remote_directory=$RemoteDirectory;serial=$Serial;suite=$suite;transport=$Transport} | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath $statePath
}

function Connect-Device {
    if ($Transport -eq 'adb') {
        $command = Get-Command adb -ErrorAction SilentlyContinue
        if ($command) { $script:adb = $command.Source }
        else {
            $candidate = Join-Path $packPath 'bootstrap\windows\adb.exe'
            if (-not (Test-Path -LiteralPath $candidate)) { $candidate = Join-Path (Split-Path $packPath) 'DuoVoice\adb.exe' }
            if (-not (Test-Path -LiteralPath $candidate)) { throw 'ADB missing. Restore bootstrap/windows/adb.exe from the prepared pack or install Android Platform Tools.' }
            $script:adb = $candidate
        }
        if (-not $script:Serial) {
            $devices = @(& $script:adb devices | ForEach-Object { if ($_ -match '^(\S+)\s+device$') { $matches[1] } })
            if ($devices.Count -ne 1) { throw 'Connect exactly one authorized USB device, or pass -Serial from adb devices.' }
            $script:Serial = $devices[0]
        }
        & $script:adb -s $script:Serial get-state
        if ($LASTEXITCODE -ne 0) { throw 'ADB connection failed' }
    } elseif (-not $DeviceHost) { throw 'SSH requires -DeviceHost. Use USB ADB for physically offline measurements.' }
}

function Invoke-Box([string]$Command, [switch]$Interactive) {
    if ($Transport -eq 'adb') {
        if ($Interactive) { & $script:adb -s $script:Serial shell -t $Command }
        else { & $script:adb -s $script:Serial shell $Command }
    } else { & ssh -t "${DeviceUser}@${DeviceHost}" $Command }
    if ($LASTEXITCODE -ne 0) { throw 'Box command stopped. Read the error; raw logs remain in results.' }
}

function Run-Action([string]$Selected) {
    Connect-Device
    if ($Selected -in @('Benchmark','Demo','Components') -and $Transport -ne 'adb') {
        throw 'Offline test cannot depend on SSH over the disconnected network. Use -Transport adb with the same -RemoteDirectory, or run run_box.sh at the box console.'
    }
    switch ($Selected) {
        'Prepare' {
            $localHash = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $packPath 'manifest.json')).Hash.ToLowerInvariant()
            if ($Transport -eq 'adb') {
                $remoteHash = (& $script:adb -s $script:Serial shell "sha256sum '$RemoteDirectory/manifest.json' 2>/dev/null") -join ''
                if ($remoteHash -notmatch "^$localHash\s") {
                    Invoke-Box "test ! -e '$RemoteDirectory' && mkdir -p '$RemoteDirectory'"
                    foreach ($entry in Get-ChildItem -LiteralPath $packPath -Force | Where-Object { $_.Name -notin @('results','.venv','.native','__pycache__') }) {
                        & $script:adb -s $script:Serial push $entry.FullName "$RemoteDirectory/"
                        if ($LASTEXITCODE -ne 0) { throw 'ADB copy failed. Keep partial files; choose a new -RemoteDirectory for a fresh transfer.' }
                    }
                }
                Invoke-Box "mkdir -p '$RemoteDirectory/results'"
            } else {
                & (Join-Path $packPath 'transfer.ps1') -Pack $packPath -Python $Python -DeviceHost $DeviceHost -DeviceUser $DeviceUser -RemoteDirectory $RemoteDirectory
            }
            Save-Connection
            Invoke-Box "cd '$RemoteDirectory' && bash run_box.sh prepare" -Interactive
        }
        'Benchmark' {
            $script:suite = 'results/evidence_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
            Save-Connection
            Invoke-Box "cd '$RemoteDirectory' && bash run_box.sh benchmark --suite '$suite' --runs $Runs --limit $Limit" -Interactive
        }
        'Demo' {
            if (-not $suite) { throw 'Run Benchmark first so the live demo belongs to the same evidence suite.' }
            $audioArgs = ''
            if ($Mic -ge 0) { $audioArgs += " --mic $Mic" }
            if ($Speaker -ge 0) { $audioArgs += " --speaker $Speaker" }
            Invoke-Box "cd '$RemoteDirectory' && bash run_box.sh demo --suite '$suite' --minutes 30$audioArgs" -Interactive
        }
        'Components' {
            $output = 'results/native_' + (Get-Date -Format 'yyyyMMdd_HHmmss')
            Invoke-Box "cd '$RemoteDirectory' && bash run_box.sh components --output '$output'" -Interactive
        }
        'Export' {
            if (-not $suite) { throw 'Run Benchmark first.' }
            Invoke-Box "cd '$RemoteDirectory' && bash run_box.sh export --suite '$suite'" -Interactive
        }
        'Collect' {
            $output = Join-Path (Split-Path $packPath) ('campus_results_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
            if ($Transport -eq 'adb') {
                New-Item -ItemType Directory -Path $output | Out-Null
                & $script:adb -s $script:Serial pull "$RemoteDirectory/results" $output
                if ($LASTEXITCODE -ne 0) { throw 'ADB collection failed; retain the partial copy.' }
            } else {
                & (Join-Path $packPath 'collect.ps1') -DeviceHost $DeviceHost -DeviceUser $DeviceUser -RemoteDirectory $RemoteDirectory -Output $output
            }
            Write-Host "Collected evidence: $output"
            foreach ($evidence in Get-ChildItem -LiteralPath (Join-Path $output 'results') -Directory -Filter 'evidence_*') {
                if (Test-Path -LiteralPath (Join-Path $evidence.FullName 'checksums.sha256')) {
                    & $Python (Join-Path $packPath 'source\DuoVoice\campus_8550\evidence.py') verify-checksums --suite $evidence.FullName
                    if ($LASTEXITCODE -ne 0) { throw 'Copied evidence failed checksum verification; keep the box copy.' }
                }
            }
            Write-Host 'Keep the entire suite. Review quality_review.csv and attach the actual uncut video before submission.'
        }
    }
}

if ($Action -ne 'Menu') { Run-Action $Action; exit 0 }
while ($true) {
    Write-Host "`nOneVoice Phase 3 | USB ADB | $RemoteDirectory"
    Write-Host '1 Prepare/copy/install offline'
    Write-Host '2 Benchmark -> five JSON reports + Table 3'
    Write-Host '3 Live dialogue/video (~30 min)'
    Write-Host '4 DSP component profiles (separate from pipeline)'
    Write-Host '5 Refresh evidence reports'
    Write-Host '6 Collect to laptop'
    Write-Host '0 Exit'
    $choice = Read-Host 'Choose'
    if ($choice -eq '0') { break }
    $actions = @{'1'='Prepare';'2'='Benchmark';'3'='Demo';'4'='Components';'5'='Export';'6'='Collect'}
    if ($actions.ContainsKey($choice)) {
        try { Run-Action $actions[$choice] } catch { Write-Warning $_.Exception.Message }
    }
}
