"""Tk callbacks must not make capture wait for the UI while holding its lock."""
from pathlib import Path
import subprocess
import sys
import textwrap
import unittest


class GUIResponsivenessTests(unittest.TestCase):
    def test_language_toggle_does_not_deadlock_with_capture_meter_callback(self):
        script = textwrap.dedent("""
            import threading
            import tkinter as tk
            from unittest.mock import patch
            from pipeline import OneVoicePipeline
            from ui.app_gui import DuoVoiceGUI

            try:
                root = tk.Tk()
            except tk.TclError:
                raise SystemExit(77)
            root.withdraw()
            with patch.object(OneVoicePipeline, '_prewarm_models'), patch.object(DuoVoiceGUI, '_populate_audio_devices'):
                gui = DuoVoiceGUI(root)
            entered, finished = threading.Event(), threading.Event()
            failures = []

            def capture_callback():
                try:
                    with gui.pipeline._capture_lock:
                        entered.set()
                        gui._handle_audio_level(.02, .08, True, 'speech')
                        finished.set()
                except BaseException as exc:
                    failures.append(str(exc))

            worker = threading.Thread(target=capture_callback, daemon=True)
            def toggle():
                worker.start()
                assert entered.wait(1), 'Capture did not start'
                gui.pipeline.set_auto_detect_language(False)
                assert finished.is_set(), 'Capture is still waiting for the Tk thread'
                root.after(0, root.quit)

            root.after(0, toggle)
            root.mainloop()
            worker.join(1)
            gui.pipeline.close()
            root.destroy()
            assert not failures, failures
            print('capture and language toggle completed')
        """)
        try:
            result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[1],
                                    capture_output=True, text=True, timeout=8)
        except subprocess.TimeoutExpired:
            self.fail("Tk language toggle deadlocked with the capture callback")
        if result.returncode == 77:
            self.skipTest("Tk desktop runtime unavailable")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("capture and language toggle completed", result.stdout)

    def test_close_returns_without_waiting_for_native_inference(self):
        script = textwrap.dedent("""
            import threading
            import time
            import tkinter as tk
            from unittest.mock import patch
            from pipeline import OneVoicePipeline
            from ui.app_gui import DuoVoiceGUI
            try:
                root = tk.Tk()
            except tk.TclError:
                raise SystemExit(77)
            root.withdraw()
            with patch.object(OneVoicePipeline, '_prewarm_models'), patch.object(DuoVoiceGUI, '_populate_audio_devices'):
                gui = DuoVoiceGUI(root)
            release = threading.Event()
            gui.pipeline.inference_thread = threading.Thread(target=lambda: release.wait(2), daemon=True)
            gui.pipeline.inference_thread.start()
            started = time.perf_counter()
            gui._on_close()
            elapsed = time.perf_counter() - started
            release.set()
            assert elapsed < .2, f'Closing blocked the Tk thread for {elapsed:.3f}s'
            root.after(3000, root.quit)
            root.mainloop()
            print('close remained responsive')
        """)
        result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, text=True, timeout=8)
        if result.returncode == 77:
            self.skipTest("Tk desktop runtime unavailable")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("close remained responsive", result.stdout)

    def test_meter_burst_is_coalesced_and_worker_status_reaches_the_ui(self):
        script = textwrap.dedent("""
            import threading
            import tkinter as tk
            from unittest.mock import patch
            from pipeline import OneVoicePipeline
            from ui.app_gui import DuoVoiceGUI
            try:
                root = tk.Tk()
            except tk.TclError:
                raise SystemExit(77)
            root.withdraw()
            with patch.object(OneVoicePipeline, '_prewarm_models'), patch.object(DuoVoiceGUI, '_populate_audio_devices'):
                gui = DuoVoiceGUI(root)
            finished = threading.Event()
            def burst():
                for i in range(5000):
                    gui._handle_audio_level(.02, .08, True, str(i))
                gui._handle_status('error: test microphone disconnected')
                finished.set()
            worker = threading.Thread(target=burst, daemon=True)
            worker.start()
            assert finished.wait(.5), 'A worker is blocked waiting for Tk'
            assert gui._ui_events.qsize() <= 1, 'Every meter frame was buffered instead of coalesced'
            root.after(100, root.quit)
            root.mainloop()
            assert '4999' in gui.lbl_vu_info.cget('text'), 'Latest meter state did not render'
            assert 'test microphone disconnected' in gui.lbl_mic_status.cget('text')
            gui.pipeline.close()
            root.destroy()
            print('meter burst remained bounded and status rendered')
        """)
        result = subprocess.run([sys.executable, "-c", script], cwd=Path(__file__).resolve().parents[1],
                                capture_output=True, text=True, timeout=8)
        if result.returncode == 77:
            self.skipTest("Tk desktop runtime unavailable")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("meter burst remained bounded and status rendered", result.stdout)
