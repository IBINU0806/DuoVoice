# Công cụ đo cho build hiện tại

Đọc [hướng dẫn chạy tuần tự lấy 5 log](../docs/EVIDENCE_RUNBOOK_VI.md).
Bộ bằng chứng [08/11/2026](../evidence/README.md) ghi một phiên corpus có lỗi,
đánh giá AI trên văn bản và 7 lượt microphone xác minh UX một phần. Các kết quả
build cũ đã được dọn khỏi source; không gộp chúng vào phép đo hiện tại.

| Script | Chức năng |
|---|---|
| `evidence_suite.py` | `prepare`, `run`, `quality`, `export`: đóng băng dataset, chạy các session độc lập và xuất 5 JSON chính |
| `run_response_time_benchmark.py` | Replay WAV theo thời gian thực qua pipeline thật, trace công đoạn, output text/WAV riêng từng segment, warm-up tách riêng |
| `analyze_response_time.py` | Phân tích timing ghi được: n, mean/median/P95 nearest-rank theo phiên/chiều, missing/failed |
| `measure_run.py` | Wrapper stdout/stderr, sampled process-tree RSS, optional NVIDIA VRAM và Python socket guard |
| `record_model_sizes.py` | File bytes, mtime/SHA-256, weights/resources và installation riêng; không nạp model |
| `record_device_ux.py` | Ghi timestamp quan sát thao tác/gián đoạn/phục hồi, completed/aborted/incomplete và duration thực |
| `run_pipeline_replay.py`, `analyze_replay.py` | Diagnostic replay theo chiều thủ công và lexical ASR diagnostics |
| `run_audio_e2e_benchmark.py` | Diagnostic complete-file component inference; bỏ qua capture endpoint, không phải latency người dùng |

Lưu kết quả mới trong `.system_generated/evidence_<timestamp>/`, không ghi vào
source benchmark. Không sửa raw log để làm đẹp kết quả. 5 file chính giữ liên kết
đến log gốc; gửi cả suite để kiểm chứng.

Quality dùng input/output thật và bảng reviewer, không suy ra accuracy/clarity/
naturalness bằng heuristic giống từ. Chưa chấm thì score null. Replay không chứng
minh mic thật; driver onset không phải acoustic onset; memory lấy mẫu có thể bỏ
lỡ peak ngắn. Qualcomm profiling là phép đo component riêng, ngoài suite PC này.
