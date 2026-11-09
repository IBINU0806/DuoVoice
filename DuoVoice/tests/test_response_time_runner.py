import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from benchmarks.run_response_time_benchmark import (
    TraceRecorder, build_execution_plan, load_manifest, runtime_snapshot, timing_from_events,
)


class ResponseTimeRunnerTests(unittest.TestCase):
    def test_manifest_rejects_changed_audio(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wav = root / "sample.wav"
            wav.write_bytes(b"actual")
            manifest = root / "dataset_manifest.jsonl"
            manifest.write_text(json.dumps({
                "sample_id": "x", "pair": "vi-zh", "source_audio": str(wav),
                "source_audio_sha256": hashlib.sha256(b"different").hexdigest(),
            }) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash"):
                load_manifest(manifest)

    def test_execution_interleaves_directions_and_separates_warmup(self):
        samples = [
            {"sample_id": f"v{i}", "pair": "vi-zh"} for i in range(3)
        ] + [{"sample_id": f"z{i}", "pair": "zh-vi"} for i in range(3)]
        plan = build_execution_plan(samples, run_index=1)
        self.assertEqual([row["warmup"] for row in plan], [True] * 4 + [False] * 6)
        self.assertEqual([row["pair"] for row in plan[4:]], ["vi-zh", "zh-vi"] * 3)
        self.assertEqual({row["sample_id"] for row in plan[4:]}, {row["sample_id"] for row in samples})

    def test_trace_maps_two_segments_and_their_distinct_waveforms(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            recorder = TraceRecorder(root, "s1", 1, "auto")
            recorder.set_input("a1", "VM-0815", "vi-zh", False)
            for index in range(2):
                key = f"job-{index}"
                base = index * 10
                recorder.on_trace({"event": "utterance_submit", "job_key": key, "perf_counter_ns": (base + 2) * 1_000_000,
                                   "monotonic_s": base + 2, "wall_time_ns": 1_700_000_000_000_000_000,
                                   "speech_ended_at_monotonic_s": base + 1, "queued_at_monotonic_s": base + 2,
                                   "job_pair": ("vi", "zh")})
                recorder.on_trace({"event": "inference_start", "job_key": key, "perf_counter_ns": (base + 3) * 1_000_000,
                                   "monotonic_s": base + 3, "wall_time_ns": 1_700_000_000_000_000_001})
                record = {"pair": "vi-zh", "asr_ms": 4.0, "nmt_ms": 5.0, "tts_ms": 6.0,
                          "speech_end_to_waveform_ms": 7000.0, "tts_cache_enabled": False}
                recorder.on_trace({"event": "waveform_ready", "job_key": key, "perf_counter_ns": (base + 8) * 1_000_000,
                                   "monotonic_s": base + 8, "wall_time_ns": 1_700_000_000_000_000_002,
                                   "record": record, "audio": np.full(240, (index + 1) / 5, dtype=np.float32)})
            recorder.drain()
            rows = recorder.finalize_input()
            recorder.close()
            self.assertEqual([r["segment_id"] for r in rows], [1, 2])
            self.assertEqual([r["timing_ms"]["endpoint_wait_ms"] for r in rows], [1000.0, 1000.0])
            self.assertNotEqual(rows[0]["output_wav_sha256"], rows[1]["output_wav_sha256"])
            self.assertEqual(rows[0]["timing_ms"]["speech_end_to_playback_ms"], None)
            self.assertTrue(all("audio" not in event and "record" not in event
                                for group in recorder.events.values() for event in group))

    def test_missing_markers_remain_null(self):
        timing = timing_from_events([{"event": "utterance_submit", "perf_counter_ns": 2_000_000,
                                      "monotonic_s": 2.0, "speech_ended_at_monotonic_s": 1.0}], {"asr_ms": 0.0})
        self.assertEqual(timing["endpoint_wait_ms"], 1000.0)
        self.assertIsNone(timing["queue_wait_ms"])
        self.assertIsNone(timing["speech_end_to_first_waveform_ms"])
        self.assertIsNone(timing["asr_ms"])

    def test_asr_span_includes_detection(self):
        timing = timing_from_events([
            {"event": "asr_start", "perf_counter_ns": 1_000_000},
            {"event": "language_detection_start", "perf_counter_ns": 2_000_000},
            {"event": "language_detection_end", "perf_counter_ns": 4_000_000},
            {"event": "asr_end", "perf_counter_ns": 9_000_000},
        ], {})
        self.assertEqual(timing["asr_ms"], 8.0)
        self.assertEqual(timing["language_detection_ms"], 2.0)

    def test_runtime_snapshot_reads_actual_nmt_instance(self):
        asr = SimpleNamespace(_model=None, model_id="asr", _backend="transformers", _device="cpu")
        nmt = SimpleNamespace(_model=None, last_backend="nllb_pytorch", _device="cpu")
        tts = SimpleNamespace(tts=SimpleNamespace(last_backend="piper", cache_enabled=False, _voices={}))
        pipeline = SimpleNamespace(asr_vi=asr, asr_zh=asr, nmt=nmt, tts=tts)
        snapshot = runtime_snapshot(pipeline)
        self.assertEqual(snapshot["nmt"]["backend"], "nllb_pytorch")

    def test_zero_vad_segments_do_not_create_utterance_record(self):
        with tempfile.TemporaryDirectory() as temp:
            recorder = TraceRecorder(Path(temp), "s1", 1, "auto")
            try:
                recorder.set_input("a1", "silence", "vi-zh", False)
                self.assertEqual(recorder.finalize_input(), [])
            finally:
                recorder.close()


if __name__ == "__main__":
    unittest.main()
