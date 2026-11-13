param([string]$RemoteDirectory='', [string]$Serial='', [int]$Mic=15, [int]$Speaker=12,
      [ValidateRange(1,600)][int]$ReadyTimeoutSeconds=300)
$ErrorActionPreference='Stop'
if ($RemoteDirectory -and $RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$') { throw 'Invalid remote directory' }
if ($Serial -and $Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Invalid serial' }
$env:PYTHONUTF8='1'; $env:PYTHONIOENCODING='utf-8'
$root=$PSScriptRoot
$python=Join-Path $root 'DuoVoice\myenv\Scripts\python.exe'
$bridge=Join-Path $root 'DuoVoice\campus_8550\usb_audio_bridge.py'
$adb=Join-Path $root 'campus_8550_ready_20261112\bootstrap\windows\adb.exe'
foreach($candidate in @('campus_8550_ready\results\operator_connection.json','campus_8550_ready_20261112\results\operator_connection.json')) {
    $path=Join-Path $root $candidate
    if(Test-Path -LiteralPath $path) {
        $saved=Get-Content -Raw -Encoding UTF8 -LiteralPath $path | ConvertFrom-Json
        if(-not $RemoteDirectory) { $RemoteDirectory=$saved.remote_directory }
        if(-not $Serial) { $Serial=$saved.serial }
        break
    }
}
if($RemoteDirectory -notmatch '^/data/duovoice_[A-Za-z0-9_-]+$' -or $Serial -notmatch '^[A-Za-z0-9._:-]+$') { throw 'Prepare the campus connection first or supply -RemoteDirectory and -Serial.' }
foreach($file in @($python,$bridge,$adb)) { if(-not(Test-Path -LiteralPath $file)) { throw "Missing file: $file" } }
function ADB-Check { if($LASTEXITCODE -ne 0) { throw 'ADB operation failed; read the preceding error.' } }
& $adb -s $Serial get-state; ADB-Check
$links=(& $adb -s $Serial shell 'ss -ltn') -join "`n"
if($links -match ':28855\s') { throw 'Audio bridge is already running. Use the existing window; finish or stop it before starting another.' }
$forward=(& $adb forward --list) -join "`n"
if($forward -notmatch "(?m)^$([regex]::Escape($Serial))\s+tcp:28855\s+tcp:28855\s*$") {
    & $adb -s $Serial forward --no-rebind tcp:28855 tcp:28855; ADB-Check
}
$stamp=Get-Date -Format 'yyyyMMdd_HHmmss'
$output=Join-Path $root "campus_results_usb_audio_$stamp"
New-Item -ItemType Directory -Path $output | Out-Null
$remote="$RemoteDirectory/results/usb_audio_laptop_$stamp"
& $adb -s $Serial shell "mkdir '$remote'"; ADB-Check
& $adb -s $Serial push $bridge "$remote/usb_audio_bridge.py"; ADB-Check
$command="cd '$RemoteDirectory' && echo " + '$$' + " > '$remote/server.pid' && exec env LD_LIBRARY_PATH=$RemoteDirectory/.native/usr/lib/aarch64-linux-gnu DUOVOICE_PORTAUDIO_LIBRARY=$RemoteDirectory/.native/usr/lib/aarch64-linux-gnu/libportaudio.so.2 PYTHONPATH=$RemoteDirectory/bootstrap:$RemoteDirectory/source/DuoVoice .venv/bin/python $remote/usb_audio_bridge.py server --pack . --output $remote/evidence"
$server=$null
$clientExit=1
try {
    $server=Start-Process -FilePath $adb -ArgumentList @('-s',$Serial,'shell','-n','-T',('"'+$command+'"')) -RedirectStandardOutput (Join-Path $output 'box_stdout.log') -RedirectStandardError (Join-Path $output 'box_stderr.log') -WindowStyle Hidden -PassThru
    Write-Host 'Loading models on AIBox. Keep box network disconnected and USB connected...'
    $deadline=(Get-Date).AddSeconds($ReadyTimeoutSeconds)
    while($true) {
        if($server.HasExited) { Get-Content (Join-Path $output 'box_stderr.log') -Tail 15; throw 'Box audio server stopped.' }
        & $adb -s $Serial shell "test -f '$remote/evidence/ready.json'"
        if($LASTEXITCODE -eq 0) { break }
        if((Get-Date) -gt $deadline) { throw "Box not ready; logs: $output" }
        Start-Sleep -Seconds 2
    }
    & $python -X utf8 $bridge client --mic $Mic --speaker $Speaker --output (Join-Path $output 'laptop')
    $clientExit=$LASTEXITCODE
} finally {
    if($server -and -not $server.HasExited -and -not $server.WaitForExit(5000)) {
        $taskRemotePid=((& $adb -s $Serial shell "cat '$remote/server.pid'") -join '').Trim()
        if($taskRemotePid -match '^[0-9]+$') {
            & $adb -s $Serial shell "if grep -Fq '$remote/usb_audio_bridge.py' /proc/$taskRemotePid/cmdline; then kill -INT $taskRemotePid; fi"
        }
        if(-not $server.WaitForExit(15000)) { Write-Warning "Box server may still be stopping; owned PID $taskRemotePid, log folder $remote" }
    }
    & $adb -s $Serial pull $remote (Join-Path $output 'box')
    Write-Host "Audio evidence: $output"
}
if($clientExit -ne 0) { throw 'Audio client stopped with an error. Logs were retained.' }
