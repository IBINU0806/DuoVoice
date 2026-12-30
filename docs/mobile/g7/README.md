# G7 · Chuẩn bị beta kín

Chưa tuyển người, mời qua TestFlight, mở đợt Google Play hay nhận đánh giá thực tế. Dùng [kịch bản thử](PILOT.md) sau khi xác nhận thiết bị và xử lý các lỗi quan trọng của G6. Không dùng bản debug để phát hành rộng rãi.

## Chấm phiên đầu

Tạo bảng trống bằng lệnh đầu. Sau khi thu thập kết quả hợp lệ, chạy lệnh cuối để chấm. Tệp nằm ngoài Git.

~~~powershell
python -B tools/mobile_eval/beta.py init .local/g7/beta.csv
python -B tools/mobile_eval/beta.py self-test
python -B tools/mobile_eval/beta.py score .local/g7/beta.csv
~~~

Mỗi người dùng một mã U01–U30, một dòng, một cặp chính như vi-en. Không ghi tên, địa chỉ, nội dung trao đổi, file giọng hoặc email. Dùng android hoặc ios cho nền tảng. Chọn quiet, shop hoặc site cho môi trường. Không thực hiện trong khu vực vận hành. Đánh dấu bilingual_reviewer=yes nếu người đó có thể đánh giá độc lập cả hai chiều, còn lại ghi no.

Ghi đúng 10 kết quả nhiệm vụ cho mỗi người. Phân loại từng mục vào tasks_met (độc lập), tasks_assisted (cần trợ giúp), tasks_failed (không hoàn thành) hoặc tasks_missing (chưa quan sát).

1. Chọn tiếng của mình và tiếng còn lại.
2. Chuẩn bị cặp và kiểm tra âm thanh.
3. Ngắt Internet sau khi tải.
4. Đọc hoặc nhập câu đầu tiên và kiểm tra câu gốc.
5. Đổi chiều, luân phiên đủ 10 lượt hội thoại.
6. Hủy một lượt và thử lại.
7. Sửa một câu gốc có số bị nhầm.
8. Nhận ra cảnh báo sai số trên tình huống thử do điều phối viên chuẩn bị.
9. Nghe chậm rồi dừng phát.
10. Thoát phiên và kiểm tra trạng thái lịch sử.

Ghi số lượt hội thoại vào turns, lỗi trọng yếu chưa giải quyết vào critical_open (yes hoặc no). Chọn issue_category từ none, translation, speech, delivery, connectivity, usability, privacy hoặc other. Nếu cần điều tra, ghi riêng mã phiên bản, bước tái hiện với nội dung giả, điều mong đợi và điều quan sát. Không đính kèm dữ liệu người dùng.

## Điều kiện xem xét

Đủ 20–30 người, cả hai nền tảng, ba môi trường và ít nhất hai người đánh giá cho từng cặp trong sáu cặp. Tối thiểu 80% tổng số người phải tự hoàn thành cả 10 nhiệm vụ. Thiếu lượt, thiếu nhiệm vụ, thiếu người đánh giá hoặc có lỗi trọng yếu đang mở đều chặn kết luận. Trường hợp 16/20 người tự hoàn thành và 4 người cần trợ giúp đạt 80%. Đây là kiểm thử công cụ bằng dữ liệu trong bộ nhớ.

Mỗi tuần rà theo nhóm lỗi, ngôn ngữ, thiết bị và công đoạn. Ưu tiên rò rỉ nội dung, mic không dừng, sai số và sai chiều. Thử lại mẫu gây lỗi và một mẫu độc lập trước khi đóng. Không tự động gửi báo cáo ra ngoài. Việc đạt ngưỡng này chưa đủ để phát hành.
