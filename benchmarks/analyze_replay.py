"""Summarize a pipeline WAV-replay JSON without loading models or changing it.

WER/CER, exact-match, and character similarity are lexical diagnostics; they do
not measure translation semantics. P95 uses nearest rank: ceil(0.95*n)-1.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_audio_e2e_benchmark import edit_distance, normalize_characters, normalize_words


def nearest_rank_p95(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1] if ordered else None


def latency_summary(values):
    if not values:
        return {key: None for key in ("mean", "median", "min", "max", "p95_nearest_rank")}
    return {"mean": statistics.mean(values), "median": statistics.median(values),
            "min": min(values), "max": max(values), "p95_nearest_rank": nearest_rank_p95(values)}


STAGE_FIELDS = ("asr_ms", "nmt_ms", "tts_ms", "queue_wait_ms", "speech_end_to_waveform_ms")


def _valid_timing(value, field, index):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"Invalid {field} timing in result {index}: expected finite nonnegative number")


def analyze_report(report, source_report_path, source_report_sha256=None):
    if not isinstance(report, dict) or not isinstance(report.get("inputs"), list) or not isinstance(report.get("results"), list):
        raise ValueError("Replay report must contain input and result lists")
    inputs, results = report["inputs"], report["results"]
    counts = []
    for index, row in enumerate(inputs):
        count = row.get("generated_segments")
        if isinstance(count, bool) or not isinstance(count, int) or count < 0:
            raise ValueError(f"Invalid generated_segments for input {index}")
        counts.append(count)
    if sum(counts) != len(results):
        raise ValueError(f"Generated segment counts sum to {sum(counts)} but report has {len(results)} results")

    cursor = 0
    rows = []
    all_stage_values = {field: [] for field in STAGE_FIELDS}
    all_stage_values["speech_end_to_playback_ms"] = []
    pair_acc = {}
    for input_index, (source, count) in enumerate(zip(inputs, counts)):
        pair = source.get("pair")
        if not isinstance(pair, str) or pair.split("-", 1)[0] not in {"vi", "zh"}:
            raise ValueError(f"Invalid language pair for input {input_index}")
        start, end = cursor, cursor + count
        segment_rows = results[start:end]
        for result_index, item in enumerate(segment_rows, start):
            if not isinstance(item.get("transcript", ""), str) or not isinstance(item.get("translation", ""), str):
                raise ValueError(f"Non-string transcript or translation in result {result_index}")
            if item.get("pair") != pair:
                raise ValueError(f"Pair mismatch: input {input_index} is {pair}, result {result_index} is {item.get('pair')}")
            for field in STAGE_FIELDS:
                if field in item:
                    _valid_timing(item[field], field, result_index)
                    all_stage_values[field].append(float(item[field]))
                elif field != "queue_wait_ms":
                    raise ValueError(f"Missing {field} timing in result {result_index}")
            playback = item.get("speech_end_to_playback_ms")
            if item.get("playback_started") is True and playback is None:
                raise ValueError(f"playback_started is true but playback latency is missing in result {result_index}")
            if playback is not None:
                _valid_timing(playback, "speech_end_to_playback_ms", result_index)
            if item.get("playback_started") is True and isinstance(playback, (int, float)) and not isinstance(playback, bool):
                all_stage_values["speech_end_to_playback_ms"].append(float(playback))

        src_lang = pair.split("-", 1)[0]
        transcript = " ".join(item.get("transcript", "") for item in segment_rows).strip()
        translation = " ".join(item.get("translation", "") for item in segment_rows).strip()
        reference_source = source.get("reference_source", "")
        reference_target = source.get("reference_target", "")
        if not all(isinstance(value, str) for value in (transcript, translation, reference_source, reference_target)):
            raise ValueError(f"Text field is not a string for input {input_index}")
        reference_tokens = normalize_characters(reference_source) if src_lang == "zh" else normalize_words(reference_source)
        hypothesis_tokens = normalize_characters(transcript) if src_lang == "zh" else normalize_words(transcript)
        edit_count = edit_distance(reference_tokens, hypothesis_tokens)
        error_rate = edit_count / max(1, len(reference_tokens))
        target_reference = normalize_characters(reference_target)
        target_hypothesis = normalize_characters(translation)
        target_similarity = max(0.0, 1.0 - edit_distance(target_reference, target_hypothesis) / max(1, len(target_reference)))
        exact = normalize_words(translation) == normalize_words(reference_target)
        stage_rows = {field: [float(item[field]) for item in segment_rows if field in item] for field in STAGE_FIELDS}
        row = {"id": source.get("id"), "pair": pair, "result_indices": list(range(start, end)),
               "generated_segments": count, "transcript": transcript, "translation": translation,
               "reference_source": reference_source, "reference_target": reference_target,
               "source_error_metric": "CER" if src_lang == "zh" else "WER",
               "source_edit_count": edit_count, "source_reference_token_count": len(reference_tokens),
               "source_error_rate": error_rate,
               "source_reference_alignment_warning": error_rate > 1.0,
               "alignment_warning_note": "Heuristic flag when error rate exceeds 1; this does not prove the reference text is wrong.",
               "target_char_similarity": target_similarity, "translation_exact": exact,
               "translation_diagnostics_note": "Lexical diagnostics only; they do not assess semantic translation quality.",
               "stage_latency_ms": {field: latency_summary(values) for field, values in stage_rows.items()}}
        rows.append(row)
        acc = pair_acc.setdefault(pair, {"edits": 0, "tokens": 0, "rates": [], "similarities": [], "exact": []})
        acc["edits"] += edit_count
        acc["tokens"] += len(reference_tokens)
        acc["rates"].append(error_rate)
        acc["similarities"].append(target_similarity)
        acc["exact"].append(exact)
        cursor = end

    pairs = {}
    for pair, values in pair_acc.items():
        pairs[pair] = {"sample_count": len(values["rates"]),
                       "source_error_metric": "CER" if pair.startswith("zh-") else "WER",
                       "corpus_source_error_rate": values["edits"] / max(1, values["tokens"]),
                       "mean_source_error_rate": statistics.mean(values["rates"]),
                       "median_source_error_rate": statistics.median(values["rates"]),
                       "mean_target_char_similarity": statistics.mean(values["similarities"]),
                       "translation_exact_rate": statistics.mean(values["exact"])}
    source_path = Path(source_report_path).resolve()
    digest = source_report_sha256 or hashlib.sha256(source_path.read_bytes()).hexdigest()
    return {"schema": 1, "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_report": str(source_path), "source_report_sha256": digest,
            "passed": report.get("passed"), "failures": report.get("failures", []),
            "scope": {"physical_microphone": report.get("physical_microphone", False),
                      "physical_qdc_device": report.get("physical_qdc_device", False),
                      "acoustic_full_duplex_verified": report.get("acoustic_full_duplex_verified", False),
                      "physical_playback_requested": report.get("physical_playback_requested", False),
                      "realtime_input_pacing": report.get("realtime_input_pacing"),
                      "real_models": report.get("real_models"),
                      "tts_cache_enabled": report.get("tts_cache_enabled"),
                      "measurement_note": report.get("measurement_note")},
            "input_count": len(inputs), "result_count": len(results), "pairs": pairs,
            "stage_latency_ms": {field: latency_summary(values) for field, values in all_stage_values.items()},
            "inputs": rows,
            "metric_notes": {"source_error": "Vi uses WER; zh uses CER. Corpus rate is edit-count/token-count weighted.",
                             "target_similarity": "Character similarity and normalized exact match are lexical diagnostics, not semantic quality.",
                             "p95": "Nearest-rank percentile: sorted[ceil(0.95*n)-1].",
                             "playback_latency": "Only includes numeric speech_end_to_playback_ms where playback_started is true."}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing output: {args.output}")
    raw_report = args.input.read_bytes()
    report = json.loads(raw_report.decode("utf-8"))
    source_digest = hashlib.sha256(raw_report).hexdigest()
    summary = analyze_report(report, args.input, source_digest)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(f"Saved {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
