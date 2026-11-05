"""Stationary room noise must not hold finished speech open indefinitely."""
import unittest

import numpy as np

from asr.phowhisper import StreamingASR


class StationaryNoiseTests(unittest.TestCase):
    def test_calibrated_room_noise_allows_sentence_to_finish(self):
        rng = np.random.default_rng(197)
        segmenter = StreamingASR()
        output = []
        segmenter.on_utterance = lambda audio, reason: output.append((audio, reason))
        speech = (0.04 * np.sin(2*np.pi*300*np.arange(480)/16000)).astype(np.float32)
        for _ in range(80):
            segmenter.process_stream(rng.normal(0, .004, 480).astype(np.float32))
        for _ in range(30):
            segmenter.process_stream(speech + rng.normal(0, .004, 480).astype(np.float32))
        for _ in range(40):
            segmenter.process_stream(rng.normal(0, .004, 480).astype(np.float32))
        self.assertEqual(len(output), 1, "Fan-like RMS variation must allow a 450ms pause to close the sentence")
        self.assertEqual(output[0][1], 'endpoint')
        self.assertLess(len(output[0][0]), 16000*2)
        self.assertFalse(segmenter._speech_seen)

    def test_quiet_voiced_ending_over_room_noise_remains_in_the_utterance(self):
        rng = np.random.default_rng(991)
        segmenter = StreamingASR()
        output = []
        segmenter.on_utterance = lambda audio, reason: output.append(audio)
        wave = np.sin(2*np.pi*300*np.arange(480)/16000).astype(np.float32)
        for _ in range(80):
            segmenter.process_stream(rng.normal(0, .004, 480).astype(np.float32))
        for _ in range(20):
            segmenter.process_stream(wave*.04 + rng.normal(0, .004, 480).astype(np.float32))
        for _ in range(20):
            segmenter.process_stream(wave*.007 + rng.normal(0, .004, 480).astype(np.float32))
        self.assertEqual(output, [], "The lower-volume final syllable must not be cut into a pause")
        for _ in range(40):
            segmenter.process_stream(rng.normal(0, .004, 480).astype(np.float32))
        self.assertEqual(len(output), 1)
        self.assertGreaterEqual(len(output[0]), 480*40)


if __name__ == '__main__':
    unittest.main()
