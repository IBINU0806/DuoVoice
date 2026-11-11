# Đối chiếu với thông báo BTC

Nguồn: nội dung email người dùng cung cấp trong cuộc trò chuyện; tài liệu thiết bị từ [Drive BTC](https://drive.google.com/drive/folders/1T3gATZM4R_zuMwJ2uCsuXLszh5It4sdg), mục `4. Box user guide and source code / KIMQ8550`.

| Nội dung BTC | Cách thực hiện trong bộ chuẩn bị |
|---|---|
| Đội chọn AIBOX 8550 / QCS8550 | Gói nhắm Linux ARM64; chạy probe để ghi nhận image thực tế |
| Ca 3 tiếng tại Saigon AI Hub, VNG Campus | Runbook phân bổ 180 phút, giữ 15 phút cuối lấy kết quả |
| Mang laptop, sạc và thiết bị phục vụ dự án | Checklist vật dụng trong README; người dùng tự kiểm tra vật dụng thực tế |
| Mang model, ứng dụng, dữ liệu và tệp cần thiết | Có source, weights/tokenizers/Piper sidecars, corpus hai chiều, tensors và baseline |
| USB-C hỗ trợ dữ liệu; HDMI/adapter phù hợp nếu cần | Checklist USB-C data + DP Alt Mode → HDMI; ADB/SSH đúng user guide |
| Tải sẵn tài liệu/model/dữ liệu/công cụ kết nối | Bốn PDF KIMQ8550, models, wheels ARM64, script chuyển file/kiểm tra đã đóng gói; ADB/SSH trên laptop đã kiểm tra |
| Tài khoản/mật khẩu nhận tại khu vực trải nghiệm | Script nhận user/IP thực tế; không dùng mặc định mật khẩu trong tài liệu |
| Thu kết quả/ghi hình cho Technical Submission | Log raw, timing, RAM theo mẫu, WAV và kịch bản minh chứng; video/mic thật thực hiện tại campus |
| Khuyến khích AI Hub / Device Cloud | Giữ workflow cũ riêng; không thay bằng chứng QCS8550 bằng profile Galaxy S23 |

Thông báo có thời gian kiểm thử từ chiều 10/11 đến 15/11/2026, các ca 09–12, 12–15, 15–18; tối đa hai suất mỗi đội và cần email xác nhận. Người dùng đã tự đăng ký; bộ công cụ không đăng ký, đổi, hủy hoặc gửi email.

Các bước kiểm tra hash, tách CPU/NPU, tạo venv riêng, từ chối ghi đè và bảo toàn log là cách triển khai kỹ thuật của đội; không trình bày chúng như điều khoản bổ sung của BTC.

Tài liệu phần cứng còn có hướng dẫn build/flash OS và cài thư viện hệ thống. Những phần đó không cần thiết cho thử ứng dụng trên box BTC đã bố trí; khi image/runtime có vấn đề, dùng log để nhờ kỹ thuật viên hỗ trợ theo đúng tài liệu.
