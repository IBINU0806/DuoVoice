# Phạm vi xác minh

- Demo PC: Windows x64/Python 3.12, model local, dịch Việt ↔ Trung, phát bằng Piper.
- Benchmark chính: 360 file đầu vào ngày 31/10, 387 đoạn sinh và bắt đầu phát;
  có guard mạng Python nhưng chưa xác nhận ngắt Wi-Fi vật lý.
- Qualcomm: encoder/vocoder riêng lẻ trên AI Hub, decoder diagnostic trên CPU máy tính;
  chưa có application E2E trên Snapdragon. Giữ cả cấu hình không đạt gate số học.
- Chưa xác nhận acoustic full-duplex, AEC trong môi trường thực, hai người nói đồng thời,
  chất lượng dịch ngữ nghĩa hay video hội thoại liên tục 30 phút.
- `passed=true` của replay là chạy không ghi nhận lỗi runtime; không có nghĩa mọi câu dịch đúng.
- WER/CER, character similarity và exact match là chỉ số lexical. Cảnh báo lệch reference
  của dataset được giữ nguyên và cần người song ngữ kiểm tra.
- NLLB được chia ba part vận chuyển; model hoàn chỉnh chỉ ghép cục bộ và bị Git ignore.
- Model bên thứ ba có giấy phép riêng, xem `THIRD_PARTY_NOTICES.md`.

Xem [evidence index](../evidence/README.md) và [kết quả kiểm tra gói](TEST_REPORT.md).
