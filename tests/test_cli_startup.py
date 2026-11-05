"""CLI lifecycle and direction checks with real workers and no model/device I/O."""
import contextlib
import io
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import app
from config import cfg
from pipeline import OneVoicePipeline


class InputDevice:
    """PortAudio boundary: opening/starting can fail without using a microphone."""

    default = SimpleNamespace(device=(0, 0))

    def __init__(self, open_error=None, start_error=None, stop_error=None):
        self.open_error, self.start_error, self.stop_error = open_error, start_error, stop_error
        self.closed = False

    def query_devices(self, device=None, kind=None):
        info = {"name": "test microphone", "max_input_channels": 1, "default_samplerate": 16000}
        return info if device is not None or kind is not None else [info]

    def InputStream(self, **options):
        if self.open_error:
            raise self.open_error
        return self

    def start(self):
        if self.start_error:
            raise self.start_error

    def stop(self):
        if self.stop_error:
            raise self.stop_error

    def close(self):
        self.closed = True


class CLIStartupTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def make_pipeline(self):
        pipeline = OneVoicePipeline(prewarm=False, playback_enabled=False)
        pipeline._ready_event.set()
        self.addCleanup(pipeline.close)
        return pipeline

    def make_app(self):
        pipeline = self.make_pipeline()
        with patch.object(app, "OneVoicePipeline", return_value=pipeline):
            instance = app.OneVoiceApp()
        return instance

    def assert_closed(self, instance):
        self.assertFalse(instance.is_running)
        self.assertFalse(instance.pipeline.is_running)
        for worker in (instance.pipeline.worker_thread, instance.pipeline.inference_thread):
            self.assertFalse(worker and worker.is_alive())
        with self.assertRaisesRegex(RuntimeError, "closed"):
            instance.pipeline.playback.play([0.1], 16000)

    def test_missing_sounddevice_returns_failure_and_closes_pipeline(self):
        instance = self.make_app()
        with patch.object(app, "sd", None), patch.object(app, "HAS_SOUNDDEVICE", False):
            self.assertEqual(instance.start(), 1)
        self.assert_closed(instance)

    def test_microphone_open_failure_returns_failure_and_stops_workers(self):
        instance = self.make_app()
        with patch.object(app, "sd", InputDevice(open_error=OSError("microphone unavailable"))), patch.object(
            app, "HAS_SOUNDDEVICE", True
        ):
            self.assertEqual(instance.start(), 1)
        self.assert_closed(instance)

    def test_stream_start_failure_still_closes_stream_when_stop_fails(self):
        instance = self.make_app()
        device = InputDevice(start_error=OSError("cannot start input"), stop_error=OSError("not started"))
        with patch.object(app, "sd", device), patch.object(app, "HAS_SOUNDDEVICE", True):
            self.assertEqual(instance.start(), 1)
        self.assertTrue(device.closed)
        self.assert_closed(instance)

    def test_model_initialization_failure_also_closes_pipeline(self):
        instance = self.make_app()
        instance.pipeline._ready_event.clear()
        instance.pipeline._load_error = OSError("missing local model")
        instance.pipeline._initialization_done.set()
        with patch.object(app, "sd", InputDevice()), patch.object(app, "HAS_SOUNDDEVICE", True):
            self.assertEqual(instance.start(), 1)
        self.assert_closed(instance)

    def test_ctrl_c_exits_successfully_and_closes_stream(self):
        instance = self.make_app()
        device = InputDevice(start_error=KeyboardInterrupt())
        with patch.object(app, "sd", device), patch.object(app, "HAS_SOUNDDEVICE", True):
            self.assertEqual(instance.start(), 0)
        self.assertTrue(device.closed)
        self.assert_closed(instance)

    def run_entrypoint(self, arguments, device):
        pipelines = []

        def create_pipeline():
            pipeline = self.make_pipeline()
            pipelines.append(pipeline)
            return pipeline

        output = io.StringIO()
        with patch.multiple(cfg, active_lang_pair=("vi", "zh"), src_lang="vi", tgt_lang="zh",
                            auto_detect_language=False, enable_barge_in=False, aec_delay_ms=0, enable_beamforming=False), patch.dict(
            sys.modules, {"sounddevice": device}
        ), patch("pipeline.OneVoicePipeline", side_effect=create_pipeline), patch.object(
            sys, "argv", ["app.py", *arguments]
        ), contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            try:
                runpy.run_path(str(Path(app.__file__)), run_name="__main__")
            except SystemExit as exc:
                code = exc.code
            else:
                code = 0
        return code, output.getvalue(), pipelines

    def test_default_and_explicit_auto_enable_bidirectional_live_conversation(self):
        for arguments in ([], ["--pair", "auto"]):
            with self.subTest(arguments=arguments):
                code, output, pipelines = self.run_entrypoint(arguments, InputDevice(start_error=KeyboardInterrupt()))
                self.assertEqual(code, 0, output)
                self.assertTrue(pipelines[0].auto_detect_language)
                self.assertIn("Speak Vietnamese or Chinese", output)

    def test_pair_is_applied_before_pipeline_creation_and_changes_prompt(self):
        for pair, expected, prompt in (("vi-zh", ("vi", "zh"), "Vietnamese"),
                                       ("zh-vi", ("zh", "vi"), "Chinese")):
            with self.subTest(pair=pair):
                code, output, pipelines = self.run_entrypoint(
                    ["--pair", pair], InputDevice(start_error=KeyboardInterrupt())
                )
                self.assertEqual(code, 0, output)
                self.assertEqual(pipelines[0]._pair, expected)
                self.assertIn(f"Speak {prompt}", output)

    def test_entrypoint_propagates_microphone_failure_status(self):
        code, output, _ = self.run_entrypoint([], InputDevice(open_error=OSError("no microphone")))
        self.assertEqual(code, 1, output)

    def test_list_devices_without_sounddevice_returns_failure(self):
        code, output, pipelines = self.run_entrypoint(["--list-devices"], None)
        self.assertEqual(code, 1, output)
        self.assertEqual(pipelines, [])

    def test_unsupported_pair_is_rejected_before_pipeline_creation(self):
        code, output, pipelines = self.run_entrypoint(["--pair", "en-vi"], InputDevice())
        self.assertEqual(code, 2, output)
        self.assertEqual(pipelines, [])


if __name__ == "__main__":
    unittest.main()
