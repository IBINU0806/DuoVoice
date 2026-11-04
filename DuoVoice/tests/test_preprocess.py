"""Protect the high-pass response and state across arbitrary capture frame boundaries."""
import unittest

import numpy as np
from scipy.signal import sosfilt

from audio.preprocess import AudioPreprocessor


class CaptureFilterTests(unittest.TestCase):
    def test_asr_processing_does_not_depend_on_capture_frame_boundaries(self):
        time = np.arange(16000, dtype=np.float64) / 16000
        signal = (0.03 + 0.06 * np.sin(2 * np.pi * 137 * time)
                  + 0.02 * np.sin(2 * np.pi * 450 * time)).astype(np.float32)
        expected = AudioPreprocessor().process_for_asr(signal)
        processor = AudioPreprocessor()
        actual = np.concatenate([processor.process_for_asr(signal[i:i+480])
                                 for i in range(0, len(signal), 480)])
        np.testing.assert_allclose(actual, expected, atol=3e-6, rtol=2e-4)

    def test_highpass_matches_two_biquads_across_irregular_frame_sizes(self):
        processor = AudioPreprocessor()
        # Independently specified 80 Hz, Q=0.7071 coefficients for 16 kHz capture.
        b = [0.9780302778589486, -1.9560605557178972, 0.9780302778589486]
        a = [1.0, -1.9555778328194147, 0.9565432786163801]
        samples = np.random.default_rng(7).normal(0, 0.05, 12000).astype(np.float32)
        expected = sosfilt([b + a, b + a], samples).astype(np.float32)
        actual = []
        offset = 0
        for length in [1, 2, 17, 480, 3, 160, 1024, 4313, 6000]:
            chunk = samples[offset:offset + length]
            if not len(chunk):
                break
            first = processor._filter_biquad(chunk, processor.b_coef, processor.a_coef, processor.hpf_state1)
            actual.append(processor._filter_biquad(first, processor.b_coef, processor.a_coef, processor.hpf_state2))
            offset += len(chunk)
        self.assertEqual(offset, len(samples))
        np.testing.assert_allclose(np.concatenate(actual), expected, atol=2e-6, rtol=2e-4)

    def test_empty_filter_frame_does_not_reset_streaming_history(self):
        processor = AudioPreprocessor()
        state = np.array([0.25, -0.1], dtype=np.float32)
        result = processor._filter_biquad(np.zeros(0, np.float32), processor.b_coef, processor.a_coef, state)
        self.assertEqual(result.shape, (0,))
        np.testing.assert_array_equal(state, [np.float32(0.25), np.float32(-0.1)])
