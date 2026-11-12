"""Submission drafts must follow the measured host and preserve evidence gaps."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class SubmissionDraftTests(unittest.TestCase):
    def module(self):
        spec = importlib.util.spec_from_file_location('submission_evidence', ROOT / 'campus_8550/evidence.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertTrue(callable(getattr(module, 'write_submission_draft', None)),
                        'Submission draft export is missing')
        return module

    def test_pc_rehearsal_keeps_actual_host_and_missing_video_in_submission_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            suite = Path(directory)
            (suite / 'TABLE_3.md').write_text('Measured latency: 900 ms', encoding='utf-8')
            context = {'context': 'pc', 'target_requested': 'QCS8550',
                       'pack_manifest_sha256': 'abc123',
                       'source_build': {'build_id': 'test-build', 'source_commit': '1234'},
                       'actual_host': {'platform': 'Windows-test', 'machine': 'AMD64',
                                       'packages': {'torch': '2.11.0'}}}
            fields = self.module().write_submission_draft(suite, context, {},
                        {'completed': False, 'status': 'not_started', 'actual_duration_s': None})
            saved = json.loads((suite / 'submission_fields.json').read_text(encoding='utf-8'))
            self.assertEqual(saved, fields)
            self.assertEqual(fields['benchmark_host']['platform'], 'Windows-test')
            self.assertEqual(fields['build_id'], 'test-build')
            self.assertFalse(fields['demo_completed'])
            self.assertIsNone(fields['video_sha256'])
            self.assertIn('actual_demo_device_and_audio_setup', fields['pending_fields'])
            draft = (suite / 'SUBMISSION_DRAFT.md').read_text(encoding='utf-8')
            self.assertIn('Windows-test', draft)
            self.assertIn('900 ms', draft)

    def test_attached_video_and_observed_duration_survive_without_inventing_access_links(self):
        with tempfile.TemporaryDirectory() as directory:
            suite = Path(directory)
            (suite / 'TABLE_3.md').write_text('Table 3', encoding='utf-8')
            fields = self.module().write_submission_draft(suite,
                        {'context': 'campus', 'pack_manifest_sha256': 'f' * 64,
                         'actual_host': {'platform': 'Linux-test', 'machine': 'aarch64'}},
                        {'file_sha256': 'a' * 64, 'network_disconnection_seconds': 8,
                         'demo_start_seconds': 15, 'uncut_confirmed': True},
                        {'completed': True, 'status': 'completed', 'actual_duration_s': 1805})
            self.assertEqual(fields['build_id'], 'pack-' + 'f' * 16)
            self.assertEqual(fields['actual_duration_s'], 1805)
            self.assertEqual(fields['video_sha256'], 'a' * 64)
            self.assertIn('judge_accessible_video_package_evidence_links', fields['pending_fields'])


if __name__ == '__main__':
    unittest.main()
