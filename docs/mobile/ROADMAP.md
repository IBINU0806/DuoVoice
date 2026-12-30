# OneVoice Mobile · Kế hoạch phát triển Android và iOS

Bản kế hoạch 1.0 · 25/12/2026 · Mốc mã nguồn PC [aa92ad30](https://github.com/IBINU0806/DuoVoice/commit/aa92ad30ca1eb245e10150eeb304c106fab9d77d)

**Phạm vi cập nhật.** [OneVoice Work](../../mobile/README.md) ưu tiên nhà máy, xưởng, kho và công trường. Ba chế độ gồm dùng chung máy, ghép hai điện thoại và quản lý phát một chiều cho nhóm mục tiêu 11–30 người nghe. Mỗi máy chọn tiếng Việt, Anh, Hàn hoặc Trung phổ thông. Thử trước trên Xiaomi 17T. Đánh giá từng cặp Android và iOS thực, không suy rộng khả năng kết nối từ giả lập.

**Mốc G1 bổ sung.** Đã có bản thử Android và nguồn iOS. Cần build trên Mac, kiểm tra ghép chéo, thử ở mức 2/5/11/20/30 người, đo mất gói, thời gian tới lúc nghe, xác nhận hiểu và khả năng kết nối lại. Dùng [bộ câu công việc](../../mobile/data/README.md) làm chính. Bản thử nhóm yêu cầu mở app và đối chiếu mã từng cặp. Chưa phê duyệt triển khai thực địa. Lịch 36 tuần ban đầu chưa tính phần mở rộng nhóm, cần ước tính lại sau thử tải.

**Quyết định quan trọng nhất trong 5 tuần đầu** là kiểm chứng khả năng dịch và phát âm ngoại tuyến trên hai điện thoại thật. Chỉ đầu tư giao diện hoàn chỉnh sau khi đã đo được chất lượng, độ trễ và dung lượng của một lượt dịch.

## 1. Phạm vi và lịch dự kiến

Giả định một lập trình viên làm 20 giờ/tuần, có thể mượn thiết bị và nhờ người song ngữ đánh giá. Tổng kế hoạch là **720 giờ trong 36 tuần**, cộng **4 tuần dự phòng** cho tích hợp, đổi model và xét duyệt. Thời gian làm việc của người đánh giá, chờ tài khoản, mua thiết bị và huấn luyện model mới nằm ngoài 720 giờ. Đánh giá lại ước tính sau tuần 5 và 14. Các mốc bên dưới tính từ ngày thực sự bắt đầu.

| Giai đoạn | Tuần | Giờ | Sản phẩm bàn giao |
| --- | --- | ---: | --- |
| G0 · Xác định người dùng và chuẩn bị | 1–2 | 40 | Kịch bản sử dụng, thiết bị và dữ liệu đã rà soát |
| G1 · Thử nghiệm công nghệ | 3–5 | 60 | Một lượt dịch thực trên Android và iOS, quyết định chọn công nghệ |
| G2 · Nền tảng ứng dụng | 6–9 | 80 | App cài được trên hai hệ điều hành, quản lý mic và gói ngôn ngữ |
| G3 · MVP Việt ⇄ Anh | 10–14 | 100 | Hai người hội thoại ngoại tuyến bằng hai nút nói |
| G4 · Đủ bốn ngôn ngữ | 15–20 | 120 | Đủ 12 chiều dịch bằng giọng nói và văn bản |
| G5 · Hội thoại tự động và trải nghiệm | 21–25 | 100 | Nhận ngôn ngữ, ngắt câu, sửa và đọc lại, giao diện bốn thứ tiếng |
| G6 · Chất lượng và an toàn dữ liệu | 26–29 | 80 | Báo cáo theo thiết bị, quy trình kiểm thử, ứng viên beta |
| G7 · Thử nghiệm với người dùng | 30–33 | 80 | TestFlight, Google Play closed test và các lỗi đã phân loại |
| G8 · Phát hành và vận hành | 34–36 | 60 | Bản 1.0 gửi duyệt, hướng dẫn hỗ trợ và xử lý sự cố |
| Dự phòng | 37–40 | 80 | Đổi thành phần yếu, sửa lỗi hoặc xử lý phản hồi từ kho ứng dụng |

Nếu chỉ có 10 giờ/tuần, phần kỹ thuật tương đương khoảng 72 tuần trước dự phòng. Nếu có 30 giờ/tuần, con số này khoảng 24 tuần. Thời gian thử nghiệm liên tục và xét duyệt vẫn phải xếp riêng.

### Người dùng và tình huống ưu tiên

- **Quản lý ca và tổ trưởng** cần truyền đạt một thông báo cho nhiều người khác ngôn ngữ và theo dõi số người xác nhận.
- **Hai đồng nghiệp khác ngôn ngữ** cần trao đổi lịch làm việc, mã hàng, số lượng và xác nhận phủ định.
- **Người muốn đọc thay vì phát loa** cần chữ lớn, sửa văn bản trước khi dịch và tắt tự đọc ở nơi công cộng.

Một phiên lý tưởng bắt đầu bằng chọn cặp ngôn ngữ, kiểm tra gói đã sẵn sàng, đưa máy giữa hai người và chạm nút nói. Sau mỗi lượt, hiển thị bản gốc và bản dịch, cho sửa câu nhận dạng sai, phát lại ở tốc độ chậm hoặc yêu cầu nói lại. Khi kết thúc, xóa nội dung phiên theo mặc định.

### Sáu cặp và mười hai chiều

| Cặp | Chiều 1 | Chiều 2 | Mốc dự kiến | Trọng tâm kiểm tra |
| --- | --- | --- | --- | --- |
| Việt ⇄ Anh | vi → en | en → vi | G3 | Giọng vùng miền, tên riêng, tiền, giờ |
| Việt ⇄ Trung | vi → zh | zh → vi | G4 đợt 1 | Thanh điệu, giản thể, phủ định, đơn vị |
| Việt ⇄ Hàn | vi → ko | ko → vi | G4 đợt 1 | Kính ngữ, đuôi câu, số đếm |
| Anh ⇄ Trung | en → zh | zh → en | G4 đợt 2 | Tên riêng, số điện thoại, thuật ngữ |
| Anh ⇄ Hàn | en → ko | ko → en | G4 đợt 2 | Chủ thể, lịch hẹn, cách xưng hô |
| Hàn ⇄ Trung | ko → zh | zh → ko | G4 đợt 2 | Mất ý qua ngôn ngữ trung gian, số lượng, thời điểm |

Chọn **Trung phổ thông, chữ giản thể** cho lần đầu. Mã logic `zh` được ánh xạ riêng sang mã mà từng API yêu cầu, ví dụ `zh-Hans` cho giao diện và `zh-CN` cho giọng phù hợp. Các giọng khởi điểm khác là `vi-VN`, `en-US` và `ko-KR`. Người dùng chọn hai ngôn ngữ của phiên để xác định đích dịch. Chế độ tự động chỉ quyết định ai đang nói trong cặp đã chọn. Nếu không chắc, hỏi lại bằng hai nút thay vì đoán và phát sai.

**Để sau 1.0** gồm hội thoại nhiều người nói chồng, nhận diện người nói, dịch cuộc gọi, nhân bản giọng, OCR, tài khoản, đồng bộ cloud, thu âm nền và gói trả phí. Không quảng bá để thay phiên dịch chuyên môn trong tình huống rủi ro cao.

## 2. Tận dụng bản Windows

Giữ [DuoVoice](../../DuoVoice/README.md) làm bản tham chiếu và môi trường thử thuật toán. Tạo ứng dụng di động ở `mobile/` ngang cấp với `DuoVoice/` khi bắt đầu thực hiện. Không đưa môi trường Python, kho wheel Windows, dữ liệu mẫu hoặc toàn bộ model PC vào ứng dụng.

| Mã hiện có | Tái sử dụng | Việc cần làm trên mobile |
| --- | --- | --- |
| [pipeline.py](../../DuoVoice/pipeline.py) | Hàng đợi, ID phiên, hủy kết quả cũ, mốc thời gian | Tách lựa chọn ngôn ngữ khỏi câu lệnh cố định vi/zh. Mỗi lượt giữ nguyên chiều và phiên bản model lúc bắt đầu |
| [asr/phowhisper.py](../../DuoVoice/asr/phowhisper.py) và [asr/whisper.py](../../DuoVoice/asr/whisper.py) | Logic ngắt câu, lọc nhiễu, phát hiện ngôn ngữ | Thử ASR đa ngữ gọn. Kiểm chuẩn ngưỡng riêng cho câu ngắn, hạn chế lọc nhầm “OK”, “no”, số và một âm tiết |
| [audio/](../../DuoVoice/audio/) | PCM mono 16 kHz, khung 30 ms, khoảng lặng 450 ms là điểm xuất phát | Thu và phát bằng API hệ điều hành. Đo lại ngưỡng, xử lý tai nghe và gián đoạn |
| [config.py](../../DuoVoice/config.py) và [nmt/nllb.py](../../DuoVoice/nmt/nllb.py) | Mã ngôn ngữ, kiểm tra giới hạn, bản dịch tham chiếu | Tạo ma trận đầy đủ 4 × 3. Không đóng gói NLLB hiện tại vào bản phát hành |
| [tts/cosyvoice.py](../../DuoVoice/tts/cosyvoice.py) | Tách câu, giữ số thập phân, phát từng cụm | Hiện dùng Piper Việt/Trung. Thử giọng hệ thống và phương án dự phòng có quyền sử dụng cho bốn tiếng |
| [eval_mode.py](../../DuoVoice/eval_mode.py), [benchmarks](../../DuoVoice/benchmarks/README.md), [tests](../../DuoVoice/tests/) | Quy ước ID mẫu, đo theo công đoạn, kiểm tra hồi quy | Bổ sung công cụ so sánh mobile riêng. CLI hiện chỉ hỗ trợ hai chiều và có thể làm trống thư mục đầu ra mới |

### Kiểm tra dữ liệu đã thực hiện

Đã đọc chỉ mục và định dạng âm thanh trong ba bộ dữ liệu song ngữ ở bản PC. Đây là kiểm tra tệp và liên kết, chưa xác nhận nội dung lời nói bằng người nghe.

| Dữ liệu | Kết quả kiểm tra | Hành động |
| --- | --- | --- |
| Việt ⇄ Anh | 100 bản ghi mỗi chiều. Chỉ 100/100 chiều Việt → Anh ghép được file. Chiều Anh → Việt ghép được 0/100 | Bảng dùng ID VE, thư mục Anh dùng EV. Thử đổi tiền tố vẫn khớp 0. Tìm bảng gốc hoặc đối chiếu nội dung với người nghe. Cách ly mẫu chưa rõ |
| Việt ⇄ Hàn | 180 bản ghi có đường dẫn mỗi chiều. Cả 180 file phía Hàn có nội dung MP3 | Xác thực codec, chuyển bản sao về PCM16 mono 16 kHz và kiểm tra câu tham chiếu |
| Việt ⇄ Trung | 180 bản ghi có đường dẫn mỗi chiều, nhiều tần số lấy mẫu và số kênh | Giữ bản gốc, xử lý như bộ Việt ⇄ Hàn |
| Anh ⇄ Hàn, Anh ⇄ Trung, Hàn ⇄ Trung | Chưa có bộ kiểm thử trực tiếp tương ứng trong ba bộ trên | Tạo kịch bản gốc, lấy bản dịch tham chiếu độc lập và thu âm có đồng thuận |

Trong **920 file** của ba bộ, **343 file có đuôi WAV nhưng nội dung MP3**. Đọc theo định dạng thực tế rồi tạo bản đã chuẩn hóa ngoài Git. Không đổi đuôi để giả lập chuyển mã. Kiểm tra nguồn và quyền sử dụng trước khi dùng dữ liệu cho sản phẩm, huấn luyện hoặc phân phối. Nếu chưa rõ, dùng mẫu tự tạo, không đóng gói dữ liệu cũ.

## 3. Kiến trúc đề xuất

**Bản thử G1** dùng giao diện web đóng gói cục bộ với cầu nối Java và Swift. Thử công nghệ tại máy trước khi cân nhắc chuyển giao diện sang Flutter. Thông báo nhóm đi từ máy chủ phòng đến từng máy nghe bằng Nearby Connections, chỉ truyền chữ và mã câu. Bên nhận dịch và phát theo ngôn ngữ đã chọn.

~~~text
Giao diện di động · chọn cặp, hai nút nói, lịch sử phiên, cài đặt
    ↓ lệnh và sự kiện chứa sessionId, turnId
Bộ điều phối · cấp quyền, kiểm tra gói, hủy, giới hạn bộ nhớ
    ↓
Mic → chuẩn hóa PCM → xác định cuối câu → nhận dạng tiếng → văn bản
    → kiểm tra ngôn ngữ → dịch → văn bản đích → giọng đọc → loa
    ↑
Quản lý gói · kiểm tra khả dụng, tải, kiểm tra toàn vẹn, xóa
~~~

### Lựa chọn cần thử trên thiết bị

| Thành phần | Thử đầu tiên | Tiêu chí quyết định và dự phòng |
| --- | --- | --- |
| Nhận dạng giọng nói | [whisper.cpp](https://github.com/ggml-org/whisper.cpp) với Whisper tiny và base **đa ngữ**, thử lượng tử hóa | So chất lượng bốn tiếng, tốc độ, nhiệt, RAM trên cùng clip. Không chọn bản đuôi .en. Nếu thiếu chất lượng, thử model lớn hơn cho máy mạnh hoặc [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) với model phù hợp từng tiếng |
| Dịch văn bản | [ML Kit Translation](https://developers.google.com/ml-kit/language/translation) có [cả bốn mã](https://developers.google.com/ml-kit/language/translation/translation-language-support) và gói tải theo nhu cầu | Đánh giá riêng sáu chiều không có tiếng Anh vì ML Kit dịch qua tiếng Anh. Nếu trượt chuẩn, thử model trực tiếp có giấy phép phù hợp. Chỉ cân nhắc dịch máy chủ ở phiên bản khác khi người dùng chủ động cho phép |
| Phát âm | [Android TextToSpeech Voice](https://developer.android.com/reference/android/speech/tts/Voice) và [AVSpeechSynthesisVoice](https://developer.apple.com/documentation/avfaudio/avspeechsynthesisvoice) | Liệt kê giọng đã cài, kiểm tra nhu cầu mạng và phát thử khi bật chế độ máy bay. Nếu thiếu, hướng dẫn tải giọng hoặc cung cấp gói giọng hợp lệ đã thử. Chỉ hiện chữ khi chưa có giọng và báo rõ giới hạn |
| Phát hiện lời nói | Hai nút chạm nói trước, ngưỡng năng lượng và khoảng lặng sau | Thử thêm VAD từ sherpa-onnx khi có tiếng quạt, đường phố. Tạm ngừng mic lúc phát loa. Tính năng ngắt phát phải hoạt động cả khi model chưa trả kết quả |
| Dữ liệu ứng dụng | Cài đặt nhỏ và lịch sử trong bộ nhớ | Lịch sử lâu dài chỉ bật khi người dùng chọn. Không lưu audio mặc định, không cần tài khoản hoặc backend cho bản đầu |

**Ràng buộc phát hành.** [Model card NLLB-200](https://huggingface.co/facebook/nllb-200-distilled-600M) ghi CC-BY-NC-4.0 và định hướng nghiên cứu, ngoài phạm vi triển khai sản phẩm. [Hồ sơ thư viện PC](../../DuoVoice/docs/THIRD_PARTY_NOTICES.md) ghi giấy phép Piper và nguồn giọng Huayan còn chưa rõ. Kiểm tra riêng mã thực thi, trọng số, tokenizer và từng giọng. Lập bảng tên, phiên bản, nguồn, giấy phép, quyền phân phối, ghi công và ngày rà soát. Thành phần chưa rõ quyền không được đưa vào bản phát hành theo kế hoạch này.

ML Kit có [yêu cầu ghi công](https://developers.google.com/ml-kit/language/translation/translation-terms) và [thông tin xử lý dữ liệu, số liệu SDK](https://developers.google.com/ml-kit/terms). Tách kiểm tra “hội thoại hoạt động khi mất mạng” khỏi kiểm tra dữ liệu SDK gửi khi có mạng. Lập danh sách kết nối thực tế trước khi công bố lời hứa về riêng tư.

### Hợp đồng phần mềm và vòng đời

- `LanguagePair` lưu hai mã khác nhau. `Capabilities` cho biết riêng khả năng nhận tiếng, dịch, đọc và dùng ngoại tuyến theo thiết bị. Tại mỗi lần mở app, kiểm tra lại gói do hệ điều hành quản lý.
- `Turn` mang ID phiên, ID lượt, ngôn ngữ nguồn/đích, trạng thái, thời điểm, phiên bản model. Kết quả đến muộn sau khi dừng, đổi cặp hoặc mở phiên khác bị loại.
- `Idle → Listening → Recognizing → Translating → Speaking → Idle`. Mỗi trạng thái có đường hủy hoặc báo lỗi. Khi khóa máy hoặc có cuộc gọi, dừng mic và phát âm, yêu cầu người dùng chủ động tiếp tục.
- Tải gói theo cặp với hiển thị dung lượng và tiến độ. Dùng trình quản lý chính thức cho gói SDK. Với model tự quản, xác minh phiên bản, chữ ký danh mục và SHA-256, kiểm tra dung lượng trống, kích hoạt nguyên tử, cho quay lại bản tốt. Không tải mã thực thi từ máy chủ.
- Dự kiến thêm `mobile/lib/features/`, `mobile/lib/core/`, `mobile/android/`, `mobile/ios/`, `mobile/integration_test/`, `tools/mobile_eval/`. Windows giữ nguyên cấu trúc cũ. CI di động dùng checkout chọn lọc, bỏ tải LFS của PC khi không cần.

## 4. Công việc từng giai đoạn

Mỗi ô là một đầu việc có thể đưa vào GitHub Issues. Chỉ đánh dấu xong khi có kết quả kiểm tra và quyết định đi tiếp. Kết quả kỹ thuật giữ cục bộ, chỉ đưa nhận xét tổng hợp đã loại dữ liệu nhận dạng vào repo.

### G0 · Tuần 1–2 · Chốt sản phẩm và điều kiện thử

Xem [hồ sơ G0](g0/README.md), [bản mẫu hội thoại](g0/prototype.html) và [bộ câu công việc](../../mobile/data/README.md) và [kết quả G1](g1/RESULTS.md). Đã soạn đủ văn bản P05. Các bản dịch còn chờ duyệt song ngữ và thu âm.

**40 giờ · Phụ thuộc** vào khả năng dùng điện thoại thật và tiếp cận máy Mac.

- [ ] P01 · Phỏng vấn 5–8 người có nhu cầu khác nhau. Quan sát họ dùng công cụ hiện tại để kiểm tra số thùng, xác nhận ca và xử lý một câu bị dịch sai.
- [ ] P02 · Vẽ ba luồng chính trên giấy hoặc Figma. Thử với ít nhất ba người từ lúc chọn cặp tới nghe kết quả và sửa câu.
- [ ] P03 · Chọn một Android tầm trung và một iPhone làm máy chuẩn. Ghi model, RAM, hệ điều hành, dung lượng trống và các giọng có sẵn. Đặt lịch dùng Mac ngay tuần đầu.
- [ ] P04 · Kiểm kê bản quyền, chuẩn hóa dữ liệu thử và lập danh mục mẫu. Tách dữ liệu tinh chỉnh và dữ liệu đánh giá theo người nói và nội dung.
- [x] P05 · Tạo danh sách 40 câu thử nhanh, 10 câu gốc mỗi tiếng, có các tình huống giao ca, kho hàng, xác nhận và hỏi lại. Ghi trước bản dịch mong đợi.

**Qua giai đoạn khi** có bản mô tả một trang, ba luồng sử dụng, hai thiết bị thật, kế hoạch build iOS và bộ mẫu được phép sử dụng. Nếu chưa có Mac, tiếp tục thử Android và đánh dấu lịch iOS đang phụ thuộc thiết bị.

### G1 · Tuần 3–5 · Chứng minh tính khả thi

**60 giờ · Phụ thuộc** P03–P05. Chỉ cần giao diện thử một màn hình.

- [ ] P06 · Build bản thử OneVoice Work trên hai máy thật, thử xin quyền mic, ghi 5 giây, phát lại và giải phóng tài nguyên.
- [ ] P07 · Chạy hai cấu hình ASR đa ngữ trên cùng 40 câu. Ghi thời gian nạp, RAM cao nhất, độ trễ và các lỗi nhận dạng riêng cho từng tiếng.
- [ ] P08 · Dịch văn bản chuẩn qua đủ 12 chiều. Cho người biết hai tiếng đánh dấu câu đổi nghĩa, đặc biệt Việt ⇄ Hàn, Việt ⇄ Trung và Hàn ⇄ Trung.
- [ ] P09 · Thử bốn giọng hệ thống trên mỗi máy. Xóa thử một gói do ứng dụng quản lý, tải lại, đóng app, bật chế độ máy bay rồi mở lại.
- [ ] P10 · Ghép mic → nhận dạng → dịch → đọc trên mỗi nền tảng. Thử ít nhất Việt ⇄ Anh và Hàn ⇄ Trung, mỗi chiều 10 lượt trên mỗi máy. Ghi quyết định chọn model và phương án dự phòng.

**Qua giai đoạn khi** hai máy hoàn thành một phiên sau khi khởi động lại không có mạng, đã biết cặp yếu nhất và biết phương án cung cấp đủ giọng. Nếu hỏng một mắt xích, dùng tối đa hai tuần dự phòng cho thử nghiệm thứ hai trước khi chốt kiến trúc.

### G2 · Tuần 6–9 · Xây nền tảng di động

Xem [bản thử G2 và các điều kiện còn mở](g2/README.md).

**80 giờ · Phụ thuộc** quyết định công nghệ của G1.

- [ ] P11 · Tạo `mobile/`, cấu hình môi trường phát triển và phát hành riêng, khóa phiên bản SDK, chuẩn hóa định danh ứng dụng, CI Android và build iOS trên macOS.
- [ ] P12 · Xây bộ điều phối lượt nói và lớp giao tiếp ASR, dịch, TTS. Viết bộ giả lập cho trạng thái chậm, lỗi, hủy, đổi cặp và callback về sai thứ tự.
- [ ] P13 · Xử lý quyền mic, đổi loa và tai nghe Bluetooth, cuộc gọi, khóa màn hình, đổi sample rate và thoát app. Có chỉ báo mic rõ ràng.
- [ ] P14 · Xây màn hình tải, xóa và kiểm tra gói. Thử hết bộ nhớ, mất mạng giữa chừng, hủy tải, gói không hợp lệ và nâng cấp phiên bản.
- [ ] P15 · Đặt sẵn cấu trúc bản địa hóa bốn tiếng, chữ lớn, tương phản, đọc màn hình. Thiết lập log kỹ thuật loại bỏ nội dung nói.

**Qua giai đoạn khi** có hai bản cài đặt lặp lại được, 50 chu kỳ bắt đầu/dừng mỗi máy không treo, không còn mic sau khi thoát và không phát kết quả của lượt đã hủy.

### G3 · Tuần 10–14 · MVP Việt ⇄ Anh

[Bản thử hội thoại và kết quả G3](g3/README.md)

**100 giờ · Phụ thuộc** các hợp đồng và nền tảng G2. Mục tiêu là dùng được trong cuộc trò chuyện thật.

- [ ] P16 · Làm luồng lần đầu mở app, chọn Việt và Anh, hiển thị dung lượng tải, xin quyền mic đúng lúc và hướng dẫn kiểm tra loa.
- [ ] P17 · Làm hai nút nói tách biệt. Chạm bắt đầu, chạm dừng, có hủy và chỉ báo đang nghe, đang dịch hoặc đang đọc.
- [ ] P18 · Hiển thị câu gốc và dịch, sửa văn bản rồi dịch lại, nhập bàn phím nếu không cấp quyền mic, sao chép và phát lại chậm.
- [ ] P19 · Thêm thông báo riêng cho không nghe rõ, câu quá dài, thiếu model, thiếu giọng, thiết bị bận và kết quả rỗng. Luôn có hành động khôi phục.
- [ ] P20 · Chạy 50 lượt mỗi chiều trên mỗi máy chuẩn trong chế độ máy bay. Mời 5 người thử một kịch bản liên tục 10 phút, ghi các điểm cần trợ giúp.

**Qua giai đoạn khi** ít nhất 4/5 người hoàn thành chọn cặp, dịch hai chiều, sửa và phát lại không cần hướng dẫn. Tối thiểu 95% lượt có đầu ra kỹ thuật hợp lệ ở mỗi chiều trên từng máy. Đánh giá độ đúng ngữ nghĩa riêng.

### G4 · Tuần 15–20 · Bốn ngôn ngữ và 12 chiều

[Xem ma trận thử và các lỗi cần duyệt](g4/README.md).

**120 giờ · Phụ thuộc** quy trình hai chiều ổn định.

- [ ] P21 · Tuần 15–16, thêm Trung phổ thông và Hàn. Kiểm tra dấu câu CJK, chữ Hàn, cách đọc số, tên riêng, ngày, tiền tệ và khoảng trắng.
- [ ] P22 · Tuần 17, hoàn thiện Việt ⇄ Trung và Việt ⇄ Hàn. Đối chiếu lỗi cùng câu với PC khi có model tham chiếu phù hợp.
- [ ] P23 · Tuần 18, bật Anh ⇄ Trung, Anh ⇄ Hàn và Hàn ⇄ Trung. Sinh tự động 12 chiều từ tập bốn mã, loại trường hợp nguồn trùng đích.
- [ ] P24 · Tuần 19, đánh giá trực tiếp sáu chiều không có tiếng Anh. Đối chiếu bản gốc với bản cuối, phân biệt lỗi do dịch và lỗi do nhận dạng.
- [ ] P25 · Tuần 20, chạy đủ 24 tổ hợp nền tảng × chiều. Thử tải từng cặp, chuyển cặp khi dịch, xóa gói dùng chung, khởi động lại và phát khi ngoại tuyến.

**Qua giai đoạn khi** từng tổ hợp có thể nhập văn bản, nhận giọng nói, dịch và đọc khi đã cài đủ gói. Chiều nào chỉ hiển thị chữ được đánh dấu chưa hoàn tất. Nếu một cặp không đạt, lùi mốc công bố đủ 12 chiều hoặc thay engine cho cặp đó.

### G5 · Tuần 21–25 · Trải nghiệm hội thoại

[Xem phạm vi thử G5 và các giới hạn nhận giọng](g5/README.md).

**100 giờ · Phụ thuộc** kết quả G4.

- [ ] P26 · Tự phát hiện ngôn ngữ trong cặp. Dùng ngưỡng tin cậy được đo từ mẫu thật, xử lý câu lẫn tiếng, im lặng, tên riêng và tiếng ngoài cặp.
- [ ] P27 · Tự chốt câu khi người dùng ngừng nói. Thử ngưỡng khoảng lặng 350, 450 và 650 ms, kiểm tra cắt cuối câu và độ trễ. Luôn giữ lựa chọn thủ công.
- [ ] P28 · Làm chế độ đối diện có thể xoay phần chữ của người thứ hai, chỉnh cỡ chữ, tắt phát loa, dừng ngay và quay lại lượt trước.
- [ ] P29 · Hoàn thiện bản địa hóa giao diện, trợ giúp và thông báo lỗi bằng bốn thứ tiếng. Thử VoiceOver, TalkBack, chữ phóng to và màn hình nhỏ.
- [ ] P30 · Thêm lịch sử văn bản tùy chọn, xóa một lượt hoặc toàn bộ, chính sách tự xóa và nút phản hồi không tự đính kèm hội thoại.

**Qua giai đoạn khi** xử lý được 20 lượt luân phiên không tự thu lại lời loa trong phòng thử, hủy phản hồi cũ tức thì và phục hồi sau gián đoạn. Nếu tự nhận chưa đạt chuẩn, giữ hai nút nói làm mặc định và ghi rõ trạng thái tính năng.

### G6 · Tuần 26–29 · Kiểm thử và tối ưu

[Kết quả giả lập và giới hạn](g6/README.md) · [Ma trận máy thật](g6/MATRIX.md)

**80 giờ · Phụ thuộc** bộ dữ liệu kiểm tra riêng và người đánh giá song ngữ đã bố trí từ G0.

- [ ] P31 · Đo bộ kiểm tra ở mục 5 trên hai máy chuẩn. Chạy thêm các tình huống cốt lõi trên Android cấu hình thấp, máy cao cấp và iPhone đời cũ còn hỗ trợ.
- [ ] P32 · Tối ưu thời gian nạp model, bộ nhớ, số luồng CPU, kích thước gói, nhiệt và pin. Đo lại cùng đầu vào sau mỗi thay đổi.
- [ ] P33 · Xử lý mất mạng, thiếu dung lượng, tai nghe bị rút, chuyển nền, cập nhật gói lỗi, khởi động lại giữa phiên và đổi quyền mic trong Settings.
- [ ] P34 · Kiểm tra luồng dữ liệu ra mạng, log, cache, bản sao lưu hệ thống, xóa lịch sử và báo lỗi. Kiểm tra ứng dụng cài từ gói phát hành thực.
- [ ] P35 · Chốt phiên bản hệ điều hành, cấu hình thấp nhất, danh sách thiết bị đã thử và lỗi còn tồn tại. Đóng băng tính năng beta.

**Qua giai đoạn khi** không có lỗi chặn phát hành, đạt mức kỹ thuật tối thiểu trên hai máy chuẩn và có danh sách cụ thể những gì chưa hỗ trợ. Không dùng kết quả trên giả lập để quyết định hiệu năng.

### G7 · Tuần 30–33 · Beta thực tế

[Kịch bản và công cụ tổng hợp G7](g7/README.md). Chưa tuyển người hoặc triển khai qua kho.

**80 giờ · Phụ thuộc** tài khoản phát hành, ký ứng dụng và phiên bản đã qua G6.

- [ ] P36 · Tuyển 20–30 người, mỗi cặp ít nhất hai người có thể đánh giá hai chiều. Phân bổ Android, iPhone và ít nhất ba môi trường nghe.
- [ ] P37 · Mở nhóm Play closed testing và TestFlight. Mỗi người thử tải gói, 10 lượt giao tiếp, sửa một câu sai, mất mạng, đổi cặp và phản hồi.
- [ ] P38 · Mỗi tuần phân loại lỗi theo ngôn ngữ, thiết bị và công đoạn. Yêu cầu người thử tự chọn đoạn muốn chia sẻ, loại thông tin cá nhân.
- [ ] P39 · Sửa lỗi nghiêm trọng, thêm kiểm thử hồi quy và chạy lại đầy đủ các chiều bị ảnh hưởng. Đo tỷ lệ người tự hoàn thành buổi đầu.
- [ ] P40 · Chốt bản ứng viên, lịch sử thay đổi, nội dung kho ứng dụng, chính sách riêng tư và hướng dẫn đánh giá khi không có mạng.

**Qua giai đoạn khi** đạt tiêu chuẩn mục 5, điều kiện của tài khoản phát hành và ít nhất 80% người thử hoàn thành phiên đầu mà không cần trợ giúp. Thời gian duyệt ngoài quyền kiểm soát của dự án.

### G8 · Tuần 34–36 · Phát hành và hỗ trợ

[Kiểm tra bản dựng và quy trình G8](g8/README.md). Bản dựng release cục bộ chưa ký, chưa phát hành.

**60 giờ · Phụ thuộc** bản ứng viên ổn định, tài khoản đã xác minh và các khai báo chính xác.

- [ ] P41 · Ký Android App Bundle và iOS archive, kiểm tra cài mới và nâng cấp, quyền, chữ ký, mã phiên bản, biểu tượng, ảnh chụp và bốn bộ mô tả ứng dụng.
- [ ] P42 · Kiểm tra chính sách hiện hành, thông tin thu thập dữ liệu và giấy phép. Ghi rõ gói cần tải lần đầu, giới hạn giọng offline và cách bật lại mic.
- [ ] P43 · Gửi duyệt hai kho. Cung cấp hướng dẫn thử một cặp có mạng để tải gói rồi chuyển sang chế độ máy bay. Kiểm tra bản được phân phối thật.
- [ ] P44 · Thử quy trình dừng phát hành, trở lại phiên bản model đã kiểm chứng và gửi bản vá ứng dụng. Với lần phát hành đầu, giới hạn nhóm beta trước khi mở công khai. Dùng phát hành theo đợt cho bản cập nhật khi được hỗ trợ.
- [ ] P45 · Trong 48 giờ đầu, kiểm tra lỗi cài đặt, tải gói, crash và phản hồi. Trong tuần đầu, ưu tiên lỗi mất dữ liệu, phát sai chiều và treo máy trước tính năng mới.

**Hoàn thành 1.0 khi** ứng dụng có thể tải từ cả hai kho tại thị trường đã chọn, đủ 12 chiều trên cấu hình công bố, có kênh hỗ trợ đang hoạt động và quy trình khắc phục đã thử.

## 5. Đo chất lượng và quyết định phát hành

Các con số dưới đây là **mục tiêu đề xuất**, chưa phải kết quả đo của OneVoice Mobile. Chốt lại ngưỡng và hai thiết bị chuẩn sau G1, trước khi mở bộ kiểm tra độc lập. Ghi mọi thay đổi vào nhật ký quyết định cùng lý do.

### Bộ kiểm tra độc lập

1. Từ G0 đến G4, chuẩn bị 50 đoạn ghi âm mới mỗi ngôn ngữ, ít nhất 5 người nói mỗi tiếng. Với mỗi tiếng, lấy 20 câu giao tiếp, 10 câu về giá và số lượng, 10 câu về thời gian và địa điểm, 10 câu có phủ định hoặc dễ nhầm. Trộn giọng vùng miền, tốc độ nói, 30 đoạn yên tĩnh và 20 đoạn có ồn thực tế. Xin phép ghi âm, xác định thời hạn lưu và cách rút lại đồng ý.
2. Mỗi đoạn có mã ẩn danh, câu gốc đã nghe lại, ba bản dịch tham chiếu và danh sách chi tiết phải giữ nguyên. Không trùng 40 câu đã dùng để chọn model. Bổ sung riêng câu rất ngắn, im lặng, tiếng ngoài cặp và nói lẫn tiếng để thử chế độ tự động.
3. Chạy 200 đoạn × 3 đích × 2 máy chuẩn, tổng **1.200 lượt** ở chế độ chọn chiều bằng tay. Nạp âm thanh ở đầu vào PCM để so sánh lặp lại. Chạy văn bản chuẩn riêng để phân biệt lỗi ASR với lỗi dịch. Thử lại qua mic và loa thật ít nhất 10 lượt mỗi chiều mỗi máy để phát hiện lỗi đường âm thanh.
4. Chấm riêng từng chiều trên từng máy, 50 lượt mỗi ô. Người song ngữ nghe nguồn, đọc bản dịch, nghe giọng đích và chấm từ 1 đến 5. Điểm 5 là đúng, tự nhiên. Điểm 4 giữ đủ ý, có thể hơi cứng. Điểm 3 thiếu một ý. Điểm 2 sai ý chính. Điểm 1 vô nghĩa hoặc đảo nghĩa. Mời người thứ hai chấm độc lập ít nhất 20% mẫu và tất cả trường hợp tranh cãi hoặc có nguy cơ gây hiểu nhầm nghiêm trọng.
5. Khi sửa dựa trên lỗi đã thấy, đưa mẫu đó vào bộ hồi quy và dùng mẫu mới để xác nhận chất lượng. Với 50 lượt, một lỗi đã làm thay đổi 2 điểm phần trăm. Công bố cả số mẫu, thiết bị và điều kiện đo. Chưa thể suy rộng tỷ lệ này cho mọi người dùng.

### Tiêu chuẩn đề xuất cho từng chiều trên từng máy chuẩn

| Chỉ số | Mục tiêu bản 1.0 | Cách đo và xử lý khi trượt |
| --- | --- | --- |
| Hoàn thành kỹ thuật | ≥ 49/50 | Có câu nguồn, bản dịch đúng ngôn ngữ và phát âm được khi ngoại tuyến. Tính cả lỗi, treo và hết thời gian vào mẫu số |
| Đúng nghĩa đầu cuối | ≥ 45/50 đạt 4–5 điểm | Tính cả các lượt mất đầu ra. Tách lỗi nhận dạng, dịch, đọc. Không lấy chiều tốt bù cho chiều kém |
| Chi tiết trọng yếu | 0 lỗi nghiêm trọng đã xác nhận còn mở trong bộ phát hành | Đối chiếu số tiền, đơn vị, giờ, ngày, phủ định và chiều dịch. Sửa hoặc yêu cầu xác nhận rõ trước khi phát câu chưa chắc chắn |
| Nhận dạng | Báo cáo riêng từng tiếng, từng mức ồn | Đo tỷ lệ lỗi theo từ cho Anh, theo âm tiết cách nhau bằng khoảng trắng cho Việt, theo ký tự cho Hàn và Trung. Chuẩn hóa Unicode, quy tắc số, dấu câu và khoảng trắng nhất quán. So với mốc G1 trên cùng bộ hồi quy |
| Giọng đọc | ≥ 45/50 câu nghe hiểu ngay lần đầu | Người nghe chưa xem chữ ghi lại ý và con số chính. Bắt buộc thử cả bốn giọng sau khi khởi động lại ở chế độ máy bay |
| Độ trễ khi đã nạp model | Trung vị ≤ 2 giây, 95% ≤ 5 giây | Từ cuối tiếng nói tới âm thanh đầu tiên thực sự ra loa cho câu dài 3–8 giây. Ghi riêng thời gian chờ ngắt câu, ASR, dịch, TTS và lần mở đầu tiên. Đo sự kiện phát thực, đối chiếu bằng thu âm ngoài với câu thử |
| Hoạt động liên tục | Phiên 30 phút không treo, không bị hệ điều hành đóng vì bộ nhớ, không tự thu lại loa | Ghi RAM đỉnh, pin, cảnh báo nhiệt và độ trễ đầu/cuối phiên. Nếu chậm khi nóng, thử giảm luồng, đổi model hoặc điều chỉnh cấu hình tối thiểu |
| Tự chọn chiều | ≥ 95% đúng trên câu rõ, không tự phát sai chiều ở bộ tình huống mơ hồ | Chạy riêng 20 câu rõ mỗi chiều mỗi máy, tính cả lượt yêu cầu chọn lại vào số chưa đúng. Với câu mơ hồ, hỏi người dùng. Tắt tự động cho cặp chưa đạt và giữ hai nút thủ công |
| Giao diện | Đủ 4 bộ chuỗi, không còn khóa dịch thô, thao tác chính dùng được với trình đọc màn hình | Thử ngôn ngữ giao diện khác cặp hội thoại. Rà bằng người bản ngữ, thử chữ lớn, xoay máy và trường hợp từ chối quyền mic |

**Mẫu lưu kết quả** cho từng lượt, dùng ID thay nội dung hội thoại trong báo cáo kỹ thuật.

~~~text
build, device, os, model_version, clip_id, src, dst, mode, noise,
offline, cold_start, asr_ms, translation_ms, tts_ms, end_to_audio_ms,
peak_ram_mb, completed, meaning_score, critical_error, intelligible, failure_stage
~~~

### Quy tắc xử lý lỗi

- **P0** gồm rò rỉ hội thoại, thu mic sau khi dừng, mất dữ liệu hoặc ứng dụng hỏng diện rộng. Dừng phân phối bản lỗi trong phạm vi có thể, cô lập thành phần liên quan, thông báo cho người bị ảnh hưởng khi cần và kiểm tra lại bản vá.
- **P1** gồm một chiều không dịch được, phát sai chiều, lỗi nghiêm trọng về nghĩa còn tái hiện hoặc không dùng được ngoại tuyến dù đủ gói. Chặn phát hành, xác định nguyên nhân, thêm kiểm thử và đo lại các cặp dùng chung thành phần.
- **P2** gồm lỗi hiển thị nhỏ, diễn đạt chưa tự nhiên hoặc cải thiện tiện ích. Ghi tác động, người xử lý và bản dự kiến sửa. Nâng mức lỗi nếu ngăn hoàn thành hội thoại.
- Chỉ ký bản 1.0 khi không còn P0/P1, đủ 24 ô đạt các ngưỡng bắt buộc, đã thử phục hồi bản model tự quản và hoàn tất rà soát giấy phép. Có thể duy trì beta cho một số cặp trong thời gian khắc phục. Chức năng tự động có thể phát hành riêng sau khi đạt chuẩn.

## 6. Nguồn lực, ngân sách và hai kho ứng dụng

### Chuẩn bị sớm để tránh chậm ngày ra mắt

| Thời điểm | Việc cần chuẩn bị | Đầu ra cần giữ |
| --- | --- | --- |
| G0–G1 | Android SDK 35 và Java 17 đã có trong môi trường build. Bố trí [macOS và Xcode để build iOS](https://docs.flutter.dev/deployment/ios), một Android và một iPhone thật. Đặt tên và kiểm tra khả năng sử dụng tên ứng dụng trên hai kho | Hồ sơ máy, bản build thử, danh sách người đánh giá cho sáu cặp, chi phí đi mượn hoặc thuê |
| G2 | Chọn application ID và bundle ID ổn định, thiết lập ký thử, quản lý khóa trong kho bí mật của CI và lưu bản phục hồi an toàn. Tách môi trường thử với phát hành | Quy trình build từ máy sạch, phân quyền phát hành và kiểm thử khôi phục khóa phù hợp từng nền tảng |
| G3–G4 | Đo dung lượng ứng dụng, model, giọng và dung lượng tạm khi nâng cấp. So sánh chi phí phân phối gói tự quản với gói của SDK | Dung lượng tải theo cặp và khi cài đủ bốn tiếng. Hướng dẫn Wi-Fi, tải lại và xóa gói |
| G5–G6 | Xác minh tài khoản, chuẩn bị nhóm thử, trang hỗ trợ và chính sách riêng tư. Rà các thư viện native Android về [64 bit và trang bộ nhớ 16 KB](https://support.google.com/googleplay/android-developer/answer/17492799?hl=en). Kiểm tra lại target API, Xcode, SDK và yêu cầu hiện hành | Bản cài thật từ kênh thử, kiểm kê thư viện, quyền, dữ liệu, mục đích dùng mic và giấy phép |
| G7–G8 | Chốt biểu tượng, ảnh chụp thật, mô tả bốn tiếng, độ tuổi, liên hệ hỗ trợ, đường dẫn quyền riêng tư, ghi công, thị trường và ghi chú cho người duyệt | Trang sản phẩm nêu rõ tải gói lần đầu, giọng cần cài, ngôn ngữ, giới hạn và cách xóa dữ liệu |

**Google Play.** Với [tài khoản cá nhân tạo sau 13/11/2023](https://support.google.com/googleplay/android-developer/answer/14151465?hl=en), lập lịch để ít nhất 12 người tham gia closed test liên tục 14 ngày trước khi xin quyền phát hành chính thức. Nên tuyển 15–18 người Android để dự phòng rút nhóm, cộng thêm người dùng iPhone. Dành thời gian chờ xét quyền phát hành và rà [Data safety](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en) kể cả SDK bên thứ ba.

**Apple.** Đưa bản thử nội bộ lên trước. Dự trù thời gian duyệt bản đầu cho người thử bên ngoài qua [TestFlight](https://developer.apple.com/testflight/). Đối chiếu [App Privacy](https://developer.apple.com/app-store/app-privacy-details/) với lưu lượng mạng thực tế của cả ứng dụng và SDK. Kiểm tra [hướng dẫn xét duyệt](https://developer.apple.com/app-store/review/guidelines/) và các khai báo quyền riêng tư cần thiết trước khi nộp.

Bốn ngôn ngữ trong ứng dụng độc lập với danh sách quốc gia phân phối. Đề xuất mở trước ở Việt Nam nếu có thể hỗ trợ người dùng tại đây. Trước khi chọn thêm thị trường, kiểm tra khả năng tải gói, dịch vụ phụ thuộc, kênh phân phối và quy định tại địa phương. Kiểm tra lại các điều kiện của cả hai kho gần ngày gửi.

### Chi phí và nhân sự

| Khoản | Cách lập dự toán |
| --- | --- |
| Tài khoản phát hành | [Google Play Console](https://support.google.com/googleplay/android-developer/answer/6112435?hl=en) 25 USD một lần và [Apple Developer Program](https://developer.apple.com/help/account/membership/program-enrollment) 99 USD/năm. Nếu đăng ký mới cả hai theo mức chuẩn, phí tài khoản năm đầu khoảng **124 USD**, chưa tính thuế hoặc chênh lệch địa phương |
| Thời gian lập trình | 720 giờ cơ sở + 80 giờ dự phòng. Theo dõi giờ thực tế từng tuần. Số tuần kỹ thuật còn lại bằng số giờ ước tính còn lại chia số giờ có thể làm mỗi tuần |
| Người đánh giá | 1.200 lượt × 1–2 phút/lượt, cộng chấm lại 20%, khoảng 24–48 giờ đánh giá. Dự toán riêng cho soạn câu, dịch tham chiếu, thu âm, xử lý bất đồng và kiểm tra giao diện. Nhân số giờ với đơn giá đã thỏa thuận |
| Thiết bị và vận hành | Ưu tiên mượn máy, lấy báo giá Mac, máy thử, CI macOS, tên miền, hỗ trợ và lưu trữ gói nếu cần. Chi phí truyền gói tự quản phụ thuộc số lượt tải kể cả tải lại × dung lượng × đơn giá |
| Bản quyền | Có thể phát sinh phí model, giọng hoặc công cụ. Đánh giá trước G2. Không coi toàn bộ chi phí phát triển là 124 USD |

### Quyết định sau khi phát hành

- **Sau 30 ngày**, tổng hợp tỷ lệ tải gói thành công, phiên đầu hoàn thành, lỗi theo thiết bị và cặp dịch từ báo cáo kho ứng dụng, phản hồi tự nguyện hoặc thử nghiệm có đồng ý. Ưu tiên bản vá cho ba vấn đề phổ biến nhất.
- **Sau 60 ngày**, thử cải thiện cặp yếu nhất, giảm kích thước tải và độ trễ. Chỉ thay model sau khi chạy lại bộ hồi quy. Đánh giá nhu cầu quay lại bằng khảo sát nhóm beta sau 7 và 30 ngày.
- **Sau 90 ngày**, quyết định giữa cải thiện hội thoại tự động, thêm từ vựng chuyên ngành hoặc mở rộng thị trường dựa trên nhu cầu và chi phí hỗ trợ. Xem xét mô hình thu phí sau khi kiểm tra lại quyền thương mại. Duy trì bản dịch cơ bản ngoại tuyến theo phạm vi đã công bố.

## 7. Lịch 10 ngày làm việc đầu tiên

Giả định 4 giờ/ngày, 5 ngày/tuần. Có thể đổi thứ tự nếu chờ người phỏng vấn hoặc thiết bị. Đây là lịch thực hiện P01–P05, đã tính trong 40 giờ của G0.

| Ngày | Công việc trong 4 giờ | Kết quả có thể kiểm tra |
| ---: | --- | --- |
| 1 | Viết mục tiêu một trang, chọn ba kịch bản, mời người phỏng vấn và đặt lịch dùng Mac, Android, iPhone | Danh sách thiết bị, người tham gia và lịch xác nhận |
| 2 | Phỏng vấn nhóm đầu, quan sát họ dịch một câu hỏi số thùng và sửa số lượng | Ghi chú ẩn danh và ba điểm vướng lớn |
| 3 | Hoàn thành 5–8 cuộc phỏng vấn, chốt người dùng chính, ưu tiên tình huống mất mạng | Phạm vi 1.0 và những tính năng hoãn |
| 4 | Vẽ luồng chọn cặp và tải gói, hai nút hội thoại, sửa và phát lại. Thêm trạng thái thiếu quyền mic | Bản mẫu bấm thử hoặc sơ đồ giấy |
| 5 | Cho ba người thử, chỉnh luồng. Ghi thông số máy và kiểm tra công cụ build | Danh sách lỗi trải nghiệm, thiết bị nào còn thiếu |
| 6 | Lập bảng quyền sử dụng cho model, giọng và dữ liệu. Hẹn người song ngữ kiểm tra từng cặp | Bảng thành phần được phép thử, cần làm rõ hoặc loại |
| 7 | Kiểm tra ID và định dạng dữ liệu. Cách ly 100 câu chưa ghép. Tạo thử bản PCM từ mẫu được phép dùng | Danh mục nguồn, codec thực, tệp chuẩn và nhận xét sau khi nghe |
| 8 | Soạn 40 câu thử nhanh, chia đều bốn tiếng. Nhờ kiểm tra ba bản dịch đích mỗi câu | Bảng 40 câu và 120 ô dịch tham chiếu, ghi ô chưa xác nhận |
| 9 | Thu và nghe lại mẫu đã được đồng ý. Đánh dấu số lượng, thời gian, đơn vị và phủ định cần giữ | Bộ thử nhanh tách khỏi bộ đánh giá độc lập |
| 10 | Rà P01–P05, chốt tiêu chí thử G1, ghi rủi ro và lên lịch đo trên hai máy | Quyết định bắt đầu G1 hoặc danh sách phụ thuộc còn thiếu kèm ngày xử lý |

**Kết quả cần xem đầu tiên khi bắt đầu viết code** là một video hoặc buổi trình diễn trực tiếp trên hai máy thật. Mở ứng dụng khi đã tải gói, bật chế độ máy bay, nói một câu, nghe bản dịch, đổi chiều, dừng giữa lượt và thử lại. Ghi cả điểm chưa đạt để quyết định có tiếp tục với bộ công nghệ đã chọn hay không.
