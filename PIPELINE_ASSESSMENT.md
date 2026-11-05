# Đánh giá pipeline, full-duplex và voice cloning

Đánh giá dựa trên source sau sửa và log chạy thật trong `benchmarks/`. Các số đo
là của PC Windows này; không suy rộng thành số đo Snapdragon hoặc môi trường nhà máy.

## Những gì đã được sửa

| Vấn đề | Cách xử lý |
| --- | --- |
| Âm báo bị coi là lời dịch | Bỏ tone/FSQ giả khỏi TTS. Chỉ Piper/SAPI/Edge tạo speech thật; không có backend thì báo lỗi. Emergency bank chỉ nhận WAV thu âm thực và khớp nguyên câu. |
| Mất câu khi model đang chạy | Tách capture/endpoint khỏi inference; câu hoàn chỉnh vào hàng đợi có giới hạn. Không xóa audio đang thu sau mỗi bản dịch. |
| Worker trùng sau Start/Stop | Start có tính idempotent; Stop yêu cầu dừng và chờ có giới hạn; không cho restart khi worker cũ còn chạy. Kết quả cũ bị chặn bằng generation. |
| Đảo chiều làm đổi ngôn ngữ của lượt đang chạy | Mỗi utterance giữ riêng cặp ngôn ngữ và thế hệ hội thoại. GUI cũng chụp cặp ngôn ngữ khi bắt đầu tác vụ. |
| Khởi tạo hỏng vẫn báo ready | Tách trạng thái khởi tạo hoàn tất/thành công/thất bại. ASR warm-up chạy qua model bằng tín hiệu không im lặng. |
| AEC bỏ qua playback reference | Cấp PCM đưa vào native writer, dùng ước lượng thời gian từ clock/latency driver; capture giữ timestamp ADC. Ngắt phát thu hồi reference để không khử phần âm chưa phát. |
| Callback loa bị trễ khi chạy model | Sau ba lượt callback underflow, chuyển sang native blocking writer ở worker riêng và giới hạn thread Piper. Underflow nếu xảy ra vẫn là lỗi; thời gian bắt đầu phát là ước lượng driver. |
| Test xóa database thật, báo xanh thiếu căn cứ | Thay bằng bộ regression độc lập; test thất bại trả exit code khác 0. Demo tích hợp không chạy khi chỉ import module. |
| Exporter/cloud lỗi nhưng điền số đẹp | Bỏ `MOCK_SUCCESS`, không tự gán latency/NPU/RAM. Thiếu SDK/model, compile/profile thất bại đều báo lỗi. |
| Tokenizer/model/BLE giả | Không tạo stub model. Vocoder đòi checkpoint đã huấn luyện. BLE chưa có transport thì không báo đã gửi. |
| Ngôn ngữ sai và dữ liệu lệch cột | NLLB dùng đúng FLORES code, cặp không hỗ trợ báo lỗi; parser XLSX bảo toàn ô trống. Live ASR/TTS chỉ nhận Việt–Trung. |
| Phụ thuộc và thông tin nhạy cảm | Cài Piper, tách SDK Qualcomm, pin bản runtime đã kiểm thử, loại phụ thuộc model-zoo xung đột; ignore private key/cache mới. Không tự sửa lịch sử Git hoặc thu hồi token trên tài khoản. |

## Khả năng đáp ứng sơ đồ full-duplex

Sơ đồ hợp lý ở mức kiến trúc. Cần phân biệt ba năng lực:

1. **Vừa thu âm vừa phát lời dịch:** đã tách worker và hàng đợi để thực hiện.
2. **Ngắt lời có kiểm soát:** có generation/cancellation; tùy chọn barge-in hủy cả
   response đang chờ TTS, không chỉ waveform đã bắt đầu phát. Mặc định tắt để việc
   nói câu tiếp theo không vô tình xóa bản dịch câu trước.
3. **Full-duplex âm học ổn định:** chưa được xác minh. Cần kiểm thử loa/mic thật,
   echo có độ trễ, clipping, reverberation, double-talk, tiếng ồn và lệch clock.

AEC NLMS hiện tại là baseline để kiểm tra luồng reference, không phải AEC3 đã
hiệu chuẩn. Filter chỉ mô hình hóa được một cửa sổ echo hữu hạn; tìm tương quan
trong filter không thay thế đo độ trễ thiết bị. Không nên bật tự động barge-in
trong môi trường nhà máy chỉ vì test synthetic đã qua.

Đường triển khai tiếp theo phù hợp là đưa WebRTC Audio Processing/AEC3 hoặc DSP
AEC của thiết bị vào lớp audio native, giữ callback nhẹ và đồng bộ render/capture.
WebRTC APM có thể dùng độc lập và hỗ trợ xử lý AEC; API có đường render/reverse
stream và thông tin delay. [Tài liệu WebRTC APM](https://webrtc.googlesource.com/src/+/refs/heads/main/modules/audio_processing/g3doc/audio_processing_module.md)

Hai MEMS không mặc nhiên tách được hai người nói cùng lúc. Nếu yêu cầu là dịch
Việt ↔ Trung đồng thời cho hai người, cần định tuyến microphone/người nói và
luồng output riêng, hoặc speaker separation/diarization đã đánh giá. Bản hiện tại
đổi chiều thủ công, không tự nhận diện hai người nói chồng nhau.

ASR hiện dùng endpoint 450 ms rồi giải mã utterance. Sau khi NMT dịch hoàn chỉnh,
TTS live/GUI sinh và phát từng cụm, giữ một full WAV để xuất; chưa phải token-streaming.
Vì vậy không thể gọi bản hiện tại là simultaneous interpretation dưới 500 ms.
Muốn giảm mạnh độ trễ cần ASR streaming chuyên dụng, chính sách chốt prefix dịch,
TTS phát chunk sớm và kiểm thử việc sửa/dừng bản dịch khi câu nguồn chưa hoàn tất.

Lượt sửa local 04/11 đã bổ sung phát TTS từng cụm, buffer capture có giới hạn chính
xác, hủy GUI request qua các stage và kiểm tra WAV dài; xem
[đối chiếu Phase 3/kế hoạch](docs/PHASE3_REVIEW_AND_PLAN_2026_11_04.md). Đây là các
thay đổi source mới, chưa biến mốc benchmark đầy đủ bên dưới thành số liệu build mới.

## TTS có voice cloning không?

**Hiện tại không.** Piper dùng checkpoint giọng cố định; SAPI/Edge cũng dùng giọng
có sẵn. Random speaker embeddings, mel giả và vocoder chưa huấn luyện không tạo
voice cloning; các nhánh này đã bị loại khỏi runtime. Truyền speaker tùy ý hoặc
generic ONNX/CosyVoice session hiện báo lỗi rõ ràng.

Có thể bổ sung backend clone thật, nhưng cần model hỗ trợ ngôn ngữ đích, reference
audio, conditioning/encoder thật và phép đo similarity/intelligibility. CosyVoice
3 công bố zero-shot/cross-lingual cloning và streaming; danh sách chín ngôn ngữ
chính thức hiện không có tiếng Việt. Không thể suy ra checkpoint đó đã clone tốt
Việt–Trung chỉ từ tên “multilingual”. [Repository CosyVoice chính thức](https://github.com/QwenAudio/CosyVoice)

Đánh giá khách quan: clone tiếng Trung trên PC/GPU là hướng khả thi; giữ cùng giọng
qua cả Việt và Trung cần checkpoint hỗ trợ Việt đã được kiểm chứng hoặc huấn luyện
bổ sung. Chưa có bằng chứng để cam kết clone realtime trên Snapdragon trong repo
này. Nên giữ Piper làm baseline ổn định, thử clone trong môi trường/model riêng,
đo tốc độ, RAM, lỗi phát âm, số/đơn vị và độ giống giọng trước khi thay runtime.
Piper là hệ TTS local; API hiện dùng không nhận reference audio để clone.
[Piper chính thức](https://github.com/OHF-Voice/piper1-gpl)

## Bằng chứng và giới hạn kết quả

Đợt đầy đủ ngày 31/10/2026 là căn cứ hiện hành: 360 đầu vào, 387 đoạn speech
được sinh và bắt đầu native playback, không drop frame/utterance; cache TTS tắt.
Trung bình VAD-end → waveform 3.985,27 ms; → playback theo driver 4.605,46 ms.
WER tiếng Việt theo corpus 18,6785%; CER tiếng Trung 18,6488%. Đây là độ lỗi
nhận dạng so với reference, không phải điểm dịch ngữ nghĩa.

Đọc [evidence index](benchmarks/README.md) để xem raw JSON, 387 WAV, P95, RSS,
cảnh báo reference và 11 cấu hình Qualcomm, gồm cả cấu hình không đạt gate.
Native interrupt nằm tại
`evidence/20261031/native_interrupt/native_interrupt.json`.
Kết quả này không đo acoustic stop latency, full-duplex, hai người nói thật hay
application E2E trên Snapdragon. Không cộng profile encoder thành E2E.

Ngày 03/11 kiểm tra lại source sau dọn: 88 test ở source nhóm, 92 test ở bản nộp,
mỗi suite có 1 test bỏ qua vì API socket không có trên Windows. Replay nhỏ mới
dùng để xác nhận khả năng chạy của gói, không thay thế thống kê 360 đầu vào.
Nội dung dịch vẫn cần đánh giá song ngữ; không thay prediction bằng reference.

## Điều kiện nghiệm thu tiếp theo

Đánh giá trên tập dữ liệu lớn hơn, có người song ngữ kiểm tra câu phủ định, thuật
ngữ, số và đơn vị. Tách cold/warm/cache, ghi rõ phần endpoint/inference/playback.
Chạy liên tục khi tốc độ nói vượt tốc độ suy luận để kiểm tra overload minh bạch.
Sau đó hiệu chuẩn hai MEMS và loopback/AEC trên phần cứng, kiểm tra echo-only,
near-end-only, double-talk và độ trễ ngắt phát trước khi bật barge-in mặc định.
