import json
import gc
import os
from pathlib import Path
import sys
import tempfile
import unittest
import warnings
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
import measure_run


class MeasureRunTests(unittest.TestCase):
    def test_gpu_process_rows_keep_unknown_memory_unavailable(self):
        self.assertEqual(measure_run.parse_nvidia_memory('10, 12\n11, 7\n', {10}), 12 * 1024 * 1024)
        self.assertIsNone(measure_run.parse_nvidia_memory('10, [N/A]\n', {10}))
        self.assertIsNone(measure_run.parse_nvidia_memory('11, 7\n', {10}))
        self.assertIsNone(measure_run.parse_nvidia_memory('10, 12\n11, [N/A]\n', {10, 11}))

    def test_captures_nonzero_exit_and_process_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "run"
            report = measure_run.run(
                [sys.executable, "-c", "import time; print('progress', flush=True); time.sleep(.25); raise SystemExit(7)"],
                output, sample_interval_s=0.05,
            )
            self.assertEqual(report["exit_code"], 7)
            self.assertGreater(report["process_tree_peak_rss_bytes"], 0)
            self.assertEqual(report["sample_interval_ms"], 50)
            self.assertFalse(report["network_disconnected_verified"])
            self.assertIn("miss", report["rss_measurement_caveat"].lower())
            self.assertTrue(report["started_at_utc"] and report["ended_at_utc"])
            self.assertIn("progress", (output / "stdout.log").read_text())
            self.assertTrue((output / "stderr.log").exists())

    def test_python_network_guard_denies_and_records_connect(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "guarded"
            script = "import socket; socket.create_connection(('127.0.0.1', 9), timeout=.1)"
            report = measure_run.run([sys.executable, "-c", script], output,
                                     deny_python_network=True, sample_interval_s=0.05)
            self.assertNotEqual(report["exit_code"], 0)
            self.assertFalse(report["network_disconnected_verified"])
            attempts = json.loads((output / "network_attempts.json").read_text())
            self.assertTrue(attempts)
            self.assertIn(attempts[0]["operation"], {"connect", "getaddrinfo"})
            self.assertIn("127.0.0.1", attempts[0]["destination"])

    def test_refuses_nonempty_output_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "existing"
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("keep")
            with self.assertRaises(FileExistsError):
                measure_run.run([sys.executable, "-c", "pass"], output)
            self.assertEqual(marker.read_text(), "keep")

    def test_records_script_mutation_and_before_after_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "mutate.py"
            script.write_text("from pathlib import Path\np=Path(__file__)\np.write_text(p.read_text() + '# modified\\n')\n")
            report = measure_run.run([sys.executable, str(script)], root / "mutation")
            self.assertFalse(report["source_unchanged_during_run"])
            before, after = report["source_sha256_before"], report["source_sha256_after"]
            key = str(script.resolve())
            self.assertNotEqual(before["command_script"][key], after["command_script"][key])

    def test_python_bootstrap_preserves_requested_interpreter(self):
        command = ["python-custom.exe", "benchmarks/run_pipeline_replay.py", "--limit", "1"]
        child = measure_run._child_command(command, guard=True)
        self.assertEqual(child[0], "python-custom.exe")
        self.assertEqual(child[1], "-c")

    def test_rejects_python_interpreter_options_other_than_c(self):
        for option in ("-m", "-u"):
            with self.subTest(option=option), self.assertRaises(ValueError):
                measure_run._child_command(["python", option, "module_or_script"], guard=False)

    def test_redacts_paired_hf_token_flags(self):
        safe = measure_run._safe_command([
            "python", "script.py", "--hf-token", "secret-one", "--hf_token", "secret-two"
        ])
        self.assertNotIn("secret-one", safe)
        self.assertNotIn("secret-two", safe)
        self.assertEqual(safe[-4:], ["--hf-token", "<redacted>", "--hf_token", "<redacted>"])

    @unittest.skipUnless(hasattr(__import__("socket").socket, "sendmsg"), "socket.sendmsg is unavailable")
    def test_guard_denies_sendmsg_when_supported(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "sendmsg"
            script = "import socket; s=socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM); s.sendmsg([b'x'])"
            report = measure_run.run([sys.executable, "-c", script], output, deny_python_network=True)
            self.assertNotEqual(report["exit_code"], 0)
            attempts = json.loads((output / "network_attempts.json").read_text())
            self.assertEqual(attempts[0]["operation"], "sendmsg")

    def test_guard_denies_dns_lookup_and_strips_credential_environment(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(
            os.environ, {"SERVICE_API_TOKEN": "dont-record-me", "SOME_PASSWORD": "also-secret"}
        ):
            output = Path(directory) / "dns"
            script = "import os, socket; print(os.getenv('SERVICE_API_TOKEN')); socket.getaddrinfo('localhost', 80)"
            report = measure_run.run([sys.executable, "-c", script], output, deny_python_network=True)
            self.assertNotEqual(report["exit_code"], 0)
            self.assertIn("SERVICE_API_TOKEN", report["credential_env_vars_removed"])
            self.assertNotIn("dont-record-me", (output / "stdout.log").read_text())
            attempts = json.loads((output / "network_attempts.json").read_text())
            self.assertTrue(attempts)
            self.assertEqual(attempts[0]["operation"], "getaddrinfo")

    def test_instant_exit_reports_peak_rss_or_unavailable(self):
        with tempfile.TemporaryDirectory() as directory:
            report = measure_run.run([sys.executable, "-c", "pass"], Path(directory) / "instant")
            peak = report["process_tree_peak_rss_bytes"]
            self.assertTrue(peak is None or peak > 0)
            if peak is None:
                self.assertEqual(report["rss_sample_count"], 0)
                self.assertIn("unavailable", report["rss_measurement_caveat"].lower())

    def test_closes_child_output_pipes(self):
        with tempfile.TemporaryDirectory() as directory, warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            measure_run.run([sys.executable, "-c", "pass"], Path(directory) / "pipes")
            gc.collect()
            self.assertFalse([warning for warning in caught if issubclass(warning.category, ResourceWarning)])


if __name__ == "__main__":
    unittest.main()
