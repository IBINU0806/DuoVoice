import csv
import json
import io
import tempfile
import unittest
from pathlib import Path

from benchmarks.evidence_suite import prepare_manifest, quality_report, memory_report, export_suite
from benchmarks.record_device_ux import record_session


class EvidenceSuiteTests(unittest.TestCase):
    def test_manifest_missing_audio_fails_instead_of_dropping_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(FileNotFoundError):
                prepare_manifest(root / 'manifest.jsonl', [
                    {'id': 'x', 'pair': 'vi-zh', 'source_audio': str(root / 'missing.wav'),
                     'source': 'xin chao', 'target': 'hello'}])
            self.assertFalse((root / 'manifest.jsonl').exists())

    def test_quality_keeps_failed_inputs_and_does_not_invent_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = Path(tmp)
            session = suite / 'session_01'
            session.mkdir()
            def save(name, rows):
                (session / name).write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
            save('execution_manifest.jsonl', [
                {'input_attempt_id': '1', 'sample_id': 'a', 'pair': 'vi-zh', 'warmup': False,
                 'source_reference': 'source', 'target_reference': 'target'},
                {'input_attempt_id': '2', 'sample_id': 'b', 'pair': 'zh-vi', 'warmup': False,
                 'source_reference': 'src', 'target_reference': 'tgt'}])
            save('input_results.jsonl', [{'input_attempt_id': '1', 'status': 'ok'},
                                         {'input_attempt_id': '2', 'status': 'error', 'errors': ['no speech']}])
            save('utterance_timings.jsonl', [
                {'input_attempt_id': '1', 'segment_id': 1, 'status': 'ok', 'transcript': 'src', 'translation': 'first'},
                {'input_attempt_id': '1', 'segment_id': 2, 'status': 'ok', 'transcript': 'more', 'translation': 'second'}])
            result = quality_report(suite)
            self.assertEqual(result['n_inputs'], 2)
            self.assertEqual(result['n_failed_inputs'], 1)

            # Export all five reports from fixture evidence, without running models.
            (session / 'run_metadata.json').write_text(json.dumps({
                'run_id': 'session_01', 'status': 'complete_with_errors', 'planned_inputs': 2,
                'planned_steady_inputs': 2}), encoding='utf-8')
            (suite / 'run_plan.json').write_text('{"requested_sessions": 1}', encoding='utf-8')
            (suite / 'run_status.json').write_text('[{"session":"session_01","exit_code":1}]', encoding='utf-8')
            (suite / 'sizes').mkdir()
            (suite / 'sizes/model_sizes.json').write_text('{"unit":"bytes","all_model_resources_bytes":123}', encoding='utf-8')
            record_session(suite / 'ux', 'fixture', 'test-build', io.StringIO('scenario_start\nscenario_end aborted no-device\n'))
            export_suite(suite)
            self.assertEqual(len(list(suite.glob('0*.json'))), 5)
            ux = json.loads((suite / '05_device_operation_ux.json').read_text(encoding='utf-8'))
            self.assertEqual(ux['status'], 'aborted')
            self.assertEqual(json.loads((suite / '03_model_size.json').read_text(encoding='utf-8'))['all_model_resources_bytes'], 123)
            export_suite(suite)  # Re-export derived outputs without replacing raw or ratings.
            self.assertEqual(result['n_inputs'], 2)

            self.assertEqual(result['n_reviewed'], 0)
            self.assertIsNone(result['scores'])
            with (suite / 'quality_review.csv').open(encoding='utf-8-sig') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]['actual_translation'], 'first second')
            self.assertEqual(rows[1]['status'], 'error')
            rows[0].update(reviewer='Tester', method='human bilingual', accuracy='4', clarity='5', naturalness='3', notes='observed')
            with (suite / 'quality_review.csv').open('w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
            result = quality_report(suite)
            self.assertEqual(result['n_reviewed'], 1)
            self.assertEqual(result['scores']['accuracy_mean'], 4)
            self.assertEqual(result['n_failed_inputs'], 1)
            rows[0]['actual_translation'] = 'edited evidence'
            with (suite / 'quality_review.csv').open('w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
            with self.assertRaisesRegex(ValueError, 'evidence changed'):
                quality_report(suite)

    def test_memory_missing_gpu_is_unknown_never_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            suite = Path(tmp)
            measured = suite / 'measurements/session_01'
            measured.mkdir(parents=True)
            (measured / 'measurement.json').write_text(json.dumps({
                'process_tree_peak_rss_bytes': 1048576, 'rss_sample_count': 3,
                'sample_interval_ms': 100, 'exit_code': 1}), encoding='utf-8')
            report = memory_report(suite)
            self.assertEqual(report['peak_ram_bytes'], 1048576)
            self.assertIsNone(report['peak_vram_bytes'])
            self.assertEqual(report['sessions'][0]['exit_code'], 1)


if __name__ == '__main__':
    unittest.main()
