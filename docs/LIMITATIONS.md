# Phạm vi và giới hạn

## Ứng dụng PC

DuoVoice chạy local trên Windows x64/Python 3.12 với CPU, hỗ trợ dịch Việt ⇄ Trung theo từng lượt nói và phát giọng bằng Piper. ASR chờ kết thúc lượt nói. Chưa xác minh hội thoại âm học full-duplex, hai người nói đồng thời hoặc hiệu quả AEC trong môi trường thực. Voice cloning chưa được triển khai.

## Các phiên đo

- **PC corpus, 08/11/2026:** một phiên có 360 input steady-state, 349 thành công, 11 lỗi và 4 warm-up. Timing được tính trên 381 segment hợp lệ trong 392 segment. Điểm chất lượng là đánh giá AI trên văn bản theo rubric nội bộ; chưa có đánh giá nghe hoặc hội đồng song ngữ.
- **AIBox, 12/11/2026:** ba phiên có 24/24, 23/24 và 22/24 input thành công, bao gồm warm-up. Pipeline chạy CPU, tắt playback trong benchmark. Profile DSP thành phần được báo cáo riêng; ASR không qua kiểm tra tương đương số học. Các kết quả này chưa chứng minh toàn bộ ứng dụng E2E trên NPU Snapdragon.
- **PC microphone, 13/11/2026:** 104 record được xuất, gồm 51 Việt → Trung và 53 Trung → Việt. Năm record có TTS cache. Log không xác định tổng số lượt thử hoặc độ chính xác dịch. Timing playback là ước lượng phần mềm, chưa phải phép đo âm học.

Video PC dài 33:04,81, hiển thị thao tác tắt Wi-Fi ở khoảng 00:06 trước khi mở ứng dụng. Không có log giám sát liên tục mọi giao diện mạng trong video. Cửa sổ hội thoại khoảng 31:46,8 bao gồm nghỉ, xử lý và playback; thời lượng này không tương đương 31 phút nói liên tục. Các nhận xét lịch sử được giữ nguyên trong thư mục evidence tương ứng.

## Đóng gói và kiểm tra

- Kiểm tra hồi quy và toàn vẹn gói không thay thế thử nghiệm microphone/loa hoặc phép đo model mới.
- Chưa thực hiện cài đặt offline trên một máy tính sạch thứ hai trong lần rà soát này.
- NLLB được vận chuyển bằng ba phần Git LFS và ghép cục bộ; binary hoàn chỉnh bị Git ignore.
- Model, dataset và thư viện bên thứ ba có điều khoản sử dụng riêng trong [Third-party notices](THIRD_PARTY_NOTICES.md).

Xem [danh mục bằng chứng](../evidence/README.md) và [kết quả kiểm tra](TEST_REPORT_2026_11_14.md).
