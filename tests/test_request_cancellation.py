"""A cancelled GUI request must never resume speech after a native model returns."""
from concurrent.futures import CancelledError
from types import SimpleNamespace
import threading
import unittest
from unittest.mock import Mock, patch

import numpy as np

from audio.playback import PlaybackTicket
from pipeline import OneVoicePipeline
from ui.app_gui import DuoVoiceGUI


class RequestCancellationTests(unittest.TestCase):
    def make_gui(self):
        gui = DuoVoiceGUI.__new__(DuoVoiceGUI)
        gui.pipeline = OneVoicePipeline(prewarm=False)
        gui.pipeline.tts.tts.cache_enabled = False
        gui.current_src, gui.current_tgt = "vi", "zh"
        gui._benchmark_records = []
        gui.root = SimpleNamespace(after=lambda delay, callback, *args: callback(*args))
        for name in ("btn_run_test", "btn_run_audio", "lbl_mic_status", "card_asr", "card_asr_sub",
                     "card_nmt", "card_nmt_sub", "card_tts", "card_tts_sub", "card_tot", "card_tot_sub",
                     "_append_log"):
            setattr(gui, name, Mock())
        return gui

    def test_gui_cancel_during_native_work_prevents_speech_and_success_record(self):
        for source, phase, translation in (("text", "nmt", "hello, world."),
                                           ("text", "tts", "hello"),
                                           ("audio", "asr", "hello, world."),
                                           ("audio", "nmt", "hello, world."),
                                           ("audio", "tts", "hello")):
            with self.subTest(source=source, phase=phase):
                gui = self.make_gui()
                pipeline = gui.pipeline
                played = []
                wave = np.ones(240, np.float32) * 0.1

                def result(stage, value):
                    if phase == stage:
                        pipeline.interrupt_playback()
                    return value

                def play(*args, **kwargs):
                    played.append(args[0])
                    ticket = PlaybackTicket()
                    ticket.started.set()
                    ticket.done.set()
                    return ticket

                with patch.object(pipeline, "transcribe_audio", side_effect=lambda *a, **k: result("asr", "new input")), patch.object(
                    pipeline.nmt, "translate", side_effect=lambda *a, **k: result("nmt", translation)
                ), patch.object(pipeline.tts.tts, "_piper", side_effect=lambda *a, **k: result("tts", wave)), patch.object(
                    pipeline.playback, "play", side_effect=play
                ), patch("soundfile.read", return_value=(wave, 16000)):
                    if source == "text":
                        gui._execute_inference_thread("new input", pair=("vi", "zh"))
                    else:
                        path = SimpleNamespace(exists=lambda: True, name="input.wav")
                        gui._execute_audio_thread((path, "sample", "reference"), ("vi", "zh"))
                self.assertEqual(played, [], "Interruption must revoke the in-flight GUI request")
                self.assertEqual(gui._benchmark_records, [])

    def test_gui_cancel_between_single_phrase_synthesis_and_enqueue_prevents_speech(self):
        gui = self.make_gui()
        pipeline = gui.pipeline
        original = pipeline._play_audio
        played = []

        def race(*args, **kwargs):
            pipeline.interrupt_playback()
            return original(*args, **kwargs)

        with patch.object(pipeline.nmt, "translate", return_value="hello"), patch.object(
            pipeline.tts.tts, "_piper", return_value=np.ones(240, np.float32) * 0.1
        ), patch.object(pipeline, "_play_audio", side_effect=race), patch.object(
            pipeline.playback, "play", side_effect=lambda *a, **k: played.append(a[0])
        ):
            gui._execute_inference_thread("new input", pair=("vi", "zh"))
        self.assertEqual(played, [])
        self.assertEqual(gui._benchmark_records, [])

    def test_single_phrase_synthesis_observes_interruption_without_a_gui(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)

        def synthesize(*args, **kwargs):
            pipeline.interrupt_playback()
            return np.ones(240, np.float32) * 0.1

        with patch.object(pipeline.tts, "synthesize_stream", side_effect=synthesize):
            with self.assertRaises(CancelledError):
                pipeline.synthesize_speech("hello", "zh")

    def test_audio_output_callback_can_interrupt_without_deadlocking(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        pipeline.on_audio_output = lambda audio: pipeline.interrupt_playback()
        worker = threading.Thread(target=pipeline._play_audio, args=(np.ones(24, np.float32) * 0.1,), daemon=True)
        worker.start()
        worker.join(0.2)
        self.assertFalse(worker.is_alive(), "Application callbacks cannot hold the conversation lock")
