# G6 · Bản thử 0.7.0

**Ngày 30/12/2026** · Đã chạy Android 15 giả lập x86-64, Wi-Fi tắt và chế độ máy bay bật. Chưa đủ dữ liệu để đóng băng beta. Không có kết quả từ Xiaomi 17T, iPhone, máy cấu hình thấp hoặc phòng nhiều máy thật.

## P31–P32 · Kiểm tra và tối ưu

Giữ tối đa hai bộ dịch dùng gần nhất khi không còn tác vụ đang chạy. Giải phóng khi đóng phiên. So sánh trên cùng máy ảo, cùng thứ tự test600, mỗi chiều 50 lượt nhập qua giao diện. Mỗi bản đo một lần, lấy PSS của tiến trình Android sau từng lô.

| Bản | Có văn bản | Cảnh báo | PSS lớn nhất trong 12 mẫu | Tổng thời gian 12 lô |
| --- | ---: | ---: | ---: | ---: |
| 0.6.0 | 600/600 | 109 | 722 MiB | 80,581 giây |
| 0.7.0 trước khi nâng target SDK | 600/600 | 109 | 292 MiB | 84,624 giây |

Giảm khoảng 60% mức PSS lớn nhất quan sát được. Thời gian chạy cả bộ tăng khoảng 5%, gồm cả thao tác và chờ WebView. Không suy ra độ trễ giọng nói từ các số này.

Pha `soak` trước khi đổi target SDK chạy 1.800.048 ms, 180/180 lượt văn bản, đổi chiều mỗi 10 giây. PSS mẫu cao nhất 318 MiB, trung vị của 12 lượt đầu 229 ms và 12 lượt cuối 176 ms, lượt lâu nhất 1.457 ms. Không treo và có thể thoát sạch. Không đo pin, nhiệt, tự thu lại loa hoặc môi trường ồn.

Chạy lại theo [thiết lập G1](../g1/TESTING.md). Pha `ui` dùng đủ 600 câu. Pha `soak` cần giữ ứng dụng ở tiền cảnh 30 phút trên máy giả lập đã có gói. Kết quả cục bộ nằm trong `.local/g1/ui-6.json`, `.local/g1/ui-7.json` và `.local/g6/soak.json`. Dùng [ma trận](MATRIX.md) riêng cho máy thật.

## P33–P35 · Kiểm tra trước beta

- Kiểm tra lại quyền ngay trước khi mở AudioRecord và xử lý khi bị thu hồi. Android tắt sao lưu, thêm quy tắc loại dữ liệu ứng dụng khi chuyển máy, hạn chế tự điền. iOS dùng kho WebKit không lưu lâu dài. Cần quan sát lưu lượng và nhật ký SDK trên máy thật.
- Bản cuối dùng minSdk 26, target và compile SDK 36, Java 17. Android Lint cục bộ còn 0 lỗi và 6 cảnh báo. Có cảnh báo phiên bản phụ thuộc, thuộc tính theo API, WebView dùng JavaScript và phép tính dung lượng khả dụng. Cần thử trên Android 16 thật. Bản build iOS Simulator G4 đã thành công, chưa có iPhone.
- `python -B tools/mobile_eval/check_mobile.py <apk>` kiểm tra ZIP, tài nguyên và một số mẫu tệp nhạy cảm. Đây là kiểm tra tĩnh có giới hạn. Không thay thế đánh giá quyền riêng tư, chữ ký hoặc lưu lượng mạng. Không đưa dữ liệu đo riêng tư vào Git.
