"""Long live speech must preserve samples and respect the decoder audio window."""
import unittest
from types import SimpleNamespace

import numpy as np

from asr.phowhisper import StreamingASR
from config import MAX_ASR_BUFFER_SAMPLES


class CaptureBufferTests(unittest.TestCase):
    def segmenter(self):
        segmenter = StreamingASR()
        segments = []
        segmenter.on_utterance = lambda wave, reason: segments.append((wave, reason))
        return segmenter, segments

    def test_continuous_speech_flushes_at_the_exact_decoder_window(self):
        segmenter, segments = self.segmenter()
        frame = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
        for _ in range(MAX_ASR_BUFFER_SAMPLES // 480):
            segmenter.process_stream(frame)
        self.assertEqual(len(segments), 1)
        self.assertEqual(len(segments[0][0]), MAX_ASR_BUFFER_SAMPLES)
        self.assertEqual(segments[0][1], "max-utterance")

    def test_irregular_frames_keep_every_sample_across_window_and_reset(self):
        segmenter, segments = self.segmenter()
        wave = (0.1 * np.sin(2 * np.pi * 317 * np.arange(16000 * 32) / 16000)).astype(np.float32)
        for offset in range(0, len(wave), 479):
            segmenter.process_stream(wave[offset:offset + 479])
        segmenter._transcribe("test-end")
        self.assertEqual(len(segments), 2)
        self.assertTrue(all(len(audio) <= MAX_ASR_BUFFER_SAMPLES for audio, _ in segments))
        np.testing.assert_array_equal(np.concatenate([audio for audio, _ in segments]), wave)
        snapshot = segments[0][0].copy()
        segmenter.process_stream(np.ones(480, np.float32) * 0.2)
        segmenter.process_stream(np.ones(480, np.float32) * 0.2)
        np.testing.assert_array_equal(segments[0][0], snapshot)

    def test_large_capture_block_is_processed_without_exceeding_window(self):
        segmenter, segments = self.segmenter()
        wave = (0.1 * np.sin(2 * np.pi * 317 * np.arange(16000 * 32) / 16000)).astype(np.float32)
        try:
            segmenter.process_stream(wave)
            segmenter._transcribe("test-end")
        except ValueError as exc:
            self.fail(f"A large capture block must be framed instead of overflowing the buffer: {exc}")
        self.assertEqual(len(segments), 2)
        self.assertTrue(all(len(audio) <= MAX_ASR_BUFFER_SAMPLES for audio, _ in segments))
        np.testing.assert_array_equal(np.concatenate([audio for audio, _ in segments]), wave)

    def test_failed_direct_decode_releases_full_capture_window(self):
        def failed(*args, **kwargs):
            raise RuntimeError("decoder failed")

        segmenter = StreamingASR(asr_engine=SimpleNamespace(transcribe=failed, language="vi"))
        frame = (0.1 * np.sin(2 * np.pi * 300 * np.arange(480) / 16000)).astype(np.float32)
        with self.assertRaisesRegex(RuntimeError, "decoder failed"):
            segmenter.process_stream(np.tile(frame, MAX_ASR_BUFFER_SAMPLES // 480))
        self.assertEqual(len(segmenter.buffer), 0)
        segmenter.process_stream(frame)
        self.assertFalse(segmenter._speech_seen)
