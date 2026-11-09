#!/usr/bin/env python3
import argparse
import json
import re
import statistics
import sys
import time
from pathlib import Path

import soundfile as sf

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from asr.whisper import WhisperASR
from dataset_loader import btc_data
from nmt.nllb import StreamingNMT
from tts.cosyvoice import StreamingTTS


def normalize_words(text: str) -> list[str]:
    return re.sub(r"[^\w\s]", "", text.lower(), flags=re.UNICODE).split()


def normalize_characters(text: str) -> list[str]:
    return [character for character in text.lower() if character.isalnum()]


def edit_distance(reference: list[str], hypothesis: list[str]) -> int:
    row = list(range(len(hypothesis) + 1))
    for ref_index, ref_token in enumerate(reference, 1):
        next_row = [ref_index]
        for hyp_index, hyp_token in enumerate(hypothesis, 1):
            next_row.append(
                min(
                    next_row[-1] + 1,
                    row[hyp_index] + 1,
                    row[hyp_index - 1] + (ref_token != hyp_token),
                )
            )
        row = next_row
    return row[-1]


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, int(round((len(ordered) - 1) * fraction)))
    return ordered[index]


def benchmark(pair: str, limit: int, include_tts: bool, warmup: bool) -> dict:
    if limit < 1:
        raise ValueError("limit must be positive")
    samples = [sample for sample in btc_data.load_samples(pair) if sample.get("source_audio")][:limit]
    if not samples:
        raise RuntimeError(f"No source WAV files found for {pair}")

    src_lang, tgt_lang = pair.split("-", 1)
    asr_model = "vinai/PhoWhisper-small" if src_lang == "vi" else "openai/whisper-small"
    asr = WhisperASR(model_id=asr_model, language=src_lang)
    nmt = StreamingNMT()
    tts = StreamingTTS() if include_tts else None
    if tts is not None:
        tts.tts.cache_enabled = False  # Measure synthesis, never a stored BTC recording.

    asr_warmup_ms = None
    nmt_warmup_ms = None
    if warmup:
        warm_audio, warm_sr = sf.read(samples[0]["source_audio"], dtype="float32")
        started = time.perf_counter()
        warm_transcript = asr.transcribe(warm_audio, sample_rate=warm_sr, language=src_lang)
        asr_warmup_ms = (time.perf_counter() - started) * 1000.0
        started = time.perf_counter()
        nmt.translate(warm_transcript, src_lang=src_lang, tgt_lang=tgt_lang)
        nmt_warmup_ms = (time.perf_counter() - started) * 1000.0

    rows = []
    for sample in samples:
        audio, sample_rate = sf.read(sample["source_audio"], dtype="float32")
        reference_source = sample.get("source", "")
        reference_target = sample.get("target", "")

        total_started = time.perf_counter()
        stage_started = time.perf_counter()
        transcript = asr.transcribe(audio, sample_rate=sample_rate, language=src_lang)
        asr_ms = (time.perf_counter() - stage_started) * 1000.0
        if not isinstance(transcript, str) or not transcript.strip():
            raise RuntimeError(f"ASR returned no transcript for {sample.get('id')}")

        stage_started = time.perf_counter()
        translation = nmt.translate(transcript, src_lang=src_lang, tgt_lang=tgt_lang)
        nmt_ms = (time.perf_counter() - stage_started) * 1000.0
        if not isinstance(translation, str) or not translation.strip():
            raise RuntimeError(f"NMT returned no translation for {sample.get('id')}")

        tts_ms = 0.0
        tts_backend = "disabled"
        audio_samples = 0
        if tts is not None:
            stage_started = time.perf_counter()
            output_audio = tts.synthesize_stream(translation, lang=tgt_lang)
            tts_ms = (time.perf_counter() - stage_started) * 1000.0
            output_audio = tts.tts._validate(output_audio)
            tts_backend = tts.tts.last_backend
            audio_samples = len(output_audio)

        total_ms = (time.perf_counter() - total_started) * 1000.0
        reference_words = normalize_words(reference_source)
        transcript_words = normalize_words(transcript)
        source_tokens = normalize_characters(reference_source) if src_lang == "zh" else reference_words
        hypothesis_tokens = normalize_characters(transcript) if src_lang == "zh" else transcript_words
        error_count = edit_distance(source_tokens, hypothesis_tokens)
        source_error_rate = error_count / max(1, len(source_tokens))
        translation_exact = normalize_words(translation) == normalize_words(reference_target)
        reference_target_characters = normalize_characters(reference_target)
        translation_characters = normalize_characters(translation)
        target_char_similarity = max(
            0.0,
            1.0 - edit_distance(reference_target_characters, translation_characters)
            / max(1, len(reference_target_characters)),
        )

        row = {
            "id": sample.get("id"),
            "source_audio": sample["source_audio"],
            "audio_duration_s": round(len(audio) / sample_rate, 3),
            "reference_source": reference_source,
            "transcript": transcript,
            "wer": round(source_error_rate, 4) if src_lang != "zh" else None,
            "cer": round(source_error_rate, 4) if src_lang == "zh" else None,
            "source_error_metric": "CER" if src_lang == "zh" else "WER",
            "source_error_rate": round(source_error_rate, 4),
            "source_edit_count": error_count,
            "source_reference_token_count": len(source_tokens),
            "review_source_reference_alignment": source_error_rate > 1.0,
            "reference_target": reference_target,
            "translation": translation,
            "translation_exact": translation_exact,
            "target_char_similarity": round(target_char_similarity, 4),
            "asr_backend": asr._backend,
            "nmt_backend": nmt.last_backend,
            "tts_backend": tts_backend,
            "tts_output_samples": audio_samples,
            "asr_ms": round(asr_ms, 2),
            "nmt_ms": round(nmt_ms, 2),
            "tts_ms": round(tts_ms, 2),
            "post_speech_e2e_ms": round(total_ms, 2),
        }
        rows.append(row)
        print(
            f"{row['id']}: {row['source_error_metric']}={source_error_rate:.3f}, ASR={asr_ms:.0f} ms, "
            f"NMT={nmt_ms:.0f} ms ({row['nmt_backend']}), "
            f"TTS={tts_ms:.0f} ms ({tts_backend}), E2E={total_ms:.0f} ms"
        )

    latencies = [row["post_speech_e2e_ms"] for row in rows]
    asr_latencies = [row["asr_ms"] for row in rows]
    nmt_latencies = [row["nmt_ms"] for row in rows]
    tts_latencies = [row["tts_ms"] for row in rows] if include_tts else []
    error_values = [row["source_error_rate"] for row in rows]
    metrics = {
        "pair": pair,
        "sample_count": len(rows),
        "real_audio": True,
        "physical_qdc_device": False,
        "asr_warmup_ms": round(asr_warmup_ms, 2) if asr_warmup_ms is not None else None,
        "nmt_warmup_ms": round(nmt_warmup_ms, 2) if nmt_warmup_ms is not None else None,
        "asr_backend": asr._backend,
        "source_error_metric": "CER" if src_lang == "zh" else "WER",
        "mean_source_error_rate": round(statistics.mean(error_values), 4),
        "median_source_error_rate": round(statistics.median(error_values), 4),
        "corpus_source_error_rate": round(sum(row["source_edit_count"] for row in rows) / max(1, sum(row["source_reference_token_count"] for row in rows)), 4),
        "tts_cache_enabled": False,
        "tts_success_count": sum(row["tts_output_samples"] > 0 for row in rows),
        "scope": "local_wav_to_waveform" if include_tts else "local_wav_to_translated_text",
        "source_reference_alignment_warnings": sum(
            row["review_source_reference_alignment"] for row in rows
        ),
        "translation_exact_rate": round(statistics.mean(row["translation_exact"] for row in rows), 4),
        "mean_target_char_similarity": round(
            statistics.mean(row["target_char_similarity"] for row in rows), 4
        ),
        "mean_asr_ms": round(statistics.mean(asr_latencies), 2),
        "p95_asr_ms": round(percentile(asr_latencies, 0.95), 2),
        "mean_nmt_ms": round(statistics.mean(nmt_latencies), 2),
        "p95_nmt_ms": round(percentile(nmt_latencies, 0.95), 2),
        "mean_tts_ms": round(statistics.mean(tts_latencies), 2) if tts_latencies else None,
        "p95_tts_ms": round(percentile(tts_latencies, 0.95), 2) if tts_latencies else None,
        "mean_post_speech_e2e_ms": round(statistics.mean(latencies), 2),
        "p50_post_speech_e2e_ms": round(statistics.median(latencies), 2),
        "p95_post_speech_e2e_ms": round(percentile(latencies, 0.95), 2),
        "measurement_note": "Real BTC WAV input on the local PC; not Qualcomm physical-device E2E evidence.",
    }
    return {"metrics": metrics, "samples": rows}


def main() -> None:
    parser = argparse.ArgumentParser(description="Real-audio DuoVoice post-speech E2E benchmark")
    parser.add_argument("--pair", default="vi-zh", choices=["vi-zh", "zh-vi"])
    parser.add_argument("--limit", type=int, default=3)
    parser.add_argument("--no-tts", action="store_true")
    parser.add_argument("--no-warmup", action="store_true")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "benchmarks" / "audio_e2e_results.json")
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit(f"Refusing to overwrite existing output: {args.output}")

    result = benchmark(args.pair, args.limit, not args.no_tts, not args.no_warmup)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    print(json.dumps(result["metrics"], ensure_ascii=False, indent=2))
    print(f"Saved: {args.output}")


if __name__ == "__main__":
    main()
