"""A stalled UI leaves a local traceback; a healthy/closed UI does not."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class UIWatchdogTests(unittest.TestCase):
    def run_watchdog(self, body):
        with tempfile.TemporaryDirectory() as directory:
            code = ("import time\nfrom runtime.ui_watchdog import watch_gui\n"
                    f"with watch_gui({directory!r}, timeout=0.5) as heartbeat:\n{body}\n"
                    "time.sleep(0.6)\n")
            result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            logs = list(Path(directory).glob("gui_*.log"))
            self.assertEqual(len(logs), 1)
            return logs[0].read_text(encoding="utf-8")

    def test_stalled_main_thread_leaves_a_stack_trace(self):
        output = self.run_watchdog("    time.sleep(0.7)")
        self.assertIn("Timeout", output)
        self.assertIn("<module>", output)

    def test_heartbeats_and_shutdown_cancel_false_hang_reports(self):
        output = self.run_watchdog("    for _ in range(8):\n        heartbeat()\n        time.sleep(0.02)")
        self.assertNotIn("Timeout", output)
        self.assertIn("GUI closed", output)
