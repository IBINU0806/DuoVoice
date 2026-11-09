# Phạm vi xác minh

- Demo PC: Windows x64/Python 3.12, model local, dịch Việt ↔ Trung, phát bằng Piper.
- Benchmark hiện hành 08/11: một phiên có lỗi; 360 input steady-state, 349 thành công,
  11 lỗi và 4 warm-up. Timing trên 381 segment hợp lệ/392 tổng. Guard Python socket
  không chứng minh đã ngắt mạng vật lý. Không có application E2E trên Snapdragon.
- Chưa xác nhận acoustic full-duplex, AEC trong môi trường thực, hai người nói đồng thời,
  video hội thoại liên tục 30 phút. Chất lượng văn bản do AI chấm rubric nội bộ,
  chưa thay thế hội đồng song ngữ hoặc đánh giá nghe.
- 7 lượt microphone có callback playback; trải nghiệm nghe, ngắt/dừng/phục hồi và
  thời lượng hội thoại chưa xác nhận. Trạng thái UX là partial_verification.
- Không chuyển lexical similarity thành độ chính xác ngữ nghĩa. Giữ nguyên lỗi,
  prediction và reference; không loại mẫu lỗi để cải thiện số liệu.
- NLLB được chia ba part vận chuyển; model hoàn chỉnh chỉ ghép cục bộ và bị Git ignore.
- Model bên thứ ba có giấy phép riêng, xem `THIRD_PARTY_NOTICES.md`.

Xem [evidence index](../evidence/README.md) và [kiểm tra gói](TEST_REPORT_2026_11_09.md).
