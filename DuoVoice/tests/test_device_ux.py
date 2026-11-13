import io
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.record_device_ux import export_session, record_session, summarize_session


class DeviceUxTests(unittest.TestCase):
    def test_export_keeps_hashed_live_records_readable_and_detects_tampering(self):
        with tempfile.TemporaryDirectory() as temp:
            source, target = Path(temp) / 'source', Path(temp) / 'exported'
            record_session(source, 'live', 'build', io.StringIO('scenario_start\nscenario_end completed observed\n'))
            raw = json.dumps([{'pair': 'vi-zh', 'input_type': 'live_microphone'}]).encode()
            records = source / 'capture/records.json'
            records.parent.mkdir()
            records.write_bytes(raw)
            meta_path = source / 'ux_summary.json'
            meta = json.loads(meta_path.read_text(encoding='utf-8'))
            meta['evidence_source'] = {'microphone_records_file': 'capture/records.json',
                                      'microphone_records_sha256': hashlib.sha256(raw).hexdigest()}
            meta_path.write_text(json.dumps(meta), encoding='utf-8')
            exported = export_session(source, target)
            self.assertTrue((target / 'capture/records.json').is_file(), 'Export lost its hashed microphone records')
            self.assertEqual((target / 'capture/records.json').read_bytes(), raw)
            self.assertEqual(summarize_session(target)['records'], exported['records'])
            (target / 'capture/records.json').write_bytes(b'[]')
            with self.assertRaisesRegex(ValueError, 'evidence hash'):
                summarize_session(target)

    def test_metadata_cannot_turn_aborted_events_into_completed_session(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'session'
            record_session(source, 'fixture', 'build', io.StringIO('scenario_start\nscenario_end aborted no-device\n'))
            path = source / 'ux_summary.json'
            meta = json.loads(path.read_text(encoding='utf-8'))
            meta.update(status='completed', completed=True, actual_duration_s=999, event_counts={'note': 99})
            path.write_text(json.dumps(meta), encoding='utf-8')
            result = summarize_session(source)
            self.assertEqual(result['status'], 'aborted')
            self.assertFalse(result['completed'])
            self.assertNotEqual(result['actual_duration_s'], 999)
            self.assertEqual(result['event_counts']['note'], 0)

    def test_reversed_markers_cannot_complete_session(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / 'session'
            record_session(source, 'fixture', 'build', io.StringIO('scenario_start\nscenario_end completed observed\n'))
            path = source / 'ux_events.jsonl'
            events = path.read_text(encoding='utf-8').splitlines()
            path.write_text('\n'.join(reversed(events)) + '\n', encoding='utf-8')
            self.assertEqual(summarize_session(source)['status'], 'incomplete')

    def test_microphone_report_recomputes_ranges_cache_and_ignores_stale_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, target = root / 'source', root / 'exported'
            record_session(source, 'fixture', 'build', io.StringIO('scenario_start\nscenario_end aborted unknown\n'))
            raw = [
                {'pair': 'vi-zh', 'input_type': 'live_microphone', 'transcript': 'one', 'translation': 'uno',
                 'playback_started': True, 'speech_end_to_playback_ms': 4321.317,
                 'speech_end_to_waveform_ms': 4266, 'asr_ms': 25, 'nmt_ms': 7, 'tts_ms': 12,
                 'tts_backend': 'mixed', 'tts_chunk_backends': ['wav_cache', 'piper_zh_offline']},
                {'pair': 'zh-vi', 'input_type': 'live_microphone', 'transcript': 'two', 'translation': 'dos',
                 'playback_started': True, 'speech_end_to_playback_ms': 3368.317,
                 'speech_end_to_waveform_ms': 2766, 'asr_ms': 18, 'nmt_ms': 4, 'tts_ms': 2,
                 'tts_backend': 'wav_cache', 'tts_chunk_backends': ['wav_cache']},
            ]
            (source / 'raw.json').write_text(json.dumps(raw), encoding='utf-8')
            events = [{'event': 'scenario_start', 'elapsed_s': None, 'timestamp_local': None},
                      {'event': 'scenario_end', 'elapsed_s': None, 'timestamp_local': None,
                       'outcome': 'partial_verification'}]
            (source / 'ux_events.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in events), encoding='utf-8')
            meta = json.loads((source / 'ux_summary.json').read_text(encoding='utf-8'))
            meta.update(evidence_source={'raw_log_file': 'raw.json'},
                        records_summary={'speech_end_to_playback_ms_range': [1, 999]},
                        method='stale method', status='completed', completed=True,
                        operator_retrospective_confirmation={'heard_speaker_both_directions': 'unknown'})
            (source / 'ux_summary.json').write_text(json.dumps(meta), encoding='utf-8')
            result = summarize_session(source)
            self.assertEqual(result['status'], 'partial_verification')
            self.assertFalse(result['completed'])
            self.assertIsNone(result['actual_duration_s'])
            self.assertEqual(result['records_summary']['speech_end_to_playback_ms_range'], [3368.317, 4321.317])
            self.assertEqual(result['records_summary']['full_cache_record_indices'], [2])
            self.assertEqual(result['records_summary']['partial_cache_record_indices'], [1])
            self.assertIsNone(result['records_summary']['tts_ms_range_fresh'])
            diagnostic = source / 'diagnostics/gui.log'
            diagnostic.parent.mkdir()
            diagnostic.write_text('GUI started\nGUI closed\n', encoding='utf-8')
            meta['evidence_source']['gui_diagnostic_log'] = 'diagnostics/gui.log'
            (source / 'ux_summary.json').write_text(json.dumps(meta), encoding='utf-8')
            exported = export_session(source, target)
            self.assertEqual(exported['records_summary'], result['records_summary'])
            report = (target / 'device_operation_ux_report.md').read_text(encoding='utf-8')
            self.assertIn('4321.317', report)
            self.assertIn('3368.317', report)
            self.assertEqual((target / 'raw.json').read_bytes(), (source / 'raw.json').read_bytes())
            self.assertEqual((target / 'diagnostics/gui.log').read_bytes(), diagnostic.read_bytes())
            exported_meta = json.loads((target / 'ux_summary.json').read_text(encoding='utf-8'))
            exported_meta['evidence_source']['raw_log_sha256'] = '0' * 64
            (target / 'ux_summary.json').write_text(json.dumps(exported_meta), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'hash differs'):
                summarize_session(target)
            exported_meta['evidence_source']['raw_log_sha256'] = exported['evidence_source']['raw_log_sha256']
            (target / 'ux_summary.json').write_text(json.dumps(exported_meta), encoding='utf-8')
            events.insert(1, {'event': 'note', 'record_index': 1, 'transcript': 'changed evidence'})
            (target / 'ux_events.jsonl').write_text(''.join(json.dumps(e) + '\n' for e in events), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'differs from raw microphone record'):
                summarize_session(target)

    def test_completed_scenario_uses_observed_markers_and_keeps_annotations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            session = root / "session"
            commands = io.StringIO("scenario_start\ncontrol start-button pressed\ninterruption noisy-room\n"
                                   "recovery moved-closer\nvideo_sync 12.5 camera-clock-shown\n"
                                   "scenario_end completed spoken-output-heard\n")
            summary = record_session(session, "demo", "build-7", commands, expected_duration_s=15)
            events = [json.loads(line) for line in (session / "ux_events.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(summary["status"], "completed")
            self.assertTrue(summary["actual_duration_s"] >= 0)
            self.assertEqual(summary["expected_duration_s"], 15)
            self.assertEqual([item["event"] for item in events],
                             ["scenario_start", "control", "interruption", "recovery", "video_sync", "scenario_end"])
            self.assertEqual(events[4]["video_seconds"], 12.5)
            self.assertIn("+07:00", events[0]["timestamp_local"])
            self.assertTrue((session / "device_operation_ux_report.md").is_file())

    def test_eof_preserves_incomplete_attempt_without_inventing_end(self):
        with tempfile.TemporaryDirectory() as temp:
            session = Path(temp) / "session"
            summary = record_session(session, "demo", "build-7", io.StringIO("scenario_start\ncontrol mode-toggle observed\n"))
            self.assertEqual(summary["status"], "incomplete")
            self.assertIsNone(summary["actual_duration_s"])
            self.assertEqual(summary["event_counts"].get("scenario_end", 0), 0)

    def test_explicit_abort_is_separate_from_completion(self):
        with tempfile.TemporaryDirectory() as temp:
            summary = record_session(Path(temp) / "session", "demo", "build-7",
                                     io.StringIO("scenario_start\nscenario_end aborted playback-device-unavailable\n"))
            self.assertEqual(summary["status"], "aborted")
            self.assertTrue(summary["attempted"])
            self.assertFalse(summary["completed"])

    def test_missing_start_cannot_yield_duration_or_completion(self):
        with tempfile.TemporaryDirectory() as temp:
            summary = record_session(Path(temp) / "session", "demo", "build-7",
                                     io.StringIO("scenario_end completed output-heard\n"))
            self.assertEqual(summary["status"], "incomplete")
            self.assertIsNone(summary["actual_duration_s"])

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            session = Path(temp) / "session"
            session.mkdir()
            (session / "notes.txt").write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                record_session(session, "demo", "build-7", io.StringIO(""))
            self.assertEqual((session / "notes.txt").read_text(encoding="utf-8"), "keep")

    def test_export_recomputes_summary_to_new_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, exported = root / "session", root / "review"
            record_session(source, "demo", "build-7", io.StringIO("scenario_start\nscenario_end completed done\n"))
            summary = export_session(source, exported)
            self.assertEqual(summary["status"], "completed")
            self.assertEqual(summary["actual_duration_s"],
                             json.loads((source / "ux_summary.json").read_text(encoding="utf-8"))["actual_duration_s"])
            self.assertTrue((exported / "video_index.csv").is_file())
            self.assertTrue((exported / "device_operation_ux_report.md").is_file())

    def test_invalid_video_anchor_is_not_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            session = Path(temp) / "session"
            record_session(session, "demo", "build-7", io.StringIO("video_sync not-a-second bad\n"))
            self.assertEqual((session / "ux_events.jsonl").read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
