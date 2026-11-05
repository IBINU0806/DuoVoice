"""Exploratory matched synthetic-noise probe; no production source mutations."""
from pathlib import Path
import argparse
import contextlib
import hashlib
import importlib.metadata
import io
import json
import sys
import time

import numpy as np
import soundfile as sf
from scipy.signal import lfilter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from audio.preprocess import AudioPreprocessor
from dataset_loader import btc_data


def candidate_class(flatness_threshold=None, continuation=1.35):
    source = Path(__file__).with_name('baseline_phowhisper.py').read_text(encoding='utf-8')
    assert source.count('self.noise_floor * 1.35') == 1
    original = '''            if chunk_rms <= noise_ceiling:
                self.noise_floor = 0.97 * self.noise_floor + 0.03 * chunk_rms'''
    candidate = '''            spectrum = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk)))) ** 2
            spectrum = spectrum[max(1, int(150 * len(chunk) / SAMPLE_RATE)):]
            flatness = float(np.exp(np.mean(np.log(spectrum + 1e-15))) / (np.mean(spectrum) + 1e-15))
            if flatness > 0.35 and chunk_rms > noise_ceiling:
                self.noise_floor = max(self.noise_floor, chunk_rms * 0.7)
            elif chunk_rms <= noise_ceiling:
                self.noise_floor = 0.97 * self.noise_floor + 0.03 * chunk_rms'''
    assert original in source
    namespace = {'__name__': 'noise_experiment_candidate'}
    if flatness_threshold is not None:
        candidate = candidate.replace('flatness > 0.35', f'flatness > {flatness_threshold}')
        source = source.replace(original, candidate)
    source = source.replace('self.noise_floor * 1.35', f'self.noise_floor * {continuation}')
    exec(compile(source, '<noise_experiment_candidate>', 'exec'), namespace)
    return namespace['StreamingASR']


def probe_metadata():
    paths = [Path(__file__), Path(__file__).with_name('baseline_phowhisper.py'),
             ROOT/'asr/phowhisper.py', ROOT/'audio/preprocess.py', ROOT/'asr/whisper.py', ROOT/'config.py']
    return {'python_executable': sys.executable, 'python_version': sys.version,
            'versions': {name: importlib.metadata.version(name) for name in ('numpy', 'scipy', 'torch', 'transformers', 'piper-tts')},
            'source_sha256': {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
            'baseline_noise_margin': 1.35, 'candidate_noise_margin': 1.7}


def noise(kind, length, seed):
    rng = np.random.default_rng(seed)
    value = rng.normal(size=length)
    if kind == 'fan':
        value = lfilter([1], [1, -0.93], value)
        value += 0.7 * np.sin(2 * np.pi * 120 * np.arange(length) / 16000)
    return (value / np.sqrt(np.mean(value ** 2))).astype(np.float32)


def segment(audio, cls):
    preprocessor = AudioPreprocessor()
    model = cls()
    index, onset, records = 0, [], []
    segment_start = [0]
    def state(event):
        if event == 'speech_start':
            onset.append(index)
            segment_start[0] = index - len(model.buffer)
    model.on_state_change = state
    model.on_utterance = lambda wave, reason: records.append({
        'end': index, 'samples': len(wave), 'reason': reason,
        'start': segment_start[0], 'audio_end': segment_start[0] + len(wave),
    })
    start = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        for offset in range(0, len(audio), 480):
            index = min(offset + 480, len(audio))
            model.process_stream(preprocessor.process_for_asr(audio[offset:index]))
    return {'onsets': onset, 'segments': records, 'active_at_end': model._speech_seen,
            'noise_floor': model.noise_floor,
            'compute_ms': (time.perf_counter() - start) * 1000}


StreamingASR = candidate_class()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError(output)
    classes = {'baseline': StreamingASR, 'continuation_margin': candidate_class(continuation=1.7),
               'broadband_calibration': candidate_class(.35, 1.7),
               'colored_calibration': candidate_class(.08, 1.7)}
    rows = []
    clean_rows = []
    for pair in ('vi-zh', 'zh-vi'):
        for sample in btc_data.load_samples(pair)[:4]:
            wave, rate = sf.read(sample['source_audio'], dtype='float32')
            wave = AudioPreprocessor().resample(wave, rate, 16000)
            if wave.ndim > 1:
                wave = wave.mean(axis=1)
            active = wave[np.abs(wave) > .005]
            scale = .04 / max(float(np.sqrt(np.mean(active ** 2))), 1e-6)
            wave = wave * scale
            speech_start, speech_end = 19200, 19200 + len(wave)
            clean = np.concatenate([np.zeros(speech_start, np.float32), wave, np.zeros(16000, np.float32)])
            for level in (1.0, .2):
                clean_rows.append({'pair': pair, 'id': sample['id'], 'gain': level,
                                   'results': {name: segment(clean * level, cls) for name, cls in classes.items()}})
            for kind in ('white', 'fan'):
                for snr in (20, 10, 5):
                    floor = .04 / 10 ** (snr / 20)
                    mixture = clean + noise(kind, len(clean), 197) * floor
                    row = {'pair': pair, 'id': sample['id'], 'kind': kind, 'snr_db': snr,
                           'speech_start': speech_start, 'speech_end': speech_end,
                           'source': sample['source'], 'audio': sample['source_audio'], 'results': {}}
                    for name, cls in classes.items():
                        result = segment(mixture, cls)
                        result['false_preamble_onsets'] = sum(i < speech_start for i in result['onsets'])
                        result['early_speech_onset'] = any(speech_start <= i <= speech_start + 3200 for i in result['onsets'])
                        result['timely_endpoint'] = any(speech_end <= s['end'] <= speech_end + 12800 for s in result['segments'])
                        retained = np.zeros(len(clean), bool)
                        for item in result['segments']:
                            retained[max(0, item['start']):item['audio_end']] = True
                        result['speech_energy_retained'] = float(np.sum(clean[retained]**2) / (np.sum(clean**2) + 1e-15))
                        row['results'][name] = result
                    rows.append(row)
    only_noise = []
    for kind in ('white', 'fan'):
        for floor in (.002, .005, .01, .02):
            audio = noise(kind, 16000 * 4, 991) * floor
            only_noise.append({'kind': kind, 'rms': floor,
                               'results': {name: segment(audio, cls) for name, cls in classes.items()}})
    report = {'note': 'Synthetic noise, normalized mic-level speech; endpoint probe only, no quality-score or hardware claim.',
              'rows': rows, 'noise_only': only_noise, 'clean': clean_rows,
              'metadata': probe_metadata()}
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    for name in classes:
        print(name, {key: sum(row['results'][name][key] for row in rows)
                     for key in ('false_preamble_onsets', 'early_speech_onset', 'timely_endpoint')},
              'noise_false_onsets', sum(len(row['results'][name]['onsets']) for row in only_noise),
              'clean_segments', sum(len(row['results'][name]['segments']) for row in clean_rows),
              'retained_95pct', sum(row['results'][name]['speech_energy_retained'] >= .95 for row in rows),
              'compute_ms', round(sum(row['results'][name]['compute_ms'] for row in rows), 2))
    print(output)
