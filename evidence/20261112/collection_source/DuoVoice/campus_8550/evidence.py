"""One-command Phase 3 evidence suite. Human quality review/video remain explicit."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from campus_8550.campus import digest, probe, resolve_dataset, save, verify


def network_snapshot(net=Path('/sys/class/net')):
    net = Path(net)
    interfaces, active, errors = [], [], []
    if not net.is_dir():
        errors.append('Network interface state unavailable')
    else:
        for path in sorted(net.iterdir()):
            if path.name == 'lo':
                continue
            try:
                state = (path / 'operstate').read_text().strip()
                try:
                    carrier = (path / 'carrier').read_text().strip()
                except OSError:
                    carrier = None
                row = {'name': path.name, 'operstate': state, 'carrier': carrier}
                interfaces.append(row)
                if state not in {'down', 'lowerlayerdown', 'notpresent'} and (carrier != '0' or state == 'up'):
                    active.append(path.name)
            except OSError as exc:
                errors.append(f'{path.name}: {exc}')
    return {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'interfaces': interfaces,
            'active_interfaces': active, 'errors': errors, 'disconnected': not active and not errors,
            'method': 'Linux non-loopback link/carrier snapshot; physical disconnection must also be shown in the demo video.'}


def require_target(context):
    if context == 'campus' and (platform.system() != 'Linux' or platform.machine().lower() not in {'aarch64', 'arm64'}):
        raise RuntimeError('Campus mode requires Linux ARM64; use --context pc only for a labelled rehearsal')


class NetworkMonitor:
    def __init__(self, output, required):
        self.output, self.required = Path(output), required
        self.stopped = threading.Event()
        self.samples, self.failures = 0, 0
        self.thread = None
        self.error = None

    def start(self):
        snapshot = network_snapshot()
        if self.required and not snapshot['disconnected']:
            raise RuntimeError('Disconnect Ethernet/Wi-Fi on the BOX first; retain ADB over USB. '
                               + json.dumps(snapshot['active_interfaces']))
        self.output.parent.mkdir(parents=True, exist_ok=True)
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        try:
            with self.output.open('x', encoding='utf-8') as stream:
                while True:
                    snapshot = network_snapshot()
                    stream.write(json.dumps(snapshot) + '\n')
                    stream.flush()
                    self.samples += 1
                    self.failures += not snapshot['disconnected']
                    if self.stopped.wait(2):
                        return
        except Exception as exc:
            self.error = f'{type(exc).__name__}: {exc}'

    def stop(self):
        self.stopped.set()
        if self.thread:
            self.thread.join(5)
        return {'required': self.required, 'sample_interval_s': 2, 'samples': self.samples,
                'failed_samples': self.failures,
                'monitor_error': self.error,
                'all_observed_disconnected': bool(self.samples) and self.failures == 0 and not self.error and
                    not (self.thread and self.thread.is_alive()),
                'video_disconnection_proof': 'pending separate operator-supplied video'}


def validate_plan(runs, limit):
    if runs < 1 or limit < 1:
        raise ValueError('runs and limit-per-pair must be positive')


def prepare(pack, suite, context):
    pack, suite = Path(pack).resolve(), Path(suite).resolve()
    require_target(context)
    if suite.exists():
        raise FileExistsError('Use a new suite; raw evidence is never overwritten')
    errors = verify(pack)
    if errors:
        raise ValueError(f'Pack integrity failed: {errors[:5]}')
    rows = resolve_dataset(pack / 'testdata/dataset.jsonl')
    suite.mkdir(parents=True)
    manifest = json.loads((pack / 'manifest.json').read_text(encoding='utf-8'))
    save(suite / 'campus_context.json', {'context': context, 'offline_required': context == 'campus',
         'pack_manifest_sha256': digest(pack / 'manifest.json'),
         'source_build': manifest['metadata'],
         'package_inventory': {'file_count': len(manifest['files']),
                               'logical_bytes': sum(entry['bytes'] for entry in manifest['files'].values())},
         'target_requested': 'HSPTEK KIMQ8550 / QCS8550', 'actual_host': probe(),
         'pipeline_scope': 'CPU on the actual host; native DSP component results are separate',
         'protocol': 'Table 3 of Phase 3 template; three sessions and five JSON files are team collection conventions'})
    (suite / 'dataset_manifest.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    from benchmarks.record_model_sizes import write_outputs
    sizes = write_outputs(ROOT, ROOT, suite / 'sizes')
    if any(group['status'] == 'missing' or not group['weight_bytes'] for group in sizes['model_groups'].values()):
        raise FileNotFoundError('Missing runtime model group')
    sizes['installation']['scope_note'] = 'Application source/model/corpus tree only; sibling .venv, wheelhouse, SDK and test results excluded.'
    save(suite / 'sizes/model_sizes.json', sizes)
    from benchmarks.evidence_suite import refresh_checksums
    refresh_checksums(suite / 'sizes')
    if (pack / 'protocol').is_dir():
        shutil.copytree(pack / 'protocol', suite / 'protocol')
    return suite


def benchmark(pack, suite, context='campus', runs=3, limit=10, playback=False, speaker=None):
    validate_plan(runs, limit)
    require_target(context)
    # Refuse an online campus run before expensive model inventory or inference.
    if context == 'campus' and not network_snapshot()['disconnected']:
        raise RuntimeError('Box network is active/unverified. Use USB ADB and disconnect the box network before measuring.')
    suite = prepare(pack, suite, context)
    os.environ.update(HF_HUB_OFFLINE='1', HF_DATASETS_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                      DUOVOICE_ALLOW_ONLINE_TTS='0', CUDA_VISIBLE_DEVICES='', PYTHONIOENCODING='utf-8')
    monitor = NetworkMonitor(suite / 'network_samples.jsonl', context == 'campus')
    monitor.start()
    code = 1
    try:
        from benchmarks.evidence_suite import run_sessions
        code = run_sessions(suite, runs, limit, not playback, speaker, mode='auto')
    finally:
        save(suite / 'network_observation.json', monitor.stop())
        if (suite / 'session_01/execution_manifest.jsonl').exists():
            export(suite)
    print(f'Phase 3 raw evidence: {suite}', flush=True)
    return code


def export(suite):
    suite = Path(suite).resolve()
    from benchmarks.evidence_suite import export_suite, refresh_checksums
    ux = suite / 'ux_live'
    selected = suite / 'ux_selection.json'
    if selected.is_file():
        from campus_8550.campus import inside
        ux = inside(suite, json.loads(selected.read_text(encoding='utf-8'))['relative_path'])
    if not (ux / 'ux_summary.json').is_file():
        ux = suite / 'ux'
        if not ux.exists():
            ux.mkdir()
            (ux / 'ux_events.jsonl').write_text('', encoding='utf-8')
            save(ux / 'ux_summary.json', {'scenario': 'Prepared factory dialogue about 30 minutes',
                 'build': 'see campus_context.json and source hashes', 'expected_duration_s': 1800})
    export_suite(suite, ux_dir=ux)
    reports = {str(i): json.loads(next(suite.glob(f'{i:02d}_*.json')).read_text(encoding='utf-8')) for i in range(1, 6)}
    quality, timing, sizes, memory, operation = [reports[str(i)] for i in range(1, 6)]
    context_path = suite / 'campus_context.json'
    context = json.loads(context_path.read_text(encoding='utf-8')) if context_path.exists() else {}
    observation = suite / 'network_observation.json'
    network = json.loads(observation.read_text(encoding='utf-8')) if observation.exists() else {}
    video_path = suite / 'video_evidence.json'
    video = json.loads(video_path.read_text(encoding='utf-8')) if video_path.exists() else {}
    pending = []
    if quality['n_unreviewed'] or not quality['n_reviewed']:
        pending.append('quality_review')
    if not operation['completed'] or (operation.get('actual_duration_s') or 0) < 1500:
        pending.append('live_demo')
    if not (video.get('uncut_confirmed') and video.get('network_disconnection_visible') and video.get('file_sha256')):
        pending.append('video')
    if context.get('context') != 'campus' or not network.get('all_observed_disconnected'):
        pending.append('campus_offline_measurement')
    statuses = timing.get('run_status', [])
    if len(statuses) != timing.get('suite_plan', {}).get('requested_sessions') or not statuses or any(r['exit_code'] for r in statuses):
        pending.append('benchmark_sessions')
    if not memory.get('peak_ram_bytes'):
        pending.append('memory')
    status = {'submission_evidence_complete': not pending, 'pending': pending,
              'five_json_reports_exported': True, 'context': context.get('context'),
              'note': 'Complete means the local evidence checklist is filled; it is not organizer acceptance or translation-quality certification.'}
    save(suite / 'evidence_status.json', status)
    stats = timing['groups']['pooled_steady_state']['metrics']['speech_end_to_waveform_ms']
    qtext = (json.dumps(quality['scores'], ensure_ascii=False) if quality['scores'] else
             f'Pending bilingual review; {quality["n_inputs"]} inputs, {quality["n_failed_inputs"]} failed; real examples in CSV/JSON')
    lines = ['# Table 3 evidence draft', '', f'Actual context: {context.get("context", "unrecorded")}. Read campus_context.json for device/software.', '',
             '| Area | Result and method | Evidence reference |', '|---|---|---|',
             f'| Translation quality | {qtext} | 01_translation_quality.json; quality_review.csv |',
             f'| Inference / response time | Last VAD speech frame to full waveform; mean {stats["mean_ms"]} ms, median {stats["median_ms"]}, P95 {stats["p95_ms"]}; n={stats["n_valid"]} steady segments. Component timing is separate. | 02_inference_response_time.json; session_*/utterance_timings.jsonl |',
             f'| Model size | Model resources {sizes.get("all_model_resources_bytes")} bytes; weights/config/installation separated in inventory. | 03_model_size.json; sizes/file_sizes.jsonl |',
             f'| Peak memory | Sampled process-tree RSS {memory.get("peak_ram_bytes")} bytes; VRAM {memory.get("peak_vram_bytes")} (null means unavailable/not measured). | 04_peak_memory.json; measurements/session_*/measurement.json |',
             f'| Device operation & UX | {operation["status"]}; observed duration {operation.get("actual_duration_s")} s. Controls/interruption/recovery retained. | 05_device_operation_ux.json; {operation.get("ux_source_path")} |', '',
             'Pending: ' + ', '.join(pending), '',
             'Five JSON reports are a team convention covering the template rows. Sample subset and repeat count must be reported; they do not represent the hidden test set. Video must be actual, continuous, show network disconnection immediately before live voice-to-voice, and cover the prepared scenario of about 30 minutes.',
             'Piper/ASR native DSP component benchmarks are separate from whole-pipeline response time. Never relabel CPU host data as a QCS8550/NPU result.']
    (suite / 'TABLE_3.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    write_submission_draft(suite, context, video, operation)
    refresh_checksums(suite)
    return status


def write_submission_draft(suite, context, video, operation):
    """Use observed metadata for sections 1–3; leave human-only facts explicit."""
    suite = Path(suite)
    build = context.get('source_build', {})
    manifest_hash = context.get('pack_manifest_sha256')
    fields = {
        'build_id': build.get('build_id') or ('pack-' + manifest_hash[:16] if manifest_hash else 'Unrecorded'),
        'pack_manifest_sha256': manifest_hash,
        'source_commit': build.get('source_commit'),
        'context': context.get('context', 'unrecorded'),
        'benchmark_host': context.get('actual_host', {}),
        'demo_completed': bool(operation.get('completed')),
        'actual_duration_s': operation.get('actual_duration_s'),
        'video_sha256': video.get('file_sha256'),
        'pending_fields': ['registered_team_name', 'actual_demo_device_and_audio_setup',
                           'noise_and_microphone_distance', 'video_duration_and_exchange_timestamps',
                           'judge_accessible_video_package_evidence_links', 'repository_visibility_and_judge_access'],
    }
    save(suite / 'submission_fields.json', fields)
    host = fields['benchmark_host']
    package = context.get('package_inventory', {})
    text = f'''# Prototype submission draft

Draft for transfer into protocol/Phase3_Template_Original.docx. Replace every bracketed field with observed facts. Read evidence_status.json before submission.

## 1. Prototype summary

Team: [registered team name]. Project: DuoVoice.
Submitted build: {fields['build_id']}. Package manifest SHA-256: {manifest_hash or 'Unrecorded'}.
Source commit: {fields['source_commit'] or 'Unrecorded'}; packaged source hashes identify any uncommitted changes.
Language pair prepared: Vietnamese ↔ Mandarin Chinese. Directions actually demonstrated: [confirm from live microphone records and video].
Scenario: a Vietnamese operator and a Mandarin-speaking technician perform a simulated factory handover, including equipment IDs, quantities, negation, fault reporting and confirmation. Script: SCENARIO_30_MIN_VI.md; planned duration about 30 minutes.
Observed dialogue status: {operation.get('status', 'not measured')}; completed: {fields['demo_completed']}; duration: {fields['actual_duration_s']} seconds (null means not measured).
Test conditions: [actual noise, microphone distance, speaker roles, microphone/headphone model and connections].
Benchmark context: {fields['context']}. Recorded benchmark host: {host.get('platform', 'Unrecorded')}; architecture: {host.get('machine', 'Unrecorded')}.
Actual demo device: [confirm board/SoC identity with BTC, RAM, OS/image version and audio setup from video and live runtime.json]. A requested QCS8550 target does not establish the identity of a measured host.
Progress since Phase 2: local two-way recognition, translation and Piper speech output; automatic language direction, conversation controls, offline packaging and traceable performance records. CPU pipeline and optional DSP graph profiles are reported separately. Limitations include recognition/translation errors in technical terms, numbers and negation, turn-taking and unverified acoustic full-duplex.

## 2. Demo video

Video URL: [judge-accessible URL]. Actual video duration: [mm:ss].
Attached original video SHA-256: {fields['video_sha256'] or 'Not attached'}.
Network disconnected at video second: {video.get('network_disconnection_seconds', 'Not recorded')}; demo starts at: {video.get('demo_start_seconds', 'Not recorded')}.
First Vietnamese → Chinese exchange: [mm:ss]. First Chinese → Vietnamese exchange: [mm:ss]. Controls/recovery: [mm:ss]. Scenario end: [mm:ss].
Record the actual box, readable transcript/translation and audio output continuously. Show network disconnection immediately before the demo. Hash and operator confirmation do not independently verify video contents.

## 3. Solution package

### 3.1 Files and access

Offline package URL: [judge-accessible download URL]. File/folder name: [final distributed name]. Version: {fields['build_id']}.
Format: Python source + models + offline Linux ARM64 wheels + launch scripts. Repository: [URL and exact release/commit; visibility and judge access required by the current Brief].
Sealed package inventory: {package.get('file_count', 'Unrecorded')} files, {package.get('logical_bytes', 'Unrecorded')} logical bytes; excludes generated results and the installed venv. Model resources and application installation scope are measured separately in 03_model_size.json.
Contents: source/DuoVoice (application, model/tokenizer/Piper sidecars, corpus); dependencies/cp310 and cp312 (hash-locked ARM64 wheels); bootstrap (virtualenv, private PortAudio/ALSA, Windows ADB); deployment (component tensors, ONNX and DLC); sdk (QAIRT subset); testdata; documents; protocol; launch scripts and results.

### 3.2 Architecture of the demonstrated solution

```text
Box boundary — local CPU runtime
USB mic → capture/VAD/endpoint → Whisper language detection
  → Vietnamese: PhoWhisper-small CT2 INT8 / Chinese: Whisper-small
  → NLLB-200-distilled-600M → Piper vi_VN-vais1000-medium / zh_CN-huayan-medium
  → playback queue → box audio device
Separate optional experiment: ASR encoder / Piper vocoder segment → SNPE DSP → tensors/profile
```

Recorded benchmark runtime versions:
```json
{json.dumps(host.get('packages', {}), ensure_ascii=False, indent=2)}
```
Python: {host.get('python', 'Unrecorded')}. Actual live runtime: see selected UX directory/runtime.json.
Whisper dynamic INT8 is attempted where supported; confirm the loaded backend in raw logs. NLLB uses the packaged CPU configuration; Piper uses local ONNX CPU voices. Benchmark speech cache and online TTS are disabled. UI controls in the CLI: heard, interrupt, pause, resume, note, finish, stop. Qualcomm AI Hub/Device Cloud are development tools, outside the demo runtime. DSP component profiles do not establish a full NPU pipeline or end-to-end acceleration.

### 3.3 Minimum requirements to run this build

Target compatibility prepared: Linux aarch64, Ubuntu 22.04, CPython 3.10 or 3.12. AIBOX reference specification: QCS8550, 16 GB RAM, 128 GB UFS; actual image and peripherals require on-box verification. Lower RAM/CPU configurations are not tested minimums.
Storage: sealed package size above plus an installed venv, output WAVs and results; allow at least 15 GB free as a planning estimate, not a measured minimum. No CUDA/VRAM requirement for the CPU pipeline. SDK/HTP compatibility applies only to the separate DSP experiment.
Audio: USB microphone and speaker/headphones recognized by ALSA/PortAudio on the box. Laptop control: Windows PowerShell, USB data cable, ADB supplied in bootstrap/windows. Optional display: USB-C DP Alt Mode → HDMI adapter; micro-USB console is a separate connection.

### 3.4 Install and run offline

Prepare: copy the complete sealed package to a writable laptop folder, connect box power and USB data, and plug microphone/headphones into the box. Open CHAY_CAMPUS.bat.
Install: choose 1 Prepare. It copies/verifies the package, creates a private venv, installs local hash-locked wheels, checks imports and lists audio devices. Select actual IDs with -Mic and -Speaker if necessary. No source edits are needed.
Disconnect and launch: disable box Wi-Fi and unplug box Ethernet while retaining USB ADB. Choose 2 Benchmark. Record the continuous video and show disconnection immediately before choosing 3 Demo. Wait for models and microphone ready, then follow the scenario in both directions.
Controls: interrupt stops playback; pause/resume controls microphone; note records observed conditions; heard is entered only after hearing output; finish ends a completed scenario, stop preserves an early/incomplete attempt.
Reset/troubleshoot: retain raw errors, check the cable/ADB authorization/audio IDs, and retry using a new suite. Prepare can verify/reuse a complete install; a partial transfer requires a new remote directory. Use 5 Refresh reports then 6 Collect. After bilingual CSV review and attaching the video, use Finish-Evidence.ps1 on the laptop. Keep the box copy until the collected copy is verified.

## 4. Self-recorded test results

Test record: benchmark context recorded at {host.get('created_utc', 'Unrecorded')} UTC; build/device above; Vietnamese → Chinese and Chinese → Vietnamese; frozen dataset_manifest.jsonl with per-input references and source hashes. Report actual attempted counts, failed inputs and warm-up exclusions from the five reports. Conditions: [actual background noise and audio setup].
Evidence folder: [judge-accessible URL containing the complete suite, logs and screenshots].

{(suite / 'TABLE_3.md').read_text(encoding='utf-8')}

Known limitations and next steps: retain all observed failure cases. Verify ARM64 compatibility and audio on the actual box, assess numbers/negation with a bilingual reviewer, and integrate acceleration only after component parity and DSP profiles pass.
Before submitting: make build/device/version consistent across this document, video, package and evidence; complete accessible links and actual conditions; use the current Brief for repository access and final submission rules.
'''
    (suite / 'SUBMISSION_DRAFT.md').write_text(text, encoding='utf-8')
    return fields


def attach_video(suite, source, network_seconds, demo_seconds, uncut):
    suite, source = Path(suite), Path(source).resolve()
    if not source.is_file() or source.stat().st_size == 0:
        raise FileNotFoundError('Provide the actual uncut recording')
    if network_seconds < 0 or demo_seconds < network_seconds:
        raise ValueError('Video timestamps must place network disconnection before demo start')
    save(suite / 'video_evidence.json', {'source_file': str(source), 'file_bytes': source.stat().st_size,
         'file_sha256': digest(source), 'network_disconnection_seconds': network_seconds,
         'demo_start_seconds': demo_seconds, 'uncut_confirmed': uncut,
         'network_disconnection_visible': True, 'verification': 'operator-provided recording and timestamps; content needs review'})
    return export(suite)


def verify_checksums(suite, allow_quality_review=False):
    from campus_8550.campus import inside
    suite = Path(suite).resolve()
    errors = []
    lines = (suite / 'checksums.sha256').read_text(encoding='utf-8').splitlines()
    if not lines:
        raise ValueError('Empty evidence checksums')
    for line in lines:
        expected, relative = line.split('  ', 1)
        path = inside(suite, relative)
        if allow_quality_review and relative == 'quality_review.csv':
            continue
        if not path.is_file() or digest(path) != expected:
            errors.append(relative)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    run = commands.add_parser('benchmark')
    run.add_argument('--pack', type=Path, required=True)
    run.add_argument('--suite', type=Path, required=True)
    run.add_argument('--context', choices=('campus', 'pc'), default='campus')
    run.add_argument('--runs', type=int, default=3)
    run.add_argument('--limit', type=int, default=10)
    run.add_argument('--playback', action='store_true')
    run.add_argument('--speaker', type=int)
    output = commands.add_parser('export')
    output.add_argument('--suite', type=Path, required=True)
    checked = commands.add_parser('verify-checksums')
    checked.add_argument('--suite', type=Path, required=True)
    demo = commands.add_parser('demo')
    demo.add_argument('--suite', type=Path, required=True)
    demo.add_argument('--context', choices=('campus', 'pc'), default='campus')
    demo.add_argument('--minutes', type=float, default=30)
    demo.add_argument('--mic', type=int)
    demo.add_argument('--speaker', type=int)
    video = commands.add_parser('video')
    video.add_argument('--suite', type=Path, required=True)
    video.add_argument('--file', type=Path, required=True)
    video.add_argument('--network-seconds', type=float, required=True)
    video.add_argument('--demo-seconds', type=float, required=True)
    video.add_argument('--confirm-uncut', action='store_true')
    args = parser.parse_args()
    if args.action == 'benchmark':
        return benchmark(args.pack, args.suite, args.context, args.runs, args.limit, args.playback, args.speaker)
    if args.action == 'demo':
        from campus_8550.live_demo import run
        return run(args.suite, args.context, args.minutes, args.mic, args.speaker)
    if args.action == 'verify-checksums':
        errors = verify_checksums(args.suite)
        print(json.dumps({'passed': not errors, 'mismatches': errors}))
        return int(bool(errors))
    errors = verify_checksums(args.suite, allow_quality_review=True)
    if errors:
        raise ValueError(f'Evidence changed before export: {errors[:5]}; restore the original raw files')
    if args.action == 'video':
        report = attach_video(args.suite, args.file, args.network_seconds, args.demo_seconds, args.confirm_uncut)
    else:
        report = export(args.suite)
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Evidence workflow stopped: {exc}', file=sys.stderr)
        raise SystemExit(1)
