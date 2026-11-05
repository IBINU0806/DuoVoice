"""Live endpoint decisions must distinguish quiet endings from isolated noise peaks."""
import unittest

import numpy as np

from asr.phowhisper import StreamingASR


class LiveASRQualityTests(unittest.TestCase):
    def segmenter(self):
        segmenter = StreamingASR()
        segments = []
        segmenter.on_utterance = lambda audio, reason: segments.append((audio, reason))
        return segmenter, segments

    @staticmethod
    def speech():
        return (0.04 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)

    def test_low_energy_background_peaks_do_not_delay_the_endpoint(self):
        segmenter, segments = self.segmenter()
        background = np.full(480, 0.0004, np.float32)
        background[120] = 0.006
        for _ in range(80):
            segmenter.process_stream(background)
        for _ in range(20):
            segmenter.process_stream(self.speech())
        for _ in range(20):
            segmenter.process_stream(background)

        self.assertEqual(len(segments), 1, "A few noise peaks must not hold a finished sentence open")
        self.assertEqual(segments[0][1], "endpoint")
        self.assertLess(len(segments[0][0]), 16000 * 2)
        self.assertFalse(segmenter._speech_seen)

    def test_soft_ending_with_sustained_energy_is_retained(self):
        segmenter, segments = self.segmenter()
        silence = np.zeros(480, np.float32)
        soft_ending = np.zeros(480, np.float32)
        soft_ending[::16] = 0.0045
        soft_ending[8::16] = -0.0045
        for _ in range(80):
            segmenter.process_stream(silence)
        for _ in range(20):
            segmenter.process_stream(self.speech())
        for _ in range(20):
            segmenter.process_stream(soft_ending)
        self.assertEqual(segments, [], "Soft ending must remain part of the active utterance")
        for _ in range(20):
            segmenter.process_stream(silence)

        self.assertEqual(len(segments), 1)
        self.assertGreaterEqual(len(segments[0][0]), 480 * 40)


if __name__ == "__main__":
    unittest.main()
