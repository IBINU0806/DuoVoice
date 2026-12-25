"""Validate G0 prompts, expand 120 tests and optionally record consenting speakers."""
import argparse
import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "docs/mobile/g0/quick40.csv"
OUT = ROOT / ".local/mobile-g0"
LANGS = ("vi", "en", "ko", "zh")
CATEGORIES = {"address", "price", "time", "negation", "short", "directions",
              "work", "correction", "quantity", "repeat"}


def load_prompts():
    with PROMPTS.open(encoding="utf-8-sig", newline="") as handle:
        items = list(csv.DictReader(handle))
    if len(items) != 40 or len({r["id"] for r in items}) != 40:
        raise ValueError("Expected 40 unique IDs")
    for lang in LANGS:
        source = [r for r in items if r["source"] == lang]
        if Counter(r["category"] for r in source) != Counter(CATEGORIES):
            raise ValueError(f"Check categories for {lang}")
        if len({r[lang] for r in items}) != 40:
            raise ValueError(f"Repeated text in {lang}")
        for r in source:
            if (not re.fullmatch(f"G0-{lang.upper()}-(0[1-9]|10)", r["id"])
                    or not all(r[k].strip() for k in (*LANGS, "critical_vi", "review"))):
                raise ValueError(f"Check prompt {r['id']}")
    return items


def expand(items):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "quick120.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["id", "src", "dst", "source_text", "expected",
                         "critical_vi", "review", "split"])
        for item in items:
            src = item["source"]
            for dst in LANGS:
                if src != dst:
                    writer.writerow([item["id"], src, dst, item[src], item[dst],
                                     item["critical_vi"], item["review"], "dev"])


def record(items, lang, speaker):
    import numpy as np
    import sounddevice as sd
    import soundfile as sf
    from scipy.signal import resample_poly

    folder = OUT / "dev" / speaker
    print("Chỉ dùng nội bộ cho G0–G1. Không dùng để huấn luyện hoặc chia sẻ.")
    print("Xác nhận người đọc đã đồng ý, đã thống nhất thời hạn lưu và cách yêu cầu xóa.")
    if input("Gõ DONGY để tiếp tục, Enter để thoát: ").strip() != "DONGY":
        return
    rate = int(sd.query_devices(kind="input")["default_samplerate"])
    folder.mkdir(parents=True, exist_ok=True)
    for item in items:
        if item["source"] != lang:
            continue
        dest = folder / (item["id"] + ".wav")
        if dest.exists():
            print("Đã lưu, bỏ qua", dest.name)
            continue
        while True:
            print(item["id"], item[lang])
            if input("Enter để thu 8 giây, q để thoát: ").lower() == "q":
                return
            print("Đang thu…", flush=True)
            audio = sd.rec(rate * 8, samplerate=rate, channels=1, dtype="float32", blocking=True)
            print("Đã tắt mic. Đang nghe lại…", flush=True)
            sd.play(audio, rate, blocking=True)
            peak = float(np.max(np.abs(audio)))
            if not 0.005 <= peak < 0.999:
                print("Âm quá nhỏ hoặc có thể vỡ tiếng. Chỉnh mic và thử lại.")
                continue
            choice = input("Đúng câu, đủ tiếng? y để lưu, q thoát, Enter thu lại: ").lower()
            if choice == "q":
                return
            if choice == "y":
                pcm = resample_poly(audio[:, 0], 16000, rate)
                pcm *= min(1.0, 0.999 / max(float(np.max(np.abs(pcm))), 0.001))
                with dest.open("xb") as stream:
                    sf.write(stream, pcm, 16000, subtype="PCM_16", format="WAV")
                print("Đã lưu", dest.name)
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--record", choices=LANGS)
    parser.add_argument("--speaker", help="Anonymous speaker code, e.g. S01")
    args = parser.parse_args()
    if args.record and not re.fullmatch(r"S[0-9]{2,4}", args.speaker or ""):
        parser.error("--record requires --speaker S01 or another anonymous code")
    prompts = load_prompts()
    expand(prompts)
    print("40 prompts / 120 references / 12 directions (dev only)")
    if args.record:
        record(prompts, args.record, args.speaker)
