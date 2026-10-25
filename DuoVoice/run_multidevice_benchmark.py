import os
import sys
import time
import json
from pathlib import Path
import numpy as np

# Ensure UTF-8 output
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import qai_hub as hub

hub.set_session_token('qczkbeuqet60lr9rv7niik9oydrgjb2sb8d0zbvu')

PROJECT_ROOT = Path(__file__).resolve().parent
BENCHMARK_DIR = PROJECT_ROOT / "benchmarks"
BENCHMARK_DIR.mkdir(parents=True, exist_ok=True)

COMPILE_JOBS = [
    {
        "id": "j5wz2o765",
        "name": "Samsung Galaxy S24 Ultra",
        "chipset": "Snapdragon 8 Gen 3 (SM8650)",
        "tier": "Flagship Mobile (Next-Gen)",
        "hexagon": "v75",
        "slug": "S24Ultra_8Gen3"
    },
    {
        "id": "jp44kq18p",
        "name": "Samsung Galaxy S25 Ultra",
        "chipset": "Snapdragon 8 Elite (SM8750)",
        "tier": "Ultra-Flagship Mobile (Cutting-Edge)",
        "hexagon": "v79",
        "slug": "S25Ultra_8Elite"
    },
    {
        "id": "j57n0z4vp",
        "name": "Snapdragon X Elite CRD",
        "chipset": "Snapdragon X Elite (SC8380XP)",
        "tier": "Edge Compute / Industrial PC / Copilot+",
        "hexagon": "v73",
        "slug": "XElite_Compute"
    },
    {
        "id": "jpxrnv43p",
        "name": "QCS8550 (Proxy)",
        "chipset": "Qualcomm QCS8550 Industrial IoT",
        "tier": "Industrial IoT & Smart Headset Gateway",
        "hexagon": "v73",
        "slug": "QCS8550_Industrial"
    },
    {
        "id": "jgnql2nkg",
        "name": "Dragonwing RB3 Gen 2 Vision Kit",
        "chipset": "Qualcomm QCS6490 Embedded Robotics",
        "tier": "Embedded Robotics & Factory Sensor",
        "hexagon": "v68",
        "slug": "RB3Gen2_Robotics"
    }
]

print("=" * 80)
print("  QUALCOMM MULTI-DEVICE BENCHMARK PIPELINE — DUOVOICE")
print("  Targeting: Snapdragon 8 Gen 3, 8 Elite, X Elite & Industrial IoT")
print("=" * 80)

# 1. Wait for all compile jobs to complete
print("\n[Step 1] Verifying and waiting for Compilation Jobs...")
compiled_models = {}

for dev_info in COMPILE_JOBS:
    job_id = dev_info["id"]
    job = hub.get_job(job_id)
    print(f"Checking {dev_info['name']} ({job_id})...")
    while not job.get_status().finished:
        print(f"  Still compiling {dev_info['name']}... status={job.get_status().code}")
        time.sleep(5)
        job = hub.get_job(job_id)

    if job.get_status().success:
        print(f"  ✓ Compilation SUCCESS: {dev_info['name']} -> {job.url}")
        compiled_models[dev_info["slug"]] = {
            "dev_info": dev_info,
            "compile_job": job,
            "target_model": job.get_target_model(),
            "device": job.device
        }
    else:
        print(f"  ✗ Compilation FAILED for {dev_info['name']}: {job.get_status().message}")

# 2. Submit Profile and Inference Jobs
print("\n[Step 2] Submitting Physical Hardware Profile & Inference Jobs...")
active_profile_jobs = {}
active_inference_jobs = {}

test_inputs = {
    "audio_spectrogram": [np.random.randn(1, 80, 100).astype(np.float32)]
}

for slug, data in compiled_models.items():
    dev_info = data["dev_info"]
    target_model = data["target_model"]
    device = data["device"]
    
    # Profile Job
    p_name = f"DuoVoice_{dev_info['slug']}_Physical_Profile"
    print(f"\nSubmitting Profile Job on physical {device.name}...")
    p_job = hub.submit_profile_job(
        model=target_model,
        device=device,
        name=p_name
    )
    print(f"  Profile Job ID:  {p_job.job_id}")
    print(f"  Profile Job URL: {p_job.url}")
    active_profile_jobs[slug] = p_job

    # Inference Job
    i_name = f"DuoVoice_{dev_info['slug']}_Physical_Inference"
    print(f"Submitting Inference Job on physical {device.name}...")
    i_job = hub.submit_inference_job(
        model=target_model,
        device=device,
        inputs=test_inputs,
        name=i_name
    )
    print(f"  Inference Job ID:  {i_job.job_id}")
    print(f"  Inference Job URL: {i_job.url}")
    active_inference_jobs[slug] = i_job

# 3. Wait for Profile & Inference Jobs
print("\n[Step 3] Waiting for Physical Hardware Execution on Qualcomm Device Cloud...")
results_summary = []

for slug, p_job in active_profile_jobs.items():
    dev_info = compiled_models[slug]["dev_info"]
    print(f"\nWaiting for {dev_info['name']} Profile Job ({p_job.job_id})...")
    p_job.wait()
    
    i_job = active_inference_jobs[slug]
    print(f"Waiting for {dev_info['name']} Inference Job ({i_job.job_id})...")
    i_job.wait()

    if p_job.get_status().success:
        profile_data = p_job.download_profile()
        exec_sum = profile_data.get('execution_summary', {})
        est_lat_us = exec_sum.get('estimated_inference_time', 0)
        peak_mem_bytes = exec_sum.get('estimated_inference_peak_memory', 0)
        peak_mem_mb = peak_mem_bytes / (1024 * 1024)
        
        # Check NPU layers
        layers = profile_data.get('execution_detail', [])
        npu_layers = [l for l in layers if l.get('compute_unit') == 'NPU']
        npu_ratio = (len(npu_layers) / len(layers) * 100) if layers else 100.0

        print(f"  ✓ {dev_info['name']} Results:")
        print(f"    - Estimated Latency: {est_lat_us} µs ({est_lat_us / 1000.0:.3f} ms)")
        print(f"    - Peak Memory:      {peak_mem_mb:.2f} MB")
        print(f"    - NPU Layers:        {len(npu_layers)}/{len(layers)} ({npu_ratio:.1f}%)")

        results_summary.append({
            "device_name": dev_info["name"],
            "chipset": dev_info["chipset"],
            "tier": dev_info["tier"],
            "hexagon": dev_info["hexagon"],
            "latency_us": est_lat_us,
            "latency_ms": round(est_lat_us / 1000.0, 3),
            "peak_mem_mb": round(peak_mem_mb, 2),
            "npu_ratio": round(npu_ratio, 1),
            "compile_job_url": compiled_models[slug]["compile_job"].url,
            "profile_job_url": p_job.url,
            "inference_job_url": i_job.url,
            "inference_status": i_job.get_status().code
        })
    else:
        print(f"  ✗ Profile Job FAILED on {dev_info['name']}: {p_job.get_status().message}")

# Save JSON results
out_json = BENCHMARK_DIR / "QUALCOMM_MULTI_DEVICE_EVIDENCE.json"
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(results_summary, f, indent=2)

print(f"\n[✓] Results successfully exported to {out_json}")
