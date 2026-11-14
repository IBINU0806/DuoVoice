# Kết quả kiểm tra · 14/11/2026

Kiểm tra trên Windows x64, CPython 3.12.8, sử dụng môi trường hiện có.

| Kiểm tra | Kết quả |
| --- | --- |
| Repo làm việc: `python test_system.py` | 239 test; 0 lỗi; 13 bỏ qua |
| Repo nộp: `python test_system.py` | 213 test; 0 lỗi; 13 bỏ qua |
| Xác thực Qualcomm bằng biến môi trường và cấu hình SDK | Test mới thất bại trước khi sửa, thành công sau khi sửa; không gọi dịch vụ thật |
| Word V3 | Copy nguyên byte; ZIP integrity hợp lệ |
| Toàn vẹn payload và dependency offline | PASS: 1.776 file inventory, 27 tài nguyên model, 103 file Python; pip check và hash-locked offline dry-run hợp lệ |

Mỗi suite bỏ qua 12 test GUI do Tcl/Tk không khả dụng trong môi trường kiểm tra và 1 test `socket.sendmsg` không hỗ trợ trên Windows. Log đầy đủ nằm trong [packaging validation](../evidence/packaging_validation_20261114/).

Source dùng chung được đối chiếu SHA-256; các launcher GUI/CLI và hướng dẫn đo riêng của gói được giữ lại. Model, cấu hình và bằng chứng đo gốc không đổi. Không chạy lại benchmark suy luận, thử microphone/loa thực tế hoặc cài mới trên máy tính sạch thứ hai trong lần rà soát này. Bản Word được đánh dấu hoàn thành theo bản V3 do nhóm cung cấp; kiểm tra này không thay thế quyết định chấp nhận của ban tổ chức.
