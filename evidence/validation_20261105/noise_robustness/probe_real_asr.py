"""Small real-model stationary-noise check with existing model files only."""
from pathlib import Path
import argparse
import hashlib
import contextlib
import io
import json
import time

from probe_segmentation import ROOT, StreamingASR, candidate_class, noise, probe_metadata
import numpy as np
import soundfile as sf
from audio.preprocess import AudioPreprocessor
from asr.whisper import WhisperASR
from dataset_loader import btc_data


def capture(audio, cls):
    processor = AudioPreprocessor()
    segmenter = cls()
    output = []
    segmenter.on_utterance = lambda wave, reason: output.append(wave.copy())
    start = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        for offset in range(0, len(audio), 480):
            segmenter.process_stream(processor.process_for_asr(audio[offset:offset+480]))
    return output, (time.perf_counter() - start) * 1000


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    output = parser.parse_args().output
    if output.exists():
        raise FileExistsError(output)
    engines = {'vi': WhisperASR(), 'zh': WhisperASR(model_id='openai/whisper-small', language='zh')}
    rows = []
    variant = candidate_class(continuation=1.7)
    for pair in ('vi-zh', 'zh-vi'):
        lang = pair[:2]
        for source_index in (0, 2):
            sample = btc_data.load_samples(pair)[source_index]
            speech, rate = sf.read(sample['source_audio'], dtype='float32')
            speech = AudioPreprocessor().resample(speech, rate, 16000)
            if speech.ndim > 1:
                speech = speech.mean(axis=1)
            active = speech[np.abs(speech) > .005]
            speech *= .04 / max(float(np.sqrt(np.mean(active**2))), 1e-6)
            clean = np.concatenate([np.zeros(19200, np.float32), speech, np.zeros(16000, np.float32)])
            for kind in ('clean', 'fan', 'white'):
                audio = clean if kind == 'clean' else clean + noise(kind, len(clean), 197) * .004
                row = {'pair': pair, 'id': sample['id'], 'noise': kind,
                       'snr_db': None if kind == 'clean' else 20,
                       'reference': sample['source'], 'variants': {}}
                for name, cls in (('baseline', StreamingASR), ('margin1_7', variant)):
                    waves, compute_ms = capture(audio, cls)
                    outputs = []
                    for wave in waves:
                        start = time.perf_counter()
                        detected, probability = engines['zh'].detect_language(wave)
                        transcript = engines[lang].transcribe(wave, language=lang)
                        outputs.append({'samples': len(wave), 'language': detected,
                                        'probability': probability, 'transcript': transcript,
                                        'inference_ms': (time.perf_counter() - start)*1000})
                    row['variants'][name] = {'capture_ms': compute_ms, 'segments': outputs}
                rows.append(row)
                print(json.dumps(row, ensure_ascii=True), flush=True)
    metadata = probe_metadata()
    metadata['source_sha256'][str(Path(__file__).resolve().relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    output.write_text(json.dumps({'scope': 'Synthetic stationary noise, four dataset clips; no mic quality claim.',
                                  'rows': rows, 'metadata': metadata}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(output, flush=True)
