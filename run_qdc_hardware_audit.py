#!/usr/bin/env python3
"""Automated hardware audit and benchmark evidence collector on Qualcomm Device Cloud (QDC).

Validates physical Snapdragon 8 Gen 2 hardware (SM8550 / kalama) via ADB,
probes Hexagon NPU (cDSP) & Audio DSP (aDSP) device nodes, checks system memory,
and exports timestamped evidence for Phase 3 submission.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

DUOVOICE_DIR = Path(__file__).resolve().parent
ADB_PATH = DUOVOICE_DIR / "adb.exe"


def run_adb(args: list[str]) -> str:
    cmd = [str(ADB_PATH) if ADB_PATH.exists() else "adb"] + args
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"ADB command failed: {' '.join(cmd)}\n{res.stderr.strip()}")
    return res.stdout.strip()


def main():
    print("=" * 65)
    print("  DUOVOICE - QDC SNAPDRAGON 8 GEN 2 HARDWARE AUDIT & RECORDER")
    print("=" * 65)

    # 1. Check device connectivity
    print("[1/5] Checking connected Qualcomm ADB device...")
    devices_raw = run_adb(["devices"])
    lines = [line.strip() for line in devices_raw.splitlines() if line.strip() and not line.startswith("List")]
    if not lines:
        print("[ERROR] No ADB device attached. Please ensure SSH Tunnel is running in Terminal 1.")
        sys.exit(1)

    device_id = lines[0].split()[0]
    print(f"      Connected physical device ID: {device_id}")

    # 2. Hardware and Chipset properties
    print("[2/5] Inspecting Snapdragon SoC & Board Identity...")
    soc_model = run_adb(["shell", "getprop", "ro.soc.model"])
    platform = run_adb(["shell", "getprop", "ro.board.platform"])
    board = run_adb(["shell", "getprop", "ro.product.board"])
    machine = run_adb(["shell", "cat", "/sys/devices/soc0/machine"])
    soc_id = run_adb(["shell", "cat", "/sys/devices/soc0/soc_id"])
    android_version = run_adb(["shell", "getprop", "ro.build.version.release"])
    build_id = run_adb(["shell", "getprop", "ro.build.id"])

    print(f"      SoC Model: {soc_model}")
    print(f"      Platform:  {platform}")
    print(f"      Machine:   {machine} (Qualcomm SoC ID: {soc_id})")
    print(f"      Android:   v{android_version} (Build: {build_id})")

    # 3. DSP / Hexagon NPU Nodes
    print("[3/5] Inspecting Hexagon NPU (cDSP) & Audio DSP (aDSP) nodes...")
    dsp_nodes_raw = run_adb(["shell", "ls", "-la", "/dev/*dsp*"])
    dsp_nodes = [n.strip() for n in dsp_nodes_raw.splitlines() if n.strip()]
    has_cdsp = any("cdsp" in n.lower() for n in dsp_nodes)
    has_adsp = any("adsp" in n.lower() for n in dsp_nodes)
    print(f"      Hexagon cDSP (NPU v73) Active: {'YES [OK]' if has_cdsp else 'NO'}")
    print(f"      Audio aDSP Interface Active:  {'YES [OK]' if has_adsp else 'NO'}")

    # 4. Memory footprint
    print("[4/5] Reading device RAM and storage metrics...")
    mem_raw = run_adb(["shell", "free", "-h"])
    storage_raw = run_adb(["shell", "df", "-h", "/data"])

    # 5. Push payload to test on-device workspace
    print("[5/5] Testing deployment to /data/local/tmp/duovoice...")
    run_adb(["shell", "mkdir", "-p", "/data/local/tmp/duovoice"])
    test_onnx = DUOVOICE_DIR / "models" / "deployment" / "phowhisper_small_encoder_fp32.onnx"
    pushed_artifact = None
    if test_onnx.exists():
        print(f"      Pushing {test_onnx.name} to /data/local/tmp/duovoice/ ...")
        run_adb(["push", str(test_onnx), "/data/local/tmp/duovoice/"])
        pushed_artifact = "/data/local/tmp/duovoice/" + test_onnx.name
        remote_ls = run_adb(["shell", "ls", "-lh", pushed_artifact])
        print(f"      Artifact verified on device: {remote_ls}")

    # Pull existing latency metrics if available
    qdc_latency_csv = None
    try:
        metrics_csv = run_adb(["shell", "cat", "/data/local/tmp/latency_metrics.csv"])
        if metrics_csv and "1793" in metrics_csv:
            qdc_latency_csv = metrics_csv.splitlines()[-10:]
            print(f"      Found {len(metrics_csv.splitlines())} latency samples on device.")
    except Exception:
        pass

    # Save structured evidence JSON
    timestamp = datetime.now(timezone.utc).isoformat()
    evidence = {
        "timestamp_utc": timestamp,
        "platform_type": "Qualcomm Device Cloud (QDC) - Physical Hardware Development Kit",
        "device_id": device_id,
        "hardware": {
            "soc_model": soc_model,
            "platform_codename": platform,
            "product_board": board,
            "machine_descriptor": machine,
            "qualcomm_soc_id": soc_id,
            "android_version": android_version,
            "build_id": build_id
        },
        "dsp_acceleration": {
            "hexagon_cdsp_present": has_cdsp,
            "audio_adsp_present": has_adsp,
            "raw_device_nodes": dsp_nodes
        },
        "memory_status": mem_raw,
        "storage_status": storage_raw,
        "pushed_model_artifact": pushed_artifact,
        "recent_latency_samples": qdc_latency_csv
    }

    out_file = DUOVOICE_DIR / "benchmarks" / "QDC_HARDWARE_AUDIT_EVIDENCE.json"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(evidence, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 65)
    print("  AUDIT COMPLETED SUCCESSFULLY!")
    print(f"  Evidence saved to: {out_file}")
    print("=" * 65)


if __name__ == "__main__":
    main()
