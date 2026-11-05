#!/usr/bin/env python3
"""Piper input preparation; CLI forwards to the verified AI Hub workflow."""

import sys
from pathlib import Path

import numpy as np
from piper import PiperVoice

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


INPUT_LENGTH = 128


def make_inputs(voice: PiperVoice, text: str, input_length: int = INPUT_LENGTH,
                deterministic: bool = False) -> dict[str, np.ndarray]:
    phoneme_ids = []
    for sentence in voice.phonemize(text):
        phoneme_ids.extend(voice.phonemes_to_ids(sentence))
    used_length = len(phoneme_ids)
    if not 0 < used_length <= input_length:
        raise ValueError(f"Piper input contains {used_length} phoneme IDs; bucket is {input_length}. Split text or choose a larger bucket.")
    padded = np.zeros((1, input_length), dtype=np.int64)
    padded[0, :used_length] = phoneme_ids
    return {
        "input": padded,
        "input_lengths": np.array([used_length], dtype=np.int64),
        "scales": np.array([0.0, 1.0, 0.0] if deterministic else [0.667, 1.0, 0.8], dtype=np.float32),
    }


def main() -> None:
    from runtime.aihub_workflow import main as workflow_main
    workflow_main()


if __name__ == "__main__":
    main()
