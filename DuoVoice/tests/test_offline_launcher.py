"""Run the offline wrapper through cmd.exe against an isolated GUI launcher."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(os.name == "nt", "Windows batch launcher")
class OfflineLauncherTests(unittest.TestCase):
    def test_offline_wrapper_overrides_inherited_online_setting_and_preserves_status(self):
        source = Path(__file__).resolve().parents[1] / "run_offline.bat"
        self.assertTrue(source.is_file(), "Offline GUI launcher is missing")
        for status in (0, 7):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                project = root / "offline demo"
                project.mkdir()
                shutil.copyfile(source, project / source.name)
                (project / "run_gui.bat").write_text(
                    '@echo off\n'
                    '> "%~dp0observed.txt" echo %DUOVOICE_ALLOW_ONLINE_TTS%\n'
                    '>> "%~dp0observed.txt" echo %HF_HUB_OFFLINE%\n'
                    '>> "%~dp0observed.txt" echo %TRANSFORMERS_OFFLINE%\n'
                    f'exit /b {status}\n', encoding="ascii", newline="\r\n"
                )
                env = dict(os.environ, DUOVOICE_ALLOW_ONLINE_TTS="1", HF_HUB_OFFLINE="0",
                           TRANSFORMERS_OFFLINE="0")
                result = subprocess.run(
                    ["cmd.exe", "/d", "/c", str(project / source.name)], cwd=root,
                    env=env, capture_output=True, text=True, timeout=10
                )
                self.assertEqual(result.returncode, status, result.stdout + result.stderr)
                self.assertEqual((project / "observed.txt").read_text().splitlines(), ["0", "1", "1"])


if __name__ == "__main__":
    unittest.main()
