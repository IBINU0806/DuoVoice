# Kết quả kiểm tra · 26/11/2026 (OVAC Eval Mode CLI)

Kiểm tra trên Windows 11 Home Single Language 26H2 (`Build 26300.9974`, x64), CPython `3.12.8`.

| Kiểm tra | Kết quả |
| --- | --- |
| Repo làm việc (`DuoVoice`): `myenv\Scripts\python.exe test_system.py` | 239 test trong 76,925 s; 0 lỗi; 1 bỏ qua |
| Repo nộp: `myenv\Scripts\python.exe test_system.py` | 213 test trong 63,189 s; 0 lỗi; 1 bỏ qua |
| Eval CLI: `pytest tests/test_eval_cli.py -v` | 3 passed trong 4,73 s (`eval_cli_tests.log`) |
| Checksum bằng chứng lịch sử (`evidence/20261108/checksums.sha256`) | 441 tệp khớp SHA-256; 0 lỗi |
| Tự kiểm thử OVAC CLI (`evidence/eval_20261126/`) | 360/360 `ok` (`180 vi2zh` + `180 zh2vi`), `elapsed_s=1561.27`, `checksums.txt` khớp 367/367 tệp |
| Toàn vẹn payload và dependency offline (`tools/verify_package.py`) | Đã cập nhật `BUILD_INFO.json` & `PACKAGE_MANIFEST.json` và chạy kiểm tra trước khi push (`PASS`) |

Mỗi suite `test_system.py` chỉ bỏ qua 1 test (`socket.sendmsg` không hỗ trợ trên Windows); 12 test GUI Tcl/Tk đã chạy và đạt. Các log kiểm tra được lưu trong [packaging validation 26/11](../evidence/packaging_validation_20261126/).

Mã nguồn suy luận, model và trọng số bản `finish-v1` không thay đổi. Gói chưa chạy lại lượt `360` câu trên một máy Windows độc lập thứ hai tắt toàn bộ card mạng và chưa có người biết song ngữ nghe đối soát toàn bộ WAV đầu ra; mẫu `vi2zh_VM_1475` vẫn giữ nguyên hiện tượng lặp từ NLLB để khớp bản demo.
