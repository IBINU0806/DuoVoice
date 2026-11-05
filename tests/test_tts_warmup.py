"""Ready must include usable, uncached speech in both supported languages."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from pipeline import OneVoicePipeline


class SpeechWarmupTests(unittest.TestCase):
    def test_missing_voice_does_not_report_ready(self):
        for unavailable in ("vi", "zh"):
            with self.subTest(unavailable=unavailable), tempfile.TemporaryDirectory() as directory:
                pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)

                def speech(text, lang):
                    if lang == unavailable:
                        return None
                    return np.linspace(-0.2, 0.2, 2400, dtype=np.float32)

                with patch.object(pipeline.asr_vi, "_ensure_loaded"), patch.object(
                    pipeline.asr_zh, "_ensure_loaded"
                ), patch.object(pipeline.asr_vi, "transcribe"), patch.object(
                    pipeline.asr_zh, "transcribe"
                ), patch.object(pipeline.nmt, "translate", return_value="warmup"), patch.object(
                    pipeline.tts.tts, "_piper", side_effect=speech
                ), patch.object(pipeline.tts.tts, "_sapi", return_value=None), patch(
                    "tts.cosyvoice.TTS_ALLOW_ONLINE_FALLBACK", False
                ), patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory)):
                    pipeline._prewarm_models()
                self.assertFalse(pipeline.is_ready)
                self.assertTrue(pipeline.tts.tts.cache_enabled)
                with self.assertRaisesRegex(RuntimeError, "speech backend"):
                    pipeline.wait_until_ready(0.1)

    def test_warmup_does_not_write_audio_into_the_user_cache(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        wave = np.linspace(-0.2, 0.2, 2400, dtype=np.float32)
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(pipeline.asr_vi, "_ensure_loaded"), patch.object(
                pipeline.asr_zh, "_ensure_loaded"
            ), patch.object(pipeline.asr_vi, "transcribe"), patch.object(
                pipeline.asr_zh, "transcribe"
            ), patch.object(pipeline.nmt, "translate", return_value="warmup"), patch.object(
                pipeline.tts.tts, "_piper", return_value=wave
            ), patch("tts.cosyvoice.TTS_CACHE_DIR", Path(directory)):
                pipeline._prewarm_models()
            self.assertTrue(pipeline.is_ready)
            self.assertTrue(pipeline.tts.tts.cache_enabled)
            self.assertEqual(list(Path(directory).iterdir()), [])
