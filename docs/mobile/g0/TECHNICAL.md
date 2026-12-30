# Kiểm kê kỹ thuật · G0

> **Cập nhật 29/12/2026.** Xem [bản thử](../../../mobile/README.md), [bộ câu công việc](../../../mobile/data/README.md) và [kết quả Android giả lập](../g1/RESULTS.md).

Rà soát ngày 25/12/2026. Các đường dẫn lệnh tính từ thư mục gốc OneVoice trên Windows.

## Thiết bị và môi trường

| Hạng mục | Đã thấy | Hành động tiếp theo |
| --- | --- | --- |
| Máy làm việc | Windows NT 10.0.26300, Python 3.12, môi trường DuoVoice có soundfile, sounddevice, NumPy và SciPy | Dùng cho chuẩn bị dữ liệu, lập trình Android và kiểm thử logic |
| Java | JDK 17, Gradle 8.11.1 và Android Gradle Plugin 8.9.2 | Ưu tiên JAVA_HOME thay vì Java 8 trên PATH |
| Android | SDK 35 cục bộ và Android 15 giả lập x86-64, đã build và chạy APK | Đo bổ sung trên Xiaomi 17T và một máy tầm trung |
| Apple | Có mã Swift. Chưa có Mac và iPhone | Cần macOS, Xcode và iPhone thật để ký, chạy và kiểm tra ghép máy |

**Lịch đề xuất, chưa đặt chỗ.** Tuần 1 chọn hai máy có thể dùng lặp lại tới G6, ưu tiên thiết bị sẵn có. Tuần 2 dành một buổi với Mac và iPhone để kiểm tra Xcode, kết nối và cấu hình ký thử. Tuần 3 dự kiến build ứng dụng thử, kiểm tra cấp quyền mic và phát lại trên cả hai máy. Tuần 5 đo lại sau khi khởi động nguội và bật chế độ máy bay. Ghi riêng từng giọng thực sự phát được ngoại tuyến, tránh suy từ tên ngôn ngữ hiển thị.

## Hồ sơ thành phần và quyết định tạm thời

Không tự động chuyển quyền sử dụng từ thư viện sang trọng số, dữ liệu hoặc giọng. Trước G2 lưu lại nguồn phiên bản cụ thể, thông báo bản quyền, giấy phép và điều kiện phân phối của từng thành phần đã chọn. Bảng này phục vụ sàng lọc kỹ thuật, chưa phê duyệt phát hành.

| Thành phần | Căn cứ | Quyết định G0 |
| --- | --- | --- |
| [whisper.cpp](https://github.com/ggml-org/whisper.cpp/blob/master/LICENSE) và [Whisper gốc](https://github.com/openai/whisper#license) | Mã và trọng số gốc theo MIT | Ưu tiên thử tiny và base đa ngữ. Ghi nguồn chuyển đổi và giữ thông báo giấy phép |
| [PhoWhisper-small](https://huggingface.co/vinai/PhoWhisper-small), [Whisper-small trên Hugging Face](https://huggingface.co/openai/whisper-small) | Thẻ mô hình tương ứng ghi BSD-3-Clause và Apache-2.0 | Chỉ đối chiếu bản PC. Xác minh đúng bản lưu và phụ thuộc nếu chọn lại |
| [NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M) | CC-BY-NC-4.0, tác giả xác định phạm vi nghiên cứu và loại trừ triển khai sản phẩm | Loại khỏi gói mobile thương mại |
| ML Kit Translation | [Ghi công](https://developers.google.com/ml-kit/language/translation/translation-terms), [điều khoản và số liệu sử dụng](https://developers.google.com/ml-kit/terms) | Thử với văn bản tự soạn. Kiểm tra ghi công, tải gói, hoạt động khi mất mạng và công bố xử lý dữ liệu SDK |
| [Piper 1.8.0 trong repo](../../../DuoVoice/docs/licenses/piper-tts-1.8.0_METADATA) | Metadata ghi GPL-3.0-or-later | Chưa đưa engine PC lên điện thoại. Xem xét nghĩa vụ nếu phân phối |
| [Vais1000](https://huggingface.co/rhasspy/piper-voices/blob/main/vi/vi_VN/vais1000/medium/MODEL_CARD), [Huayan](https://huggingface.co/rhasspy/piper-voices/blob/main/zh/zh_CN/huayan/medium/MODEL_CARD) | Phần dữ liệu của Vais1000 dẫn CC BY 4.0, Huayan ghi Unknown | Chưa chọn phân phối cả hai. Kiểm tra thêm quyền trọng số, dữ liệu nền và giọng |
| Giọng hệ điều hành | Phụ thuộc nhà cung cấp, thiết bị và phiên bản | Thử gọi API hệ thống. Không sao chép gói giọng của hệ điều hành |
| Dữ liệu PC | Chưa xác nhận quyền cho mục đích mobile, lời đọc và người nói | Cách ly toàn bộ. Không huấn luyện, đánh giá chính thức, đưa lên kho ứng dụng hoặc gửi bên thứ ba |
| Bộ 40 câu mới | Văn bản soạn riêng cho G0. Bản dịch đang ở mức dự thảo | Dùng thử logic. Quyền thu, nghe và lưu bản ghi phải được xác nhận riêng |

## P04 · Kiểm tra dữ liệu cũ

Chạy [audit_g0.py](../../../tools/mobile_eval/audit_g0.py) khi cần tái lập. Công cụ đọc ba bộ song ngữ, không quét `factory_audio`. Lệnh ghi lại danh mục và các bản sao kỹ thuật cùng tên trong `.local/mobile-g0/quarantine/pcm16/`. Không chỉnh sửa dữ liệu gốc.

~~~powershell
.\DuoVoice\myenv\Scripts\python.exe -B tools\mobile_eval\audit_g0.py
~~~

| Nhóm | Kết quả |
| --- | --- |
| Đầu vào | 920 file, 920 SHA-256 khác nhau, 577 WAV và 343 MP3 mang đuôi .wav |
| Khớp đường dẫn | 100 Việt → Anh, 180 mỗi chiều Việt ⇄ Hàn và Việt ⇄ Trung. Tổng 820 |
| Cần điều tra | Hai bảng tính tiếng Anh trùng SHA-256. 100 dòng Anh → Việt thiếu tệp theo ID và 100 file tiếng Anh không khớp nhãn. Không ghép theo thứ tự hoặc đổi tiền tố |
| Bản sao | 820 WAV PCM16 mono 16 kHz, khoảng 80 MB. Đã so sánh thời lượng với đầu vào, sai lệch dưới 2 ms mỗi file theo danh mục. Chưa nghe duyệt nội dung |
| Danh mục | `.local/mobile-g0/inventory.csv` gồm 1.020 dòng do đếm riêng 100 nhãn thiếu âm thanh và 100 tệp âm thanh chưa có nhãn phù hợp. Tất cả mang `split=excluded` |

Bản chuẩn hóa giải mã theo định dạng thật, lấy trung bình các kênh, đổi tần số bằng lọc đa pha, giảm biên độ nếu đỉnh vượt miền PCM. Cột `peak_before_limit` ghi đỉnh trước khi giới hạn. Không đánh giá trùng người nói từ mã băm. Không sửa thủ công file sinh tự động.

## P05 · Bộ thử nhanh và thu âm

Bộ câu hiện hành ở `.local/work-data/quick40.csv` gồm 10 câu gốc mỗi tiếng. [Bản cũ](quick40.csv) chỉ để đối chiếu. `source` xác định cột gốc. Ba cột còn lại là bản dịch dự kiến. Trường `critical_vi` nêu ý phải giữ. Có thể có nhiều cách dịch đúng. Mỗi câu mang trạng thái `draft` cho đến khi người song ngữ duyệt. Mở CSV theo UTF-8.

~~~powershell
.\DuoVoice\myenv\Scripts\python.exe -B tools\mobile_eval\quick_g0.py --work
~~~

Chạy `python -B mobile/data/generate.py` trước. Lệnh trên kiểm tra và tạo lại `.local/mobile-g0/work120.csv`, không mở mic. Có 10 mẫu mỗi chiều, 120 lượt văn bản mỗi máy. Dùng các mẫu này cho G1, không cộng vào bộ đo độc lập G6. Ghi kết quả duyệt vào `work-reviews.csv` riêng, không ghi vào tệp sinh tự động.

**Khi có người đọc đã đồng ý** theo [hướng dẫn thực địa](FIELDWORK.md), chạy ví dụ dưới cho tiếng Việt. Thay `vi` bằng `en`, `ko` hoặc `zh` cho ngôn ngữ khác và thay mã người nói đúng người.

~~~powershell
.\DuoVoice\myenv\Scripts\python.exe -B tools\mobile_eval\quick_g0.py --work --record vi --speaker S01
~~~

Công cụ yêu cầu xác nhận trước khi truy cập mic, thu từng đoạn 8 giây sau khi bấm Enter, phát lại và chỉ lưu khi chọn y. Dùng tai nghe. Nếu sai câu hoặc thiếu âm, thu lại. File đã lưu được bỏ qua ở lần sau. Kết quả ở `.local/mobile-g0/dev/S01/`. Dữ liệu ghi âm không tự mã hóa hoặc tự xóa. Giữ trên máy được kiểm soát, không đồng bộ lên đám mây. Theo dõi hạn xóa trong `speakers.csv`.

Khi đo độ trễ hãy đánh dấu thời điểm thực sự nói xong, loại khoảng lặng cuối cửa sổ 8 giây khỏi mốc tham chiếu. Bộ đánh giá G6 phải có câu và người nói khác, lưu riêng theo mã `eval`. Chỉ dùng người nói và nội dung có nguồn rõ ràng. Ghi nhận mẫu không hợp lệ, không điền kết quả còn thiếu bằng dữ liệu tổng hợp.
