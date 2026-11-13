"""Timestamp operator observations during an actual device scenario."""
import argparse
import csv
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import hashlib
import math
from pathlib import Path
import shutil
import sys
import time

EVENTS = {'scenario_start', 'scenario_end', 'control', 'interruption', 'recovery', 'note', 'video_sync'}


def _summary(events, scenario, build, expected_duration_s):
    start = next((e for e in events if e['event'] == 'scenario_start'), None)
    end = next((e for e in events if e['event'] == 'scenario_end'), None)
    ordered = start is not None and end is not None and events.index(start) < events.index(end)
    valid = (ordered and
             start.get('elapsed_s') is not None and end.get('elapsed_s') is not None and
             end['elapsed_s'] >= start['elapsed_s'])
    invalid_time = ordered and start.get('elapsed_s') is not None and end.get('elapsed_s') is not None and not valid
    status = end.get('outcome', 'incomplete') if ordered and not invalid_time else 'incomplete'
    if status not in {'completed', 'aborted', 'partial_verification'}:
        status = 'incomplete'
    return {'scenario': scenario, 'build': build, 'status': status, 'attempted': start is not None,
            'completed': status == 'completed', 'actual_duration_s': end['elapsed_s'] - start['elapsed_s'] if valid else None,
            'expected_duration_s': expected_duration_s,
            'started_at_local': start['timestamp_local'] if start else None,
            'ended_at_local': end['timestamp_local'] if end else None,
            'method': 'Operator observations timestamped at entry with monotonic clock; not automatic UI verification.',
            'event_counts': {name: sum(e['event'] == name for e in events) for name in EVENTS}, 'events': events}


def _write(output, summary):
    (output / 'ux_summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Device operation & UX', '', summary['method'], '',
             f"Scenario: {summary['scenario']}", f"Build: {summary['build']}",
             f"Status: {summary['status']}; completed: {summary['completed']}",
             f"Actual dialogue duration (s): {summary['actual_duration_s']}", '']
    if 'records' in summary:
        lines += ['## Microphone records', '', 'Driver playback is a software estimate, not acoustic onset.', '',
                  '| Record | Pair | Transcript | Translation | ASR ms | NMT ms | TTS ms | Waveform ms | Driver playback ms | TTS backend |',
                  '|---|---|---|---|---:|---:|---:|---:|---:|---|']
        for index, row in enumerate(summary['records'], 1):
            cells = [index] + [row.get(key) for key in ('pair', 'transcript', 'translation', 'asr_ms', 'nmt_ms', 'tts_ms',
                                                        'speech_end_to_waveform_ms', 'speech_end_to_playback_ms', 'tts_backend')]
            lines.append('| ' + ' | '.join(f'{v:.3f}' if isinstance(v, float) else str(v).replace('|', '\\|').replace('\n', ' ') for v in cells) + ' |')
        lines += ['', summary['tts_cache_notes'], '',
                  'Operator confirmations: ' + json.dumps(summary.get('operator_retrospective_confirmation', {}), ensure_ascii=False),
                  'Application lifecycle (not dialogue duration): ' + json.dumps(summary.get('application_lifecycle', {}), ensure_ascii=False),
                  'Evidence: ' + json.dumps(summary['evidence_source'], ensure_ascii=False), '']
    lines += ['## Events', '']
    lines += [f"- {e.get('timestamp_local') or 'timestamp unknown'} {e['event']}: {e.get('note', '')}" for e in summary['events']]
    (output / 'device_operation_ux_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    with (output / 'video_index.csv').open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f); writer.writerow(['timestamp_local', 'elapsed_s', 'video_seconds', 'note'])
        writer.writerows([e['timestamp_local'], e['elapsed_s'], e['video_seconds'], e['note']]
                         for e in summary['events'] if e['event'] == 'video_sync')


def record_session(output, scenario, build, commands=None, expected_duration_s=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    events, started = [], time.monotonic()
    print('Enter observed events: scenario_start; control NOTE; interruption NOTE; recovery NOTE; note TEXT;')
    print('scenario_end completed|aborted NOTE; optional video_sync SECONDS NOTE. Enter quit to save.')
    try:
        with (output / 'ux_events.jsonl').open('x', encoding='utf-8') as log:
            for line in (sys.stdin if commands is None else commands):
                parts = line.strip().split(maxsplit=1)
                if not parts:
                    continue
                name, note = parts[0], parts[1] if len(parts) > 1 else ''
                if name == 'quit':
                    break
                if name not in EVENTS:
                    print(f'Unknown event: {name}'); continue
                extra = {}
                if name == 'video_sync':
                    try:
                        value, *rest = note.split(maxsplit=1)
                        seconds = float(value)
                        if not math.isfinite(seconds) or seconds < 0:
                            raise ValueError()
                    except ValueError:
                        print('video_sync requires non-negative seconds'); continue
                    extra['video_seconds'], note = seconds, rest[0] if rest else ''
                if name == 'scenario_start' and any(e['event'] == name for e in events):
                    print('Scenario already started'); continue
                if name == 'scenario_end':
                    if not note:
                        print('Use scenario_end completed|aborted NOTE'); continue
                    outcome, *rest = note.split(maxsplit=1)
                    if outcome not in {'completed', 'aborted'}:
                        print('Use scenario_end completed|aborted NOTE'); continue
                    extra['outcome'] = outcome
                now = datetime.now(timezone.utc)
                row = {'event': name, 'note': note, 'elapsed_s': time.monotonic() - started,
                       'timestamp_utc': now.isoformat(),
                       'timestamp_local': now.astimezone(timezone(timedelta(hours=7))).isoformat(), **extra}
                events.append(row); log.write(json.dumps(row, ensure_ascii=False) + '\n'); log.flush()
                print(f"Recorded {name} at {row['timestamp_local']}")
                if name == 'scenario_end':
                    break
    except KeyboardInterrupt:
        print('Interrupted; saving incomplete observations.')
    finally:
        summary = _summary(events, scenario, build, expected_duration_s)
        _write(output, summary)
    return summary


def export_session(source, output):
    source, output = Path(source), Path(output)
    summary = summarize_session(source)
    output.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source / 'ux_events.jsonl', output / 'ux_events.jsonl')
    for field in ('raw_log_file', 'microphone_records_file'):
        name = summary.get('evidence_source', {}).get(field)
        if name:
            relative = (source / name).resolve().relative_to(source.resolve())
            destination = output / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / relative, destination)
            summary['evidence_source'][field] = relative.as_posix()
    diagnostic = summary.get('evidence_source', {}).get('gui_diagnostic_log')
    if diagnostic and (source / diagnostic).is_file() and (source / diagnostic).resolve().is_relative_to(source.resolve()):
        destination = output / diagnostic
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / diagnostic, destination)
    _write(output, summary)
    return summary


def summarize_session(source):
    source = Path(source)
    meta = json.loads((source / 'ux_summary.json').read_text(encoding='utf-8'))
    events = [json.loads(line) for line in (source / 'ux_events.jsonl').read_text(encoding='utf-8').splitlines() if line]
    summary = _summary(events, meta['scenario'], meta['build'], meta.get('expected_duration_s'))
    for field in ('evidence_source', 'application_lifecycle', 'operator_retrospective_confirmation', 'translation_flaws_preserved',
                  'pipeline_hardcoded_fields', 'software_driver_vs_physical_hearing'):
        if field in meta:
            summary[field] = meta[field]
    evidence = summary.get('evidence_source', {})
    if evidence.get('microphone_records_file'):
        raw_path = (source / evidence['microphone_records_file']).resolve()
        if not raw_path.is_relative_to(source.resolve()):
            raise ValueError('Live microphone records must stay inside the UX folder')
        actual_hash = hashlib.sha256(raw_path.read_bytes()).hexdigest()
        if evidence.get('microphone_records_sha256') != actual_hash:
            raise ValueError('Live microphone records differ from their evidence hash')
        raw = json.loads(raw_path.read_text(encoding='utf-8-sig'))
        if not isinstance(raw, list) or not all(isinstance(row, dict) for row in raw):
            raise ValueError('Expected a list of live microphone records')
        for event in events:
            index = event.get('record_index')
            if index is not None and (not isinstance(index, int) or isinstance(index, bool) or not 1 <= index <= len(raw)):
                raise ValueError('Invalid live microphone record_index')
            if index is not None and event.get('pair') not in (None, raw[index - 1].get('pair')):
                raise ValueError('Live observation pair differs from its raw record')
        summary['records'] = raw
        summary['records_summary'] = {'total_records': len(raw),
            'pairs': dict(Counter(row.get('pair', 'unknown') for row in raw)),
            'all_records_live_microphone': bool(raw) and all(row.get('input_type') == 'live_microphone' for row in raw)}
        summary['tts_cache_notes'] = 'Live microphone observations; see raw per-record backend/cache fields. Replay results are separate.'
        summary['method'] = 'Timestamped live microphone scenario, hashed raw output records and explicit operator observations; driver onset is not acoustic hearing.'
    if evidence.get('raw_log_file'):
        raw_path = (source / evidence['raw_log_file']).resolve()
        if not raw_path.is_relative_to(source.resolve()):
            raise ValueError('Raw microphone log must be inside the UX session directory')
        with raw_path.open('rb') as stream:
            actual_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
        if evidence.get('raw_log_sha256') not in (None, actual_hash):
            raise ValueError('Raw microphone log hash differs from evidence metadata')
        raw = json.loads(raw_path.read_text(encoding='utf-8-sig'))
        if not isinstance(raw, list) or not raw or not all(isinstance(r, dict) for r in raw):
            raise ValueError('Expected a nonempty list of microphone records')
        for event in events:
            index = event.get('record_index')
            if index is None:
                continue
            if not isinstance(index, int) or isinstance(index, bool) or not 1 <= index <= len(raw):
                raise ValueError('Invalid microphone record_index')
            for key in ('pair', 'input_type', 'transcript', 'translation', 'asr_ms', 'nmt_ms', 'tts_ms',
                        'speech_end_to_waveform_ms', 'speech_end_to_playback_ms', 'tts_backend', 'playback_started'):
                if key in event and event[key] != raw[index - 1].get(key):
                    raise ValueError(f'UX event differs from raw microphone record {index}: {key}')
        def value_range(key, records=raw):
            values = [r[key] for r in records if isinstance(r.get(key), (int, float)) and not isinstance(r[key], bool)
                      and math.isfinite(r[key]) and r[key] >= 0]
            return [min(values), max(values)] if values else None
        full_cache, partial_cache = [], []
        for index, row in enumerate(raw, 1):
            chunks = row.get('tts_chunk_backends') or []
            if row.get('tts_backend') == 'wav_cache' or (chunks and all(c == 'wav_cache' for c in chunks)):
                full_cache.append(index)
            elif 'wav_cache' in chunks:
                partial_cache.append(index)
        affected = set(full_cache + partial_cache)
        summary['records'] = raw
        summary['records_summary'] = {
            'total_records': len(raw), 'pairs': dict(Counter(r.get('pair', 'unknown') for r in raw)),
            'all_records_live_microphone': all(r.get('input_type') == 'live_microphone' for r in raw),
            'playback_started_records': sum(r.get('playback_started') is True for r in raw),
            'asr_ms_range': value_range('asr_ms'), 'nmt_ms_range': value_range('nmt_ms'),
            'tts_ms_range_fresh': value_range('tts_ms', [r for i, r in enumerate(raw, 1) if i not in affected]),
            'speech_end_to_waveform_ms_range': value_range('speech_end_to_waveform_ms'),
            'speech_end_to_playback_ms_range': value_range('speech_end_to_playback_ms'),
            'full_cache_record_indices': full_cache, 'partial_cache_record_indices': partial_cache,
            'cache_affected_record_indices': sorted(affected)}
        summary['tts_cache_notes'] = (f'Full TTS cache records: {full_cache}; partial TTS cache records: {partial_cache}. '
                                      'Live microphone records are kept separate from corpus benchmark timing.')
        summary['method'] = ('Retrospective summary from the original GUI microphone export and diagnostic log. '
                             'Per-utterance timestamps and dialogue duration are unknown; not recorded with a monotonic clock.')
        summary['verification_scope'] = ('Software processing and playback callbacks only. Hearing, interruption/recovery and dialogue duration '
                                          'require separate operator confirmation; completed=false when raw events mark partial_verification.')
        summary['evidence_source'] = {**evidence, 'raw_log_sha256': actual_hash, 'raw_log_size_bytes': raw_path.stat().st_size}
    return summary


def write_outputs(source):
    source = Path(source)
    summary = summarize_session(source)
    _write(source, summary)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--build', required=True)
    parser.add_argument('--expected-duration-s', type=float)
    args = parser.parse_args()
    record_session(args.output_dir, args.scenario, args.build, expected_duration_s=args.expected_duration_s)
