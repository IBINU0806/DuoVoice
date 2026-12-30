# OneVoice Work · Kết quả thử G0 và G1 đến 29/12/2026

**Quyết định** · Tiếp tục thử nội bộ với câu mẫu, nhập chữ và đối chiếu thủ công. Chưa chốt công nghệ nhận giọng hoặc cho phép dùng tại xưởng. Thiết bị Android 15 giả lập đã chạy được khi mất mạng sau khi tải gói. Chưa chứng minh được khả năng dùng ở nơi ồn, kết nối nhiều máy thật hoặc hoạt động trên iPhone.

[Bản thử và hướng dẫn cài](../../../mobile/README.md) · [Cách tái lập phép đo](TESTING.md) · [G0](../g0/README.md) · [Lộ trình](../ROADMAP.md)

## Đối chiếu công việc

| Mục | Kết quả kiểm chứng | Việc còn mở |
| --- | --- | --- |
| P01 | Đã chuyển kịch bản sang kho, giao ca, phân biệt số thực nhận và số trên phiếu | 0 cuộc phỏng vấn trong mục tiêu 5–8 |
| P02 | Bản mẫu qua 12 chiều, tải lại khi ngắt mạng, từ chối mic, gõ, sửa số, nghe lại và đổi người | 0/3 người dùng thực tế |
| P03 | Máy phát triển Windows, Android 15 AOSP x86-64 API 35, SDK 35 và JDK 17 | Đo Xiaomi 17T. Chưa có Mac và iPhone |
| P04 | 820 bản sao chuẩn hóa chưa xác nhận, 100 nhãn thiếu âm thanh và 100 tệp chưa ghép. Loại khỏi thử nghiệm | Mẫu giọng thật có đồng thuận, tách người nói |
| P05 | Đủ 40 câu công việc, 10 câu mỗi tiếng, 120 bản dịch dự kiến. 60 ý có sẵn trong ứng dụng | Còn chờ người song ngữ duyệt. Không cộng các bản dịch thành ý độc lập |
| P06 | Build APK 0.2.0-pilot, xác minh chữ ký v2 và căn chỉnh ZIP 16 KB. Máy ảo không cấp tín hiệu âm thanh, thử mic 5 giây đã báo im lặng | Cần thử quyền hệ thống, thu và nghe lại trên Android và iOS thật |
| P07 | So sánh tiny và base trên cùng 40 đoạn eSpeak NG ở Windows và Android giả lập | Chưa chọn model. Đo lại với giọng thật, tiếng ồn và máy đích |
| P08 | 120 lượt nhanh và 600 lượt biến thể qua 12 chiều ML Kit khi tắt mạng | Duyệt nghĩa, đơn vị, số và phủ định. Ưu tiên Hàn → Trung, Việt và Anh |
| P09 | Tải vi, ko, zh, thử xóa rồi tải lại gói Hàn. Sau khi mở lại ở chế độ máy bay và tắt Wi-Fi, giao diện báo 12/12. Tạo WAV ở cả bốn tiếng | Đánh giá phát ra loa, độ rõ và giọng hệ thống trên máy thật |
| P10 | Mỗi cấu hình Android chạy 10 lượt mỗi chiều Việt ⇄ Anh và Hàn ⇄ Trung từ WAV tới nhận giọng, dịch và tạo WAV | Chưa thử đường mic → loa trên máy thật hoặc iOS. Chưa có Google Play services hay nhận giọng hệ thống trên ảnh máy ảo này |

## Các lỗi và tình huống đã kiểm tra

- APK dịch “Tôi làm việc ở đây.” thành “I work here.” khi ngắt mạng. Câu “Thùng số 3 thuộc đơn nào?” trả về “어떤 번호 상자?” thiếu cả số và ý đơn hàng. Giao diện chặn nghe khi mất số. Kiểm tra 50 vòng mở và thoát trên cùng màn hình không còn thẻ hội thoại. Thiếu Google Play services có hướng dẫn dùng chung máy.
- Gemini Helium High trong Antigravity đề xuất tình huống và rà ba bản dịch. Hai trường hợp còn lại mất số ca 7 ở Anh → Trung và dịch sai ca 13 thành “consolidated tank” ở Hàn → Anh. Các ca hồi quy tự động kiểm tra dấu hiệu mất số. Phát hiện mọi lỗi nghĩa vẫn cần người đánh giá.
- Đã sửa quy tắc làm câu hỏi về giờ giao ca thành khẳng định và xóa trạng thái xác nhận cũ khi đổi người gửi. Bổ sung kiểm tra thay đổi số lần phủ định, cụm chỉ một tá, giờ và dấu phân cách. Cảnh báo chỉ áp dụng cho dịch máy. Không sửa âm thầm nội dung gốc.
- Chrome kiểm tra 60 câu × 12 chiều, định dạng cầu nối iOS mô phỏng, ghép máy bị từ chối, ẩn xác nhận khi bản dịch có cảnh báo, hủy đọc và phản hồi đến trễ. Chưa biên dịch Swift hoặc chạy WebKit trên iPhone.
- Giao thức qua 100 lượt ở mỗi mức 1, 11, 20 và 30 máy nghe mô phỏng. Kiểm tra phòng đôi hai chiều, giới hạn 30, tin trùng và sai thứ tự, chặn xác nhận từ người chưa nhận tin. Người đến sau chỉ nhận thông báo mới. Trang quản lý và 30 trang người nghe ở bốn tiếng đã xử lý 90 lượt giao và xác nhận, mỗi tin được đưa vào hai lần để kiểm tra chống lặp. Một người rời phòng làm số người và xác nhận hiện tại cùng giảm còn 29. Đây là kiểm tra logic, chưa đo được đường truyền, tốc độ phát loa hoặc mức hiểu thực sự.

## Cách đọc số liệu

Bên dưới là kết quả đo trên máy phát triển. Windows dùng faster-whisper CPU INT8. Bộ đo Android dùng sherpa-onnx với Whisper INT8, ML Kit 17.0.3 và eSpeak NG. Ứng dụng thử sử dụng nhận giọng và đọc của hệ điều hành nếu có. Hai engine thử Whisper và eSpeak nằm ngoài APK ứng dụng. Bốn mươi khung câu biến thể dùng năm giá trị số mỗi khung. Đánh giá độc lập phải dùng khung khác.

## Dịch văn bản ngoại tuyến

Kết quả thô ML Kit, bỏ qua câu mẫu và quy tắc trong app. Bảng chỉ tính test600. So sánh các nhóm chữ số theo thứ tự. Khác định dạng cũng có thể bị đánh dấu. Không có cảnh báo vẫn có thể sai nghĩa. p50 và p95 lấy theo thứ hạng làm tròn lên.

- quick120 · 120/120 có chữ, 1 khác chuỗi số, 5 cảnh báo khi áp quy tắc của app.
- test600 · 600/600 có chữ, 47 khác chuỗi số, 103 cảnh báo khi áp quy tắc của app.

| Chiều | Khác chuỗi số / 50 | Có cảnh báo / 50 | p50 / p95 (ms) |
| --- | ---: | ---: | ---: |
| vi → en | 0 | 12 | 32 / 39 |
| vi → ko | 1 | 8 | 76 / 95 |
| vi → zh | 1 | 5 | 71 / 99 |
| en → vi | 1 | 5 | 33 / 53 |
| en → ko | 3 | 6 | 55 / 70 |
| en → zh | 2 | 2 | 51 / 85 |
| ko → vi | 9 | 14 | 73 / 104 |
| ko → en | 9 | 14 | 38 / 55 |
| ko → zh | 13 | 15 | 85 / 111 |
| zh → vi | 3 | 3 | 79 / 115 |
| zh → en | 2 | 12 | 41 / 54 |
| zh → ko | 3 | 7 | 73 / 118 |

## Giọng tổng hợp

| Nền tảng | Model | vi | en | ko | zh | ASR p50 / p95 (ms) | Bộ nhớ (MiB) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | tiny | 80.0% | 28.1% | 91.1% | 73.1% | 466 / 518 | 295 |
| Android | tiny | 87.7% | 31.6% | 85.2% | 66.7% | 244 / 423 | 414 |
| Windows | base | 75.4% | 10.5% | 177.0% | 83.3% | 812 / 937 | 387 |
| Android | base | 75.4% | 7.0% | 76.3% | 78.2% | 402 / 739 | 552 |

- Windows tiny · nạp 509 ms, 39/40 bản chép lời dịch được trên Android.
- Android tiny · nạp 684/581/613/550 ms (vi/en/ko/zh), 40/40 có đầu ra WAV, dịch 53 / 180 ms, tạo WAV 6 / 12 ms, tổng 309 / 530 ms (p50 / p95).
- Windows base · nạp 705 ms, 40/40 bản chép lời dịch được trên Android.
- Android base · nạp 1230/915/1013/867 ms (vi/en/ko/zh), 40/40 có đầu ra WAV, dịch 47 / 157 ms, tạo WAV 6 / 15 ms, tổng 515 / 813 ms (p50 / p95).

Tỷ lệ lỗi là tổng khoảng cách chỉnh sửa chia tổng đơn vị gốc, 10 câu mỗi tiếng. Tách theo khoảng trắng cho vi/en và theo ký tự cho ko/zh. Có thể vượt 100% do chèn thêm. Windows đo đỉnh bộ nhớ tiến trình, Android lấy PSS lớn nhất trong các mẫu sau mỗi lượt. Độ trễ tổng không tính nạp model, thu mic hoặc thời gian phát ra loa. Không dùng giọng tổng hợp để suy ra chất lượng ở xưởng.
