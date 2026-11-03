"""Auto-detects newly connected QDC device, creates duovoice directory,
and automatically pushes the required models if missing.
"""
from pathlib import Path
import subprocess
import sys
import time

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

DUOVOICE_DIR = Path(__file__).resolve().parent
ADB_PATH = DUOVOICE_DIR / "adb.exe"
MODEL_PATH = DUOVOICE_DIR / "models" / "deployment" / "phowhisper_small_encoder_fp32.onnx"
TARGET_DIR = "/data/local/tmp/duovoice"
TARGET_FILE = f"{TARGET_DIR}/{MODEL_PATH.name}"


def run_adb(args: list[str]) -> subprocess.CompletedProcess:
    cmd = [str(ADB_PATH) if ADB_PATH.exists() else "adb"] + args
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def check_and_push_model():
    print("=" * 65)
    print("  DUOVOICE — AUTO-PREPARE QUALCOMM DEVICE (QDC)")
    print("=" * 65)

    # 1. Wait for ADB device
    print("[1/3] Đang tìm kiếm bo mạch Snapdragon qua ADB...")
    res = run_adb(["devices"])
    lines = [l.strip() for l in res.stdout.splitlines() if l.strip() and not l.startswith("List")]

    if not lines:
        print("[!] Chưa thấy thiết bị. Đang thử reset adb server...")
        run_adb(["kill-server"])
        time.sleep(1)
        res = run_adb(["devices"])
        lines = [l.strip() for l in res.stdout.splitlines() if l.strip() and not l.startswith("List")]

    if not lines:
        print("\n[LỖI] Không tìm thấy thiết bị ADB!")
        print("  -> Vui lòng đảm bảo cửa sổ SSH Tunnel đang chạy.")
        return False

    dev_id = lines[0].split()[0]
    print(f"  ✓ Đã kết nối bo mạch vật lý: {dev_id}")

    # Check SoC
    soc = run_adb(["shell", "getprop", "ro.soc.model"]).stdout.strip()
    platform = run_adb(["shell", "getprop", "ro.board.platform"]).stdout.strip()
    print(f"  ✓ Phần cứng: {soc} ({platform})")

    # 2. Check if model already exists on device
    print("\n[2/3] Kiểm tra tệp mô hình trên bo mạch...")
    check = run_adb(["shell", f"ls -lh {TARGET_FILE}"])

    if "No such file" in check.stderr or "No such file" in check.stdout or not check.stdout.strip():
        print(f"  -> Phát hiện session mới! Chưa có {MODEL_PATH.name} trên thiết bị.")
        print(f"  -> Đang tự động tạo thư mục {TARGET_DIR}...")
        run_adb(["shell", f"mkdir -p {TARGET_DIR}"])

        print(f"  -> Đang tự động đẩy mô hình {MODEL_PATH.name} (336MB) sang bo mạch...")
        print("     (Quá trình này mất khoảng 40 - 60 giây, vui lòng đợi...)")

        t0 = time.time()
        push_res = run_adb(["push", str(MODEL_PATH), f"{TARGET_DIR}/"])
        if push_res.returncode == 0:
            elapsed = time.time() - t0
            print(f"  ✓ Đã nạp mô hình thành công lên bo mạch! (Thời gian: {elapsed:.1f}s)")
        else:
            print(f"  ✗ Lỗi khi nạp mô hình: {push_res.stderr.strip()}")
            return False
    else:
        print(f"  ✓ Mô hình đã có sẵn trên bo mạch: {check.stdout.strip()}")

    # 3. Verify final directory
    print("\n[3/3] Xác thực trạng thái cuối cùng:")
    final_ls = run_adb(["shell", f"ls -lh {TARGET_DIR}"]).stdout.strip()
    print(f"  {final_ls}")

    print("\n" + "=" * 65)
    print("  ✓ BO MẠCH ĐÃ SẴN SÀNG 100%! BẠN CÓ THỂ VÀO ADB SHELL.")
    print("=" * 65)
    return True


if __name__ == "__main__":
    success = check_and_push_model()
    sys.exit(0 if success else 1)
