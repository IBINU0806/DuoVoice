"""Exercise ASR audio ingress with model/device inference isolated."""
from types import SimpleNamespace
import unittest

import numpy as np
import torch

from asr.whisper import WhisperASR


class WindowProcessor:
    def __init__(self):
        self.audio = []

    def __call__(self, audio, sampling_rate, return_tensors):
        self.audio.append(audio.copy())
        # The real Whisper feature extractor has a finite 30-second window.
        return {"input_features": torch.tensor([[len(self.audio), min(len(audio), 480000)]])}

    def batch_decode(self, generated, **kwargs):
        return [f"window{int(generated[0, 0])}"]


class WhisperAudioTests(unittest.TestCase):
    def transformer(self):
        engine = WhisperASR(language="vi")
        engine._loaded = True
        engine._device = "cpu"
        engine._processor = WindowProcessor()
        engine._model = SimpleNamespace(generate=lambda input_features, **kwargs: input_features)
        return engine

    def test_long_transformers_audio_preserves_tail_language_and_global_gain(self):
        engine = self.transformer()
        requests = []

        def generate(input_features, **kwargs):
            requests.append(kwargs)
            self.assertTrue(engine._inference_lock.locked())
            return input_features

        engine._model.generate = generate
        audio = np.concatenate([np.full(480000, 0.2, np.float32), np.full(16000, 0.05, np.float32)])
        text = engine.transcribe(audio, language="zh")
        self.assertEqual(text, "window1 window2")
        self.assertEqual([len(part) for part in engine._processor.audio], [480000, 16000])
        np.testing.assert_allclose(np.concatenate(engine._processor.audio), audio / 0.2 * 0.85)
        self.assertEqual([request["language"] for request in requests], ["zh", "zh"])

    def test_later_window_failure_never_returns_a_successful_prefix(self):
        engine = self.transformer()

        def generate(input_features, **kwargs):
            if int(input_features[0, 0]) == 2:
                raise RuntimeError("tail decoding failed")
            return input_features

        engine._model.generate = generate
        with self.assertRaisesRegex(RuntimeError, "tail decoding failed"):
            engine.transcribe(np.full(496000, 0.2, np.float32))

    def test_direct_resampling_rejects_out_of_band_audio_before_decoding(self):
        engine = WhisperASR()
        engine._loaded = True
        engine._backend = "faster-whisper"
        received = []

        def transcribe(audio, **kwargs):
            received.append(audio.copy())
            return [SimpleNamespace(text="real decoder output")], None

        engine._model = SimpleNamespace(transcribe=transcribe)
        t = np.arange(4800) / 48000
        audio = (0.2 * np.sin(2 * np.pi * 1000 * t) + 0.2 * np.sin(2 * np.pi * 12000 * t)).astype(np.float32)
        self.assertEqual(engine.transcribe(audio, sample_rate=48000), "real decoder output")
        self.assertEqual(len(received[0]), 1600)
        frequencies = np.fft.rfftfreq(1400, 1 / 16000)
        spectrum = np.abs(np.fft.rfft(received[0][100:-100]))
        passband = spectrum[(frequencies > 800) & (frequencies < 1200)].max()
        alias = spectrum[(frequencies > 3800) & (frequencies < 4200)].max()
        self.assertLess(alias / passband, 0.02)
