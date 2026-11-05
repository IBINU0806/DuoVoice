"""Long speech must preserve content and queue its first phrase before the rest is synthesized."""
import tempfile
import unittest
from concurrent.futures import CancelledError
import threading
from pathlib import Path
from unittest.mock import patch

import numpy as np

from audio.playback import PlaybackTicket
from pipeline import OneVoicePipeline, Utterance
from tts.cosyvoice import SpeechTTS


class LongSpeechTests(unittest.TestCase):
    def test_numeric_token_is_not_split_at_a_character_limit(self):
        from tts.cosyvoice import speech_segments
        for token in ("12.5", "12:30", "1,500"):
            with self.subTest(token=token):
                text = "甲" * 77 + token
                parts = speech_segments(text, "zh")
                self.assertTrue(any(token in part for part in parts))
                self.assertEqual("".join(parts), text)

    def test_gui_interrupt_between_synthesis_and_enqueue_does_not_restart_audio(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.tts.tts.cache_enabled = False
        original_play = pipeline._play_audio
        calls = []

        def race(*args, **kwargs):
            pipeline.interrupt_playback()
            return original_play(*args, **kwargs)

        def device_play(*args, **kwargs):
            calls.append(True)
            ticket = PlaybackTicket()
            ticket.started.set()
            ticket.done.set()
            return ticket

        with patch.object(pipeline.tts.tts, "_piper", return_value=np.ones(240, np.float32)*.1), patch.object(
            pipeline, "_play_audio", side_effect=race
        ), patch.object(pipeline.playback, "play", side_effect=device_play):
            try:
                pipeline.synthesize_speech("您好,今天检查设备。", "zh")
            except CancelledError:
                pass
        self.assertEqual(calls, [], "Cancelled GUI speech must never be requeued")

    def test_interrupt_stops_generation_of_remaining_phrases(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.tts.tts.cache_enabled = False
        generated = []

        def speech(text, lang):
            generated.append(text)
            return np.ones(240, np.float32) * 0.1

        def play(*args, **kwargs):
            pipeline.interrupt_playback()
            ticket = PlaybackTicket()
            ticket.cancelled = True
            ticket.done.set()
            return ticket

        with patch.object(pipeline.tts.tts, "_piper", side_effect=speech), patch.object(
            pipeline, "_play_audio", side_effect=play
        ):
            with self.assertRaises(CancelledError):
                pipeline.synthesize_speech("您好,今天检查设备。", "zh")
        self.assertEqual(len(generated), 1)

    def test_first_playback_timestamp_is_not_overwritten_by_later_phrases(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.is_running = True
        pipeline.tts.tts.cache_enabled = False
        record = {"playback_started": False}
        waveform = np.ones(240, np.float32) * 0.1
        job = Utterance(waveform, ("vi", "zh"), 0, 0, 1.0, 1.0)
        clock = iter([10.0, 20.0])

        def play(*args, on_started, **kwargs):
            on_started(next(clock))
            ticket = PlaybackTicket()
            ticket.started.set()
            ticket.done.set()
            return ticket

        with patch.object(pipeline.tts.tts, "_piper", return_value=waveform), patch.object(
            pipeline.playback, "play", side_effect=play
        ):
            pipeline.synthesize_speech("您好,今天检查设备。", "zh", record, job)
        self.assertEqual(record["speech_end_to_playback_ms"], 9000.0)

    def test_playback_backpressure_can_be_interrupted(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.tts.tts.cache_enabled = False
        queued = threading.Event()
        outcomes = []

        def play(*args, **kwargs):
            queued.set()
            return PlaybackTicket()

        def run():
            try:
                pipeline.synthesize_speech("您好,今天检查设备。", "zh")
            except CancelledError:
                outcomes.append("cancelled")

        with patch.object(pipeline.tts.tts, "_piper", return_value=np.ones(240, np.float32)*0.1), patch.object(
            pipeline, "_play_audio", side_effect=play
        ):
            worker = threading.Thread(target=run)
            worker.start()
            try:
                self.assertTrue(queued.wait(2))
                pipeline.interrupt_playback()
                worker.join(2)
                self.assertFalse(worker.is_alive())
                self.assertEqual(outcomes, ["cancelled"])
            finally:
                pipeline.interrupt_playback()
                worker.join(2)

    def test_tts_chunks_keep_decimal_numbers_and_bound_unpunctuated_text(self):
        tts = SpeechTTS()
        tts.cache_enabled = False
        texts = []
        original = "Áp suất 12.5 bar, nhiệt độ 37.5 độ. " + "kiểm tra thiết bị " * 30

        def speech(text, lang):
            texts.append(text)
            return np.ones(240, np.float32) * 0.1

        with patch.object(tts, "_piper", side_effect=speech):
            list(tts.iter_audio(original, "vi"))
        self.assertTrue(all(len(text) <= 160 for text in texts))
        self.assertIn("12.5", " ".join(texts))
        self.assertIn("37.5", " ".join(texts))
        self.assertEqual("".join(original.split()), "".join("".join(texts).split()))

    def test_live_playback_starts_before_last_phrase_is_generated(self):
        pipeline = OneVoicePipeline(prewarm=False)
        pipeline.is_running = True
        pipeline.tts.tts.cache_enabled = False
        played, generated, exported = [], [], []
        waveform = np.ones(240, np.float32) * 0.1

        def speech(text, lang):
            generated.append((text, len(played)))
            return waveform.copy()

        def play(audio, **kwargs):
            played.append(audio.copy())
            ticket = PlaybackTicket()
            ticket.started.set()
            ticket.done.set()
            return ticket

        pipeline.on_audio_output = lambda audio: exported.append(audio.copy())
        job = Utterance(waveform, ("vi", "zh"), 0, 0, 1.0, 1.0)
        with patch.object(pipeline, "transcribe_audio", return_value="chào buổi sáng"), patch.object(
            pipeline.nmt, "translate", return_value="您好,今天检查设备。"
        ), patch.object(pipeline.tts.tts, "_piper", side_effect=speech), patch.object(
            pipeline, "_play_audio", side_effect=play
        ):
            pipeline._translate_utterance(job)
        self.assertEqual(len(played), 2)
        self.assertEqual(generated[1][1], 1, "The first phrase must already be queued")
        self.assertEqual(len(exported), 1, "Export one complete utterance, not partial WAV overwrites")
        self.assertEqual(len(exported[0]), 480)
