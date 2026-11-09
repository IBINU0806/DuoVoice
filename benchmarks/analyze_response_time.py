"""Summarize recorded inference response timings without making live-audio claims."""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

METRICS = ("asr_ms", "nmt_ms", "tts_ms", "tts_wall_ms", "tts_first_chunk_ms",
           "language_detection_ms", "queue_wait_ms", "endpoint_wait_ms",
           "speech_end_to_first_waveform_ms", "speech_end_to_waveform_ms",
           "speech_end_to_playback_ms")
OUTPUTS = ("latency_summary.json", "latency_summary.csv", "inference_response_time_report.md", "evidence_index.csv")


def nearest_rank(values, percentile=0.95):
    values = sorted(values)
    return values[math.ceil(percentile * len(values)) - 1] if values else None


def _jsonl(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def _stats(rows, metric):
    valid, missing, failed = [], 0, 0
    for row in rows:
        if row.get("status") != "ok":
            failed += 1
            continue
        value = (row.get("timing_ms") or {}).get(metric)
        if (isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value) and value >= 0):
            valid.append(value)
        else:
            missing += 1
    ordered = sorted(valid)
    return {"n_planned": len(rows), "n_valid": len(valid), "n_missing": missing, "n_failed": failed,
            "mean_ms": sum(valid) / len(valid) if valid else None,
            "median_ms": (ordered[(len(ordered)-1)//2] + ordered[len(ordered)//2]) / 2 if valid else None,
            "p95_ms": nearest_rank(valid), "min_ms": min(valid) if valid else None,
            "max_ms": max(valid) if valid else None, "unit": "ms", "count_unit": "utterance segments"}


def _input_coverage(inputs, rows, metadata):
    ids_with_records = {str(r.get("input_attempt_id")) for r in rows if r.get("input_attempt_id") is not None}
    expected = metadata.get("planned_inputs", metadata.get("counts", {}).get("planned_inputs"))
    expected = expected if expected is not None else len(inputs)
    successful = [r for r in inputs if r.get("status") == "ok"]
    errors = [r for r in inputs if r.get("status") in ("error", "failed")]
    cancelled = [r for r in inputs if r.get("status") == "cancelled"]
    warmups = [r for r in inputs if r.get("warmup")]
    steady_successful = [r for r in successful if not r.get("warmup")]
    expected_steady = metadata.get("planned_steady_inputs")
    if expected_steady is None:
        expected_steady = max(0, expected - len(warmups))
    steady_ids = {str(r.get("input_attempt_id")) for r in rows if not r.get("warmup") and r.get("input_attempt_id") is not None}
    return {"n_expected_inputs": expected, "n_input_result_records": len(inputs),
            "n_warmup_inputs": len(warmups), "n_expected_steady_state_inputs": expected_steady,
            "n_processed_inputs": len(successful), "n_error_inputs": len(errors),
            "n_cancelled_inputs": len(cancelled),
            "n_inputs_without_segments": sum(str(r.get("input_attempt_id")) not in ids_with_records for r in successful),
            "n_processed_steady_state_inputs": len(steady_successful),
            "n_steady_state_inputs_without_segments": sum(str(r.get("input_attempt_id")) not in steady_ids for r in steady_successful),
            "count_unit": "input attempts"}


def analyze_suite(suite_dir):
    suite = Path(suite_dir)
    groups = {"pooled": [], "pooled_steady_state": [], "pooled_warmup": []}
    sessions, source_pairs, combinations, metadata, coverage = {}, {}, {}, {}, {}
    input_records = {}
    evidence = []
    for session_dir in sorted(suite.glob("session_*")):
        if not session_dir.is_dir():
            continue
        meta_path = session_dir / "run_metadata.json"
        meta = json.loads(meta_path.read_text(encoding="utf-8-sig")) if meta_path.exists() else {}
        session_id = str(meta.get("run_id") or session_dir.name)
        metadata[session_id] = meta
        inputs = _jsonl(session_dir / "input_results.jsonl")
        timing_path = session_dir / "utterance_timings.jsonl"
        records = _jsonl(timing_path)
        input_records[session_id] = inputs
        coverage[session_id] = _input_coverage(inputs, records, meta)
        events_path = session_dir / "events.jsonl"
        events = _jsonl(events_path)
        input_map = {str(item.get("input_attempt_id")): item for item in inputs}
        for raw in records:
            row = dict(raw)
            row["session_id"] = str(row.get("session_id") or session_id)
            if "warmup" not in row:
                row["warmup"] = bool(input_map.get(str(row.get("input_attempt_id")), {}).get("warmup", False))
            row["_file"] = timing_path.relative_to(suite).as_posix()
            row["_session_key"] = session_id
            pair = str(row.get("source_pair") or row.get("pair") or "unknown")
            row["_pair_key"] = pair
            groups["pooled"].append(row)
            groups["pooled_warmup" if row["warmup"] else "pooled_steady_state"].append(row)
            sessions.setdefault(session_id, []).append(row)
            source_pairs.setdefault(pair, []).append(row)
            combinations.setdefault((session_id, pair), []).append(row)
            matches = [e for e in events if str(e.get("input_attempt_id")) == str(row.get("input_attempt_id"))
                       and str(e.get("segment_id")) == str(row.get("segment_id"))]
            matches.sort(key=lambda e: e.get("event_seq", -1))
            evidence.append({"timing_file": row["_file"], "events_file": events_path.relative_to(suite).as_posix() if events_path.exists() else "",
                             "session_id": session_id, "input_attempt_id": row.get("input_attempt_id"),
                             "sample_id": row.get("sample_id"), "segment_id": row.get("segment_id"),
                             "source_pair": pair, "status": row.get("status"), "warmup": row["warmup"],
                             "event_seq_start": matches[0].get("event_seq") if matches else None,
                             "event_seq_end": matches[-1].get("event_seq") if matches else None,
                             "timestamp_start_utc": matches[0].get("timestamp_utc") if matches else None,
                             "timestamp_end_utc": matches[-1].get("timestamp_utc") if matches else None,
                             "timestamp_start_local": matches[0].get("timestamp_local") if matches else None,
                             "timestamp_end_local": matches[-1].get("timestamp_local") if matches else None})
    for key, rows in sessions.items():
        groups[f"session:{key}"] = rows
        groups[f"session:{key}:steady_state"] = [r for r in rows if not r["warmup"]]
        groups[f"session:{key}:warmup"] = [r for r in rows if r["warmup"]]
    for key, rows in source_pairs.items():
        groups[f"source_pair:{key}"] = rows
        groups[f"source_pair:{key}:steady_state"] = [r for r in rows if not r["warmup"]]
        groups[f"source_pair:{key}:warmup"] = [r for r in rows if r["warmup"]]
    for (session_id, pair), rows in combinations.items():
        groups[f"session:{session_id}|source_pair:{pair}:steady_state"] = [r for r in rows if not r["warmup"]]
    summary_groups = {}
    for key, rows in groups.items():
        summary_groups[key] = {"n_segments": len(rows), "n_failed_segments": sum(r.get("status") != "ok" for r in rows),
                               "n_warmup_segments": sum(bool(r.get("warmup")) for r in rows), "count_unit": "utterance segments",
                               "metrics": {metric: _stats(rows, metric) for metric in METRICS}}
        if key.startswith("session:") and "|" not in key:
            sid = key.split(":", 2)[1]
            summary_groups[key]["session_metadata"] = metadata.get(sid, {})
    total_coverage = {field: sum(c[field] for c in coverage.values()) for field in next(iter(coverage.values()), {}) if field != "count_unit"}
    total_coverage["count_unit"] = "input attempts"
    total_coverage["by_session"] = coverage
    classes = {}
    for dimension in ("backend", "cache", "mode"):
        values = []
        for row in groups["pooled"]:
            if dimension == "mode":
                value = row.get("mode") or metadata.get(row["_session_key"], {}).get("mode") or "unknown"
            elif dimension == "cache":
                value = row.get("cache")
                if value is None:
                    chunk_backends = row.get("tts_chunk_backends") or []
                    if isinstance(chunk_backends, str):
                        chunk_backends = [chunk_backends]
                    if "wav_cache" in chunk_backends:
                        value = "hit" if all(item == "wav_cache" for item in chunk_backends) else "mixed"
                    elif row.get("tts_cache_enabled") is False:
                        value = "disabled"
                    elif row.get("tts_cache_enabled") is True:
                        value = "enabled (hit state unknown)"
                    else:
                        value = "unknown"
            else:
                value = row.get(dimension, "unknown")
            values.append(json.dumps(value, sort_keys=True, ensure_ascii=False))
        counts = Counter(values)
        classes[dimension] = [{"value": json.loads(value), "n_segments": count} for value, count in sorted(counts.items())]
    return {"suite_dir": str(suite), "metric_scope": "utterance segment records", "groups": summary_groups,
            "input_coverage": {"pooled": total_coverage, "by_session": coverage},
            "session_metadata": metadata, "source_build_metadata": {k: {x: v for x, v in m.items() if x in ("git", "source_hashes", "build", "inference_config", "model_weights")} for k, m in metadata.items()},
            "recorded_classes": classes, "evidence_rows": evidence,
            "limitations": ["No human/live microphone measurement is inferred from replay records.",
                            "Driver-estimated playback timing is not acoustic onset; absent observations remain null."]}


def _fmt(value):
    return "not measured" if value is None else f"{value:g}"


def write_outputs(suite_dir):
    suite = Path(suite_dir)
    result = analyze_suite(suite)
    (suite / OUTPUTS[0]).write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (suite / OUTPUTS[1]).open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["group", "metric", "count_unit", "n_planned", "n_valid", "n_missing", "n_failed", "mean_ms", "median_ms", "p95_ms", "min_ms", "max_ms"])
        for group, details in result["groups"].items():
            for metric, stats in details["metrics"].items():
                writer.writerow([group, metric, stats["count_unit"]] + [stats[k] for k in ("n_planned", "n_valid", "n_missing", "n_failed", "mean_ms", "median_ms", "p95_ms", "min_ms", "max_ms")])
    with (suite / OUTPUTS[3]).open("w", newline="", encoding="utf-8-sig") as f:
        fields = ["timing_file", "events_file", "session_id", "input_attempt_id", "sample_id", "segment_id", "source_pair", "status", "warmup", "event_seq_start", "event_seq_end", "timestamp_start_utc", "timestamp_end_utc", "timestamp_start_local", "timestamp_end_local"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(result["evidence_rows"])
    metas = list(result["session_metadata"].values())
    starts = [m.get("started_at_local") for m in metas if m.get("started_at_local")]
    ends = [m.get("completed_at_local") for m in metas if m.get("completed_at_local")]
    start, end = (min(starts) if starts else "[start]"), (max(ends) if ends else "[end]")
    steady = result["groups"]["pooled_steady_state"]["metrics"]
    main_metric = "speech_end_to_playback_ms" if steady["speech_end_to_playback_ms"]["n_valid"] else "speech_end_to_waveform_ms"
    main = steady[main_metric]
    cov = result["input_coverage"]["pooled"]

    def session_value(meta):
        host = meta.get("host", {})
        device = " / ".join(v for v in (host.get("processor"), host.get("platform")) if v) or "not recorded"
        git = meta.get("git", {})
        hashes = meta.get("source_hashes_before", {})
        build = git.get("head") or hashes.get("pipeline.py") or meta.get("build") or "not recorded"
        source_hash = hashes.get("pipeline.py")
        if source_hash and build != source_hash:
            build += f" (pipeline source hash {source_hash})"
        replay = meta.get("replay", {})
        def yn(value):
            return "yes" if value is True else "no" if value is False else "not recorded"
        return (device, str(build), str(meta.get("mode", "not recorded")),
                yn(replay.get("realtime_pacing")), yn(replay.get("physical_playback_requested")))

    setup = [session_value(m) for m in metas]
    devices = "; ".join(dict.fromkeys(x[0] for x in setup)) or "not recorded"
    builds = "; ".join(dict.fromkeys(x[1] for x in setup)) or "not recorded"
    modes = "; ".join(dict.fromkeys(x[2] for x in setup)) or "not recorded"
    pacing = "; ".join(dict.fromkeys(x[3] for x in setup)) or "not recorded"
    playback = "; ".join(dict.fromkeys(x[4] for x in setup)) or "not recorded"
    startup = ", ".join(_fmt(m.get("startup_to_ready_ms")) for m in metas) or "not measured"
    warmups_total = sum(c["n_warmup_inputs"] for c in result["input_coverage"]["by_session"].values())
    steady_inputs_total = sum(c["n_expected_steady_state_inputs"] for c in result["input_coverage"]["by_session"].values())
    response_definition = ("last VAD speech frame to the driver-estimated onset of the first translated audio chunk; includes endpoint and queue waiting" if main_metric == "speech_end_to_playback_ms" else "last VAD speech frame to full translated waveform readiness; includes endpoint and queue waiting")
    table_groups = [("pooled steady-state", result["groups"]["pooled_steady_state"])]
    table_groups.extend((f"{key.split(':', 1)[1].removesuffix(':steady_state')} steady-state", value) for key, value in result["groups"].items() if key.startswith("source_pair:") and key.endswith(":steady_state"))
    segment_count = result["groups"]["pooled_steady_state"]["n_segments"]
    lines = ["# Inference / response time", "", f"Suite: `{suite.name}`; observed interval: {start} to {end}.", "",
             f"Segments: {segment_count} steady-state utterance segments; primary available software metric: `{main_metric}` mean {_fmt(main['mean_ms'])}, median {_fmt(main['median_ms'])}, P95 {_fmt(main['p95_ms'])} ms (nearest-rank; n={main['n_valid']} segments).", "",
             "Playback driver estimates are not acoustic onset measurements. The report makes no human or real-microphone claim.", "",
             "## English template snippet", "",
             f"> On {devices}, build {builds}, mode {modes}, real-time pacing: {pacing}, physical playback requested: {playback}, translation was measured in {len(metas)} recorded session(s) from {start} to {end}. The logs contain {cov['n_expected_inputs']} planned input attempts, including {warmups_total} warm-up attempts; {steady_inputs_total} steady-state input attempts were planned. They record {cov['n_processed_inputs']} attempts with status ok, {cov['n_error_inputs']} errors, and {cov['n_inputs_without_segments']} successful inputs with no utterance segment record. Across {segment_count} steady-state utterance segments, `{main_metric}` was mean {_fmt(main['mean_ms'])} ms, median {_fmt(main['median_ms'])} ms, and P95 {_fmt(main['p95_ms'])} ms (nearest-rank; n={main['n_valid']} segments). This interval is {response_definition}. It is a software or driver timing measure, not acoustic onset latency. Startup-to-ready values were {startup} ms by session and are excluded from steady-state statistics. Missing timing values: {main['n_missing']}; failed segment records: {main['n_failed']}.", "",
             "## Steady-state timing by direction", "", "Each cell is computed independently in milliseconds; component values are not added to estimate response time.", "",
             "| Direction / pool | Metric | Mean ms | Median ms | P95 ms | n segments |", "|---|---|---:|---:|---:|---:|"]
    for label, detail in table_groups:
        for metric, title in (("asr_ms", "ASR"), ("nmt_ms", "NMT"), ("tts_ms", "TTS compute"), (main_metric, main_metric)):
            stats = detail["metrics"][metric]
            lines.append(f"| {label} | {title} | {_fmt(stats['mean_ms'])} | {_fmt(stats['median_ms'])} | {_fmt(stats['p95_ms'])} | {stats['n_valid']} |")
    vietnamese = "B\u00e1o c\u00e1o t\u1ed5ng h\u1ee3p log theo t\u1eebng segment utterance; \u0111\u01a1n v\u1ecb m\u1eabu s\u1ed1 c\u1ee7a c\u00e1c metric l\u00e0 segment, c\u00f2n ph\u1ea7n coverage d\u00f9ng input attempt. C\u00f3 nh\u00f3m pooled, theo phi\u00ean, theo chi\u1ec1u d\u1ecbch v\u00e0 nh\u00f3m k\u1ebft h\u1ee3p phi\u00ean/chi\u1ec1u; c\u00e1c nh\u00f3m steady-state lo\u1ea1i warm-up. P95 d\u00f9ng nearest-rank v\u00e0 \u0111\u01b0\u1ee3c t\u00ednh l\u1ea1i t\u1eeb quan s\u00e1t g\u1ed1c. Gi\u00e1 tr\u1ecb âm, null, thi\u1ebfu ho\u1eb7c kh\u00f4ng h\u1eefu h\u1ea1n \u0111\u01b0\u1ee3c t\u00ednh l\u00e0 thi\u1ebfu, kh\u00f4ng d\u00f9ng l\u00e0m timing h\u1ee3p l\u1ec7. B\u00e1o c\u00e1o c\u0169ng \u0111\u1ebfm input th\u00e0nh c\u00f4ng nh\u01b0ng kh\u00f4ng c\u00f3 segment. M\u1ed1c playback t\u1eeb driver kh\u00f4ng ch\u1ee9ng minh acoustic onset; kh\u00f4ng suy ra k\u1ebft qu\u1ea3 mic th\u1eadt ho\u1eb7c ng\u01b0\u1eddi n\u00f3i th\u1eadt."
    lines.extend(["", "## \u0047i\u1ea3i th\u00edch ti\u1ebfng Vi\u1ec7t", "", vietnamese, "",
                  "## Input coverage", "", "| Session | Planned total | Warm-up | Planned steady-state | Input result rows | Status ok | Errors | Cancelled | Successful inputs without segments |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for sid, c in result["input_coverage"]["by_session"].items():
        lines.append(f"| {sid} | {c['n_expected_inputs']} | {c['n_warmup_inputs']} | {c['n_expected_steady_state_inputs']} | {c['n_input_result_records']} | {c['n_processed_inputs']} | {c['n_error_inputs']} | {c['n_cancelled_inputs']} | {c['n_inputs_without_segments']} |")
    lines.extend(["", "## Session metadata", "", "| Session | Start | End | Startup to ready (ms) |", "|---|---|---|---:|"])
    for sid, md in result["session_metadata"].items():
        lines.append(f"| {sid} | {md.get('started_at_local', 'not recorded')} | {md.get('completed_at_local', 'not recorded')} | {md.get('startup_to_ready_ms', 'not measured')} |")
    lines.extend(["", "## Backend, cache, and mode classes", ""])
    for dimension, classes in result["recorded_classes"].items():
        lines.append(f"- {dimension}: " + (", ".join(f"{c['value']} ({c['n_segments']} segments)" for c in classes) or "unreported"))
    lines.append("")
    lines.append("Evidence index: `evidence_index.csv`; event sequence/timestamps are populated only when matching records exist in `events.jsonl`. Raw timing records remain the source for recalculation.")
    (suite / OUTPUTS[2]).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite-dir", required=True, type=Path)
    args = parser.parse_args()
    write_outputs(args.suite_dir)


if __name__ == "__main__":
    main()
