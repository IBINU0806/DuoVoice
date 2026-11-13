# Kết quả phân tích lại profile DSP

Nguồn: native_20261112_165920 trên box. File native_summary.json và mọi tensor/profile gốc được giữ nguyên. native_summary_reanalyzed.json dùng parser nhận cả cycles và us, đồng thời từ chối xác nhận DSP nếu có dòng layer không đọc được, runtime CPU/khác, hoặc đơn vị chưa hỗ trợ. Tổng inference vẫn dùng microsecond từ SDK, không đổi cycles thành thời gian.

| Component | Graph thực thi | Layer DSP | Total inference SDK trung bình | Parity INT8 so với reference |
|---|---|---:|---:|---|
| Piper VI vocoder segment | Thành công | 162 | 45.400 ms | Đạt screen RMSE tương đối <= 0.25; hai output ~0.115 và ~0.100 |
| ASR encoder | Thành công | 425 | 252.254 ms | Không đạt; hai output ~0.820 và ~0.819, ngưỡng giữ nguyên 0.25 |

Đây là profile component, không phải toàn bộ ASR/TTS hay toàn ứng dụng chạy NPU. Graph inference thành công không thay được kiểm tra số học/chất lượng. Không cộng thời gian graph vào response time toàn app, không nới ngưỡng để làm ASR thành pass. Cần điều tra sai số ASR trước khi tích hợp DSP encoder vào pipeline đang dùng.

Mỗi profile có SHA-256 trong JSON; phiên bản parser đi kèm để đối chiếu. Các file profile_00 và profile_01 không được tự coi là hai lần benchmark độc lập; số liệu tổng là thống kê averaged do SNPE cung cấp cho lần chạy với hai evaluation tensor.
