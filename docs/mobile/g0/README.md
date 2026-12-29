# OneVoice Mobile · G0

> **Cập nhật G1.** Phạm vi chính đã chuyển sang [OneVoice Work](../../../mobile/README.md) cho nhà máy, xưởng và công trường. Android chuẩn là Xiaomi 17T, chưa đo trên máy thật. Mục tiêu nhóm là 11–30 người nghe. Máy phát triển đã có Android SDK 35 cục bộ. Dữ liệu và ví dụ mua vé bên dưới được giữ để đối chiếu G0. Khi khảo sát, ưu tiên giao ca, đối chiếu 18 và 20 thùng, hỏi lại số lượng và thử xác nhận đã hiểu trong phòng nhóm. Dùng [bộ câu công việc](../../../mobile/data/README.md) cho thử nghiệm mới.

Ngày khởi động 25/12/2026 · [Lộ trình](../ROADMAP.md) · [Bản mẫu bấm thử](prototype.html) · [40 câu thử](quick40.csv) · [Kịch bản khảo sát](FIELDWORK.md) · [Kiểm kê kỹ thuật](TECHNICAL.md)

## Bản mô tả sản phẩm

**Người dùng dự kiến.** Hai người không cùng ngôn ngữ cần hiểu nhau trong một giao dịch ngắn. Giả thuyết ưu tiên là người đi lại ở nơi mạng yếu. Bổ sung người làm việc với đồng nghiệp nước ngoài để kiểm tra tính hữu ích ngoài du lịch. Chưa có kết quả phỏng vấn xác nhận lựa chọn này.

**Tình huống.** Hai hành khách cần mua vé, xác nhận tổng tiền và hỏi giờ khởi hành. Người bán và người mua dùng chung một điện thoại. Nếu máy nghe nhầm “tám mươi” thành “mười tám”, người nói có thể sửa số tiền và yêu cầu phát lại. Khi không tiện nói, cả hai có thể gõ chữ.

**Giá trị cần kiểm chứng.** Hai người tự hoàn thành giao dịch bằng hai nút nói, nhận ra lỗi và sửa được trong điều kiện không có Internet sau khi cài đủ gói. Ưu tiên giữ đúng số, đơn vị, giờ và phủ định. Mục tiêu cho bài thử giao diện đầu là ít nhất 2/3 người hoàn thành độc lập cả ba luồng. Bất kỳ lỗi khiến người thử xác nhận nhầm giá đều phải được xem xét trước G1.

| Luồng | Thao tác chính | Điểm kiểm tra |
| --- | --- | --- |
| Chuẩn bị | Chọn hai tiếng → tải gói → tắt mạng → vào phiên | Hiểu lúc nào cần Internet. Tải bị ngắt phải thử lại được |
| Nói luân phiên | Người A nói → kiểm tra câu gốc và bản dịch → người B đáp | Biết nút của từng người. Có thể hủy giữa lượt |
| Khắc phục | Sửa 18.000 thành 80.000 → dịch lại → nghe chậm. Thử lần nữa khi từ chối mic | Không tiếp tục dùng giá sai. Tìm được bàn phím |

**Phạm vi.** G1 thử khả năng nhận giọng, dịch và đọc ngoại tuyến trên Android và iOS. G3 tập trung Việt ⇄ Anh. Bản 1.0 hướng đến 12 chiều giữa Việt, Anh, Hàn và Trung phổ thông giản thể. Giao diện đủ bốn tiếng. Mặc định bỏ hội thoại khi kết thúc và không lưu giọng nói. Hoãn tài khoản, đồng bộ, dịch cuộc gọi và thanh toán.

## Tình trạng G0

| Việc | Đã thực hiện | Còn cần xác minh |
| --- | --- | --- |
| P01 · Khảo sát | Có kịch bản, cách chấm và biểu mẫu cục bộ | 0/5–8 cuộc phỏng vấn. Chưa liên hệ ai |
| P02 · Trải nghiệm | Có bản mẫu HTML ba luồng. Kiểm tra logic cả 12 thứ tự chọn cặp, hai đường cấp/từ chối mic, mất mạng, sửa và phát lại | 0/3 người thử. Cần quan sát người thực sự sử dụng |
| P03 · Thiết bị | Kiểm tra môi trường Windows, ADB, Java và lịch build dự kiến | Chưa xác nhận Android, iPhone hoặc lịch Mac |
| P04 · Dữ liệu | Kiểm kê nguồn và điều kiện sử dụng. Đọc 920 tệp, chuẩn hóa 820 bản sao cục bộ, tách riêng nhóm không ghép được | Chưa xác nhận quyền, lời đọc hay danh tính người nói của dữ liệu cũ. Loại toàn bộ khỏi bộ thử mobile. Cần thu mẫu mới có đồng thuận và tách người nói |
| P05 · Câu thử | **Đã soạn đủ** 40 câu gốc và 120 bản dịch dự kiến. Đã kiểm tra tự động cấu trúc, số lượng và tính duy nhất | Chờ người song ngữ duyệt nội dung và người đọc ghi âm. Chưa dùng để công bố chất lượng |

**Quyết định hiện tại.** G0 đang thực hiện. Có thể dùng mẫu HTML và bộ văn bản ngay. Chưa đủ điều kiện chốt công nghệ G1 hoặc xếp hạng model. Mở lại quyết định sau khi có kết quả thực địa, mẫu mới và máy thật. Nếu thiếu Mac, ghi rõ nhánh iOS còn chờ trước khi thử Android riêng.

## Buổi làm việc tiếp theo

1. Mở `prototype.html` bằng trình duyệt. Để người thử chọn cặp, tải gói mô phỏng, tắt mạng và thử phiên mua vé. Dùng nút bắt đầu lại trước mỗi người. Xem hướng dẫn trong [FIELDWORK.md](FIELDWORK.md).
2. Điền thông số máy thực có vào `.local/mobile-g0/devices.csv`. Xếp lịch cho Mac và iPhone cùng lúc. Không ghi serial hoặc tài khoản.
3. Duyệt `quick40.csv` theo từng cặp. Ghi các sửa đổi có lý do trong `.local/mobile-g0/reviews.csv`, kiểm tra các chi tiết ở cột `critical_vi`. Thu mẫu sau khi có đồng ý.
4. Tổng hợp số người tự làm được, ba điểm vướng lớn, thiết bị đã xác nhận và số mẫu đủ điều kiện. Cập nhật P01–P04 trong lộ trình theo kết quả thực.

Bản mẫu dùng câu soạn trước và hiển thị mô phỏng phát âm. Không truy cập mic, tải model, phát tiếng hay dịch tự do. Chỉ công cụ thu mẫu riêng trong [hướng dẫn kỹ thuật](TECHNICAL.md) mới mở mic khi người dùng chủ động xác nhận.
