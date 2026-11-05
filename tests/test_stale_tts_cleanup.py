"""Late cleanup from cancelled synthesis cannot cancel a newer response."""
from concurrent.futures import CancelledError
import threading
import unittest
from unittest.mock import patch

import numpy as np

from pipeline import OneVoicePipeline
from tests.test_playback import PortAudioDevice


class StaleTTSCleanupTests(unittest.TestCase):
    def test_late_cancelled_tts_preserves_current_context_playback(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.tts.tts.cache_enabled = False
        device = PortAudioDevice(pause=True, native_only=True)
        entered, release = threading.Event(), threading.Event()
        outcome = []
        generated = []

        def synthesize(text, lang):
            generated.append(text)
            if len(generated) == 2:
                entered.set()
                if not release.wait(3):
                    raise RuntimeError("Test did not release the old native synthesis")
            return np.ones(2400, np.float32) * 0.1

        def old_response():
            try:
                pipeline.synthesize_speech("hello, world.", "zh")
            except CancelledError:
                outcome.append("cancelled")

        with patch("audio.playback.sd", device), patch.object(pipeline.tts.tts, "_piper", side_effect=synthesize):
            worker = threading.Thread(target=old_response, daemon=True)
            worker.start()
            try:
                self.assertTrue(entered.wait(2))
                pipeline.interrupt_playback()
                current = pipeline._play_audio(np.ones(2400, np.float32) * 0.2,
                                               expected_context=pipeline.response_context)
                release.set()
                worker.join(2)
                self.assertFalse(worker.is_alive())
                self.assertEqual(outcome, ["cancelled"])
                device.release.set()
                self.assertTrue(current.done.wait(2))
                self.assertFalse(current.cancelled, "Old TTS cleanup revoked newer speech")
            finally:
                release.set()
                device.release.set()
                worker.join(2)
                pipeline.close()
