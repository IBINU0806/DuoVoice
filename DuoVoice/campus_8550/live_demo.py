"""Record an actual on-device microphone dialogue; never synthesize operator observations."""
from collections import Counter
from datetime import datetime, timezone, timedelta
import json
import os
from pathlib import Path
import threading
import time


def demo_outcome(duration, records, heard_pairs, operator_finished, offline):
    pairs = Counter(row.get('pair') for row in records)
    played = Counter(row.get('pair') for row in records if row.get('playback_started'))
    fresh = records and all(row.get('tts_backend') != 'wav_cache' and
                            'wav_cache' not in (row.get('tts_chunk_backends') or []) for row in records)
    if (duration >= 1500 and pairs['vi-zh'] >= 3 and pairs['zh-vi'] >= 3 and played['vi-zh'] and played['zh-vi'] and fresh and
            {'vi-zh', 'zh-vi'}.issubset(heard_pairs) and operator_finished and offline):
        return 'completed'
    return 'partial_verification'


def run(suite, context='campus', minutes=30, mic=None, speaker=None):
    from campus_8550.evidence import require_target, NetworkMonitor, export
    from campus_8550.campus import save, digest
    require_target(context)
    suite = Path(suite).resolve()
    if not (suite / 'campus_context.json').is_file() or minutes <= 0:
        raise ValueError('Choose an existing benchmark suite and positive dialogue duration')
    recorded_context = json.loads((suite / 'campus_context.json').read_text(encoding='utf-8'))
    if recorded_context['context'] != context:
        raise ValueError('Do not mix PC and campus device evidence')
    name = 'ux_live' if not (suite / 'ux_live').exists() else 'ux_live_' + datetime.now().strftime('%Y%m%d_%H%M%S')
    output = suite / name
    output.mkdir()
    print('START AN UNCUT VIDEO NOW. Show the box and disconnect its Ethernet/Wi-Fi before continuing.', flush=True)
    input('Keep USB ADB connected. Press Enter after the video is recording and the box network is disconnected: ')
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1',
                      DUOVOICE_ALLOW_ONLINE_TTS='0', CUDA_VISIBLE_DEVICES='')
    monitor = NetworkMonitor(output / 'network_samples.jsonl', context == 'campus')
    monitor.start()
    events, lock, heard = [], threading.Lock(), set()
    lifecycle_start = time.monotonic()
    dialogue_start = None
    pause_started, paused_total = None, 0.0
    finished, stop_event = False, threading.Event()
    log = (output / 'ux_events.jsonl').open('x', encoding='utf-8')

    def event(kind, note='', **extra):
        now = datetime.now(timezone.utc)
        row = {'event': kind, 'note': note, 'elapsed_s': time.monotonic() - lifecycle_start,
               'timestamp_utc': now.isoformat(), 'timestamp_local': now.astimezone(timezone(timedelta(hours=7))).isoformat(), **extra}
        with lock:
            events.append(row)
            log.write(json.dumps(row, ensure_ascii=False) + '\n')
            log.flush()

    app, trace, code = None, None, 1
    try:
        from config import cfg
        cfg.auto_detect_language = True
        from app import OneVoiceApp
        from benchmarks.run_response_time_benchmark import TraceRecorder, runtime_snapshot
        app = OneVoiceApp(mic)
        app.pipeline.speaker_device = speaker
        app.pipeline.tts.tts.cache_enabled = False
        trace = TraceRecorder(output, name, 1, 'auto_live_microphone')
        trace.set_input('live', 'microphone', 'auto', False)
        app.pipeline.on_trace = trace.on_trace
        app.pipeline.on_transcription = lambda text, ms: print(f'ASR ({ms:.0f} ms): {text}', flush=True)
        app.pipeline.on_translation = lambda src, text, ms: print(f'TRANSLATION ({ms:.0f} ms): {text}', flush=True)
        app.pipeline.on_status = lambda status: (print(status, flush=True), event('note', 'pipeline ' + status))

        def controls():
            nonlocal finished, pause_started, paused_total
            print('Controls: heard | interrupt | pause | resume | note TEXT | finish | stop', flush=True)
            for line in __import__('sys').stdin:
                command, _, note = line.strip().partition(' ')
                if stop_event.is_set():
                    return
                try:
                    if command == 'heard':
                        available = [(i + 1, row) for i, row in enumerate(list(app.pipeline.results)) if row.get('playback_started')]
                        if not available:
                            print('No translated output yet; only mark heard after actually hearing it.', flush=True)
                            continue
                        index, record = available[-1]
                        pair = record['pair']
                        heard.add(pair)
                        event('control', f'operator-confirmed output heard {pair}; {note}', record_index=index, pair=pair)
                    elif command == 'interrupt':
                        app.pipeline.interrupt_playback()
                        event('control', 'interrupt-playback requested; ' + note)
                    elif command in {'pause', 'resume'}:
                        if app._stream is None:
                            continue
                        if command == 'pause':
                            if pause_started is not None:
                                continue
                            app._stream.stop()
                            pause_started = time.monotonic()
                        else:
                            app._stream.start()
                            if pause_started is not None:
                                paused_total += time.monotonic() - pause_started
                                pause_started = None
                        event('control', command + '-microphone; ' + note)
                    elif command == 'note':
                        event('note', note)
                    elif command in {'finish', 'stop'}:
                        finished = command == 'finish'
                        event('control', command + '; ' + note)
                        app.is_running = False
                        return
                except Exception as exc:
                    event('interruption', f'control {command}: {exc}')
            if not stop_event.is_set():
                event('interruption', 'Operator console closed')
                app.is_running = False

        def watch():
            nonlocal dialogue_start
            ready_printed = False
            controls_started = False
            while not stop_event.wait(.25):
                if app.is_running and not controls_started:
                    controls_started = True
                    threading.Thread(target=controls, daemon=True).start()
                if app._stream is not None and getattr(app._stream, 'active', False) and dialogue_start is None:
                    dialogue_start = time.monotonic()
                    event('scenario_start', 'Microphone stream active; two people begin the prepared factory dialogue')
                    save(output / 'runtime.json', runtime_snapshot(app.pipeline))
                if dialogue_start is not None and not ready_printed and time.monotonic() - dialogue_start >= minutes * 60:
                    ready_printed = True
                    print('Target dialogue duration reached. Finish the scenario, then type finish. Keep the video uncut.', flush=True)
                if dialogue_start is None and time.monotonic() - lifecycle_start > 360:
                    event('interruption', 'Microphone/model startup exceeded 360 s')
                    app.is_running = False
                    return

        threading.Thread(target=watch, daemon=True).start()
        code = app.start()
    except BaseException as exc:
        event('interruption', f'{type(exc).__name__}: {exc}')
    finally:
        stop_event.set()
        if app is not None:
            app.is_running = False
            app.stop()
            app.pipeline.on_status = None
        network = monitor.stop()
        save(output / 'network_observation.json', network)
        records = [{**row, 'input_type': 'live_microphone'} for row in app.pipeline.results] if app is not None else []
        save(output / 'microphone_records.json', records)
        duration = time.monotonic() - dialogue_start if dialogue_start is not None else 0
        paused = paused_total + (time.monotonic() - pause_started if pause_started is not None else 0)
        active_duration = max(0, duration - paused)
        outcome = demo_outcome(active_duration, records, heard, finished and code == 0,
                               context == 'campus' and network['all_observed_disconnected'])
        event('scenario_end', 'Operator dialogue stopped; duration excludes startup', outcome=outcome)
        log.close()
        if trace is not None:
            try:
                rows = trace.finalize_input()
                (output / 'utterance_timings.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
            finally:
                trace.close()
        save(output / 'ux_summary.json', {'scenario': 'Live Vietnamese-Chinese factory dialogue',
             'build': 'see source hashes/runtime.json', 'expected_duration_s': minutes * 60,
             'evidence_source': {'microphone_records_file': 'microphone_records.json',
                  'microphone_records_sha256': digest(output / 'microphone_records.json'),
                  'trace_file': 'events.jsonl', 'network_file': 'network_observation.json'},
             'operator_retrospective_confirmation': {'heard_pairs': sorted(heard), 'finished': finished},
             'application_lifecycle': {'elapsed_s': time.monotonic() - lifecycle_start,
                 'active_dialogue_s': active_duration, 'paused_microphone_s': paused}})
        save(suite / 'ux_selection.json', {'relative_path': name})
        export(suite)
    print(f'Live dialogue evidence: {output}; outcome={outcome}', flush=True)
    return 0 if outcome == 'completed' else 1
