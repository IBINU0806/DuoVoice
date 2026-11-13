"""Campus pack: catch leaked credentials, changed inputs and false NPU success."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
import subprocess
import shutil
import zipfile
import threading
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class CampusPackTests(unittest.TestCase):
    def tool(self):
        path = ROOT / 'campus_8550' / 'campus.py'
        self.assertTrue(path.is_file(), 'Campus preparation CLI is missing')
        spec = importlib.util.spec_from_file_location('campus_tool', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_source_selection_excludes_keys_caches_and_legacy_device_scripts(self):
        tool = self.tool()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ['pipeline.py', 'config.py', 'qdc_id.pem', 'auto_prepare_device.py',
                         'runtime/onnx_runtime.py', 'runtime/client.ini', 'runtime/.env',
                         'runtime/__pycache__/cached.py', 'campus_8550/README_VI.md']:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('sample', encoding='utf-8')
            self.assertEqual({p.relative_to(root).as_posix() for p in tool.source_files(root)},
                             {'pipeline.py', 'config.py', 'runtime/onnx_runtime.py',
                              'campus_8550/README_VI.md'})

    def test_build_refuses_missing_offline_assets_before_creating_output(self):
        tool = self.tool()
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'pack'
            with self.assertRaisesRegex(FileNotFoundError, 'assets'):
                tool.build(output, Path(directory) / 'missing_assets')
            self.assertFalse(output.exists())

    def test_integrity_detects_modified_and_missing_file_and_rejects_escape(self):
        tool = self.tool()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'model.bin').write_bytes(b'weights')
            (root / 'source.py').write_text('source')
            tool.seal(root, {'commit': 'example'})
            self.assertEqual(tool.verify(root), [])
            (root / 'model.bin').write_bytes(b'changed')
            (root / 'source.py').unlink()
            errors = tool.verify(root)
            self.assertTrue(any('model.bin' in e for e in errors))
            self.assertTrue(any('source.py' in e for e in errors))
            manifest = json.loads((root / 'manifest.json').read_text())
            manifest['files']['../outside'] = {'sha256': 'x', 'bytes': 1}
            (root / 'manifest.json').write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                tool.verify(root)

    def test_large_pack_hashes_independent_files_concurrently(self):
        tool = self.tool()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'first.bin').write_bytes(b'first')
            (root / 'second.bin').write_bytes(b'second')
            barrier = threading.Barrier(2, timeout=2)
            actual_digest = tool.digest

            def slow_io(path):
                barrier.wait()
                return actual_digest(path)

            with patch.object(tool, 'digest', side_effect=slow_io):
                try:
                    tool.seal(root, {})
                except threading.BrokenBarrierError:
                    self.fail('Independent file reads serialize; vendor SDK verification stalls on many small files')
            self.assertEqual(tool.verify(root), [])

    def test_portable_dataset_keeps_unicode_hash_and_resolves_after_move(self):
        tool = self.tool()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            audio = root / 'audio.wav'
            audio.write_bytes(b'wave')
            records = [{'sample_id': 'v1', 'pair': 'vi-zh', 'source_audio': 'audio.wav',
                        'source_audio_sha256': hashlib.sha256(b'wave').hexdigest(),
                        'source_reference': 'Không dừng máy', 'target_reference': '不要停机'}]
            manifest = root / 'dataset.jsonl'
            manifest.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in records), encoding='utf-8')
            resolved = tool.resolve_dataset(manifest)
            self.assertEqual(resolved[0]['source_audio'], str(audio.resolve()))
            self.assertEqual(resolved[0]['target_reference'], '不要停机')
            audio.write_bytes(b'changed')
            with self.assertRaises(ValueError):
                tool.resolve_dataset(manifest)

    def test_transfer_rejects_remote_shell_syntax_before_connecting(self):
        script = ROOT / 'campus_8550/transfer.ps1'
        self.assertTrue(script.is_file(), 'Transfer helper is missing')
        result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script),
                                 '-Pack', str(ROOT), '-DeviceHost', '127.0.0.1;whoami',
                                 '-DeviceUser', 'root'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Invalid device host', result.stderr)

    def test_setup_checks_architecture_before_creating_environment(self):
        script = ROOT / 'campus_8550/setup_box.sh'
        self.assertTrue(script.is_file(), 'ARM64 offline setup helper is missing')
        bash = 'C:/Program Files/Git/bin/bash.exe' if sys.platform == 'win32' else shutil.which('bash')
        if not Path(bash).is_file():
            self.skipTest('Bash unavailable on Windows')
        result = subprocess.run([bash, str(script)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires Linux ARM64', result.stderr)

    def test_collect_rejects_unscoped_remote_directory(self):
        script = ROOT / 'campus_8550/collect.ps1'
        self.assertTrue(script.is_file(), 'Collection helper is missing')
        result = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script),
                                 '-DeviceHost', '127.0.0.1', '-DeviceUser', 'root',
                                 '-RemoteDirectory', '/', '-Output', 'unused'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('RemoteDirectory must be under', result.stderr)


class CampusComponentTests(unittest.TestCase):
    def runner(self):
        path = ROOT / 'campus_8550' / 'component.py'
        self.assertTrue(path.is_file(), 'Component runner is missing')
        spec = importlib.util.spec_from_file_location('campus_component', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_qnn_requires_provider_and_existing_target_library(self):
        runner = self.runner()
        with self.assertRaises(RuntimeError):
            runner.provider_configuration('qnn', ['CPUExecutionProvider'], None)
        with self.assertRaises(FileNotFoundError):
            runner.provider_configuration('qnn', ['QNNExecutionProvider'], '/missing/libQnnHtp.so')
        self.assertEqual(runner.provider_configuration('cpu', ['CPUExecutionProvider'], None),
                         ['CPUExecutionProvider'])

    def test_comparison_rejects_wrong_shape_nonfinite_and_wrong_sample_count(self):
        import numpy as np
        compare = self.runner().compare
        expected = {'output': [np.array([[1., 2.]], dtype=np.float32)]}
        self.assertTrue(compare(expected, {'output': [np.array([[1., 2.]])]}, 0.01)['passed'])
        for actual in ({'output': [np.array([1., 2.])]},
                       {'output': [np.array([[float('nan'), 2.]])]},
                       {'output': []}, {'wrong': [np.array([[1., 2.]])]}):
            self.assertFalse(compare(expected, actual, 0.01)['passed'])
        self.assertFalse(compare(expected, {'output': [np.array([[9., 9.]])]}, 0.01)['passed'])

    def test_raw_inputs_preserve_declared_dtypes_and_named_input_order(self):
        import numpy as np
        runner = self.runner()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            metadata = {'input_names': ['mask', 'ids'], 'cal_count': 1, 'eval_count': 1}
            np.savez(root / 'inputs.npz', cal_000__mask=np.array([[1]], np.int64),
                     cal_000__ids=np.array([[7]], np.int64),
                     eval_000__mask=np.array([[1]], np.int64), eval_000__ids=np.array([[8]], np.int64))
            runner.write_raw_inputs(root, metadata, root / 'raw')
            line = (root / 'raw' / 'eval.txt').read_text().strip()
            self.assertEqual(line, 'mask:=eval_000_mask.raw ids:=eval_000_ids.raw')
            self.assertEqual(np.fromfile(root / 'raw' / 'eval_000_ids.raw', dtype=np.int64).tolist(), [8])


class DependencyLockTests(unittest.TestCase):
    def test_target_audit_rejects_windows_wheel_and_missing_direct_requirement(self):
        path = ROOT / 'campus_8550/dependencies.py'
        self.assertTrue(path.is_file())
        spec = importlib.util.spec_from_file_location('campus_dependencies', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wrong = root / 'example-1.0-cp312-cp312-win_amd64.whl'
            with zipfile.ZipFile(wrong, 'w') as wheel:
                wheel.writestr('example-1.0.dist-info/METADATA', 'Name: example\nVersion: 1.0\n')
            with self.assertRaisesRegex(ValueError, 'incompatible'):
                module.audit(root, '310')
            wrong.unlink()
            with zipfile.ZipFile(root / 'example-1.0-py3-none-any.whl', 'w') as wheel:
                wheel.writestr('example-1.0.dist-info/METADATA', 'Name: example\nVersion: 1.0\n')
            requirements = root / 'required.txt'
            requirements.write_text('numpy==2.2.6\n')
            self.assertEqual(module.audit(root, '310', requirements)['missing'], ['numpy==2.2.6'])

    def test_target_marker_finds_dependency_missing_only_on_linux_python310(self):
        path = ROOT / 'campus_8550/dependencies.py'
        self.assertTrue(path.is_file(), 'Target dependency verifier is missing')
        spec = importlib.util.spec_from_file_location('campus_dependencies', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with zipfile.ZipFile(root / 'example-1.0-py3-none-any.whl', 'w') as wheel:
                wheel.writestr('example-1.0.dist-info/METADATA',
                               'Metadata-Version: 2.1\nName: example\nVersion: 1.0\n'
                               'Requires-Python: >=3.10\n'
                               'Requires-Dist: exceptiongroup>=1; python_version < "3.11" and sys_platform == "linux"\n')
            self.assertEqual(module.audit(root, '310')['missing'], ['exceptiongroup>=1'])
            self.assertEqual(module.audit(root, '312')['missing'], [])
            module.write_lock(root, '312')
            self.assertIn('example==1.0 --hash=sha256:', (root / 'requirements.lock.txt').read_text())


if __name__ == '__main__':
    unittest.main()
