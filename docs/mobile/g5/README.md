# G5 · Điều khiển hội thoại 0.6.0

**Quyết định ngày 30/12/2026** · Giữ hai nút nói và bước duyệt câu gốc. Thiếu giọng thật có đồng ý để đo ngưỡng chuyển tiếng. Không tự đổi chiều hoặc phát loa dựa trên một dự đoán.

| Mục | Có thể thử | Phần còn mở |
| --- | --- | --- |
| P26 | Bật gợi ý Android 14+. Chỉ đề nghị đổi chiều nếu dịch vụ nhận giọng báo đủ tự tin về tiếng thứ hai trong cặp. Người dùng bấm xác nhận và kiểm tra lại bản chép. Khi có nhiều tiếng, tiếng ngoài cặp hoặc không có kết quả rõ, app yêu cầu đối chiếu | Chưa đo độ tin cậy bằng giọng người. Dịch vụ có thể không trả gợi ý. Chưa có tính năng tương đương trên iOS |
| P27 | Yêu cầu khoảng lặng 350, 450 hoặc 650 ms trên Android. Mặc định để hệ điều hành chọn. Chạm dừng và hủy vẫn dùng được | Cần đo mất âm cuối và thời gian thực tế. Dịch vụ có thể bỏ qua yêu cầu |
| P28 | Xoay riêng chữ dịch 180°, cỡ 100/125/150%, dừng phát, xem lượt trước và sửa | Thử hai người thật ngồi đối diện và ngắt khi đang đọc |
| P29 | Tùy chọn, hướng dẫn và lỗi bằng bốn tiếng. Câu gốc và đích có nhãn ngôn ngữ | Còn TalkBack và VoiceOver trên máy chuẩn |
| P30 | Lịch sử mặc định tắt. Khi bật, chỉ giữ tối đa 20 bản dịch dùng chung máy trong RAM, loại sau 15 phút hoặc khi người dùng xóa. Nếu ứng dụng bị hệ thống tạm dừng, dọn mục hết hạn khi hoạt động lại. Không giữ phòng đôi hoặc nhóm. Phản hồi chỉ chép nhóm lỗi và cặp tiếng | Bản người dùng chủ động chép có thể nằm trong bộ nhớ tạm của hệ điều hành. Thoát phiên làm sạch màn hình, lịch sử chủ động bật vẫn còn đến hạn |

Bài kiểm thử Chrome đã mô phỏng 20 lượt xác nhận luân phiên, kết quả lẫn tiếng và ngoài cặp, im lặng, ngắt âm thanh, bản chép quá dài, tùy chọn chữ và xoay, xóa từng mục, xóa toàn bộ, hết hạn, phản hồi muộn và cách ly phòng. Không phát hiện ghi vào Web Storage trong bài thử. Máy ảo AOSP thiếu dịch vụ nhận giọng tại máy. Chưa thể kết luận về tiếng vọng từ loa vào mic hoặc chọn ngưỡng tối ưu.

Tham khảo [sự kiện nhận diện tiếng Android](https://developer.android.com/reference/android/speech/RecognitionListener#onLanguageDetection(android.os.Bundle)) và [cấu hình nhận giọng](https://developer.android.com/reference/android/speech/RecognizerIntent). Kiểm tra lại bằng `node mobile/tests/options.test.js` và `node mobile/tests/speech-options.test.js` với [thiết lập G1](../g1/TESTING.md).
