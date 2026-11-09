"""Measure real-time WAV replay through the live DuoVoice pipeline.

One process is one independent session. The output directory must be new/empty.
Playback timestamps are driver estimates, never acoustic onset measurements.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import queue
import random
import shutil
import subprocess
import sys
import threading
import time
import traceback

import numpy as np
import soundfile as sf


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
VN_TZ = timezone(timedelta(hours=7))
DEFAULT_MANIFEST = ROOT / ".system_generated/evidence/dataset_manifest.jsonl"
SOURCE_FILES = ("benchmarks/run_response_time_benchmark.py", "benchmarks/analyze_response_time.py",
                "pipeline.py", "config.py", "dataset_loader.py", "asr/whisper.py", "asr/phowhisper.py",
                "nmt/nllb.py", "tts/cosyvoice.py", "audio/preprocess.py", "audio/dual_mic.py",
                "audio/aec.py", "audio/playback.py", "ui/app_gui.py", "runtime/ui_watchdog.py",
                "app.py", "run_offline.bat", "run_gui.bat", "benchmarks/evidence_suite.py",
                "benchmarks/measure_run.py", "benchmarks/record_model_sizes.py", "benchmarks/record_device_ux.py")
STAGE_EVENTS = {"language_detection_ms": ("language_detection_start", "language_detection_end"),
                "nmt_ms": ("translation_start", "translation_end"),
                "tts_wall_ms": ("tts_start", "tts_end")}


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def source_snapshot():
    return {relative: sha256_file(ROOT / relative) for relative in SOURCE_FILES}


def model_file_snapshot():
    from config import ASR_CT2_MODEL_PATH, HF_NLLB_LOCAL_PATH, HF_WHISPER_SMALL_LOCAL_PATH, MODELS_DIR
    roots = (Path(ASR_CT2_MODEL_PATH), Path(HF_NLLB_LOCAL_PATH), Path(HF_WHISPER_SMALL_LOCAL_PATH),
             Path(MODELS_DIR) / "tts")
    return {str(path): sha256_file(path) for root in roots if root.exists()
            for path in (root.rglob("*") if root.is_dir() else (root,))
            if path.is_file() and not any(part in {".git", "cache", "speech_v2"} for part in path.parts)}


def load_manifest(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(path)
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    seen = set()
    for row in rows:
        key = (row["sample_id"], row["pair"])
        if key in seen:
            raise ValueError(f"Duplicate manifest sample: {key}")
        seen.add(key)
        audio = Path(row["source_audio"])
        if not audio.is_file():
            raise FileNotFoundError(audio)
        if sha256_file(audio) != row["source_audio_sha256"]:
            raise ValueError(f"Audio hash changed for {row['sample_id']}: {audio}")
    return rows


def build_execution_plan(samples, run_index, limit=None, smoke=False):
    if run_index < 1 or (limit is not None and limit < 1):
        raise ValueError("run-index and limit must be positive")
    by_pair = {}
    for pair in ("vi-zh", "zh-vi"):
        entries = [row for row in samples if row["pair"] == pair]
        if not entries:
            raise ValueError(f"No manifest samples for {pair}")
        rng = random.Random(20261107 + run_index * 17 + (0 if pair == "vi-zh" else 1))
        rng.shuffle(entries)
        by_pair[pair] = entries[:(2 if smoke else limit)]
    plan = []
    for repeat in range(2):
        for pair in ("vi-zh", "zh-vi"):
            plan.append({**by_pair[pair][repeat % len(by_pair[pair])], "warmup": True})
    if smoke:
        for pair, sample_id in (("vi-zh", "VM-0815"), ("zh-vi", "VM-0383")):
            extra = next((row for row in samples if row["sample_id"] == sample_id and row["pair"] == pair), None)
            if extra is None:
                raise ValueError(f"Required smoke sample missing: {sample_id}/{pair}")
            if all(row["sample_id"] != sample_id for row in by_pair[pair]):
                by_pair[pair].append(extra)
    for i in range(max(map(len, by_pair.values()))):
        for pair in ("vi-zh", "zh-vi"):
            if i < len(by_pair[pair]):
                plan.append({**by_pair[pair][i], "warmup": False})
    for index, row in enumerate(plan, 1):
        row["input_attempt_id"] = f"{index:04d}"
    return plan


def _time_pair(wall_time_ns):
    utc = datetime.fromtimestamp(wall_time_ns / 1e9, timezone.utc)
    return utc.isoformat(), utc.astimezone(VN_TZ).isoformat()


def _delta_ms(start, end, field):
    if start is None or end is None or field not in start or field not in end:
        return None
    delta = (end[field] - start[field]) * (1000 if field == "monotonic_s" else 1e-6)
    return round(delta, 3) if delta >= 0 else None


def timing_from_events(events, record):
    first = lambda name: next((item for item in events if item["event"] == name), None)
    submit = first("utterance_submit")
    inference = first("inference_start")
    waveform = first("waveform_ready")
    tts = first("tts_start")
    first_chunk = next((e for e in events if e["event"] == "tts_chunk_end" and e.get("first_waveform")), None)
    playback = first("playback_start")
    speech_end = {"monotonic_s": submit["speech_ended_at_monotonic_s"]} if submit and submit.get("speech_ended_at_monotonic_s") is not None else None
    queued = {"monotonic_s": submit["queued_at_monotonic_s"]} if submit and submit.get("queued_at_monotonic_s") is not None else submit
    timing = {key: _delta_ms(first(start), first(end), "perf_counter_ns") for key, (start, end) in STAGE_EVENTS.items()}
    asr_start = first("asr_start")
    timing.update(asr_ms=_delta_ms(asr_start, first("asr_end"), "perf_counter_ns"),
                  tts_first_chunk_ms=_delta_ms(tts, first_chunk, "perf_counter_ns"),
                  endpoint_wait_ms=_delta_ms(speech_end, submit, "monotonic_s"),
                  queue_wait_ms=_delta_ms(queued, inference, "monotonic_s"),
                  speech_end_to_first_waveform_ms=_delta_ms(speech_end, first_chunk, "monotonic_s"),
                  speech_end_to_waveform_ms=_delta_ms(speech_end, waveform, "monotonic_s"),
                  speech_end_to_playback_ms=None)
    if playback and speech_end and playback.get("driver_estimated_start_monotonic_s") is not None:
        timing["speech_end_to_playback_ms"] = _delta_ms(speech_end,
            {"monotonic_s": playback["driver_estimated_start_monotonic_s"]}, "monotonic_s")
    chunks = [e for e in events if e["event"] == "tts_chunk_end" and not e.get("exhausted")]
    starts = {e.get("chunk_index"): e for e in events if e["event"] == "tts_chunk_start"}
    durations = [_delta_ms(starts.get(e.get("chunk_index")), e, "perf_counter_ns") for e in chunks]
    timing["tts_ms"] = round(sum(durations), 3) if chunks and all(v is not None for v in durations) else None
    return timing


class TraceRecorder:
    """Trace callback only enqueues references; one worker serializes and saves audio."""

    def __init__(self, output_dir, session_id, run_index, mode):
        self.output_dir = Path(output_dir)
        self.audio_dir = self.output_dir / "output_audio"
        self.audio_dir.mkdir(exist_ok=True)
        self.session_id, self.run_index, self.mode = session_id, run_index, mode
        self.queue = queue.Queue()
        self.lock = threading.Lock()
        self.context = None
        self.contexts = {}
        self.counts = {}
        self.events = {}
        self.records = {}
        self.outputs = {}
        self.tickets = {}
        self.seq = 0
        self.error = None
        self.events_file = (self.output_dir / "events.jsonl").open("x", encoding="utf-8")
        self.thread = threading.Thread(target=self._write_events, daemon=True)
        self.thread.start()

    def set_input(self, attempt_id, sample_id, pair, warmup):
        with self.lock:
            self.context = {"input_attempt_id": attempt_id, "sample_id": sample_id,
                            "source_pair": pair, "warmup": warmup}
            self.counts[attempt_id] = 0

    def on_trace(self, raw):
        event = raw.get("event") or raw.get("name")
        key = raw.get("job_key")
        with self.lock:
            if event == "utterance_submit" and key is not None and self.context:
                attempt = self.context["input_attempt_id"]
                self.counts[attempt] += 1
                self.contexts[key] = {**self.context, "segment_id": self.counts[attempt]}
            context = self.contexts.get(key, self.context if key is None else None)
            self.seq += 1
            seq = self.seq
        self.queue.put_nowait((seq, dict(raw), dict(context) if context else None))

    def _write_events(self):
        while True:
            item = self.queue.get()
            try:
                if item is None:
                    return
                seq, raw, context = item
                event = raw.get("event") or raw.get("name")
                key = raw.get("job_key")
                sanitized = {k: v for k, v in raw.items() if k not in {"record", "audio", "ticket"}}
                if key is not None:
                    self.events.setdefault(key, []).append({"event_seq": seq, **sanitized})
                if event == "waveform_ready" and key is not None:
                    self.records[key] = raw.get("record") or {}
                    audio = raw.get("audio")
                    if audio is not None and context:
                        name = f"{context['input_attempt_id']}_{context['sample_id']}_seg{context['segment_id']:02d}.wav"
                        path = self.audio_dir / name
                        sf.write(path, audio, 24000)
                        self.outputs[key] = {"output_wav_rel": path.relative_to(self.output_dir).as_posix(),
                                             "output_wav_sha256": sha256_file(path)}
                if event == "playback_queued" and key is not None and raw.get("ticket") is not None:
                    self.tickets.setdefault(key, []).append(raw["ticket"])
                wall = sanitized.get("wall_time_ns", time.time_ns())
                utc, local = _time_pair(wall)
                row = {"session_id": self.session_id, "run_index": self.run_index,
                       "event_seq": seq, "event": event, "timestamp_utc": utc, "timestamp_local": local,
                       "mode": self.mode, **(context or {}), **sanitized}
                self.events_file.write(json.dumps(row, ensure_ascii=False, default=str, allow_nan=False) + "\n")
            except Exception as exc:
                self.error = f"Trace writer: {type(exc).__name__}: {exc}"
            finally:
                self.queue.task_done()

    def drain(self):
        self.queue.join()
        self.events_file.flush()
        if self.error:
            raise RuntimeError(self.error)

    def finalize_input(self):
        self.drain()
        context = self.context
        if context is None:
            raise RuntimeError("No active input")
        attempt = context["input_attempt_id"]
        keys = [key for key, item in self.contexts.items() if item["input_attempt_id"] == attempt]
        keys.sort(key=lambda key: self.contexts[key]["segment_id"])
        rows = []
        for key in keys:
            events = self.events[key]
            record = self.records.get(key, {})
            tickets = self.tickets.get(key, [])
            error_events = [event for event in events if event["event"] in
                            {"utterance_rejected", "inference_error", "inference_cancelled"}]
            ticket_error = next((t.error for t in tickets if t.error), None)
            ticket_cancelled = any(t.cancelled for t in tickets)
            status = "error" if error_events or ticket_error or ticket_cancelled else "ok" if record else "missing_result"
            seqs = [event["event_seq"] for event in events]
            rows.append({"session_id": self.session_id, **self.contexts[key], "job_key": key,
                         "pair": record.get("pair"), "status": status,
                         "error": str(ticket_error or (error_events[0].get("error") if error_events else "")) or None,
                         "timing_ms": timing_from_events(events, record),
                         "backend": {name: record.get(f"{name}_backend") for name in ("asr", "nmt", "tts")},
                         "tts_cache_enabled": record.get("tts_cache_enabled"),
                         "tts_chunk_backends": record.get("tts_chunk_backends"),
                         "transcript": record.get("transcript"), "translation": record.get("translation"),
                         "playback_started": record.get("playback_started", False),
                         "playback_timing": record.get("playback_timing"),
                         **self.outputs.get(key, {"output_wav_rel": None, "output_wav_sha256": None}),
                         "event_seq_start": min(seqs), "event_seq_end": max(seqs)})
        return rows

    def close(self):
        self.drain()
        self.queue.put(None)
        self.queue.join()
        self.thread.join(5)
        self.events_file.close()


def wait_idle(pipeline, recorder, timeout=180):
    deadline = time.monotonic() + timeout
    while (pipeline.audio_queue.unfinished_tasks or pipeline.utterance_queue.unfinished_tasks
           or pipeline.playback.is_playing or pipeline.playback._queue.unfinished_tasks
           or pipeline.playback._reference_queue.unfinished_tasks):
        if time.monotonic() > deadline:
            raise TimeoutError("Pipeline or playback did not drain")
        time.sleep(0.025)
    recorder.drain()
    for tickets in recorder.tickets.values():
        for ticket in tickets:
            if not ticket.done.wait(max(0, deadline - time.monotonic())):
                raise TimeoutError("Playback ticket did not finish")


def runtime_snapshot(pipeline):
    import torch
    from config import cfg
    def model_info(engine):
        model = engine._model
        modules = list(model.modules()) if hasattr(model, "modules") else []
        return {"model_id": engine.model_id, "backend": engine._backend,
                "device": engine._device, "model_class": type(model).__module__ + "." + type(model).__name__,
                "parameter_dtypes": sorted({str(p.dtype) for p in model.parameters()}) if hasattr(model, "parameters") else None,
                "quantized_module_classes": sorted({type(m).__module__ + "." + type(m).__name__ for m in modules
                                                     if "quantized" in type(m).__module__.lower()}),
                "ct2_compute_type": ("float16" if str(engine._device).startswith("cuda") else "int8")
                if engine._backend == "faster-whisper" else None}
    nmt = pipeline.nmt
    model = nmt._model
    return {"asr_vi": model_info(pipeline.asr_vi), "asr_zh": model_info(pipeline.asr_zh),
            "nmt": {"backend": nmt.last_backend, "device": nmt._device,
                    "model_class": type(model).__module__ + "." + type(model).__name__,
                    "parameter_dtypes": sorted({str(p.dtype) for p in model.parameters()}) if model is not None else None,
                    "quantized_module_classes": sorted({type(m).__module__ + "." + type(m).__name__
                                                 for m in model.modules() if "quantized" in type(m).__module__.lower()}) if model is not None else None},
            "tts": {"backend": pipeline.tts.tts.last_backend, "cache_enabled": pipeline.tts.tts.cache_enabled,
                    "loaded_voices": sorted(pipeline.tts.tts._voices)},
            "torch_threads": torch.get_num_threads(), "config": {k: str(v) if isinstance(v, Path) else v
              for k, v in vars(cfg).items() if isinstance(v, (str, int, float, bool, tuple, Path))}}


def _write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False, default=str, allow_nan=False) + "\n", encoding="utf-8")


def _append_jsonl(path, row):
    with Path(path).open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(row, ensure_ascii=False, default=str, allow_nan=False) + "\n")


def _package_versions():
    versions = {}
    for name in ("torch", "transformers", "faster-whisper", "onnxruntime", "piper-tts", "sounddevice"):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def _power_mode():
    if sys.platform != "win32":
        return "not recorded"
    try:
        result = subprocess.run(["powercfg", "/getactivescheme"], capture_output=True, text=True, timeout=5)
        return result.stdout.strip() if result.returncode == 0 else "not recorded"
    except (OSError, subprocess.TimeoutExpired):
        return "not recorded"


def _git_info():
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, timeout=5)
        status = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return {"head": head.stdout.strip() if head.returncode == 0 else None,
                "status": status.stdout.splitlines() if status.returncode == 0 else None}
    except (OSError, subprocess.TimeoutExpired):
        return {"head": None, "status": None}


def _runner_marker(recorder, event, **data):
    recorder.on_trace({"event": event, "perf_counter_ns": time.perf_counter_ns(),
                       "monotonic_s": time.monotonic(), "wall_time_ns": time.time_ns(), **data})


def run(args):
    output = Path(args.output_dir).resolve()
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"Output directory must be empty: {output}")
    samples = load_manifest(args.manifest)
    plan = build_execution_plan(samples, args.run_index, args.limit, args.smoke)
    output.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.manifest, output / "dataset_manifest.jsonl")
    for item in plan:
        _append_jsonl(output / "execution_manifest.jsonl", item)
    before = source_snapshot()
    model_files_before = model_file_snapshot()
    started_wall_ns = time.time_ns()
    metadata = {"run_id": args.session_id, "run_index": args.run_index, "mode": args.mode,
                "started_at_utc": _time_pair(started_wall_ns)[0], "started_at_local": _time_pair(started_wall_ns)[1],
                "status": "incomplete", "planned_inputs": len(plan),
                "planned_steady_inputs": sum(not row["warmup"] for row in plan),
                "planned_warmup_inputs": sum(row["warmup"] for row in plan),
                "processed_inputs": 0, "error_inputs": 0,
                "source_hashes_before": before, "model_files_before": model_files_before,
                "git": _git_info(),
                "manifest_sha256": sha256_file(args.manifest), "execution_manifest_sha256": sha256_file(output / "execution_manifest.jsonl"),
                "host": {"platform": platform.platform(), "processor": platform.processor(), "python": sys.version,
                         "ram_bytes": __import__("psutil").virtual_memory().total,
                         "power_mode": _power_mode()},
                "packages": _package_versions(),
                "replay": {"frame_ms": 30, "trailing_silence_s": 1, "sample_rate": 16000,
                           "realtime_pacing": True, "between_inputs": "drain capture, inference, playback, references, trace",
                           "physical_microphone": False, "physical_playback_requested": not args.no_playback,
                           "acoustic_onset_measured": False}}
    _write_json(output / "run_metadata.json", metadata)
    from pipeline import OneVoicePipeline
    recorder = None
    pipeline = None
    errors = []
    try:
        ready_start = time.perf_counter_ns()
        pipeline = OneVoicePipeline(prewarm=True, playback_enabled=not args.no_playback)
        recorder = TraceRecorder(output, args.session_id, args.run_index, args.mode)
        pipeline.on_trace = recorder.on_trace
        pipeline.on_status = lambda status: errors.append(status) if status.startswith(("error:", "overload:")) else None
        if not pipeline.wait_until_ready(300):
            raise TimeoutError("Models did not reach ready state")
        if args.mode == "auto":
            # Exercise the actual language detector before declaring auto mode ready.
            warm_audio = (0.1 * np.sin(2 * np.pi * 220 * np.arange(16000) / 16000)).astype(np.float32)
            pipeline.asr_zh.detect_language(warm_audio)
        metadata["startup_to_ready_ms"] = round((time.perf_counter_ns() - ready_start) / 1e6, 3)
        pipeline.tts.tts.cache_enabled = False
        pipeline.set_language_pair("vi", "zh")
        pipeline.set_auto_detect_language(args.mode == "auto")
        if args.speaker_device is not None:
            pipeline.speaker_device = args.speaker_device
        metadata["inference_config"] = runtime_snapshot(pipeline)
        if not args.no_playback:
            from audio.playback import sd
            if sd is None:
                raise RuntimeError("Physical playback unavailable; rerun explicitly with --no-playback")
            info = sd.query_devices(args.speaker_device, "output")
            resolved_device = args.speaker_device if args.speaker_device is not None else int(sd.default.device[1])
            metadata["speaker"] = {"device_id": resolved_device, "name": info["name"],
                                   "sample_rate": info["default_samplerate"],
                                   "default_latency_s": info.get("default_low_output_latency")}
        pipeline.start_pipeline()
        for item in plan:
            attempt = item["input_attempt_id"]
            recorder.set_input(attempt, item["sample_id"], item["pair"], item["warmup"])
            input_started = time.time_ns()
            input_errors = []
            late = []
            status_error_before = len(errors)
            frame_drops_before = pipeline._queue_drops
            utterance_drops_before = pipeline._utterance_drops
            try:
                if args.mode == "manual":
                    pipeline.set_language_pair(*item["pair"].split("-"))
                raw, rate = sf.read(item["source_audio"], dtype="float32")
                audio = pipeline.preprocessor.resample(raw, rate, 16000)
                if audio.ndim > 1:
                    audio = audio.mean(axis=1)
                stream = np.concatenate((audio, np.zeros(16000, np.float32)))
                _runner_marker(recorder, "sample_start", input_audio_duration_s=len(audio) / 16000)
                feed_start = time.monotonic()
                late = []
                for offset in range(0, len(stream), 480):
                    # put_audio_frame timestamps capture at frame end, as a mic callback does.
                    target = feed_start + min(offset + 480, len(stream)) / 16000
                    remaining = target - time.monotonic()
                    if remaining > 0:
                        time.sleep(remaining)
                    late.append(max(0, (time.monotonic() - target) * 1000))
                    if not pipeline.put_audio_frame(stream[offset:offset + 480]):
                        input_errors.append(f"frame rejected at offset {offset}")
                wait_idle(pipeline, recorder)
                _runner_marker(recorder, "sample_end")
                rows = recorder.finalize_input()
            except Exception as exc:
                input_errors.append(f"{type(exc).__name__}: {exc}")
                rows = recorder.finalize_input()
            frame_drops = pipeline._queue_drops - frame_drops_before
            utterance_drops = pipeline._utterance_drops - utterance_drops_before
            if frame_drops or utterance_drops:
                input_errors.append(f"capture loss: {frame_drops} frames, {utterance_drops} utterances")
            input_errors.extend(errors[status_error_before:])
            if not rows:
                input_errors.append("VAD produced no utterance")
            if any(row["status"] != "ok" for row in rows):
                input_errors.append("one or more utterance segments failed")
            if not args.no_playback and any(row["status"] == "ok" and not row["playback_started"] for row in rows):
                input_errors.append("missing physical playback callback")
            for row in rows:
                _append_jsonl(output / "utterance_timings.jsonl", row)
            result = {"session_id": args.session_id, "input_attempt_id": attempt,
                      "sample_id": item["sample_id"], "source_pair": item["pair"], "warmup": item["warmup"],
                      "status": "error" if input_errors else "ok", "errors": input_errors,
                      "segment_count": sum(row["segment_id"] is not None for row in rows),
                      "frame_drops": frame_drops,
                      "utterance_rejections": utterance_drops,
                      "feed_lateness_ms": {"max": round(max(late), 3) if late else None,
                                           "mean": round(sum(late) / len(late), 3) if late else None},
                      "started_at_utc": _time_pair(input_started)[0], "completed_at_utc": _time_pair(time.time_ns())[0]}
            _append_jsonl(output / "input_results.jsonl", result)
            metadata["processed_inputs"] += 1
            metadata["error_inputs"] += bool(input_errors)
            _write_json(output / "run_metadata.json", metadata)
            print(f"{attempt} {item['pair']}/{item['sample_id']}: {result['segment_count']} segment(s), {result['status']}", flush=True)
            if input_errors and any("did not drain" in error for error in input_errors):
                raise RuntimeError("Pipeline drain timeout; subsequent inputs would be misattributed")
        if errors:
            metadata["pipeline_errors"] = errors
        metadata["status"] = "complete" if metadata["error_inputs"] == 0 and not errors else "complete_with_errors"
    except BaseException as exc:
        metadata["fatal_error"] = f"{type(exc).__name__}: {exc}"
        metadata["traceback"] = traceback.format_exc()
        metadata["status"] = "incomplete"
    finally:
        try:
            if pipeline is not None:
                pipeline.close()
        except Exception as exc:
            metadata["close_error"] = str(exc)
            metadata["status"] = "incomplete"
        try:
            if recorder is not None:
                recorder.close()
        except Exception as exc:
            metadata["trace_close_error"] = str(exc)
            metadata["status"] = "incomplete"
        metadata["completed_at_utc"], metadata["completed_at_local"] = _time_pair(time.time_ns())
        metadata["source_hashes_after"] = source_snapshot()
        metadata["model_files_after"] = model_file_snapshot()
        metadata["manifest_sha256_after"] = sha256_file(args.manifest)
        if before != metadata["source_hashes_after"] or model_files_before != metadata["model_files_after"]:
            metadata["status"] = "incomplete"
            metadata["source_changed_during_run"] = True
        if metadata["manifest_sha256"] != metadata["manifest_sha256_after"]:
            metadata["status"] = "incomplete"
            metadata["manifest_changed_during_run"] = True
        _write_json(output / "run_metadata.json", metadata)
    return metadata


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--session-id", required=True)
    parser.add_argument("--run-index", type=int, required=True)
    parser.add_argument("--mode", choices=("auto", "manual"), default="auto")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--no-playback", action="store_true")
    parser.add_argument("--speaker-device", type=int)
    args = parser.parse_args()
    try:
        report = run(args)
    except BaseException as exc:
        print(f"Benchmark setup failed: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        raise SystemExit(1)
    print(f"Benchmark {report['status']}; {report['processed_inputs']}/{report['planned_inputs']} inputs", flush=True)
    raise SystemExit(0 if report["status"] == "complete" else 1)


if __name__ == "__main__":
    main()
