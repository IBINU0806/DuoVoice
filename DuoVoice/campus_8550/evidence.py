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
    save(suite / 'campus_context.json', {'context': context, 'offline_required': context == 'campus',
         'pack_manifest_sha256': digest(pack / 'manifest.json'),
         'source_build': json.loads((pack / 'manifest.json').read_text(encoding='utf-8'))['metadata'],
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
    refresh_checksums(suite)
    return status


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


def verify_checksums(suite):
    from campus_8550.campus import inside
    suite = Path(suite).resolve()
    errors = []
    lines = (suite / 'checksums.sha256').read_text(encoding='utf-8').splitlines()
    if not lines:
        raise ValueError('Empty evidence checksums')
    for line in lines:
        expected, relative = line.split('  ', 1)
        path = inside(suite, relative)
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
