import csv
import subprocess
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "eval_mode.py"


def test_unsupported_run_is_durable_and_resumable(tmp_path):
    inputs, output = tmp_path / "judge input", tmp_path / "judge output"
    inputs.mkdir()
    output.mkdir()
    (output / "stale.txt").touch()
    (inputs / "manifest.csv").write_bytes(b"id,audio,direction\nA,audio/A.wav,vi2en\n")
    command = [sys.executable, str(SCRIPT), str(inputs), str(output)]
    first = subprocess.run(command, capture_output=True)
    assert first.returncode == 0, first.stderr
    assert not (output / "stale.txt").exists()
    result = output / "result.csv"
    original = result.read_bytes()
    assert original.startswith(b"id,status,output_text,message,duration_ms\n")
    assert list(csv.DictReader(original.decode().splitlines()))[0]["status"] == "unsupported"
    assert not list((output / "audio").iterdir())
    (output / "DONE").unlink()
    assert subprocess.run(command).returncode == 0
    assert result.read_bytes() == original
    assert (output / "DONE").read_text().startswith("team=C.T.L.B.T total=1 ok=0 elapsed_s=")


def test_cli_refuses_output_above_input(tmp_path):
    inputs = tmp_path / "input"
    inputs.mkdir()
    source = inputs / "manifest.csv"
    source.write_bytes(b"id,audio,direction\n")
    assert subprocess.run([sys.executable, str(SCRIPT), str(inputs), str(tmp_path)]).returncode != 0
    assert source.is_file()


def test_wav_export_targets_speech_loudness_and_peak_headroom():
    import numpy as np
    import torch
    from torchaudio.functional import loudness
    import eval_mode

    t = np.arange(24000) / 24000.0
    tone = (0.8 * np.sin(2 * np.pi * 1000 * t)).astype("float32")
    pcm = eval_mode.export_pcm(tone, 24000)
    decoded = torch.tensor(pcm.astype("float32") / 32768.0)[None, :]
    assert -23.15 < loudness(decoded, 24000).item() < -22.85
    assert abs(pcm.astype("int32")).max() <= 29204
