#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import HF_ASR_MODEL_ID, HF_NMT_MODEL_ID

DEPLOYMENT_DIR = PROJECT_ROOT / "models" / "deployment"


from runtime.artifacts import inspect_onnx


class EncoderOutput(torch.nn.Module):
    def __init__(self, encoder: torch.nn.Module):
        super().__init__()
        self.encoder = encoder

    def forward(self, input_tensor: torch.Tensor, attention_mask: torch.Tensor | None = None):
        if attention_mask is None:
            return self.encoder(input_tensor, return_dict=False)[0]
        return self.encoder(input_ids=input_tensor, attention_mask=attention_mask, return_dict=False)[0]


def export_asr_encoder(output_path: Path) -> None:
    from transformers import AutoModelForSpeechSeq2Seq

    model = AutoModelForSpeechSeq2Seq.from_pretrained(HF_ASR_MODEL_ID, low_cpu_mem_usage=True)
    wrapper = EncoderOutput(model.get_encoder()).eval()
    dummy_features = torch.zeros((1, 80, 3000), dtype=torch.float32)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        wrapper,
        (dummy_features,),
        str(output_path),
        input_names=["input_features"],
        output_names=["encoder_hidden_states"],
        opset_version=17,
        dynamo=False,
        external_data=True,
    )


def export_nmt_encoder(output_path: Path, sequence_length: int) -> None:
    from transformers import AutoModelForSeq2SeqLM

    model = AutoModelForSeq2SeqLM.from_pretrained(HF_NMT_MODEL_ID, low_cpu_mem_usage=True,
                                                attn_implementation="eager", local_files_only=True)
    wrapper = EncoderOutput(model.get_encoder()).eval()
    input_ids = torch.ones((1, sequence_length), dtype=torch.int64)
    attention_mask = torch.ones((1, sequence_length), dtype=torch.int64)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    torch.onnx.export(
        wrapper,
        (input_ids, attention_mask),
        str(output_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["encoder_hidden_states"],
        opset_version=17,
        dynamo=False,
        external_data=True,
    )


def submit_components(paths: list[Path], device_name: str, profile: bool) -> list[dict]:
    raise RuntimeError(
        "Legacy submission retired: use runtime/aihub_workflow.py with --model, "
        "--data, --run-dir and --precision. This script exports/validates models only.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export and validate real DuoVoice deployment components")
    parser.add_argument("--check-existing", action="store_true")
    parser.add_argument("--export-asr-encoder", action="store_true")
    parser.add_argument("--export-nmt-encoder", action="store_true")
    parser.add_argument("--nmt-sequence-length", type=int, default=128)
    parser.add_argument("--output-dir", type=Path, default=DEPLOYMENT_DIR)
    parser.add_argument("--tts-onnx", type=Path, help="Real externally exported TTS ONNX artifact")
    parser.add_argument(
        "--components",
        nargs="+",
        choices=["asr-encoder", "nmt-encoder", "tts"],
        default=["asr-encoder", "nmt-encoder", "tts"],
    )
    parser.add_argument("--submit", action="store_true")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--device", default="Samsung Galaxy S23")
    args = parser.parse_args()
    if args.submit or args.profile:
        parser.error("Use runtime/aihub_workflow.py for verified quantize/compile/inference/profile")

    asr_path = args.output_dir / "phowhisper_small_encoder_fp32.onnx"
    nmt_path = args.output_dir / "nllb_200_distilled_600m_encoder_fp32.onnx"

    if args.export_asr_encoder:
        export_asr_encoder(asr_path)
    if args.export_nmt_encoder:
        export_nmt_encoder(nmt_path, args.nmt_sequence_length)

    candidates = list((PROJECT_ROOT / "models").rglob("*.onnx")) if args.check_existing else []
    candidates.extend(path for path in (asr_path, nmt_path, args.tts_onnx) if path and path.exists())
    inspections = [inspect_onnx(path) for path in dict.fromkeys(candidates)]
    if inspections:
        print(json.dumps(inspections, ensure_ascii=False, indent=2))

    if not any(
        [args.check_existing, args.export_asr_encoder, args.export_nmt_encoder, args.submit]
    ):
        parser.error("Choose an export, validation, or submission action")
    if not inspections or any(not inspection["valid"] for inspection in inspections):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
