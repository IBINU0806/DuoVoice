"""Offline inventory. Keep every legacy clip out of mobile train/evaluation splits."""
import csv
import hashlib
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "DuoVoice"))
from dataset_loader import BTCDatasetLoader, DATA_DIR

OUT = ROOT / ".local" / "mobile-g0"
PAIRS = ("vi-en", "en-vi", "vi-ko", "ko-vi", "vi-zh", "zh-vi")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(src, dst):
    data, rate = sf.read(src, dtype="float32", always_2d=True)
    if not len(data) or not np.isfinite(data).all():
        raise ValueError(f"Invalid samples in {src}")
    mono = data.mean(axis=1)
    factor = math.gcd(rate, 16000)
    pcm = resample_poly(mono, 16000 // factor, rate // factor)
    peak = float(np.max(np.abs(pcm)))
    if peak == 0:
        raise ValueError(f"Silent audio in {src}")
    if peak >= 1:
        pcm *= 0.999 / peak
    dst.parent.mkdir(parents=True, exist_ok=True)
    sf.write(dst, pcm, 16000, subtype="PCM_16", format="WAV")
    info = sf.info(dst)
    if (info.format, info.subtype, info.channels, info.samplerate, info.frames) != (
        "WAV", "PCM_16", 1, 16000, len(pcm)
    ):
        raise ValueError(f"Output failed verification: {dst}")
    return peak


def audit():
    loader = BTCDatasetLoader()
    rows = []
    matched = set()
    for pair in PAIRS:
        samples = loader.load_samples(pair)
        if not samples:
            raise RuntimeError(f"Missing spreadsheet entries: {pair}")
        for item in samples:
            raw = item["source_audio"]
            row = dict(pair=pair, label_id=item["id"], status="missing_audio",
                       split="excluded", original="", sha256="", codec="", rate="",
                       channels="", seconds="", pcm="", peak_before_limit="")
            if raw:
                path = Path(raw).resolve()
                rel = path.relative_to(DATA_DIR)
                if path in matched:
                    raise ValueError(f"Repeated source path: {rel}")
                matched.add(path)
                output = OUT / "quarantine" / "pcm16" / rel
                peak = normalize(path, output)
                row.update(status="unverified", pcm=output.relative_to(OUT).as_posix(),
                           peak_before_limit=round(peak, 5))
            rows.append(row)
            if raw:
                describe(row, path)
    for folder in ("Vie-Eng dataset", "Vie-Kor dataset", "Vie-Man dataset"):
        for path in sorted((DATA_DIR / folder).rglob("*.wav")):
            if path.resolve() in matched:
                continue
            row = dict(pair="", label_id="", status="unmatched_file", split="excluded")
            describe(row, path)
            rows.append(row)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "inventory.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(Counter((r["pair"], r["status"]) for r in rows))
    print(Counter(r["codec"] for r in rows if r["original"]))
    print("Unique file hashes:", len({r["sha256"] for r in rows if r["original"]}))


def describe(row, path):
    info = sf.info(path)
    row.update(original=path.relative_to(DATA_DIR).as_posix(), sha256=digest(path),
               codec=info.format, rate=info.samplerate, channels=info.channels,
               seconds=round(info.duration, 3))


if __name__ == "__main__":
    audit()
