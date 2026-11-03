"""Exercise the Windows CLI entry point with the real batch interpreter."""
import os
from pathlib import Path
import subprocess
import unittest


@unittest.skipUnless(os.name == "nt", "Windows batch launcher")
class LauncherTests(unittest.TestCase):
    def run_cli(self, option):
        root = Path(__file__).resolve().parents[1]
        return subprocess.run(["cmd.exe", "/d", "/c", "run_cli.bat", option],
                              cwd=root, input="\n", capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30)

    def test_cli_help_runs_through_batch_launcher(self):
        result = self.run_cli("--help")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("--mic-device", result.stdout)

    def test_cli_argument_error_reaches_the_caller(self):
        result = self.run_cli("--definitely-invalid")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("unrecognized arguments", result.stderr)
