"""Automatic conversation routing uses audio language evidence per utterance."""
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import torch

from asr.whisper import WhisperASR
from pipeline import OneVoicePipeline, Utterance


class LanguageProcessor:
    def __call__(self, audio, sampling_rate, return_tensors):
        return {"input_features": torch.tensor([[float(np.max(audio))]])}


class LanguageModel:
    generation_config = SimpleNamespace(
        decoder_start_token_id=0,
        lang_to_id={"<|vi|>": 1, "<|zh|>": 2, "<|en|>": 3},
    )

    def __init__(self, logits):
        self.logits = logits
        self.calls = 0

    def __call__(self, input_features, decoder_input_ids, use_cache):
        self.calls += 1
        return SimpleNamespace(logits=torch.tensor([[self.logits]], dtype=torch.float32))


class AudioLanguageTests(unittest.TestCase):
    def engine(self, logits):
        engine = WhisperASR(model_id="openai/whisper-small", language="zh")
        engine._loaded, engine._device = True, "cpu"
        engine._model, engine._processor = LanguageModel(logits), LanguageProcessor()
        return engine

    def test_language_probability_compares_all_languages_and_ignores_non_language_tokens(self):
        engine = self.engine([100, -2, 4, -3])
        lang, confidence = engine.detect_language(np.full(16000, 0.1, np.float32))
        self.assertEqual(lang, "zh")
        self.assertGreater(confidence, 0.99)

    def test_unknown_and_ambiguous_audio_never_forces_vietnamese_or_chinese(self):
        for logits, expected in (([100, 0, 0, 5], "en"), ([100, 1, 1, -3], None)):
            with self.subTest(logits=logits):
                lang, _ = self.engine(logits).detect_language(np.full(16000, 0.1, np.float32))
                self.assertEqual(lang, expected)

    def test_silence_does_not_run_language_inference(self):
        engine = self.engine([100, -2, 4, -3])
        self.assertEqual(engine.detect_language(np.zeros(16000, np.float32)), (None, 0.0))
        self.assertEqual(engine._model.calls, 0)


class AutoConversationTests(unittest.TestCase):
    def pipeline(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        self.addCleanup(pipeline.close)
        pipeline._ready_event.set()
        return pipeline

    def test_cancel_during_language_detection_skips_remaining_model_work(self):
        pipeline = self.pipeline()
        decoded = []

        def detect(audio):
            pipeline.interrupt_playback()
            return "vi", 0.99

        pipeline.asr_zh.detect_language = detect
        pipeline.transcribe_audio = lambda *args, **kwargs: decoded.append(True) or "xin chào"
        job = Utterance(np.full(16000, 0.1, np.float32), ("vi", "zh"),
                        0, 0, time.monotonic(), time.monotonic(), True)
        pipeline._translate_utterance(job)
        self.assertEqual(decoded, [], "Cancelled LID must not start another expensive decode")
        self.assertEqual(pipeline.results, [])

    def test_alternating_languages_route_correct_asr_nmt_and_tts(self):
        pipeline = self.pipeline()
        routed = []
        languages = []
        spoken_languages = []
        pipeline.on_language_detected = lambda src, tgt: languages.append((src, tgt))
        pipeline.asr_vi.transcribe = lambda *a, **kw: "xin chào bạn"
        pipeline.asr_zh.transcribe = lambda *a, **kw: "你好朋友"
        pipeline.nmt.translate = lambda text, src_lang, tgt_lang: routed.append((text, src_lang, tgt_lang)) or "translated speech"
        pipeline.tts.synthesize_stream = lambda text, lang: spoken_languages.append(lang) or np.full(240, 0.1, np.float32)
        waveform = np.full(16000, 0.1, np.float32)
        with patch.object(pipeline.asr_zh, "detect_language", side_effect=[("vi", 0.9), ("zh", 0.95)]):
            for _ in range(2):
                job = Utterance(waveform, ("vi", "zh"), 0, 0, time.monotonic(), time.monotonic(), True)
                pipeline._translate_utterance(job)
        self.assertEqual(languages, [("vi", "zh"), ("zh", "vi")])
        self.assertEqual(routed, [("xin chào bạn", "vi", "zh"), ("你好朋友", "zh", "vi")])
        self.assertEqual([record["pair"] for record in pipeline.results], ["vi-zh", "zh-vi"])
        self.assertEqual(spoken_languages, ["zh", "vi"])
        self.assertEqual([record["language_confidence"] for record in pipeline.results], [0.9, 0.95])

    def test_unsupported_language_never_reaches_translation(self):
        pipeline = self.pipeline()
        waveform = np.full(16000, 0.1, np.float32)
        job = Utterance(waveform, ("vi", "zh"), 0, 0, time.monotonic(), time.monotonic(), True)
        with patch.object(pipeline.asr_zh, "detect_language", return_value=("en", 0.99)), patch.object(
            pipeline.nmt, "translate", side_effect=AssertionError("unsupported audio translated")
        ):
            with self.assertRaisesRegex(RuntimeError, "Vietnamese or Chinese"):
                pipeline._translate_utterance(job)

    def test_queued_mode_survives_toggle_and_explicit_pair_bypasses_auto(self):
        pipeline = self.pipeline()
        pipeline.is_running = True
        pipeline.set_auto_detect_language(True)
        pipeline.submit_utterance(np.full(16000, 0.1, np.float32))
        pipeline.submit_utterance(np.full(16000, 0.1, np.float32), pair=("zh", "vi"))
        pipeline.set_auto_detect_language(False)
        automatic, explicit = pipeline.utterance_queue.get_nowait(), pipeline.utterance_queue.get_nowait()
        self.assertTrue(automatic.auto_detect_language)
        self.assertFalse(explicit.auto_detect_language)
        self.assertEqual(explicit.pair, ("zh", "vi"))

    def test_capture_mode_boundary_flushes_old_segment_with_its_original_mode(self):
        pipeline = self.pipeline()
        pipeline.is_running = True
        pipeline.set_auto_detect_language(True)
        tone = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
        for _ in range(20):
            pipeline._process_chunk(tone, auto_detect_language=True)
        pipeline.set_auto_detect_language(False)
        pipeline._process_chunk(np.zeros(480, np.float32), auto_detect_language=False)
        job = pipeline.utterance_queue.get_nowait()
        self.assertTrue(job.auto_detect_language)


if __name__ == "__main__":
    unittest.main()
