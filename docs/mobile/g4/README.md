# G4 · Bốn ngôn ngữ 0.5.0

Ngày 30/12/2026. Mở **Chuẩn bị ngoại tuyến** để chọn riêng cặp cần dùng. Một cặp có hai chiều. Khi đổi cặp trong lúc dịch, app bỏ lượt đang chờ để tránh đọc bản cũ. Nếu xóa gói, kiểm tra lại tất cả cặp phụ thuộc. Bộ quy tắc cảnh báo bổ sung mã hàng, đơn vị đo và tiền tệ. Cụm tiếng Hàn 동안 chỉ thời lượng đã được tách khỏi từ phủ định 안.

## P21–P25 · Kết quả

Đo trực tiếp trong WebView của APK trên Android 15 giả lập khi tắt cả dữ liệu di động và Wi-Fi. UiProbe dùng 600 dòng test600, so với 720 lượt chọn câu mẫu trong bài web. Không cộng hai con số này thành số câu độc lập.

| Nguồn | Sang Việt | Sang Anh | Sang Hàn | Sang Trung |
| --- | ---: | ---: | ---: | ---: |
| Việt | — | 12 | 9 | 7 |
| Anh | 8 | — | 7 | 5 |
| Hàn | 14 | 15 | — | 14 |
| Trung | 3 | 12 | 3 | — |

Mỗi ô là **số cảnh báo trên 50 lượt**, không phải điểm lỗi dịch. Cả 600 lượt có đầu ra văn bản, 109 lượt yêu cầu đối chiếu. Phép thử xác nhận giao diện có chữ và đếm cảnh báo, không chấm nghĩa hoặc độ rõ giọng. Đã thử riêng Hàn ⇄ Trung 2/2 trên máy ảo. [Các mẫu hồi quy](CASES.md) kiểm tra thêm 144 biến thể đổi số. Không dùng các câu đã xem để đánh giá độc lập.

## Sáu chiều không qua giao diện tiếng Anh

Mỗi ví dụ lấy từ bản dịch thô G1 với đầu vào chữ, không có bước nhận giọng. Nhận xét phục vụ sàng lọc nội bộ, cần người biết cả hai tiếng xác minh.

| Chiều | ID | Diễn giải cần kiểm tra |
| --- | --- | --- |
| vi → ko | TEST-21-1 | Câu hỏi về đơn hàng bị rút thành câu hỏi số thùng, mất 3 |
| vi → zh | TEST-01-1 | 3 thành chữ 三, chữ CA chưa diễn đạt rõ ca làm việc |
| ko → vi | TEST-01-3 | Ca 13 biến thành “bể hợp nhất” và mất số |
| ko → zh | TEST-01-3 | Mất số 13, xuất hiện cụm 综合坦克 |
| zh → vi | TEST-03-2 | Phân xưởng số 7 thành “hội thảo”, mất số |
| zh → ko | TEST-03-2 | Mất số 7 và có từ 워크샵 cần kiểm tra theo ngữ cảnh |

Bài `matrix.test.js` đã kiểm tra sáu cặp, đổi chiều khi có phản hồi trễ, thay đổi mã hàng và đơn vị trên cả hai định dạng cầu nối mô phỏng. Còn thiếu kết quả iOS thật, nhận và đọc giọng từng chiều trên thiết bị chuẩn, đánh giá người song ngữ và so sánh với PC dùng model tương đương. Chưa đạt điều kiện công bố hỗ trợ giọng nói đủ 24 tổ hợp.
