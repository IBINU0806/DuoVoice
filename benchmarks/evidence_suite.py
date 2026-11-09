"""Prepare, run, and export the five fresh evidence logs. No inference on import."""
import argparse
import csv
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.record_model_sizes import digest, write_outputs as model_sizes


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8-sig').splitlines() if line.strip()] if path.exists() else []


def prepare_manifest(path, samples=None):
    path = Path(path)
    if path.exists():
        raise FileExistsError(path)
    if samples is None:
        from dataset_loader import BTCDatasetLoader
        loader = BTCDatasetLoader()
        samples = [{**row, 'pair': pair} for pair in ('vi-zh', 'zh-vi') for row in loader.load_samples(pair)]
    rows, seen = [], set()
    for row in samples:
        audio = Path(row.get('source_audio') or '')
        if not audio.is_file():
            raise FileNotFoundError(f"Missing audio: {row['id']}/{row['pair']}: {audio}")
        key = row['id'], row['pair']
        if key in seen or not row['source'].strip() or not row['target'].strip():
            raise ValueError(f'Duplicate ID or missing reference: {key}')
        seen.add(key)
        rows.append({'sample_id': row['id'], 'pair': row['pair'], 'source_audio': str(audio.resolve()),
                     'source_audio_sha256': digest(audio), 'source_reference': row['source'],
                     'target_reference': row['target'], 'audio_exists': True})
    if not rows:
        raise ValueError('Empty dataset')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
    return rows


def quality_report(suite):
    suite = Path(suite)
    session = suite / 'session_01'
    planned = [r for r in jsonl(session / 'execution_manifest.jsonl') if not r.get('warmup')]
    if not planned:
        raise ValueError('No planned steady-state inputs in session_01')
    segments = jsonl(session / 'utterance_timings.jsonl')
    inputs = {r['input_attempt_id']: r for r in jsonl(session / 'input_results.jsonl')}
    review_path = suite / 'quality_review.csv'
    reviews = {}
    if review_path.exists():
        with review_path.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                key = r['input_attempt_id']
                if key in reviews:
                    raise ValueError(f'Duplicate review: {key}')
                reviews[key] = r
        if set(reviews) != {r['input_attempt_id'] for r in planned}:
            raise ValueError('Review IDs differ from the frozen execution manifest')
    examples, scored = [], []
    for item in planned:
        attempt = item['input_attempt_id']
        rows = [r for r in segments if r['input_attempt_id'] == attempt]
        outcome = inputs.get(attempt, {})
        status = 'ok' if outcome.get('status') == 'ok' and rows and all(r['status'] == 'ok' for r in rows) else 'error'
        row = {'input_attempt_id': attempt, 'sample_id': item['sample_id'], 'pair': item['pair'],
               'source_audio': item.get('source_audio'), 'source_reference': item['source_reference'],
               'target_reference': item['target_reference'],
               'actual_asr': ' '.join(r.get('transcript') or '' for r in rows),
               'actual_translation': ' '.join(r.get('translation') or '' for r in rows),
               'status': status, 'errors': outcome.get('errors', ['missing input result'] if not outcome else []),
               'segments': rows, 'evidence': f'session_01/utterance_timings.jsonl; input_attempt_id={attempt}'}
        review = reviews.get(attempt, {})
        for field in ('sample_id', 'pair', 'source_reference', 'target_reference', 'actual_asr', 'actual_translation', 'status'):
            if review and review.get(field) != str(row[field]):
                raise ValueError(f'Review evidence changed for {attempt}: {field}')
        values = [review.get(k, '').strip() for k in ('accuracy', 'clarity', 'naturalness')]
        row['review'] = {k: review.get(k, '') for k in ('reviewer', 'method', 'accuracy', 'clarity', 'naturalness', 'notes')}
        if any(values):
            if not all(values) or not review.get('reviewer', '').strip() or not review.get('method', '').strip() or not review.get('notes', '').strip():
                raise ValueError(f'Incomplete review identity, scores or notes for {attempt}')
            scores = [float(v) for v in values]
            if any(not math.isfinite(v) or v < 1 or v > 5 or not v.is_integer() for v in scores):
                raise ValueError(f'Scores must be integers 1..5 for {attempt}')
            scored.append(scores)
        examples.append(row)
    if not review_path.exists():
        fields = ['input_attempt_id', 'sample_id', 'pair', 'source_audio', 'source_reference', 'target_reference',
                  'actual_asr', 'actual_translation', 'status', 'reviewer', 'method', 'accuracy', 'clarity', 'naturalness', 'notes']
        with review_path.open('x', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); writer.writeheader()
            writer.writerows({**r, **r['review']} for r in examples)
    result = {'timestamp_utc': datetime.now(timezone.utc).isoformat(),
              'test_set': 'Frozen dataset_manifest.jsonl; session_01 steady-state input attempts, including failed/missing results.',
              'manifest_sha256': digest(session / 'execution_manifest.jsonl'),
              'metric': 'Reviewer rubric 1..5 per input: accuracy (meaning), clarity (understandability), naturalness (idiomatic target language). No automatic semantic score.',
              'n_inputs': len(examples), 'n_failed_inputs': sum(r['status'] != 'ok' for r in examples),
              'n_reviewed': len(scored), 'n_unreviewed': len(examples) - len(scored),
              'scores': {f'{name}_mean': sum(r[i] for r in scored) / len(scored)
                         for i, name in enumerate(('accuracy', 'clarity', 'naturalness'))} if scored else None,
              'score_denominator': 'Reviewed inputs only; report coverage and failures separately. Ratings are reviewer judgments, not percent accuracy.',
              'examples_and_failures': examples}
    metadata_path = session / 'run_metadata.json'
    metadata = json.loads(metadata_path.read_text(encoding='utf-8-sig')) if metadata_path.exists() else {}
    result['observed_interval'] = {k: metadata.get(k) for k in ('started_at_utc', 'started_at_local', 'completed_at_utc', 'completed_at_local')}
    save(suite / '01_translation_quality.json', result)
    return result


def memory_report(suite):
    suite = Path(suite)
    sessions = []
    for path in sorted((suite / 'measurements').glob('session_*/measurement.json')):
        sessions.append({'session': path.parent.name, 'evidence': path.relative_to(suite).as_posix(),
                         **json.loads(path.read_text(encoding='utf-8-sig'))})
    ram = [r['process_tree_peak_rss_bytes'] for r in sessions if r.get('process_tree_peak_rss_bytes') is not None]
    vram = [r['nvidia_vram']['peak_process_tree_bytes'] for r in sessions
            if r.get('nvidia_vram', {}).get('peak_process_tree_bytes') is not None]
    result = {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'unit': 'bytes',
              'peak_ram_bytes': max(ram) if ram else None, 'peak_vram_bytes': max(vram) if vram else None,
              'peak_ram_MB': max(ram) / 1e6 if ram else None, 'peak_ram_GiB': max(ram) / (1024 ** 3) if ram else None,
              'peak_vram_MB': max(vram) / 1e6 if vram else None, 'peak_vram_GiB': max(vram) / (1024 ** 3) if vram else None,
              'method': 'psutil process-tree sampled RSS, default 100 ms, whole child command lifecycle including model hashing/loading, warmup, inference, playback and shutdown. Sum of RSS can double-count shared pages; brief peaks may be missed.',
              'vram_scope': 'Optional nvidia-smi per-process used GPU memory, sampled separately at 1 s. WDDM/unsupported/no GPU: unavailable, never assumed zero. CPU-only applicability must be checked against session runtime device metadata.',
              'sessions': sessions}
    save(suite / '04_peak_memory.json', result)
    return result


def run_sessions(suite, runs=3, limit=None, no_playback=False, speaker_device=None, mode='auto', sample_vram=False):
    suite = Path(suite).resolve()
    if runs < 1 or (limit is not None and limit < 1):
        raise ValueError('runs and limit must be positive')
    if list(suite.glob('session_*')):
        raise FileExistsError('Existing sessions; use a new suite to avoid mixing builds')
    save(suite / 'run_plan.json', {'requested_sessions': runs, 'limit_per_pair': limit,
                                 'mode': mode, 'playback_requested': not no_playback,
                                 'speaker_device': speaker_device, 'sample_nvidia_vram': sample_vram})
    results = []
    for i in range(1, runs + 1):
        name = f'session_{i:02d}'
        command = [sys.executable, str(ROOT / 'benchmarks/measure_run.py'), '--output-dir', str(suite / 'measurements' / name), '--deny-python-network']
        if sample_vram:
            command.append('--sample-nvidia-vram')
        command += ['--', sys.executable, str(ROOT / 'benchmarks/run_response_time_benchmark.py'),
                    '--manifest', str(suite / 'dataset_manifest.jsonl'), '--output-dir', str(suite / name),
                    '--session-id', name, '--run-index', str(i), '--mode', mode]
        if limit is not None:
            command += ['--limit', str(limit)]
        if no_playback:
            command += ['--no-playback']
        if speaker_device is not None:
            command += ['--speaker-device', str(speaker_device)]
        code = subprocess.run(command, cwd=ROOT).returncode
        results.append({'session': name, 'exit_code': code})
        save(suite / 'run_status.json', results)
        if code:
            return code
    return 0


def export_suite(suite, ux_dir=None):
    from benchmarks.analyze_response_time import write_outputs
    suite = Path(suite)
    quality_report(suite)
    timing = write_outputs(suite)
    timing['suite_plan'] = json.loads((suite / 'run_plan.json').read_text(encoding='utf-8-sig'))
    timing['run_status'] = json.loads((suite / 'run_status.json').read_text(encoding='utf-8-sig'))
    timing['definitions'] = {
        'asr_ms': 'asr_start -> asr_end; language detection separately recorded',
        'nmt_ms': 'translation_start -> translation_end',
        'tts_ms': 'Sum of compute intervals for generated chunks; tts_wall_ms may include playback backpressure',
        'speech_end_to_waveform_ms': 'Last VAD speech frame -> full waveform_ready; includes endpoint/queue',
        'speech_end_to_playback_ms': 'Last VAD speech frame -> first driver-estimated playback onset; not acoustic onset',
        'statistics': 'ms; per utterance segment; mean, median, P95 nearest-rank; exclude warmup from steady-state'}
    save(suite / '02_inference_response_time.json', timing)
    size = json.loads((suite / 'sizes/model_sizes.json').read_text(encoding='utf-8-sig'))
    save(suite / '03_model_size.json', size)
    memory_report(suite)
    suite = suite.resolve()
    if ux_dir is not None:
        target_ux = Path(ux_dir).resolve()
    elif (suite / 'ux_user_microphone' / 'ux_summary.json').exists():
        target_ux = (suite / 'ux_user_microphone').resolve()
    else:
        target_ux = (suite / 'ux').resolve()
    from benchmarks.record_device_ux import write_outputs as write_ux_outputs
    summary = write_ux_outputs(target_ux)
    try:
        rel = target_ux.relative_to(suite).as_posix()
    except ValueError:
        rel = target_ux.as_posix()
    summary['ux_source_path'] = rel
    save(suite / '05_device_operation_ux.json', summary)
    refresh_checksums(suite)


def refresh_checksums(suite):
    suite = Path(suite)
    (suite / 'checksums.sha256').write_text(''.join(
        f'{digest(p)}  {p.relative_to(suite).as_posix()}\n' for p in sorted(suite.rglob('*'))
        if p.is_file() and p != suite / 'checksums.sha256'), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'run', 'quality', 'export'])
    parser.add_argument('--suite-dir', type=Path, required=True)
    parser.add_argument('--installation', type=Path, default=ROOT)
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--limit', type=int)
    parser.add_argument('--mode', choices=['auto', 'manual'], default='auto')
    parser.add_argument('--no-playback', action='store_true')
    parser.add_argument('--speaker-device', type=int)
    parser.add_argument('--sample-nvidia-vram', action='store_true')
    parser.add_argument('--ux-dir', type=Path, help='Path to UX session folder to export as 05_device_operation_ux.json')
    args = parser.parse_args()
    suite = args.suite_dir.resolve()
    if args.action == 'prepare':
        suite.mkdir(parents=True, exist_ok=False)
        # Inventory first: the newly created suite contains no evidence to count as installation bytes.
        sizes = model_sizes(ROOT, args.installation, suite / 'sizes')
        missing = [k for k, v in sizes['model_groups'].items() if v['status'] == 'missing' or not v['weight_bytes']]
        if missing:
            raise FileNotFoundError(f'Missing model groups: {missing}')
        prepare_manifest(suite / 'dataset_manifest.jsonl')
        shutil.copyfile(ROOT / 'docs/EVIDENCE_RUNBOOK_VI.md', suite / 'protocol.md')
        print(f'Prepared {suite}; no inference has run.')
    elif args.action == 'run':
        raise SystemExit(run_sessions(suite, args.runs, args.limit, args.no_playback, args.speaker_device, args.mode, args.sample_nvidia_vram))
    elif args.action == 'quality':
        quality_report(suite); refresh_checksums(suite)
    else:
        export_suite(suite, ux_dir=args.ux_dir)


if __name__ == '__main__':
    main()
