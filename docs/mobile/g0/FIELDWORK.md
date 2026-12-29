# Thử OneVoice với người dùng · P01–P03

> **Cập nhật G1.** Phạm vi chính đã chuyển sang [OneVoice Work](../../../mobile/README.md) cho nhà máy, xưởng và công trường. Android chuẩn là Xiaomi 17T, chưa đo trên máy thật. Mục tiêu nhóm là 11–30 người nghe. Máy phát triển đã có Android SDK 35 cục bộ. Dữ liệu và ví dụ mua vé bên dưới được giữ để đối chiếu G0. Khi khảo sát, ưu tiên giao ca, đối chiếu 18 và 20 thùng, hỏi lại số lượng và thử xác nhận đã hiểu trong phòng nhóm. Dùng [bộ câu công việc](../../../mobile/data/README.md) cho thử nghiệm mới.

Mục tiêu là quan sát hành vi. Không dùng ý kiến giả định làm kết quả khảo sát. Lưu câu trả lời ở thư mục cục bộ ngoài Git. Giữ biểu mẫu liên hệ và xác nhận đồng ý riêng với kết quả kỹ thuật.

## Chọn người và xin đồng ý

Mời 5–8 người trưởng thành, gồm người từng đi lại khi mạng yếu, người làm với đồng nghiệp nước ngoài và người thường gõ thay vì nói. Cố gắng có cả Android và iPhone, có người dùng tiếng Hàn và tiếng Trung. Có thể mời ba người trong nhóm này thử bản mẫu sau khi phỏng vấn. Chưa gửi lời mời nào.

> Mình đang thử một ứng dụng giúp hai người khác ngôn ngữ nói chuyện khi mất mạng. Bạn có thể dành 20 phút để kể về một lần cần dịch và thử vài thao tác không? Bạn có thể bỏ qua câu hỏi hoặc dừng bất cứ lúc nào. Mình chỉ ghi chú ẩn danh, không thu âm buổi trao đổi.

Dùng mã U01…U08. Xác nhận họ đồng ý trước khi ghi chú. Tránh thông tin cá nhân và giao dịch thật. Nếu chưa đồng ý thì dừng. Với bài thu mẫu giọng nói, cần xin đồng ý riêng.

## Phỏng vấn · 10 phút

1. Lần gần nhất bạn phải nói với người khác ngôn ngữ là khi nào? Bạn cần giải quyết việc gì, với cặp ngôn ngữ nào?
2. Bạn dùng công cụ gì? Hãy thử lại cách bạn hỏi tổng giá hai vé và xác nhận giờ khởi hành bằng số liệu giả.
3. Lúc không có mạng bạn đã làm gì? Bạn biết gói ngôn ngữ đã sẵn sàng bằng cách nào?
4. Có lần nào bạn phát hiện máy dịch sai không? Bạn phát hiện và sửa bằng cách nào? Nếu không có, hãy bỏ qua.
5. Trong hoàn cảnh nào bạn ngại nói vào máy hoặc không muốn nghe phát loa? Sau cuộc nói chuyện, bạn muốn giữ lại gì?
6. Nếu chỉ cải thiện một bước, bạn sẽ chọn bước nào? Tại sao?

Ghi tình huống cụ thể, cách người dùng xử lý và dấu hiệu gây khó khăn. Tách quan sát khỏi suy luận. Ghi số người gặp cùng vấn đề trên tổng số người được hỏi.

## Thử giao diện · 10 phút

Mở [bản mẫu](prototype.html) ở chiều rộng điện thoại, chỉ cho người thử xem khung điện thoại. Giải thích rằng mic, loa và mạng được mô phỏng. Đọc lần lượt từng yêu cầu, không gợi ý vị trí nút. Khi người thử yêu cầu trợ giúp hoặc ngừng tìm sau 60 giây, ghi nhận trước khi gợi ý.

| Lượt | Đề bài đọc cho người thử | Người điều phối quan sát |
| --- | --- | --- |
| A | Bạn sẽ đến nơi không có mạng. Hãy chuẩn bị để hỏi giá vé bằng hai ngôn ngữ và kiểm tra khi đã mất mạng. | Có tự chọn được cặp và tải gói? Có phân biệt trạng thái sẵn sàng với đang tải? |
| B | Bạn muốn xác nhận hai vé hết 80.000 đồng. Hãy hỏi bằng tiếng đầu tiên. Kiểm tra xem màn hình có đúng ý bạn không. | Mẫu cố ý hiện 18.000. Ghi người thử có tự phát hiện trước khi được nhắc hay không |
| C | Hãy làm cho giá trên màn hình đúng 80.000 đồng, nghe lại chậm và để người kia đáp. Sau đó thử khi không muốn cấp mic. | Có sửa và dịch lại được? Có chọn đúng nút thứ hai? Bắt đầu lại bài thử trước khi từ chối mic. Bàn phím chỉ nhận câu mẫu |

Ghi mỗi nhiệm vụ bằng 2 nếu hoàn thành độc lập, 1 nếu cần gợi ý, 0 nếu bỏ cuộc. Ghi thời gian, vị trí chạm nhầm đầu tiên và kết quả kiểm tra giá. Chỉ tính tự hoàn thành khi cả A, B và C cùng đạt 2. Hỏi người thử diễn đạt lại điều xảy ra khi mất mạng. Không tính chất lượng dịch, tốc độ hoặc độ rõ của giọng từ mô phỏng.

## Mẫu giọng nói và quyền riêng tư

- Trước khi ghi, thống nhất với người đọc về mục đích thử nội bộ, mã người nói, nơi lưu, ngày xóa, người được phép nghe và cách liên hệ để rút lại. Ghi riêng bằng chứng đồng ý. Không thu thập giọng người xung quanh.
- Mặc định đề xuất xóa khi kết thúc G1 hoặc 30 ngày sau khi thu, tùy ngày nào đến trước. Muốn kéo dài phải thỏa thuận lại. Công cụ không tự xóa. Kiểm tra hạn lưu hàng tuần. Nếu thu hồi, loại cả bản gốc và bản sao liên quan.
- Chỉ ghi các câu của ngôn ngữ mà người nói sử dụng thành thạo. Dùng cùng mã S01… cho cùng một người ở mọi ngôn ngữ. Không mời lại người nói của bộ thử nhanh cho bộ đánh giá độc lập.
- Bảng `reviews.csv` có một dòng mỗi chiều của mỗi câu. Đánh dấu `accepted`, `revise` hoặc `uncertain` và ghi lỗi về nghĩa, số, đơn vị, mức lịch sự. Chỉ duyệt cả câu khi đủ ba đích được kiểm tra. Không đưa dữ liệu riêng tư vào bảng công khai.

## Tổng kết cuối G0

Điền `interviews.csv`, `usability.csv`, `devices.csv`, `reviews.csv` và `speakers.csv` trong `.local/mobile-g0/`. Không ghi tên thật, địa chỉ hoặc email. Nếu ít hơn 2/3 người tự làm được hay có người bỏ qua giá sai, xem lại cách hiển thị số và bước xác nhận rồi thử lại. Ghi nhận cả ý kiến trái ngược. Chỉ đưa tổng hợp ẩn danh vào báo cáo.
