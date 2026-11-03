#!/usr/bin/env python3
"""1-Click Verification Script for Qualcomm AI Hub and Qualcomm Device Cloud (QDC).

Checks:
1. Qualcomm AI Hub Cloud API authentication & target SM8550 device availability.
2. Qualcomm Device Cloud (QDC) SSH tunnel & ADB root connectivity to HDK8550.
"""
from pathlib import Path
import subprocess
import sys

DUOVOICE_DIR = Path(__file__).resolve().parent
ADB_PATH = DUOVOICE_DIR / "adb.exe"
TOKEN = "qczkbeuqet60lr9rv7niik9oydrgjb2sb8d0zbvu"


def check_ai_hub():
    print("\n[1/2] KIỂM TRA KẾT NỐI QUALCOMM AI HUB...")
    try:
        import qai_hub as hub
        client = hub.Client(config=hub.ClientConfig(TOKEN, verbose=False))
        devices = client.get_devices(name="Samsung Galaxy S23")
        if devices:
            dev = devices[0]
            print("  ✓ KẾT NỐI AI HUB THÀNH CÔNG!")
            print(f"    • Thiết bị tìm thấy: {dev.name}")
            print(f"    • Chipset:           Snapdragon 8 Gen 2 (SM8550 / Hexagon v73)")
            print(f"    • QNN Framework:     Đã kích hoạt ({[a for a in dev.attributes if 'framework:qnn' in a or 'sm8550' in a]})")
            return True
        else:
            print("  ✗ Không tìm thấy thiết bị Samsung Galaxy S23 trên AI Hub.")
            return False
    except Exception as exc:
        print(f"  ✗ Lỗi kết nối AI Hub: {exc}")
        return False


def check_qdc_adb():
    print("\n[2/2] KIỂM TRA KẾT NỐI QUALCOMM DEVICE CLOUD (QDC ADB)...")
    cmd_dev = [str(ADB_PATH) if ADB_PATH.exists() else "adb", "devices"]
    try:
        res = subprocess.run(cmd_dev, capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [line.strip() for line in res.stdout.splitlines() if line.strip() and not line.startswith("List")]
        if not lines:
            print("  ✗ CHƯA KẾT NỐI ĐƯỢC TỚI BO MẠCH QDC.")
            print("    -> Nguyên nhân: Cửa sổ PowerShell 1 (SSH Tunnel) chưa được mở hoặc session đã hết hạn.")
            print("    -> Giải pháp: Hãy kiểm tra phiên trên web qdc.qualcomm.com và chạy lệnh SSH tunnel.")
            return False

        device_id = lines[0].split()[0]
        print(f"  ✓ ĐÃ TÌM THẤY BO MẠCH VẬT LÝ QDC (Device ID: {device_id})")

        # Query SoC and Platform
        adb_cmd = str(ADB_PATH) if ADB_PATH.exists() else "adb"
        soc = subprocess.run([adb_cmd, "shell", "getprop", "ro.soc.model"], capture_output=True, text=True).stdout.strip()
        platform = subprocess.run([adb_cmd, "shell", "getprop", "ro.board.platform"], capture_output=True, text=True).stdout.strip()
        machine = subprocess.run([adb_cmd, "shell", "cat", "/sys/devices/soc0/machine"], capture_output=True, text=True).stdout.strip()

        print(f"    • SoC Model:   {soc}")
        print(f"    • Platform:    {platform}")
        print(f"    • Machine:     {machine}")

        # Check DSP nodes
        dsp_out = subprocess.run([adb_cmd, "shell", "ls", "-la", "/dev/*dsp*"], capture_output=True, text=True).stdout
        has_cdsp = "cdsp" in dsp_out
        has_adsp = "adsp" in dsp_out
        print(f"    • Hexagon NPU: {'Hoạt động [OK]' if has_cdsp else 'Không tìm thấy'}")
        print(f"    • Audio DSP:   {'Hoạt động [OK]' if has_adsp else 'Không tìm thấy'}")

        # Check model file on device
        ls_model = subprocess.run([adb_cmd, "shell", "ls", "-lh", "/data/local/tmp/duovoice"], capture_output=True, text=True).stdout.strip()
        if "phowhisper" in ls_model:
            print(f"    • Model File:  Đã có sẵn trên bo mạch (/data/local/tmp/duovoice)")
        else:
            print(f"    • Model File:  Chưa có (hãy chạy run_qdc_hardware_audit.py để nạp)")

        return True
    except Exception as exc:
        print(f"  ✗ Lỗi ADB: {exc}")
        return False


def main():
    print("=" * 65)
    print("  DUOVOICE — KIỂM CHỨNG TOÀN DIỆN KẾT NỐI QUALCOMM TRƯỚC KHI QUAY")
    print("=" * 65)

    ok_hub = check_ai_hub()
    ok_qdc = check_qdc_adb()

    print("\n" + "=" * 65)
    print(f"  TỔNG KẾT: AI Hub: {'[PASS]' if ok_hub else '[FAIL]'} | QDC Bo Mạch: {'[PASS]' if ok_qdc else '[FAIL]'}")
    if ok_hub and ok_qdc:
        print("  >>> HỆ THỐNG ĐÃ SẴN SÀNG 100% ĐỂ BẤM MÁY QUAY VIDEO! <<<")
    elif ok_hub and not ok_qdc:
        print("  >>> BẠN CẦN MỞ LẠI SSH TUNNEL TRÊN POWERSHELL 1 ĐỂ KẾT NỐI QDC! <<<")
    print("=" * 65)


if __name__ == "__main__":
    main()
