"""Exported timing evidence distinguishes generated speech from cache reads."""
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import numpy as np
import soundfile as sf

from pipeline import OneVoicePipeline, Utterance
from ui.app_gui import DuoVoiceGUI


def make_gui():
    gui = DuoVoiceGUI.__new__(DuoVoiceGUI)
    gui.pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
    gui.current_src, gui.current_tgt = "vi", "zh"
    gui._benchmark_records = []
    gui.root = SimpleNamespace(after=lambda delay, callback, *args: callback(*args))
    for name in ("btn_run_test", "btn_run_audio", "lbl_mic_status", "card_asr", "card_asr_sub",
                 "card_nmt", "card_nmt_sub", "card_tts", "card_tts_sub", "card_tot", "card_tot_sub",
                 "_append_log"):
        setattr(gui, name, Mock())
    return gui


class GUIEvidenceTests(unittest.TestCase):
    def test_text_and_audio_exports_distinguish_fresh_speech_from_a_cache_hit(self):
        for source in ("text", "audio"):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as directory:
                gui = make_gui()
                wave = np.linspace(-0.2, 0.2, 240, dtype=np.float32)
                source_wav = Path(directory) / "input.wav"
                sf.write(source_wav, wave, 16000)
                with patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory) / "cache"), patch.object(
                    gui.pipeline.tts.tts, "_piper", return_value=wave
                ), patch.object(gui.pipeline.nmt, "translate", return_value="hello"), patch.object(
                    gui.pipeline, "transcribe_audio", return_value="new input"
                ):
                    for _ in range(2):
                        if source == "text":
                            gui._execute_inference_thread("new input", pair=("vi", "zh"))
                        else:
                            gui._execute_audio_thread((source_wav, "sample", "reference"), ("vi", "zh"))
                self.assertEqual(len(gui._benchmark_records), 2)
                fresh, cached = gui._benchmark_records
                self.assertEqual(fresh.get("tts_backend"), "piper_zh_offline")
                self.assertEqual(cached.get("tts_backend"), "wav_cache")
                self.assertEqual(fresh.get("tts_chunk_backends"), ["piper_zh_offline"])
                self.assertEqual(cached.get("tts_chunk_backends"), ["wav_cache"])
                self.assertIs(fresh.get("tts_cache_enabled"), True)
                self.assertIs(cached.get("tts_cache_enabled"), True)

    def test_gui_export_keeps_mixed_cached_and_generated_phrase_backends(self):
        gui = make_gui()
        wave = np.linspace(-0.2, 0.2, 240, dtype=np.float32)
        with tempfile.TemporaryDirectory() as directory, patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory)), patch.object(
            gui.pipeline.tts.tts, "_piper", return_value=wave
        ), patch.object(gui.pipeline.nmt, "translate", return_value="hello, world."):
            gui.pipeline.tts.synthesize_stream("hello,", lang="zh")
            gui._execute_inference_thread("new input", pair=("vi", "zh"))
        self.assertEqual(len(gui._benchmark_records), 1)
        record = gui._benchmark_records[0]
        self.assertEqual(record.get("tts_backend"), "mixed")
        self.assertEqual(record.get("tts_chunk_backends"), ["wav_cache", "piper_zh_offline"])
        self.assertIs(record.get("tts_cache_enabled"), True)

    def test_live_waveform_record_reports_disabled_cache(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        pipeline.is_running = True
        pipeline.tts.tts.cache_enabled = False
        wave = np.linspace(-0.2, 0.2, 240, dtype=np.float32)
        job = Utterance(wave, ("vi", "zh"), 0, 0, time.monotonic(), time.monotonic())
        with tempfile.TemporaryDirectory() as directory, patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory)), patch.object(
            pipeline.tts.tts, "_piper", return_value=wave
        ), patch.object(pipeline, "transcribe_audio", return_value="new input"), patch.object(
            pipeline.nmt, "translate", return_value="hello"
        ):
            pipeline._translate_utterance(job)
            self.assertEqual(list(Path(directory).iterdir()), [])
        self.assertEqual(len(pipeline.results), 1)
        record = pipeline.results[0]
        self.assertEqual(record.get("tts_backend"), "piper_zh_offline")
        self.assertEqual(record.get("tts_chunk_backends"), ["piper_zh_offline"])
        self.assertIs(record.get("tts_cache_enabled"), False)
