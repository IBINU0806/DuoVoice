"""Regression checks use real pipeline/DSP code; model and audio-device I/O are isolated."""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from audio.aec import AcousticEchoCanceller
from audio.preprocess import AudioPreprocessor
from nmt.nllb import NLLBTranslator
from pipeline import OneVoicePipeline
from tts.emergency_audio import EmergencyAudioBank
from asr.phowhisper import StreamingASR


def make_pipeline():
    # Loading multi-GB models is tested separately by the real-audio runner.
    with patch.object(OneVoicePipeline, "_prewarm_models"):
        pipeline = OneVoicePipeline()
    pipeline._ready_event.set()
    return pipeline


def wait_for(predicate, timeout=3):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if predicate():
            return True
        time.sleep(0.01)
    return False


class RuntimeRegressions(unittest.TestCase):
    def test_missing_emergency_recording_does_not_masquerade_as_speech(self):
        bank = EmergencyAudioBank()
        self.assertIsNone(bank.get_emergency_audio("紧急停机", "zh"))

    def test_stereo_resampling_preserves_channels(self):
        audio = np.column_stack([np.ones(480), -np.ones(480)]).astype(np.float32)
        out = AudioPreprocessor().resample(audio, 48000, 16000)
        self.assertEqual(out.shape, (160, 2))
        np.testing.assert_allclose(out[80], [1, -1], atol=1e-3)

    def test_nmt_uses_requested_flores_language(self):
        translator = NLLBTranslator()
        with patch.object(translator, "_ensure_loaded"), patch.object(
            translator, "_run_inference", side_effect=lambda text, src, tgt: f"{src}/{tgt}"
        ):
            self.assertEqual(translator.translate("a new sentence", "en", "vi"), "eng_Latn/vie_Latn")
            self.assertEqual(translator.translate("một câu mới", "vi", "ko"), "vie_Latn/kor_Hang")
            with self.assertRaises(ValueError):
                translator.translate("hello", "xx", "vi")

    def test_model_load_failure_never_signals_ready(self):
        pipeline = make_pipeline()
        pipeline._ready_event.clear()
        with patch.object(pipeline.asr_vi, "_ensure_loaded", side_effect=FileNotFoundError("missing model")):
            pipeline._prewarm_models()
        self.assertFalse(pipeline.is_ready)
        with self.assertRaises(RuntimeError):
            pipeline.wait_until_ready(0.1)

    def test_repeated_start_keeps_one_capture_worker(self):
        pipeline = make_pipeline()
        try:
            pipeline.start_pipeline()
            first = pipeline.worker_thread
            pipeline.start_pipeline()
            self.assertIs(pipeline.worker_thread, first)
        finally:
            pipeline.stop_pipeline()

    def test_stop_waits_for_worker_before_restart(self):
        pipeline = make_pipeline()
        pipeline.start_pipeline()
        first = pipeline.worker_thread
        pipeline.stop_pipeline()
        self.assertFalse(first.is_alive())
        pipeline.start_pipeline()
        pipeline.stop_pipeline()

    def test_capture_keeps_next_utterance_while_inference_is_busy(self):
        pipeline = make_pipeline()
        started, release = threading.Event(), threading.Event()
        transcripts = []

        def decode(audio, **kwargs):
            started.set()
            release.wait(5)
            return "câu nói đã thu"

        def feed_utterance():
            tone = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
            for frame in [tone] * 18 + [np.zeros(480, np.float32)] * 18:
                pipeline.put_audio_frame(frame)

        pipeline.asr_vi.transcribe = decode
        pipeline.nmt.translate = lambda *a, **k: "实际翻译"
        pipeline.tts.synthesize_stream = lambda *a, **k: np.ones(240, np.float32)
        pipeline._play_audio = lambda *a, **k: None
        pipeline.on_transcription = lambda text, ms: transcripts.append(text)
        try:
            pipeline.start_pipeline()
            feed_utterance()
            self.assertTrue(started.wait(3))
            feed_utterance()
            self.assertTrue(wait_for(lambda: pipeline.audio_queue.empty()))
            # Audio must already have been segmented while the first model call is blocked.
            self.assertGreater(pipeline.utterance_queue.qsize(), 0)
            release.set()
            self.assertTrue(wait_for(lambda: len(transcripts) == 2))
        finally:
            release.set()
            pipeline.stop_pipeline()

    def test_fed_playback_reference_is_consumed_not_ignored(self):
        rng = np.random.default_rng(7)
        reference = rng.normal(0, 0.1, 16000).astype(np.float32)
        aec = AcousticEchoCanceller(filter_length=32, step_size=0.3)
        errors = []
        for frame in np.array_split(reference, 40):
            aec.feed_playback_reference(frame)
            out, _ = aec.cancel(frame * 0.6)
            errors.append(out)
        residual = np.concatenate(errors)[8000:]
        self.assertLess(float(np.mean(residual**2)), float(np.mean((reference[8000:] * 0.6)**2)) * 0.2)

    def test_language_switch_does_not_change_inflight_tts_language(self):
        pipeline = make_pipeline()
        entered, release = threading.Event(), threading.Event()
        output_languages = []
        pipeline.set_language_pair("vi", "zh")
        pipeline.asr_vi.transcribe = lambda *a, **k: "câu nói mới"

        def translate(*args, **kwargs):
            entered.set()
            release.wait(3)
            return "实际翻译"

        pipeline.nmt.translate = translate
        pipeline.tts.synthesize_stream = lambda text, lang: output_languages.append(lang) or np.ones(240, np.float32)
        pipeline._play_audio = lambda *a, **k: None
        # The same live utterance entry point is used by capture and file replay.
        try:
            pipeline.start_pipeline()
            pipeline.submit_utterance(np.ones(16000, np.float32) * 0.1, pair=("vi", "zh"))
            self.assertTrue(entered.wait(3))
            pipeline.set_language_pair("zh", "vi")
            release.set()
            self.assertTrue(wait_for(lambda: bool(output_languages)))
            self.assertEqual(output_languages, ["zh"])
        finally:
            release.set()
            pipeline.stop_pipeline()
            pipeline.set_language_pair("vi", "zh")

    def test_missing_output_device_is_error_not_simulated_success(self):
        pipeline = make_pipeline()
        with patch("audio.playback.sd", None):
            with self.assertRaises(RuntimeError):
                pipeline._play_audio(np.ones(240, np.float32))

    def test_short_noise_does_not_hold_speech_buffer_across_long_silence(self):
        segmenter = StreamingASR()
        tone = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
        segmenter.on_utterance = lambda *args: self.fail("Short sound is not a complete utterance")
        for frame in [tone] * 6 + [np.zeros(480, np.float32)] * 40:
            segmenter.process_stream(frame)
        self.assertEqual(len(segmenter.buffer), 0)
        self.assertFalse(segmenter._speech_seen)

    def test_aec_learns_echo_delay_within_its_filter(self):
        rng = np.random.default_rng(11)
        reference = rng.normal(0, 0.1, 16000).astype(np.float32)
        echo = np.concatenate([np.zeros(80), reference[:-80]]) * 0.6
        aec = AcousticEchoCanceller(filter_length=128, step_size=0.3)
        residual = []
        for index in range(0, 16000, 400):
            out, _ = aec.cancel(echo[index:index+400], reference[index:index+400])
            residual.append(out)
        self.assertLess(np.mean(np.concatenate(residual)[8000:]**2), np.mean(echo[8000:]**2) * 0.2)


if __name__ == "__main__":
    unittest.main()
