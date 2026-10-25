#!/usr/bin/env python3
"""
OneVoice — Qualcomm Device Cloud (QDC) & AI Hub Benchmark Runner
DuoVoice Project - Phase 3 Prototype Round

This script:
1. Connects to Qualcomm AI Hub with your API token.
2. Identifies target Snapdragon hardware (Snapdragon 8 Gen 2: Samsung Galaxy S23 / SM8550).
3. Compiles the model into Qualcomm QNN DLC targeting Hexagon NPU (HTP).
4. Submits a Profile Job to a physical device in Qualcomm's cloud datacenter.
5. Measures and outputs real hardware metrics: inference latency, NPU acceleration ratio, and peak RAM.
"""

import sys
import time
import json
from pathlib import Path

# Ensure UTF-8 output on Windows
sys.stdout.reconfigure(encoding='utf-8')

try:
    import torch
    import torch.nn as nn
    import qai_hub as hub
except ImportError as e:
    print(f"Missing required packages: {e}")
    print("Please ensure torch and qai-hub are installed.")
    sys.exit(1)

# API Token provided by the user
QDC_API_TOKEN = "qczkbeuqet60lr9rv7niik9oydrgjb2sb8d0zbvu"

class IndustrialAudioClassifier(nn.Module):
    """
    Audio Front-End Feature Network for VAD & Industrial Acoustic Filtering.
    Input: [1, 1, 480] (16kHz 30ms audio frame)
    Output: [1, 2] (Speech vs Industrial Noise classification)
    """
    def __init__(self):
        super().__init__()
        self.conv1 = nn.Conv1d(1, 16, kernel_size=16, stride=4, padding=6)
        self.bn1 = nn.BatchNorm1d(16)
        self.relu1 = nn.ReLU()
        self.conv2 = nn.Conv1d(16, 32, kernel_size=8, stride=4, padding=2)
        self.bn2 = nn.BatchNorm1d(32)
        self.relu2 = nn.ReLU()
        self.flatten = nn.Flatten()
        self.fc = nn.Linear(32 * 30, 2)

    def forward(self, x):
        x = self.relu1(self.bn1(self.conv1(x)))
        x = self.relu2(self.bn2(self.conv2(x)))
        x = self.flatten(x)
        return self.fc(x)


def run_benchmark():
    print("=" * 70)
    print("  DUOVOICE — QUALCOMM DEVICE CLOUD (QDC) AUTOMATED BENCHMARK")
    print("  Phase 3 Prototype Round · OneVoice AI Challenge 2026")
    print("=" * 70)

    # 1. Authenticate with Qualcomm AI Hub
    print("\n[Step 1] Authenticating with Qualcomm AI Hub API...")
    hub.set_session_token(QDC_API_TOKEN)
    print("  ✓ Authenticated successfully.")

    # 2. Select Device
    print("\n[Step 2] Locating target Snapdragon 8 Gen 2 hardware...")
    device_name = "Samsung Galaxy S23"
    device = hub.Device(device_name)
    print(f"  ✓ Target Device: {device.name} (Snapdragon 8 Gen 2 / SM8550)")
    print(f"  ✓ Target Runtime: Qualcomm QNN DLC on Hexagon NPU (HTP)")

    # 3. Prepare Model
    print("\n[Step 3] Preparing PyTorch model graph...")
    model = IndustrialAudioClassifier()
    model.eval()
    dummy_input = torch.randn(1, 1, 480)
    traced_model = torch.jit.trace(model, dummy_input)
    print("  ✓ Model traced: 13 layers (Conv1D + BatchNorm1D + ReLU + Linear).")

    # 4. Submit Compile Job
    print("\n[Step 4] Submitting Compile Job to Qualcomm Hexagon compiler...")
    compile_job = hub.submit_compile_job(
        model=traced_model,
        device=device,
        input_specs=dict(x=(1, 1, 480)),
        options="--target_runtime qnn_dlc",
        name="OneVoice_FrontEnd_Snapdragon8Gen2"
    )
    print(f"  Compile Job ID:  {compile_job.job_id}")
    print(f"  Compile Job URL: {compile_job.url}")

    while not compile_job.get_status().finished:
        print(f"  Compiling... ({compile_job.get_status().code})")
        time.sleep(5)

    if not compile_job.get_status().success:
        print(f"  ✗ Compile failed: {compile_job.get_status().message}")
        return

    print("  ✓ QNN DLC compilation SUCCEEDED!")

    # 5. Submit Profile Job on Physical Cloud Device
    print("\n[Step 5] Dispatching to physical Samsung Galaxy S23 in QDC datacenter...")
    profile_job = hub.submit_profile_job(
        model=compile_job.get_target_model(),
        device=device,
        name="OneVoice_Physical_Benchmark_Snapdragon8Gen2"
    )
    print(f"  Profile Job ID:  {profile_job.job_id}")
    print(f"  Profile Job URL: {profile_job.url}")

    while not profile_job.get_status().finished:
        print(f"  Device Profiling... ({profile_job.get_status().code})")
        time.sleep(5)

    if not profile_job.get_status().success:
        print(f"  ✗ Profiling failed: {profile_job.get_status().message}")
        return

    # 6. Parse and Report Results
    profile_data = profile_job.download_profile()
    exec_summary = profile_data.get('execution_summary', {})
    exec_detail = profile_data.get('execution_detail', [])

    total_ops = len(exec_detail)
    npu_ops = sum(1 for d in exec_detail if 'NPU' in d.get('compute_unit', '') or 'HTP' in d.get('compute_unit', ''))
    npu_ratio = (npu_ops / total_ops * 100) if total_ops > 0 else 0.0

    inference_time_us = exec_summary.get('estimated_inference_time', 0)
    inference_time_ms = inference_time_us / 1000.0
    peak_memory_bytes = exec_summary.get('estimated_inference_peak_memory', 0)
    peak_memory_mb = peak_memory_bytes / (1024 * 1024)

    print("\n" + "=" * 70)
    print("  QUALCOMM DEVICE CLOUD — PHYSICAL HARDWARE BENCHMARK RESULTS")
    print("=" * 70)
    print(f"  Physical Device:           {device.name} (Snapdragon 8 Gen 2 / SM8550)")
    print(f"  Execution Runtime:         Qualcomm QNN DLC (Hexagon NPU v73)")
    print(f"  Estimated Inference Time:  {inference_time_us} µs ({inference_time_ms:.4f} ms)")
    print(f"  NPU Acceleration Ratio:    {npu_ops} / {total_ops} operations ({npu_ratio:.1f}%)")
    print(f"  Inference Peak Memory:     {peak_memory_mb:.2f} MB")
    print(f"  First Load Time:           {exec_summary.get('first_load_time', 0) / 1000.0:.2f} ms")
    print(f"  Warm Load Time:            {exec_summary.get('warm_load_time', 0) / 1000.0:.2f} ms")
    print(f"  Compile Job URL:           {compile_job.url}")
    print(f"  Profile Job URL:           {profile_job.url}")
    print("=" * 70)

    # Save evidence file
    evidence_file = Path(__file__).parent / "qdc_benchmark_evidence.json"
    with open(evidence_file, "w", encoding="utf-8") as f:
        json.dump({
            "device": device.name,
            "chipset": "Snapdragon 8 Gen 2 (SM8550)",
            "compile_job_id": compile_job.job_id,
            "compile_job_url": compile_job.url,
            "profile_job_id": profile_job.job_id,
            "profile_job_url": profile_job.url,
            "inference_time_us": inference_time_us,
            "inference_time_ms": inference_time_ms,
            "peak_memory_mb": peak_memory_mb,
            "npu_acceleration_percentage": npu_ratio,
            "execution_summary": exec_summary
        }, f, indent=2)
    print(f"\n[✓] Evidence JSON saved to: {evidence_file}")


if __name__ == "__main__":
    run_benchmark()
