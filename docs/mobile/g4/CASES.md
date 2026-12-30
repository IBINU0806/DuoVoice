# Bộ ca G4 (bản nháp)

Bộ này có 12 câu ngắn tại nơi làm việc, mỗi câu có bản tiếng Việt, Anh, Hàn và Trung giản thể. Các nhóm nội dung gồm số lượng, thời gian, ngày tháng, đơn vị, tiền, phủ định, mã định danh, chữ viết bản địa và dấu câu CJK. Đây là dữ liệu hồi quy dự thảo, chưa được người bản ngữ duyệt và không đại diện cho chất lượng dịch thực tế hay hướng dẫn an toàn tại nơi làm việc.

`mobile/tests/g4.test.js` đọc dữ liệu từ `mobile/data/g4-cases.csv`, chạy qua 12 chiều ngôn ngữ cho từng câu và gọi `reviewFlags` trong `mobile/web/protocol.js` với các biến thể nhân tạo làm đổi số hoặc mất phủ định. Cảnh báo này chỉ hỗ trợ rà soát, không phải điểm đánh giá ngữ nghĩa. Kiểm thử không bao gồm nhận dạng giọng nói, âm thanh thực, tiếng ồn hay xác nhận độ đúng của bản dịch.

Dùng lệnh sau để kiểm tra lại từ thư mục gốc.

```powershell
node mobile/tests/g4.test.js
```

Khi sửa câu, giữ nguyên ý nghĩa giữa bốn ngôn ngữ và nhờ người song ngữ đủ năng lực duyệt lại. Không đưa tên khách hàng, công ty, đơn hàng hoặc mã lô thật vào dữ liệu.
