# G2 · Nền tảng di động 0.3.0

Ngày 30/12/2026. Đã qua thử nghiệm Android 15 giả lập. Tiếp tục kiểm chứng các điều kiện phần cứng song song với G3.

| Mục | Đã triển khai | Còn phải xác minh |
| --- | --- | --- |
| P11 | [CI](CI.md), application ID app.onevoice.work, Gradle 8.11.1, JDK 17, phân biệt bản debug, release và gói đo | Xác minh job trên GitHub, ký release riêng và chạy trên iPhone |
| P12 | Tách ID của các lượt dịch và lượt kiểm tra, hủy lượt khi đổi cặp, bỏ phản hồi muộn, giới hạn thời gian chờ | Đo ngắt lượt lúc thiết bị yếu đang tải model |
| P13 | Hủy mic và dừng phát khi chuyển nền, xử lý thay đổi thiết bị âm thanh, bỏ callback Android của lượt cũ | Gọi đến, đổi tần số lấy mẫu và chuyển tai nghe thật trên từng hệ điều hành |
| P14 | Chỉ yêu cầu tải khi kiểm tra gói. Liệt kê và xác nhận trước khi xóa. Xóa một gói làm mất trạng thái đã kiểm tra của cả sáu chiều liên quan. Android kiểm tra chỗ trống khi cần tải | Dừng kiểm tra ngăn yêu cầu tiếp theo. SDK có thể tải xong gói hiện tại. Thử nâng cấp, lỗi ổ đĩa thật và gián đoạn trên iPhone |
| P15 | Bốn tiếng, tăng tương phản, viền focus, đặt tên điều khiển và nhãn câu gốc. Không thêm log nội dung | Thử TalkBack và VoiceOver trên máy thật |

Quản lý gói dùng API [Android](https://developers.google.com/ml-kit/language/translation/android) và [iOS](https://developers.google.com/ml-kit/language/translation/ios) của ML Kit. Không hiển thị nút xóa tiếng Anh. Người dùng mở **Chuẩn bị ngoại tuyến** để tải lại trước khi dịch tự do.

**Kết quả cục bộ.** APK debug đã cài, xác minh chữ ký và căn chỉnh 16 KB. Android ở chế độ máy bay, Wi-Fi tắt, báo đủ 12 chiều, liệt kê ba model và giữ đủ ba sau khi hủy xóa. Thử im lặng, dịch câu nhập, phát hiện mất số, 50 vòng mở và thoát và thông báo thiếu Google Play services đều qua. Kiểm tra Chrome với giao diện 320 px, tăng kích thước chữ phần thân lên 200% và thử bàn phím ở bốn tiếng. Mô phỏng hủy, hết dung lượng, xóa thành công, xóa thất bại, tải lại và phản hồi đến muộn qua `packs.test.js`. Không tính các vòng mở và thoát là 50 lượt thu âm thực tế.
