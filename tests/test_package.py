"""Package verification must detect corruption before offline installation."""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import verify_package


class PackageVerificationTests(unittest.TestCase):
    def test_manifest_complete_dataset_does_not_require_untracked_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "data/Vie-Man dataset"
            dataset.mkdir(parents=True)
            payload = dataset / "sample.wav"
            payload.write_bytes(b"sample audio")
            entry = {"path": "data/Vie-Man dataset/sample.wav", "size_bytes": 12,
                     "sha256": hashlib.sha256(payload.read_bytes()).hexdigest()}
            (root / "docs").mkdir()
            (root / "docs/PACKAGE_MANIFEST.json").write_text(
                json.dumps({"categories": {"data": [entry]}}), encoding="utf-8")
            (root / "docs/MODEL_MANIFEST.json").write_text(json.dumps({"models": [{
                "relative_path": "data/Vie-Man dataset", "files": [{
                    "filename": "sample.wav", "size_bytes": 12, "sha256": entry["sha256"]}]}]}),
                encoding="utf-8")
            for name in ["run_gui.bat", "run_cli.bat", "setup_offline.bat", "verify_submission.bat"]:
                (root / name).touch()
            (root / "wheelhouse").mkdir()
            (root / "wheelhouse/fixture.whl").touch()
            with patch.object(verify_package.platform, "system", return_value="Windows"), \
                 patch.object(verify_package.platform, "architecture", return_value=("64bit", "")), \
                 patch.object(verify_package.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)):
                self.assertTrue(verify_package.run_checks(root))
                (dataset / ".DS_Store").touch()
                self.assertTrue(verify_package.run_checks(root))
                payload.unlink()
                self.assertFalse(verify_package.run_checks(root))

    @unittest.skipUnless(os.name == "nt", "Windows offline installer")
    def test_setup_handles_missing_python_without_batch_syntax_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(__file__).resolve().parents[1]
            shutil.copy2(root / "setup_offline.bat", Path(directory) / "setup_offline.bat")
            system32 = Path(os.environ["SystemRoot"]) / "System32"
            result = subprocess.run([str(system32 / "cmd.exe"), "/d", "/c", "setup_offline.bat"],
                                    cwd=directory, env=dict(os.environ, PATH=str(system32)),
                                    input="\n", capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", timeout=10)
            self.assertEqual(result.returncode, 1)
            self.assertIn("Khong tim thay lenh", result.stdout)
            self.assertNotIn("unexpected", result.stderr)

    def test_same_size_corruption_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = root / "model.bin"
            payload.write_bytes(b"good")
            entries = [{"path": "model.bin", "size_bytes": 4,
                        "sha256": hashlib.sha256(b"good").hexdigest()}]
            self.assertEqual(verify_package.verify_entries(root, entries), [])
            payload.write_bytes(b"evil")
            self.assertTrue(verify_package.verify_entries(root, entries))

    def test_lfs_pointer_is_rejected_even_when_its_hash_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = b"version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 999\n"
            (root / "model.bin").write_bytes(data)
            entry = {"path": "model.bin", "size_bytes": len(data),
                     "sha256": hashlib.sha256(data).hexdigest()}
            self.assertTrue(verify_package.verify_entries(root, [entry]))

    def test_missing_files_and_paths_outside_package_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ["missing.bin", "../outside.bin"]:
                with self.subTest(name=name):
                    entry = {"path": name, "size_bytes": 0,
                             "sha256": hashlib.sha256(b"").hexdigest()}
                    self.assertTrue(verify_package.verify_entries(root, [entry]))
