# Nhận dạng mic và xử lý câu dài — 04/11/2026

Báo cáo phép đo trên repository nhóm trước publish. Code đã được đồng bộ sang gói
submission ngày 04/11; kiểm tra gói mới tại [TEST_REPORT_2026_11_04](TEST_REPORT_2026_11_04.md).
Raw evidence: [long_speech_20261104](../benchmarks/long_speech_20261104/).
Giữ nguyên đợt đánh giá đầy đủ 360 input ngày 31/10. Các phép thử nhỏ dưới đây
không thay thế WER/CER hoặc latency của một lần đánh giá đầy đủ trên source mới.

## Vấn đề người dùng quan sát

Nhận dạng khi nói trực tiếp đôi lúc sai; câu dài có cảm giác chờ TTS lâu. Câu mẫu:

> Chào buổi sáng. Hôm nay chúng ta kiểm tra thiết bị đóng gói ở dây chuyền A trước, rồi mới phân công sản xuất.

Chưa có bản thu mic thật của tình huống lỗi. Câu này được đọc bằng Piper Việt để
chẩn đoán; kết quả từ audio tổng hợp không chứng minh độ chính xác với giọng người
dùng, mic, tiếng ồn hoặc tiếng vọng thực tế.

## Thay đổi và bằng chứng

### Tiền xử lý mic và lựa chọn ASR

`process_for_asr` từng trừ trung bình riêng từng frame 30 ms rồi mới high-pass.
Cách này làm tín hiệu phụ thuộc vị trí chia frame và có thể tạo bước nhảy ở biên.
Đã bỏ bước trừ trung bình từng frame; bộ high-pass có trạng thái vẫn loại DC.
Regression dùng tín hiệu có DC và hai thành phần tần số: trước sửa, xử lý nguyên
đoạn và xử lý theo frame lệch tối đa khoảng 0,01251; sau sửa đạt cùng kết quả trong
sai số float của test. Không đổi ngưỡng VAD, noise gate hay hệ số high-pass.

Thử CTranslate2 PhoWhisper trên 5 WAV Việt thật: VM-1506, VM-6250, VM-1475,
VM-4565, VM-9853. Chọn ba file dài nhất và hai file ngắn nhất trong khoảng 5–28 s;
không lấy VM-0383 vì đã có cảnh báo alignment trong đợt trước. Đây là tập chẩn
đoán được chọn có chủ đích, không phải tập đánh giá đại diện.

| Cấu hình trên tiền xử lý cũ | WER gộp | Thời gian ASR trung bình |
| --- | ---: | ---: |
| Beam 1, không prompt | 23/108 = 21,30% | 2.421 ms |
| Beam 3, không prompt | 23/108 = 21,30% | 2.967 ms |
| Beam 5, không prompt | 23/108 = 21,30% | 3.233 ms |
| Beam 3, prompt domain hiện có | 23/108 = 21,30% | 4.014 ms |

Giữ beam 1 và prompt tắt. Sau sửa tiền xử lý, cùng 5 WAV vẫn có 23/108 lỗi từ;
chưa có bằng chứng WER giảm. Câu tổng hợp của người dùng có 0 lỗi từ theo phép
chuẩn hóa hiện hành trước và sau. Các lượt đo không lặp nhiều lần, nên chênh lệch
latency chỉ là quan sát chẩn đoán. Xem `asr_sweep.json`, `after.json` và script/log
đi kèm để đọc nguyên văn transcript, reference và thời gian từng mẫu.

Nhánh Whisper Transformers được tăng trần từ 64 lên 444 token mới trong cửa sổ
decoder 448 vị trí; giảm ngân sách theo prompt nếu bật. Điều này không làm model
nhận dạng mọi câu đúng, không bỏ giới hạn decoder hoặc cửa sổ audio 30 s.
Nhánh CTranslate2 tiếng Việt không dùng trần Transformers 64 token cũ.

### Giảm chờ âm thanh đầu tiên

Live pipeline và hai luồng thử trong GUI dùng chung `synthesize_speech`:

- Sau ASR và NMT hoàn chỉnh, chia TTS theo dấu câu/mệnh đề và giới hạn mềm
  160 ký tự Việt hoặc 80 ký tự Trung; giữ nguyên nội dung và token số.
- Phát cụm đầu ngay khi sinh xong, tiếp tục sinh các cụm sau; có backpressure
  để không làm đầy hàng đợi loa. Ngắt phát hủy các cụm còn lại.
- Giữ một waveform đầy đủ để xuất WAV/callback đúng một lần, không phát lại
  toàn bộ ở cuối. Câu ngắn một cụm tiếp tục dùng đường xử lý đơn giản.
- `prewarm_tts_cache.py` và live sử dụng cùng quy tắc chia cụm/cache.

Với bản dịch NLLB thực của câu mẫu, `您好,今天我们先检查A线的包装设备,然后再分配生产.`,
Piper đã nạp, cache tắt:

| Phép đo | Trước | Sau |
| --- | ---: | ---: |
| Âm thanh đầu tiên sẵn sàng từ lúc gọi TTS | 280,39 ms, cả câu | 57,80 ms, cụm đầu |
| Tổng thời gian tính toán sinh TTS | 289,89 ms | 355,83 ms, 3 cụm |
| Wall time hoàn tất helper, gồm chờ hàng đợi loa | Không đo tương đương | 2.096,67 ms |
| Từ lúc gọi TTS đến bắt đầu phát theo driver | Không đo | 821,32 ms |

Đây là một phép đo, không phải mức tăng tốc chung. Tổng chi phí sinh tăng do chia
cụm; khoảng nghỉ/chi phí mở stream theo cụm có thể khác đọc nguyên câu. Mốc 57,80
ms chưa gồm ASR, NMT, endpoint hoặc độ trễ thiết bị. Mốc driver không đo acoustic
onset. Trong lượt chẩn đoán riêng, ASR câu tổng hợp mất khoảng 2,17 s và NMT câu
gốc mất 2,77 s; không cộng các lượt đo riêng thành số E2E.

`tts_ms` nay là tổng thời gian sinh các cụm, `tts_first_chunk_ms` là thời gian
đến cụm đầu sẵn sàng, `tts_wall_ms` gồm cả backpressure playback. Vì full WAV được
ghép sau khi các cụm đã được enqueue, `speech_end_to_waveform_ms` có thể gồm thời
gian chờ phát; không so trực tiếp với số của đường sinh toàn bộ trước phát cũ.

### Giới hạn NMT và bảo toàn phần cuối

Trước sửa, tokenizer cắt nguồn ở 256 token và decoder chỉ sinh tối đa 64 token
mới. Một đoạn Trung 122 token trong `translation_before.json` đã dừng ở câu Việt
“Người điều hành phải kiểm tra áp suất dầu,”, chưa gặp EOS, mất phần còn lại.

Nay token hóa không cắt ngầm; từ chối nguồn vượt 1024 token. Decoder có ngân sách
512 token mới và kiểm tra kết thúc; chạm trần hoặc chưa kết thúc thì báo lỗi để
chia đoạn, không trả phần đầu như bản dịch hoàn chỉnh. Cùng đoạn thử đã dịch đến
phần báo cáo cho trưởng nhóm, khoảng 8,18 s so với 3,44 s của bản bị cắt trước đó.
Tăng thời gian này là để sinh phần nội dung trước đây bị bỏ, không phải tối ưu tốc
độ. Chất lượng từ ngữ vẫn cần người song ngữ đánh giá; ví dụ lời chào “buổi sáng”
trong câu Việt mẫu vẫn được NLLB dịch chung thành “您好”. Không chèn reference hoặc
phrasebook thay dự đoán của model.

## Kiểm tra sau sửa

- Regression: 103 test, OK, 1 skip vì Windows không có `socket.sendmsg`.
- Test mới bao gồm tính liên tục tín hiệu, giữ đuôi đoạn dịch, nguồn quá dài,
  decoder chưa kết thúc, phát trước khi sinh hết, giữ token số, không phát lại sau
  ngắt, backpressure có thể hủy, và giữ timestamp bắt đầu của cụm đầu.
- Rà soát code độc lập đã kiểm tra lại hai lỗi chia token số và race khi ngắt ngay
  trước enqueue; không còn blocker được ghi nhận trong phạm vi rà soát.
- Model thật, input pacing thời gian thực, native playback, cache tắt: 4 WAV từ
  BTC (VM-0223/VM-0237 mỗi chiều), 4 kết quả, 4 WAV đầy đủ, cả 4 bắt đầu phát;
  không lỗi, không frame drop, không từ chối utterance. `replay.json` và phân tích
  đều `passed=true`. Hai câu nhiều cụm có 3 cụm/câu, không xuất 3 WAV riêng.
- Wrapper: 77,531 s, sampled process-tree peak RSS 5.224.882.176 byte; source ổn
  định trong lượt đo. Python network guard bật, không ghi nhận network attempt;
  native library/subprocess nằm ngoài phạm vi bảo đảm của guard.

Các bản sao raw giữ nguyên byte, gồm cả log warning và đường dẫn output gốc.
`diagnose.py` và `baseline_translation.py` chạy trước thay đổi liên quan; chạy lại
chúng trên source hiện tại sẽ đo cấu hình mới, không tái tạo baseline cũ. Scripts
ghi output cùng thư mục và từ chối ghi đè: hãy sao chép sang thư mục output mới
có cùng độ sâu khi tái lập chẩn đoán. Replay dùng runner hiện hành:

```powershell
.\myenv\Scripts\python.exe -m unittest discover -s tests -v
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\long_speech_new\replay.json
.\myenv\Scripts\python.exe benchmarks\analyze_replay.py --input .system_generated\long_speech_new\replay.json --output .system_generated\long_speech_new\analysis.json
```

Replay có hash runtime tại thời điểm chạy; sau replay chỉ sửa lời giải thích trong
docstring/comment ASR và config, không đổi hành vi. Chưa chạy lại toàn bộ 360 input, chưa đo
mic vật lý, chưa đánh giá hội thoại/tiếng vọng và chưa có điểm chất lượng dịch ngữ
nghĩa mới. Bước đánh giá tiếp theo cần bản thu mic thật của các câu lỗi để phân
biệt lỗi âm đầu/cuối, khoảng nghỉ VAD, tiếng ồn/echo và lỗi từ vựng của model.
