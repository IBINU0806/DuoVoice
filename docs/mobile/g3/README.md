# G3 · Hội thoại trên một máy 0.4.0

Ngày 30/12/2026. Dùng nội dung giả trong khu vực được phép. Bản thử này giữ bước kiểm tra câu gốc trước khi dịch hoặc gửi. Không phát trực tiếp từ micro tới người khác.

- **P16** · Mở hướng dẫn, tải gói và bấm nghe từng giọng trước khi ngắt mạng. Dung lượng hiển thị chỉ là ước tính theo [hướng dẫn ML Kit](https://developers.google.com/ml-kit/language/translation/android). Chỉ yêu cầu quyền mic khi người dùng chọn nói hoặc thử mic.
- **P17** · Trong Dùng chung máy, chọn hai tiếng. Chạm một trong hai nút nói rồi chạm lần nữa để dừng. Hủy bỏ bản ghi đang xử lý. Mỗi lượt có mã riêng để bỏ kết quả về trễ. Sau khi nhận giọng ngược chiều, giao diện và cặp ngôn ngữ chuyển theo người vừa nói.
- **P18** · Sửa câu gốc trên thẻ, nhập lại, nghe chậm hoặc chép bản dịch. Khi cảnh báo số hay phủ định xuất hiện, đối chiếu trước khi nghe và sao chép. Bộ nhớ tạm hệ thống có thể giữ bản chép sau khi thoát app.
- **P19** · Báo câu trống, quá 420 ký tự, nhận giọng không rõ, mic bận, thiếu model hoặc giọng. Bàn phím và câu mẫu vẫn dùng được. Mở Chuẩn bị ngoại tuyến để tải lại.
- **P20** · Trên Android 15 giả lập ở chế độ máy bay, Wi-Fi tắt, UiProbe đã nhập 50 câu test600 Việt → Anh và 50 câu Anh → Việt. Cả 100 lần đều có văn bản đầu ra. Chrome mô phỏng thêm 100 lượt qua hai nút nói, thử hủy và nhận bản chép cũ muộn hơn bản mới, khôi phục chiều khi sửa, nghe chậm và chép chữ. Kiểm tra JavaScript dùng `node mobile/tests/turns.test.js` sau khi thiết lập môi trường theo [G1](../g1/TESTING.md).

Các số trên đo đầu ra kỹ thuật. Chưa chấm nghĩa từng câu hoặc nghe giọng thật. Còn thiếu 50 lượt nói mỗi chiều trên từng điện thoại chuẩn, iOS và bài quan sát 5 người trong 10 phút. Chỉ đạt mục tiêu trải nghiệm khi tối thiểu 4/5 người tự hoàn thành và tối thiểu 95% lượt có đầu ra hợp lệ trên từng máy.

**CI** · Job Android của lần chạy G2 yêu cầu gói SDK cũ tên tools. G3 chuyển sang sdkmanager có sẵn trên máy Linux để chỉ cài platform và build tools 35. Bộ kiểm tra giao diện chạy độc lập với các job native.
