# Kiểm tra cuối dữ liệu campus ngày 12 tháng 11 năm 2026

**Đã thu và sao lưu được dữ liệu kiểm thử. Chưa thể xác nhận toàn bộ hồ sơ nộp bài đã hoàn thiện.** Video được loại khỏi phạm vi kiểm tra theo yêu cầu của bạn; tài liệu này không đưa ra kết luận video đạt hay không đạt.

Bản gốc vẫn giữ tại `campus_results_20261112_172823` gồm 284 file. Thư mục reviewed này gom bản kết quả đã đối chiếu và phiên âm thanh laptop kết thúc rõ ràng. Đây là bộ evidence, không chứa toàn bộ model/SDK để cài lại. Gói model/dependency gốc vẫn nằm tại `campus_8550_ready` và `campus_8550_ready_20261112`.

## Phần đã xác nhận

| Nội dung | Kết quả thực tế | Bằng chứng |
|---|---|---|
| Chạy ứng dụng trên AIBox | ASR, NLLB, Piper chạy CPU Linux ARM64; mic/loa của demo USB nằm ở laptop | runtime và bridge_context; raw input/output WAV |
| Benchmark | Đã chạy cả 3 phiên; 72 lượt gồm 12 warm-up và 60 lượt chính | results/evidence_20261112_155733/session_01 đến session_03 |
| Lượt xử lý thành công/lỗi | 69/72 thành công; 1 lỗi warm-up và 2 lỗi lượt chính | input_results.jsonl, all_session_failure_index.json; đây không phải % chính xác bản dịch |
| Thời gian phản hồi | 63 segment chính hợp lệ: mean 17.788 s, median 16.209 s, P95 29.903 s | 02_inference_response_time.json; mốc frame speech cuối đến waveform đầy đủ, không phải âm thanh tới tai |
| Model resources | 3,831,957,230 bytes, khoảng 3.83 GB; có tách weights/config/tokenizer | 03_model_size.json và sizes/file_sizes.jsonl |
| Peak RAM | RSS cây tiến trình lấy mẫu: 6,652,149,760 bytes, khoảng 6.20 GiB | 04_peak_memory.json và measurements; có thể đếm trùng shared pages/bỏ lỡ đỉnh ngắn |
| VRAM | Không đo được; giữ null | Không tự ghi thành 0 |
| Demo USB hoàn tất thao tác lưu | Phiên 172130 có status finished, operator finish; 5 lượt dịch/phát hoàn tất theo log: 3 VI→ZH, 2 ZH→VI | completed_laptop_audio/laptop; đây không phải chứng nhận chất lượng lời dịch |
| Thời lượng phiên USB đó | 323.453 s, khoảng 5 phút 23 giây | session.json; log này không chứng minh hội thoại khoảng 30 phút |
| DSP Piper vocoder | Graph chạy; 162 layer DSP, parity screen đạt | results/native_20261112_165920_reanalysis; chỉ component |
| DSP ASR encoder | Graph chạy; 425 layer DSP, parity screen không đạt: relative RMSE khoảng 0.82 > 0.25 | Giữ nguyên lỗi; chưa dùng graph này thay ASR của pipeline CPU |

Đếm input và segment là hai đơn vị khác nhau: một input có thể tách nhiều segment. Các lượt có status ok là thực thi thành công, không mặc nhiên có nghĩa transcript/bản dịch đúng. Model có lỗi nhận ngôn ngữ và sai thuật ngữ đã được giữ trong log.

## Đối chiếu tính toàn vẹn

Checksum tổng của bộ benchmark trong bản Collect gốc khớp. Các bộ bridge có checksum cũng khớp. Một checksum phụ trong `sizes/checksums.sha256` cũ không khớp `model_sizes.json` vì chương trình thêm `installation.scope_note` sau lúc tạo checksum phụ.

Đã xác minh nguyên nhân bằng cách bỏ riêng scope_note và tái serialize theo hàm xuất cũ: SHA-256 tái tạo khớp checksum phụ gốc. Không có thay đổi dữ liệu số đo hay dấu hiệu lỗi truyền file ở đây.

Trong bản reviewed, chỉ tái tạo checksum phụ sizes và checksum cha tương ứng. Giữ nguyên model_sizes.json, raw measurements, reference, prediction và ca lỗi; giữ cả hai manifest gốc trong `audit_provenance/`. Cả 12 bộ checksum của bản reviewed đều được kiểm tra khớp. Mã nguồn tạo bộ mới cũng đã sửa để ghi checksum sau ghi chú, có regression test.

## Phần chưa hoàn thiện

1. **Chất lượng dịch:** quality_review.csv có 20 mẫu dự kiến chấm, hiện 0 mẫu được chấm; scores vẫn null. Bảng này dùng session_01, còn lỗi các phiên khác được giữ trong all_session_failure_index.json. Cần người đánh giá ghi rõ phương pháp nghe/đọc, accuracy, clarity, naturalness và nhận xét, hoặc trình bày chất lượng là chưa đo/chưa chấm, không tự suy ra từ số ok.
2. **UX của kịch bản dài:** log USB hoàn tất mới dài 5 phút 23. Demo menu 3 trực tiếp box vẫn là partial_verification. Cầu USB lưu phiên riêng, dùng Enter xác định biên câu; không tự gộp thành completed của menu 3. Video không được kiểm tra trong đợt audit này.
3. **Template:** bản đang lưu tại Word/Phase 3 vẫn ghi DuoVoice-P3-PC-v1.0 ngày 09/11 và inference trên Acer/Windows. Cần cập nhật mục 1–3 theo thực tế AIBox CPU + mic/loa laptop + ADB, thời lượng và điều kiện thực. Hoàn thiện mục kết quả từ số đo này, giữ các ca lỗi và giới hạn.
4. **Code và gói nộp:** cầu mic laptop, sửa stdin ADB, parser profile cycles và checksum phụ mới đang ở local, chưa commit/push. Gói campus gốc là build trước các phần bổ sung; khi chốt nguồn/gói nộp phải kèm code/helper đúng demo, hướng dẫn và dependencies phù hợp. Quyền truy cập repo/links cho giám khảo chưa được xác minh trong đợt này.

ASR encoder DSP không đạt là giới hạn của nhánh thử nghiệm. Có thể trình bày bản runtime CPU và kết quả component đúng phạm vi; không gọi toàn app là NPU hoặc gọi parity ASR là đạt. Việc có lỗi benchmark không làm mất giá trị log, nhưng phải báo đúng số lần lỗi.

## Kết luận

**Phần lấy dữ liệu và sao lưu đã xong; phần chấm chất lượng, đồng bộ tài liệu/build và hoàn thiện gói nộp còn việc.** Có thể dùng bộ này để tổng hợp hồ sơ, nhưng chưa nên mô tả là toàn bộ evidence đã complete. Video nằm ngoài kết luận theo yêu cầu của bạn.
