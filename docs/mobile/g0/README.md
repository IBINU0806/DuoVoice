# OneVoice Work · G0

[Lộ trình](../ROADMAP.md) · [Bản mẫu](prototype.html) · [Cách phỏng vấn và chấm điểm](FIELDWORK.md) · [Chuẩn bị dữ liệu](TECHNICAL.md) · [Kết quả G1](../g1/RESULTS.md)

## Quyết định cần kiểm chứng

Người nhận hàng và tổ trưởng tại nhà máy, kho, xưởng hoặc công trường cần đối chiếu số thùng lúc giao ca khi mạng yếu. Mục tiêu đầu tiên là để hai bên tự sửa nhầm lẫn giữa số ghi trên phiếu và số thực nhận bằng một máy. Tiếp theo là phòng đôi và thông báo theo lượt cho 11–30 người nghe. Người vào sau chỉ nhận thông báo mới. Tổ trưởng phân biệt máy đã nhận tin và người tự xác nhận đã hiểu.

| Luồng | Đề bài | Điều cần quan sát |
| --- | --- | --- |
| A | Chọn hai tiếng, tải gói, ngắt mạng | Có thử lại được nếu tải bị gián đoạn? |
| B | Hỏi phiếu có ghi 20 thùng không | Có phát hiện bản mẫu cố ý hiển thị 18 thay vì 20? |
| C | Sửa về 20, nghe lại và đổi lượt. Người đáp cho biết thực nhận 18. Thử khi từ chối mic | Có phân biệt được hai số và tìm thấy bàn phím? |

Mục tiêu là ít nhất 2/3 người hoàn thành độc lập cả ba luồng. Nếu có người chấp nhận sai số lượng, cần sửa và thử lại. Mô phỏng chỉ xác nhận luồng thao tác. Không tính lần chạy tự động vào số người khảo sát.

## Tình trạng G0

| Việc | Đã thực hiện | Còn cần xác minh |
| --- | --- | --- |
| P01 · Khảo sát | Có kịch bản, cách chấm và biểu mẫu cục bộ | 0/5–8 cuộc phỏng vấn. Chưa liên hệ ai |
| P02 · Trải nghiệm | Có bản mẫu HTML ba luồng. Kiểm tra logic cả 12 thứ tự chọn cặp, hai đường cấp/từ chối mic, mất mạng, sửa và phát lại | 0/3 người thử. Cần quan sát người thực sự sử dụng |
| P03 · Thiết bị | Kiểm tra môi trường Windows, ADB, Java và lịch build dự kiến | Xiaomi 17T được chọn nhưng chưa đo. Chờ iPhone và Mac |
| P04 · Dữ liệu | Kiểm kê nguồn và điều kiện sử dụng. Đọc 920 tệp, chuẩn hóa 820 bản sao cục bộ, tách riêng nhóm không ghép được | Chưa xác nhận quyền, lời đọc hay danh tính người nói của dữ liệu cũ. Loại toàn bộ khỏi bộ thử mobile. Cần thu mẫu mới có đồng thuận và tách người nói |
| P05 · Câu thử | **Đã soạn đủ** 40 câu gốc và 120 bản dịch dự kiến. Đã kiểm tra tự động cấu trúc, số lượng và tính duy nhất | Chờ người song ngữ duyệt nội dung và người đọc ghi âm. Chưa dùng để công bố chất lượng |

**Quyết định hiện tại.** G0 đang thực hiện. Có thể dùng mẫu HTML và bộ văn bản ngay. Chưa đủ điều kiện chốt công nghệ G1 hoặc xếp hạng model. Mở lại quyết định sau khi có kết quả thực địa, mẫu mới và máy thật. Nếu thiếu Mac, ghi rõ nhánh iOS còn chờ trước khi thử Android riêng.

## Thử lại từ thư mục gốc

~~~powershell
python -B mobile/data/generate.py
python -B tools/mobile_eval/quick_g0.py --work
node mobile/tests/g0.test.js
~~~

Thiết lập Chrome và playwright-core theo [hướng dẫn](../../../mobile/README.md). Cờ `--work` tạo bảng duyệt riêng nếu chưa có và bảo toàn các nhận xét cũ. Tệp quick40 trong thư mục tài liệu là bản khảo sát ban đầu, không dùng cho ca mới.

## Buổi làm việc tiếp theo

1. Mở `prototype.html` bằng trình duyệt. Để người thử chọn cặp, tải gói mô phỏng, tắt mạng và thử phiên đối chiếu phiếu. Dùng nút bắt đầu lại trước mỗi người. Xem hướng dẫn trong [FIELDWORK.md](FIELDWORK.md).
2. Điền thông số máy thực có vào `.local/mobile-g0/devices.csv`. Xếp lịch cho Mac và iPhone cùng lúc. Không ghi serial hoặc tài khoản.
3. Duyệt `.local/work-data/quick40.csv` theo từng cặp. Ghi các sửa đổi có lý do trong `.local/mobile-g0/work-reviews.csv`, kiểm tra các chi tiết ở cột `critical_vi`. Thu mẫu sau khi có đồng ý.
4. Tổng hợp số người tự làm được, ba điểm vướng lớn, thiết bị đã xác nhận và số mẫu đủ điều kiện. Cập nhật P01–P04 trong lộ trình theo kết quả thực.

Bản mẫu dùng câu soạn trước và hiển thị mô phỏng phát âm. Không truy cập mic, tải model, phát tiếng hay dịch tự do. Chỉ công cụ thu mẫu riêng trong [hướng dẫn kỹ thuật](TECHNICAL.md) mới mở mic khi người dùng chủ động xác nhận.
