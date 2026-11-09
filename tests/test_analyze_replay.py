import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
import analyze_replay


def result(pair, transcript, translation, **changes):
    row = {"pair": pair, "transcript": transcript, "translation": translation,
           "asr_ms": 10.0, "nmt_ms": 20.0, "tts_ms": 30.0,
           "queue_wait_ms": 2.0, "speech_end_to_waveform_ms": 65.0,
           "playback_started": False}
    row.update(changes)
    return row


class AnalyzeReplayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.report_path = self.root / "source.json"
        self.report_path.write_text("{}", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_maps_multiple_results_to_each_input_sequentially(self):
        report = {"inputs": [
            {"id": "a", "pair": "vi-zh", "generated_segments": 2,
             "reference_source": "go home", "reference_target": "你好"},
            {"id": "b", "pair": "zh-vi", "generated_segments": 1,
             "reference_source": "你好", "reference_target": "hello"},
        ], "results": [
            result("vi-zh", "go", "你"), result("vi-zh", "home", "好"),
            result("zh-vi", "你坏", "hello"),
        ], "failures": [], "physical_microphone": False,
          "physical_qdc_device": False, "acoustic_full_duplex_verified": False,
          "measurement_note": "WAV replay"}
        summary = analyze_replay.analyze_report(report, self.report_path)
        self.assertEqual([row["result_indices"] for row in summary["inputs"]], [[0, 1], [2]])
        self.assertEqual(summary["inputs"][0]["transcript"], "go home")
        self.assertEqual(summary["inputs"][0]["translation"], "你 好")
        self.assertEqual(summary["inputs"][0]["source_error_rate"], 0.0)
        self.assertEqual(summary["inputs"][1]["source_error_metric"], "CER")
        self.assertEqual(summary["inputs"][1]["source_error_rate"], 0.5)
        self.assertEqual(summary["scope"]["physical_microphone"], False)
        self.assertEqual(summary["failures"], [])

    def test_keeps_zero_segment_input_and_alignment_warning(self):
        report = {"inputs": [{"id": "empty", "pair": "vi-zh", "generated_segments": 0,
                              "reference_source": "one", "reference_target": "一"}],
                  "results": [], "failures": ["No translated speech"]}
        summary = analyze_replay.analyze_report(report, self.report_path)
        self.assertEqual(len(summary["inputs"]), 1)
        self.assertEqual(summary["inputs"][0]["transcript"], "")
        self.assertFalse(summary["inputs"][0]["source_reference_alignment_warning"])
        self.assertEqual(summary["failures"], ["No translated speech"])

    def test_alignment_warning_is_only_heuristic_when_rate_exceeds_one(self):
        report = {"inputs": [{"id": "a", "pair": "vi-zh", "generated_segments": 1,
                              "reference_source": "one"}],
                  "results": [result("vi-zh", "one two three", "x")]}
        summary = analyze_replay.analyze_report(report, self.report_path)
        row = summary["inputs"][0]
        self.assertTrue(row["source_reference_alignment_warning"])
        self.assertIn("does not prove", row["alignment_warning_note"])

    def test_rejects_generated_count_result_mismatch(self):
        report = {"inputs": [{"id": "a", "pair": "vi-zh", "generated_segments": 2}],
                  "results": [result("vi-zh", "x", "y")]}
        with self.assertRaises(ValueError):
            analyze_replay.analyze_report(report, self.report_path)

    def test_rejects_result_pair_mismatch(self):
        report = {"inputs": [{"id": "a", "pair": "vi-zh", "generated_segments": 1}],
                  "results": [result("zh-vi", "x", "y")]}
        with self.assertRaises(ValueError):
            analyze_replay.analyze_report(report, self.report_path)

    def test_rejects_nonfinite_timing(self):
        report = {"inputs": [{"id": "a", "pair": "vi-zh", "generated_segments": 1}],
                  "results": [result("vi-zh", "x", "y", asr_ms=float("nan"))]}
        with self.assertRaises(ValueError):
            analyze_replay.analyze_report(report, self.report_path)

    def test_rejects_started_playback_without_numeric_latency(self):
        report = {"inputs": [{"id": "a", "pair": "vi-zh", "generated_segments": 1}],
                  "results": [result("vi-zh", "x", "y", playback_started=True,
                                     speech_end_to_playback_ms=None)]}
        with self.assertRaises(ValueError):
            analyze_replay.analyze_report(report, self.report_path)

    def test_reports_weighted_wer_and_nearest_rank_p95(self):
        report = {"inputs": [
            {"id": "a", "pair": "vi-zh", "generated_segments": 1, "reference_source": "go home"},
            {"id": "b", "pair": "vi-zh", "generated_segments": 1, "reference_source": "go"},
        ], "results": [result("vi-zh", "go homes", "a", asr_ms=10),
                      result("vi-zh", "go", "b", asr_ms=20)]}
        summary = analyze_replay.analyze_report(report, self.report_path)
        self.assertEqual(summary["pairs"]["vi-zh"]["corpus_source_error_rate"], 1 / 3)
        self.assertEqual(summary["stage_latency_ms"]["asr_ms"]["p95_nearest_rank"], 20.0)

    def test_cli_refuses_existing_output(self):
        output = self.root / "existing.json"
        output.write_text("preserve", encoding="utf-8")
        with self.assertRaises(SystemExit):
            analyze_replay.main(["--input", str(self.report_path), "--output", str(output)])
        self.assertEqual(output.read_text(encoding="utf-8"), "preserve")

    def test_cli_hashes_exact_input_bytes_it_parses(self):
        source = self.root / "input.json"
        original = json.dumps({"inputs": [], "results": [], "passed": True}, separators=(",", ":")).encode()
        source.write_bytes(original)
        output = self.root / "summary.json"
        analyze_replay.main(["--input", str(source), "--output", str(output)])
        summary = json.loads(output.read_text(encoding="utf-8"))
        import hashlib
        self.assertEqual(summary["source_report_sha256"], hashlib.sha256(original).hexdigest())


if __name__ == "__main__":
    unittest.main()
