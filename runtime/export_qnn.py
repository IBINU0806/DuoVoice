"""Compatibility entry point for the verified AI Hub workflow.

Use --help for the required model, prepared real data and fresh run directory.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class QNNModelExporter:
    def __init__(self, api_token=None):
        self.api_token = api_token

    def quantize_and_compile(self, onnx_model_path, model_name,
                             target_device_name="Samsung Galaxy S23", run_profile=False):
        raise RuntimeError(
            "Legacy API retired: use runtime/aihub_workflow.py with --model, --data, "
            "--run-dir and --precision. Quantization requires real calibration; "
            "inference requires held-out inputs and CPU references.")


def export_all():
    from runtime.aihub_workflow import main
    main()


if __name__ == "__main__":
    export_all()
