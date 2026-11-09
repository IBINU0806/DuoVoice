import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.analyze_response_time import analyze_suite, nearest_rank


class ResponseTimeAnalysisTests(unittest.TestCase):
    def make_suite(self, root):
        session = root / "session_01"
        session.mkdir()
        (session / "run_metadata.json").write_text(json.dumps({
            "run_id": "s1", "started_at_local": "start", "completed_at_local": "end",
            "planned_inputs": 5, "processed_inputs": 4, "error_inputs": 1,
            "startup_to_ready_ms": 1200, "mode": "auto",
            "git": {"head": "build-abc123"}, "source_hashes_before": {"pipeline.py": "hash-123"},
            "host": {"processor": "CPU Example", "platform": "OS Example"},
            "replay": {"realtime_pacing": True, "physical_playback_requested": True}
        }), encoding="utf-8")
        rows = [
            {"session_id":"s1", "input_attempt_id":"a1", "sample_id":"x", "source_pair":"vi-zh", "segment_id":1,
             "warmup":True, "status":"ok", "timing_ms":{"asr_ms":10,"speech_end_to_playback_ms":30}},
            {"session_id":"s1", "input_attempt_id":"a2", "sample_id":"y", "source_pair":"vi-zh", "segment_id":1,
             "warmup":False, "status":"ok", "backend":{"asr":"demo"}, "tts_cache_enabled":False, "timing_ms":{"asr_ms":20,"speech_end_to_playback_ms":50}},
            {"session_id":"s1", "input_attempt_id":"a3", "sample_id":"z", "source_pair":"zh-vi", "segment_id":1,
             "warmup":False, "status":"error", "timing_ms":{"asr_ms":999}},
            {"session_id":"s1", "input_attempt_id":"a4", "sample_id":"w", "source_pair":"zh-vi", "segment_id":2,
             "warmup":False, "status":"ok", "timing_ms":{"asr_ms":None}},
            {"session_id":"s1", "input_attempt_id":"a4", "sample_id":"w", "source_pair":"vi-zh", "segment_id":2,
             "warmup":False, "status":"ok", "timing_ms":{"asr_ms":float("nan"), "speech_end_to_playback_ms":-2}},
        ]
        (session / "utterance_timings.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows), encoding="utf-8")
        (session / "input_results.jsonl").write_text("".join(json.dumps(x)+"\n" for x in [
            {"input_attempt_id":"a1", "status":"ok", "warmup":True},
            {"input_attempt_id":"a2", "status":"ok", "warmup":False},
            {"input_attempt_id":"a3", "status":"error", "warmup":False},
            {"input_attempt_id":"a4", "status":"ok", "warmup":False},
            {"input_attempt_id":"a5", "status":"ok", "warmup":False},
        ]), encoding="utf-8")
        (session / "events.jsonl").write_text(json.dumps({"input_attempt_id":"a2", "segment_id":1, "event_seq":10, "timestamp_utc":"2026-01-01T00:00:00Z"})+"\n", encoding="utf-8")

    def test_nearest_rank_p95_uses_ceiling_rank(self):
        self.assertEqual(nearest_rank([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), 10)

    def test_analyzer_groups_counts_and_excludes_warmups_and_errors(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_suite(root)
            result = analyze_suite(root)
        pooled = result["groups"]["pooled_steady_state"]
        playback = pooled["metrics"]["speech_end_to_playback_ms"]
        self.assertEqual((playback["n_valid"], playback["n_failed"], playback["n_missing"]), (1, 1, 2))
        self.assertEqual(playback["mean_ms"], 50)
        self.assertEqual(result["groups"]["session:s1"]["session_metadata"]["startup_to_ready_ms"], 1200)
        self.assertNotIn("speech_end_to_acoustic_onset_ms", pooled["metrics"])
        self.assertEqual(result["groups"]["session:s1:steady_state"]["n_warmup_segments"], 0)
        self.assertEqual(result["groups"]["source_pair:vi-zh:steady_state"]["n_segments"], 2)
        self.assertIn("session:s1|source_pair:vi-zh:steady_state", result["groups"])
        self.assertEqual(result["input_coverage"]["pooled"]["n_expected_inputs"], 5)
        self.assertEqual(result["input_coverage"]["pooled"]["n_inputs_without_segments"], 1)
        self.assertEqual(pooled["metrics"]["asr_ms"]["n_missing"], 2)
        classes = result["recorded_classes"]
        self.assertEqual(classes["mode"], [{"value": "auto", "n_segments": 5}])
        self.assertIn({"value": "disabled", "n_segments": 1}, classes["cache"])

    def test_cli_writes_report_csv_and_evidence_index(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.make_suite(root)
            from benchmarks.analyze_response_time import write_outputs
            write_outputs(root)
            report = (root / "inference_response_time_report.md").read_text(encoding="utf-8")
            self.assertTrue((root / "latency_summary.json").is_file())
            self.assertIn("mean 50 ms", report)
            self.assertIn("5 planned input attempts", report)
            self.assertIn("4 attempts with status ok", report)
            self.assertIn("English template snippet", report)
            self.assertIn("Gi\u1ea3i th\u00edch ti\u1ebfng Vi\u1ec7t", report)
            self.assertIn("B\u00e1o c\u00e1o t\u1ed5ng h\u1ee3p", report)
            self.assertIn("CPU Example / OS Example", report)
            self.assertIn("build-abc123", report)
            self.assertIn("auto", report)
            self.assertIn("real-time pacing: yes", report)
            self.assertIn("physical playback requested: yes", report)
            self.assertIn("first translated audio chunk", report)
            self.assertIn("ASR", report)
            self.assertIn("speech_end_to_playback_ms", report)
            self.assertIn("steady-state input attempts", report)
            self.assertIn("4 steady-state input attempts", report)
            self.assertIn("| vi-zh steady-state |", report)
            self.assertTrue((root / "latency_summary.csv").is_file())
            self.assertTrue((root / "evidence_index.csv").is_file())
            evidence = (root / "evidence_index.csv").read_text(encoding="utf-8-sig")
            self.assertIn("event_seq_start", evidence)
            self.assertIn("events.jsonl", evidence)
            self.assertIn("2026-01-01T00:00:00Z", evidence)
            self.assertIn("backend", report)
            self.assertIn("demo", report)


if __name__ == "__main__":
    unittest.main()
