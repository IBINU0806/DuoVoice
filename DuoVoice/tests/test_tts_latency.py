"""Regressions for fast cached speech in the live pipeline and its timing display."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import numpy as np

from pipeline import OneVoicePipeline, Utterance
from ui.app_gui import DuoVoiceGUI


class TTSLatencyTests(unittest.TestCase):
    def test_cached_live_speech_is_measured_below_windows_clock_tick(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        pipeline.is_running = True
        waveform = np.linspace(-0.2, 0.2, 2400, dtype=np.float32)
        clock = SimpleNamespace(
            monotonic=lambda: 100.0,
            perf_counter=Mock(side_effect=[1.0, 1.002, 2.0, 2.003, 3.0, 3.00025]),
        )
        with tempfile.TemporaryDirectory() as directory, patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory)):
            with patch.object(pipeline.tts.tts, "_piper", return_value=waveform):
                pipeline.tts.synthesize_stream("cached speech", lang="zh")
            job = Utterance(waveform, ("vi", "zh"), 0, 0, 100.0, 100.0)
            with patch.object(pipeline, "transcribe_audio", return_value="xin chao"), patch.object(
                pipeline.nmt, "translate", return_value="cached speech"
            ), patch.object(pipeline.tts.tts, "_piper", side_effect=AssertionError("Cache must supply speech")), patch("pipeline.time", clock):
                pipeline._translate_utterance(job)
        record = pipeline.results[-1]
        self.assertEqual(record["tts_backend"], "wav_cache")
        self.assertAlmostEqual(record["tts_ms"], 0.25)
        self.assertAlmostEqual(record["asr_ms"], 2.0)
        self.assertAlmostEqual(record["nmt_ms"], 3.0)

    def test_live_tts_card_and_log_do_not_round_fast_speech_to_zero(self):
        gui = DuoVoiceGUI.__new__(DuoVoiceGUI)
        gui.root = Mock()
        gui.root.after.side_effect = lambda delay, callback, *args: callback(*args)
        gui.card_tts, gui.card_tot, gui._append_log = Mock(), Mock(), Mock()
        for elapsed, expected in ((0.0, "<0.1 ms"), (0.001, "<0.1 ms"), (0.25, "0.2 ms"),
                                  (9.9, "9.9 ms"), (10.0, "10 ms"), (150.0, "150 ms")):
            with self.subTest(elapsed=elapsed):
                gui._handle_latency(12.0, 20.0, elapsed, 50.0)
                label = gui.card_tts.configure.call_args.args[0]["text"]
                log = gui._append_log.call_args.args[1]
                self.assertEqual(label, expected)
                self.assertIn(f"TTS: {label}", log)


if __name__ == "__main__":
    unittest.main()
