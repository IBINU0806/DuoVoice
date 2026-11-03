"""Real playback-manager behavior with the PortAudio device boundary isolated."""
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from audio.playback import PlaybackManager
from audio.aec import AcousticEchoCanceller
import time


class CallbackStop(Exception):
    pass


class CallbackAbort(Exception):
    pass


class PortAudioDevice:
    CallbackStop, CallbackAbort = CallbackStop, CallbackAbort

    def __init__(self, pause=False, native_only=False, underflow=False):
        self.output = []
        self.first = threading.Event()
        self.release = threading.Event()
        self.native_only = native_only
        self.underflow = underflow
        if not pause:
            self.release.set()

    def query_devices(self, device, kind):
        return {"default_samplerate": 24000, "max_output_channels": 1}

    def OutputStream(self, **options):
        device = self
        if self.native_only and "callback" in options:
            raise AssertionError("Device playback must use the native blocking writer")

        class Stream:
            time = 100.0
            latency = 0.18

            def __init__(self):
                self.aborted = threading.Event()

            def __enter__(self):
                if "callback" not in options:
                    return self
                def render():
                    try:
                        for index in range(100):
                            output = np.zeros((480, 1), np.float32)
                            try:
                                options["callback"](output, 480, SimpleNamespace(outputBufferDacTime=100+index*.02, currentTime=100+index*.02), False)
                            except CallbackStop:
                                device.output.append(output.copy())
                                break
                            device.output.append(output.copy())
                            device.first.set()
                            device.release.wait(2)
                    except CallbackAbort:
                        pass
                    finally:
                        options["finished_callback"]()
                self.thread = threading.Thread(target=render)
                self.thread.start()
                return self

            def __exit__(self, *args):
                if hasattr(self, "thread"):
                    self.thread.join(3)

            def write(self, wave):
                device.output.append(wave.copy())
                device.first.set()
                while not device.release.wait(0.01):
                    if self.aborted.is_set():
                        raise RuntimeError("Native write aborted")
                return device.underflow

            def abort(self):
                self.aborted.set()
        return Stream()


class PlaybackTests(unittest.TestCase):
    def test_native_writes_are_bounded_for_driver_interruptibility(self):
        device = PortAudioDevice(native_only=True)
        player = PlaybackManager(lambda *args, **kwargs: None)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(24000, np.float32) * 0.2, 24000)
                self.assertTrue(ticket.done.wait(2))
                self.assertIsNone(ticket.error)
                self.assertLessEqual(max(len(block) for block in device.output), 2400)
            finally:
                player.close()

    def test_late_reference_feed_cannot_repopulate_after_interrupt(self):
        device = PortAudioDevice(pause=True, native_only=True)
        aec = AcousticEchoCanceller(filter_length=16)
        entered, release = threading.Event(), threading.Event()
        def delayed_reference(*args, **kwargs):
            entered.set()
            release.wait(2)
            aec.feed_playback_reference(*args, **kwargs)
        player = PlaybackManager(delayed_reference, reference_reset_callback=aec.clear_playback_reference)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(24000, np.float32) * 0.2, 24000)
                self.assertTrue(entered.wait(2))
                cancel = threading.Thread(target=player.cancel)
                cancel.start()
                self.assertTrue(ticket.done.wait(2))
                release.set()
                cancel.join(2)
                self.assertFalse(cancel.is_alive())
                self.assertFalse(np.any(aec._reference(480, 100.3)))
            finally:
                release.set()
                device.release.set()
                player.close()

    def test_interrupt_revokes_future_echo_reference_for_unplayed_audio(self):
        device = PortAudioDevice(pause=True, native_only=True)
        aec = AcousticEchoCanceller(filter_length=16)
        aec.w[0] = 0.5
        ready = threading.Event()
        def reference(*args, **kwargs):
            aec.feed_playback_reference(*args, **kwargs)
            ready.set()
        player = PlaybackManager(reference)
        player.reference_reset_callback = aec.reset
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(24000, np.float32) * 0.2, 24000)
                self.assertTrue(device.first.wait(2))
                # First reference feed may cold-load SciPy; this is not the abort-latency assertion.
                self.assertTrue(ready.wait(10))
                before, _ = aec.cancel(np.zeros(480, np.float32), timestamp=100.3)
                self.assertGreater(float(np.max(np.abs(before))), 0.01)
                player.cancel()
                self.assertTrue(ticket.done.wait(2))
                after, _ = aec.cancel(np.zeros(480, np.float32), timestamp=100.3)
                np.testing.assert_array_equal(after, np.zeros(480, np.float32))
            finally:
                device.release.set()
                player.close()

    def test_native_writer_does_not_require_python_device_callbacks(self):
        device = PortAudioDevice(native_only=True)
        player = PlaybackManager(lambda *args, **kwargs: None)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(960, np.float32) * 0.3, 24000)
                self.assertTrue(ticket.done.wait(2))
                self.assertIsNone(ticket.error)
                self.assertTrue(ticket.started.is_set())
            finally:
                player.close()

    def test_native_writer_underflow_is_still_an_error(self):
        device = PortAudioDevice(underflow=True)
        errors = []
        player = PlaybackManager(lambda *args, **kwargs: None, errors.append)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(960, np.float32) * 0.3, 24000)
                self.assertTrue(ticket.done.wait(2))
                self.assertIsNotNone(ticket.error)
                self.assertTrue(errors)
            finally:
                player.close()

    def test_slow_reference_processing_cannot_block_device_callback(self):
        device = PortAudioDevice()
        release = threading.Event()
        entered = threading.Event()
        def slow_reference(*args, **kwargs):
            entered.set()
            release.wait(3)
        player = PlaybackManager(slow_reference)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(960, np.float32) * 0.3, 24000)
                self.assertTrue(entered.wait(1))
                self.assertTrue(ticket.done.wait(0.5), "Render reference work blocked the audio callback")
            finally:
                release.set()
                player.close()

    def test_render_reference_matches_actual_device_samples(self):
        device = PortAudioDevice()
        references = []
        received = threading.Event()
        def reference(wave, **metadata):
            references.append(wave.copy())
            if sum(map(len, references)) >= 960:
                received.set()
        player = PlaybackManager(reference)
        with patch("audio.playback.sd", device):
            try:
                ticket = player.play(np.ones(960, np.float32) * 0.3, 24000)
                self.assertTrue(ticket.done.wait(3))
                self.assertIsNone(ticket.error)
                self.assertTrue(ticket.started.is_set())
                self.assertTrue(received.wait(1))
                np.testing.assert_array_equal(np.concatenate(references), np.concatenate(device.output)[:, 0])
            finally:
                player.close()

    def test_interrupt_aborts_active_audio_and_cancels_queued_audio(self):
        device = PortAudioDevice(pause=True)
        player = PlaybackManager(lambda *args, **kwargs: None)
        with patch("audio.playback.sd", device):
            try:
                first = player.play(np.ones(4800, np.float32) * 0.2, 24000)
                self.assertTrue(device.first.wait(3))
                pending = player.play(np.ones(960, np.float32) * 0.7, 24000)
                player.cancel()
                device.release.set()
                self.assertTrue(first.done.wait(3))
                self.assertTrue(first.cancelled)
                self.assertTrue(pending.cancelled)
                self.assertEqual(len(device.output), 1)
            finally:
                device.release.set()
                player.close()


if __name__ == "__main__":
    unittest.main()
