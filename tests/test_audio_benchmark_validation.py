"""Complete-file benchmark guards use real WAVs and isolated model I/O."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import soundfile as sf

from benchmarks import run_audio_e2e_benchmark as runner
from tts.cosyvoice import SpeechTTS


class AudioBenchmarkValidationTests(unittest.TestCase):
    def benchmark(self, root, *, transcript="xin chao", translation="ni hao", speech=None, include_tts=True):
        path = root / "input.wav"
        sf.write(path, np.ones(1600, np.float32) * 0.1, 16000)
        sample = {"id": "sample", "source_audio": str(path), "source": "xin chao", "target": "ni hao"}
        asr = SimpleNamespace(_backend="isolated", transcribe=lambda *args, **kwargs: transcript)
        nmt = SimpleNamespace(last_backend="isolated", translate=lambda *args, **kwargs: translation)
        speech_engine = SpeechTTS()
        speech_engine.last_backend = "isolated"
        tts = SimpleNamespace(tts=speech_engine, synthesize_stream=lambda *args, **kwargs: speech)
        with patch.object(runner.btc_data, "load_samples", return_value=[sample]), \
             patch.object(runner, "WhisperASR", return_value=asr), \
             patch.object(runner, "StreamingNMT", return_value=nmt), \
             patch.object(runner, "StreamingTTS", return_value=tts), \
             contextlib.redirect_stdout(io.StringIO()):
            return runner.benchmark("vi-zh", 1, include_tts=include_tts, warmup=False)

    def test_cli_preserves_existing_evidence_before_loading_models(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "results.json"
            output.write_text("historical evidence", encoding="utf-8")
            with patch("sys.argv", ["benchmark", "--output", str(output)]), \
                 patch.object(runner, "benchmark", side_effect=AssertionError("must not load models")):
                with self.assertRaises(SystemExit):
                    runner.main()
            self.assertEqual(output.read_text(encoding="utf-8"), "historical evidence")

    def test_empty_transcript_cannot_complete_text_only_benchmark(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "ASR"):
                self.benchmark(Path(directory), transcript="  ", include_tts=False)

    def test_empty_translation_cannot_complete_text_only_benchmark(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(RuntimeError, "NMT"):
                self.benchmark(Path(directory), translation="  ", include_tts=False)

    def test_invalid_waveform_cannot_count_as_successful_speech(self):
        for speech in [None, np.array([], np.float32), np.zeros(20, np.float32),
                       np.array([np.nan], np.float32), np.ones((2, 3), np.float32)]:
            with self.subTest(speech=speech), tempfile.TemporaryDirectory() as directory:
                with self.assertRaises(RuntimeError):
                    self.benchmark(Path(directory), speech=speech)

    def test_valid_speech_is_counted_and_cache_stays_disabled(self):
        with tempfile.TemporaryDirectory() as directory:
            report = self.benchmark(Path(directory), speech=np.ones(20, np.float32) * 0.1)
        self.assertEqual(report["metrics"]["tts_success_count"], 1)
        self.assertEqual(report["samples"][0]["tts_output_samples"], 20)
        self.assertFalse(report["metrics"]["tts_cache_enabled"])


if __name__ == "__main__":
    unittest.main()
