import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from tts.cosyvoice import CosyVoiceTTS, StreamingTTS, PIPER_MODELS


class SpeechBackendTests(unittest.TestCase):
    @unittest.skipUnless(all(path.is_file() for path in PIPER_MODELS.values()), "Optional real Piper voices are not installed")
    def test_two_real_voices_do_not_create_unbounded_audio_competing_threads(self):
        import psutil
        # Imports may initialize shared numerical-library pools; measure voice pools after imports.
        from piper import PiperVoice
        from scipy.signal import resample_poly
        process = psutil.Process()
        before = process.num_threads()
        tts = CosyVoiceTTS()
        tts.cache_enabled = False
        tts.synthesize("kiểm tra", "vi")
        tts.synthesize("测试", "zh")
        self.assertLessEqual(process.num_threads() - before, 8)

    def test_no_backend_is_explicit_failure(self):
        tts = CosyVoiceTTS()
        tts.cache_enabled = False
        with patch.object(tts, "_piper", return_value=None), patch.object(tts, "_sapi", return_value=None), patch("tts.cosyvoice.TTS_ALLOW_ONLINE_FALLBACK", False):
            with self.assertRaises(RuntimeError):
                tts.synthesize("một câu mới", lang="vi")

    def test_legacy_speaker_id_does_not_claim_voice_cloning(self):
        tts = CosyVoiceTTS()
        with self.assertRaises(NotImplementedError):
            tts.synthesize("hello", speaker_id="my_cloned_voice")

    def test_emergency_text_uses_speech_backend_when_no_recording(self):
        tts = CosyVoiceTTS()
        tts.cache_enabled = False
        expected = np.linspace(-0.2, 0.2, 2400, dtype=np.float32)
        with patch.object(tts, "_piper", return_value=expected):
            out = tts.synthesize("紧急停机", lang="zh")
        np.testing.assert_array_equal(out, expected)
        self.assertEqual(tts.last_backend, "piper_zh_offline")

    def test_missing_or_fake_onnx_session_is_not_accepted(self):
        with self.assertRaises(ValueError):
            StreamingTTS(session=object())


if __name__ == "__main__":
    unittest.main()
