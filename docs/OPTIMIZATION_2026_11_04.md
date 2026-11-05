# Tối ưu TTS và capture — 04/11/2026

Các thay đổi đang ở local của source nhóm; chưa commit/push. Baseline là commit
`3df20a954`. Giữ nguyên model weights, precision, tốc độ đọc, token ceiling và
gate đánh giá. Số liệu ngày 31/10 vẫn là đợt đánh giá đầy đủ 360 input; thử nhỏ ở
đây chỉ kiểm tra và đối chiếu thay đổi hiệu năng trên PC hiện tại.

## Thay đổi đã giữ

1. Piper dùng 4 intra-op threads thay cho 2, inter-op vẫn là 1 và spinning tắt.
   Cả hai voice dùng tối đa 8 thread tăng thêm theo regression test hiện hành.
2. Pipeline nạp và sinh speech thử cho cả hai voice trước Ready, cache tắt trong
   warm-up và được khôi phục sau đó. Không phát speech warm-up và không ghi cache.
   Thiếu voice/backend speech sẽ báo lỗi khởi tạo thay vì Ready rồi lỗi ở câu đầu.
3. Hai biquad HPF chạy recurrence all-pole trong SciPy/native và tính phần output
   bằng NumPy. Giữ coefficients, trạng thái Direct Form II và float32 output;
   không đổi ngưỡng VAD/AEC hay đáp ứng lọc để đổi lấy tốc độ.

## TTS warm, cache tắt

CPU Intel Core Ultra 7 155H, Windows x64, hai voice Piper đang dùng trong source.
Mỗi ngôn ngữ gồm 3 câu ngắn/vừa/dài, lặp 3 lần; không tính câu cold-load đầu.
So với lượt đối chứng 2 threads chạy cùng harness:

| Ngôn ngữ | 2 threads mean (ms) | 4 threads mean (ms) | Giảm |
| --- | ---: | ---: | ---: |
| vi | 198.08 | 129.14 | 34.8% |
| zh | 232.90 | 166.02 | 28.7% |

Profiler ghi khoảng 98% thời gian synthesize warm ở ONNX `session.run`; phonemize
và resample chiếm phần nhỏ. Đã thử thêm 1 thread và thấy chậm hơn. Không thêm cache
mới, không thay nội dung bằng reference và không tăng tốc độ đọc để làm ngắn WAV.
Piper có thành phần sinh ngẫu nhiên; thời lượng waveform giữa các lượt có thể khác
nhẹ. Đây là microbenchmark nhỏ, không phải điểm chất lượng/ngữ nghĩa giọng nói.

## Capture và replay

- Tiền xử lý một frame 30 ms: **0,6184 → 0,0577 ms**, giảm khoảng **90,7%**.
- Baseline chạy từ source được xuất trực tiếp tại commit cũ, cùng model payload;
  bản mới chạy từ working tree. Cả hai dùng 4 WAV, hai chiều, TTS cache tắt và
  native playback bật.
- Cuối lời nói → waveform mean: **4.156,25 → 2.972,50 ms**.
- Cuối lời nói → native playback mean: **5.117,57 → 3.938,07 ms**.
- Cả 4 transcript và 4 bản dịch giống baseline; phát đủ 4 segment, không lỗi/drop.

Baseline chưa prewarm voice nên hai câu đầu mỗi ngôn ngữ phải chịu cold-load TTS.
Bản mới chuyển việc này vào giai đoạn chờ Ready. Vì vậy phần giảm trong replay
không chỉ là tăng tốc ONNX; cần đọc riêng microbenchmark warm ở trên.
Warm-up hai lượt ghi nhận khoảng 28,00 s và 27,56 s; không kết luận khởi động nhanh
hơn từ hai lần chạy riêng có nhiễu hệ thống. Đổi lại, Ready hiện có kiểm tra TTS.

Đã thử PyTorch 2/4/8/16 threads trên 4 WAV cố định. Tất cả transcript/translation
giữ nguyên, nhưng lượt đối chứng 16 threads cuối gần 8 threads về tổng ASR+NMT;
không có cải thiện ổn định đủ rõ để thay cấu hình PyTorch hiện hành.

## Kiểm tra và tái lập

92 test: `OK (skipped=1)`. Test mới kiểm tra thiếu voice không Ready, không ghi
cache warm-up, đáp ứng HPF và trạng thái qua các kích thước frame khác nhau.
Test ngân sách thread Piper, cancellation, playback, dataset và artifact vẫn đạt.
Replay mới có guard Python network; không ghi nhận network attempt. Guard không
thay thế ngắt mạng vật lý hay bao phủ mọi native API.

Từ `DuoVoice/`:

```powershell
.\myenv\Scripts\python.exe test_system.py
.\myenv\Scripts\python.exe benchmarks\optimization_20261104\measure_tts.py --output .system_generated\tts_new.json
.\myenv\Scripts\python.exe benchmarks\optimization_20261104\measure_tts.py --threads 2 --output .system_generated\tts_control2_new.json
.\myenv\Scripts\python.exe benchmarks\run_pipeline_replay.py --pair both --limit 2 --playback --output .system_generated\replay_new.json
```

Harness profiling có kiểm tra speech hữu hạn/không im lặng, tắt cache và từ chối
ghi đè output. `--threads 0` hoặc bỏ tham số dùng cấu hình production hiện hành;
`--threads 1/2/4` tạo session cho phép thử đối chứng, không sửa cấu hình ứng dụng.

Raw JSON, log, WAV và hash nằm trong [optimization_20261104](../benchmarks/optimization_20261104/).
`inventory.json` ghi SHA-256 của từng artifact; `summary.json` tổng hợp số đo.
Các path tuyệt đối gốc trong raw report trỏ đến `.system_generated/optimization_20261104/`;
đối chiếu sang thư mục evidence cùng tên file khi đọc trên máy khác.
Chưa đo lại 360 input, speech quality song ngữ, microphone/acoustic duplex hay
Snapdragon trong lượt đo này. Code sau đó đã đồng bộ vào gói ngày 04/11; xem
[kiểm tra bản đồng bộ](TEST_REPORT_2026_11_04.md). Raw ở đây vẫn thuộc phép đo source nhóm.
