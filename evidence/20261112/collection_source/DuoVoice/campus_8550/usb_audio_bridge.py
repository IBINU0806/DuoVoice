"""Laptop audio over localhost ADB forwarding; model inference stays on the box."""
import argparse
import array
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import queue
import socket
import struct
import subprocess
import sys
import time

MAX_PAYLOAD = 16 * 1024 * 1024


def receive(sock, count):
    data = bytearray()
    while len(data) < count:
        block = sock.recv(min(count - len(data), 65536))
        if not block:
            raise ConnectionError('USB audio connection closed/truncated')
        data.extend(block)
    return bytes(data)


def send_packet(sock, header, payload=b''):
    header = {**header, 'bytes': len(payload)}
    raw = json.dumps(header, ensure_ascii=False, allow_nan=False).encode('utf-8')
    if len(raw) > 65536 or len(payload) > MAX_PAYLOAD:
        raise ValueError('Audio packet too large')
    sock.sendall(struct.pack('!I', len(raw)) + raw + payload)


def recv_packet(sock):
    size = struct.unpack('!I', receive(sock, 4))[0]
    if not 1 <= size <= 65536:
        raise ValueError('Invalid header length')
    header = json.loads(receive(sock, size).decode('utf-8'))
    size = header.get('bytes') if isinstance(header, dict) else None
    if type(size) is not int or not 0 <= size <= MAX_PAYLOAD:
        raise ValueError('Invalid audio length')
    return header, receive(sock, size)


def validate_audio(header, payload):
    if (header.get('type') != 'utterance' or header.get('sample_rate') != 16000 or
            type(header.get('turn')) is not int or header['turn'] < 1 or
            header.get('pair', 'auto') not in {'auto', 'vi-zh', 'zh-vi'} or
            not 6400 <= len(payload) <= 16000 * 4 * 30 or len(payload) % 4):
        raise ValueError('Expected 0.1–30 seconds of mono float32 LE at 16000 Hz')
    values = array.array('f')
    values.frombytes(payload)
    if sys.byteorder != 'little': values.byteswap()
    if any(not math.isfinite(x) or abs(x) > 1.01 for x in values):
        raise ValueError('Invalid/nonfinite microphone samples')


def append(path, row):
    with Path(path).open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + '\n')


def server(args):
    pack = args.pack.resolve()
    sys.path.insert(0, str(pack / 'source/DuoVoice'))
    os.environ.update(HF_HUB_OFFLINE='1', HF_DATASETS_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                      DUOVOICE_ALLOW_ONLINE_TTS='0', CUDA_VISIBLE_DEVICES='')
    import numpy as np
    import soundfile as sf
    from campus_8550.evidence import NetworkMonitor, require_target
    from campus_8550.campus import save, digest
    from benchmarks.run_response_time_benchmark import runtime_snapshot
    from config import cfg
    from pipeline import OneVoicePipeline
    require_target('campus')
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    monitor = NetworkMonitor(output / 'network_samples.jsonl', True)
    monitor.start()
    pipeline = None
    started = time.monotonic()
    try:
        cfg.auto_detect_language = True
        cfg.target_platform = 'AIBox CPU | laptop audio via USB ADB'
        pipeline = OneVoicePipeline(playback_enabled=False)
        pipeline.wait_until_ready()
        pipeline.tts.tts.cache_enabled = False
        pipeline.start_pipeline()
        save(output / 'runtime.json', runtime_snapshot(pipeline))
        save(output / 'bridge_context.json', {'scope': 'Laptop microphone/playback; ASR/NMT/Piper on box CPU',
             'input': 'manual utterance boundaries, mono float32 LE 16000 Hz', 'output_sample_rate': 24000,
             'transport': 'ADB USB forwarded localhost TCP', 'script_sha256': digest(Path(__file__)),
             'pack_manifest_sha256': digest(pack / 'manifest.json'),
             'not_the_original_direct_box_audio_demo': True})
        responses = queue.Queue()
        last_record = {}
        pipeline.on_result = lambda record: last_record.update(record)
        pipeline.on_audio_output = lambda wave: responses.put((dict(last_record), wave.copy()))
        pipeline.on_status = lambda status: responses.put(({'error': status}, None)) if status.startswith('error:') else None
        with socket.socket() as listener:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(('127.0.0.1', args.port))
            listener.listen(1)
            listener.settimeout(600)
            save(output / 'ready.json', {'pid': os.getpid(), 'port': args.port, 'address': '127.0.0.1'})
            print('USB_BRIDGE_READY', flush=True)
            connection, _ = listener.accept()
            with connection:
                connection.settimeout(600)
                send_packet(connection, {'type': 'ready', 'box_output': str(output)})
                previous_turn = 0
                while True:
                    header, payload = recv_packet(connection)
                    if header.get('type') == 'finish':
                        append(output / 'operator_events.jsonl', header)
                        send_packet(connection, {'type': 'finished'})
                        break
                    if header.get('type') == 'note':
                        append(output / 'operator_events.jsonl', header)
                        send_packet(connection, {'type': 'noted'})
                        continue
                    validate_audio(header, payload)
                    turn = header['turn']
                    if turn <= previous_turn: raise ValueError('Turn IDs must increase')
                    previous_turn = turn
                    wave = np.frombuffer(payload, dtype='<f4').copy()
                    sf.write(output / f'input_{turn:04d}.wav', wave, 16000, subtype='PCM_16')
                    request_start = time.monotonic()
                    mode = header.get('pair', 'auto')
                    pair = None if mode == 'auto' else tuple(mode.split('-'))
                    last_record.clear()
                    if not pipeline.submit_utterance(wave, pair=pair, auto_detect_language=mode == 'auto'):
                        raise RuntimeError('Box rejected utterance queue submission')
                    record, audio = responses.get(timeout=240)
                    record.update(turn=turn, requested_pair=mode,
                                  box_request_to_waveform_ms=(time.monotonic() - request_start) * 1000)
                    append(output / 'turns.jsonl', record)
                    if audio is None:
                        send_packet(connection, {'type': 'error', 'turn': turn, 'record': record})
                    else:
                        sf.write(output / f'output_{turn:04d}.wav', audio, 24000, subtype='PCM_16')
                        send_packet(connection, {'type': 'result', 'turn': turn, 'sample_rate': 24000,
                                    'record': record}, np.asarray(audio, dtype='<f4').tobytes())
    finally:
        if pipeline: pipeline.close()
        save(output / 'network_observation.json', monitor.stop())
        save(output / 'bridge_session.json', {'elapsed_s': time.monotonic() - started,
             'status': 'stopped; human dialogue/video review required', 'automatic_completion_claim': False})
        from benchmarks.evidence_suite import refresh_checksums
        refresh_checksums(output)


def play_laptop_audio(wave, source_rate, device):
    import sounddevice as sd
    from scipy.signal import resample_poly
    info = sd.query_devices(device, 'output')
    rate = int(info['default_samplerate'])
    sd.check_output_settings(device=device, samplerate=rate, channels=1, dtype='float32')
    if rate != source_rate:
        divisor = math.gcd(rate, source_rate)
        wave = resample_poly(wave, rate // divisor, source_rate // divisor)
    sd.play(wave, rate, device=device, blocking=True)


def client(args):
    import numpy as np
    import sounddevice as sd
    import soundfile as sf
    from scipy.signal import resample_poly
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    info = sd.query_devices(args.mic, 'input')
    rate = int(info['default_samplerate'])
    channels = min(2, int(info['max_input_channels']))
    print('MIC:', info['name'], '| SPEAKER:', sd.query_devices(args.speaker, 'output')['name'], flush=True)
    mode, turn = 'auto', 0
    begun = time.monotonic()
    metadata = {'started_at_utc': datetime.now(timezone.utc).isoformat(), 'mic': dict(info),
                'speaker': dict(sd.query_devices(args.speaker, 'output')),
                'model_inference_location': 'AIBox only', 'control': 'manual recording boundaries'}
    (output / 'session.json').write_text(json.dumps({**metadata, 'status': 'in_progress'}, indent=2), encoding='utf-8')
    outcome = 'incomplete'
    try:
        with socket.create_connection(('127.0.0.1', args.port), timeout=15) as connection:
            connection.settimeout(300)
            ready, _ = recv_packet(connection)
            (output / 'connection.json').write_text(json.dumps(ready, indent=2), encoding='utf-8')
            print('READY: models run on AIBox. Laptop only captures/plays audio.', flush=True)
            print('Enter = record; Enter again = send (max 30s). vi / zh / auto = direction. heard / note TEXT / finish / stop.', flush=True)
            while True:
                command = input(f'[{mode}] Enter to speak > ').strip()
                if command in {'vi', 'zh', 'auto'}:
                    mode = {'vi': 'vi-zh', 'zh': 'zh-vi', 'auto': 'auto'}[command]
                    continue
                if command in {'finish', 'stop'}:
                    metadata['operator_outcome'] = command
                    send_packet(connection, {'type': 'finish', 'operator_outcome': command,
                                'elapsed_s': time.monotonic() - begun})
                    recv_packet(connection)
                    break
                if command:
                    row = {'type': 'note', 'command': command, 'turn': turn, 'elapsed_s': time.monotonic() - begun}
                    send_packet(connection, row); recv_packet(connection)
                    append(output / 'operator_events.jsonl', row)
                    continue
                blocks, count = [], 0
                capture_errors = []
                def capture(data, frames, timing, status):
                    nonlocal count
                    if status: capture_errors.append(str(status))
                    take = min(frames, rate * 30 - count)
                    if take > 0: blocks.append(data[:take].copy()); count += take
                    if count >= rate * 30: raise sd.CallbackStop
                print('RECORDING: speak now, then press Enter.', flush=True)
                with sd.InputStream(device=args.mic, samplerate=rate, channels=channels,
                                    dtype='float32', callback=capture):
                    input()
                stopped = time.monotonic()
                if not blocks: print('No microphone samples received'); continue
                wave = np.concatenate(blocks).mean(axis=1)
                wave = resample_poly(wave, 16000 // math.gcd(rate, 16000), rate // math.gcd(rate, 16000)).astype('<f4')
                peak, rms = float(np.max(np.abs(wave))), float(np.sqrt(np.mean(wave ** 2)))
                print(f'Mic RMS={rms:.4f}, peak={peak:.4f}; sending to AIBox...', flush=True)
                turn += 1
                header = {'type': 'utterance', 'turn': turn, 'sample_rate': 16000, 'pair': mode}
                payload = wave.tobytes()
                try: validate_audio(header, payload)
                except ValueError as exc: print(exc); continue
                sf.write(output / f'input_{turn:04d}.wav', wave, 16000, subtype='PCM_16')
                send_packet(connection, header, payload)
                result, audio = recv_packet(connection)
                if result.get('turn') != turn: raise ValueError('Mismatched response turn')
                result.update(capture_errors=capture_errors, microphone_rms=rms, microphone_peak=peak,
                              recording_stop_to_response_ms=(time.monotonic() - stopped) * 1000)
                if result['type'] == 'result':
                    if result.get('sample_rate') != 24000 or not audio or len(audio) % 4:
                        raise ValueError('Invalid box speech response')
                    rendered = np.frombuffer(audio, dtype='<f4')
                    if not np.isfinite(rendered).all(): raise ValueError('Invalid box waveform')
                    record = result['record']
                    print('ASR:', record.get('transcript'), '\nTRANSLATION:', record.get('translation'), flush=True)
                    sf.write(output / f'output_{turn:04d}.wav', rendered, 24000, subtype='PCM_16')
                    result['recording_stop_to_playback_call_ms'] = (time.monotonic() - stopped) * 1000
                    result['timing_scope'] = 'Manual recording stop to laptop playback API call; includes USB roundtrip, not acoustic onset'
                    try:
                        play_laptop_audio(rendered, 24000, args.speaker)
                        result['laptop_playback_completed'] = True
                    except BaseException as exc:
                        result['laptop_playback_completed'] = False
                        result['playback_error'] = str(exc)
                        raise
                    finally:
                        append(output / 'turns.jsonl', result)
                else:
                    print('BOX ERROR:', result.get('record'), flush=True)
                    append(output / 'turns.jsonl', result)
        outcome = 'finished'
    finally:
        (output / 'session.json').write_text(json.dumps({**metadata, 'elapsed_s': time.monotonic() - begun,
             'status': outcome}, indent=2), encoding='utf-8')
    print('Saved laptop audio evidence:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('role', choices=['server', 'client'])
    parser.add_argument('--pack', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--port', type=int, default=28855)
    parser.add_argument('--mic', type=int, default=None)
    parser.add_argument('--speaker', type=int, default=None)
    args = parser.parse_args()
    try:
        if args.role == 'server' and args.pack is None: parser.error('--pack is required for server')
        (server if args.role == 'server' else client)(args)
    except (OSError, ValueError, ConnectionError, queue.Empty) as exc:
        print('USB audio bridge stopped:', exc, file=sys.stderr)
        sys.exit(1)
