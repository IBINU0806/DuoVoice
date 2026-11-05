# Xử lý đơ GUI và tiếng ồn nền — 05/11/2026

Người dùng gặp cả cửa sổ không bấm được; tiếng ồn chính là quạt, máy lạnh hoặc
máy chạy đều. Báo cáo ghi kết quả kiểm tra cục bộ trước đợt đồng bộ/publish.

## Chẩn đoán GUI

Đã tái hiện một lỗi phần mềm bằng Tk và khóa pipeline thật, không cần model hay
thiết bị: capture giữ `_capture_lock` → callback âm lượng gọi `root.after` và
chờ main thread; main thread đổi chế độ ngôn ngữ → chờ `_capture_lock`.
Hai luồng chờ nhau, cả cửa sổ không phản hồi. Test trước sửa bị timeout 8 giây;
sau sửa hoàn tất. Đây là lỗi phù hợp với hiện tượng, chưa phải kết luận chắc
chắn về lần chạy của người dùng vì lần đó chưa có log.

Thay đổi: worker gửi sự kiện qua hàng đợi Python, chỉ main thread thao tác Tk;
âm lượng chỉ giữ bản cập nhật mới nhất và mỗi lượt GUI xử lý tối đa 64 sự kiện.
Đóng app dọn worker ở background để main thread tiếp tục phản hồi.

Đo tại thời điểm kiểm tra khi app đã đóng: RAM 15,71 GiB, khả dụng 2,63 GiB,
CPU trong 1 giây 4,9%. Đây không phải số đo lúc đơ; RAM trống thấp có thể làm
nạp model chậm nhưng không đủ căn cứ để quy lỗi cho máy. Buffer có giới hạn,
không thấy hàng đợi tự tăng RAM vô hạn. AEC+HPF 300 frame ×30 ms không nạp model:
P95 0,084 ms không reference và 3,71 ms có reference; không chứng minh toàn app
đủ nhanh khi hệ thống chịu tải.

## Dấu vết khi còn tái diễn

GUI tạo log riêng ở `cache/diagnostics/gui_*.log`, ghi RAM lúc mở. Heartbeat từ
main thread reset bộ hẹn giờ; khi thiếu heartbeat 10 giây, watchdog native ghi
stack các thread vào file, không thu audio hay transcript. Timer chỉ có một
owner trong process. Chi phí reset đo 200 lần: median 0,072 ms, P95 0,168 ms;
GUI gọi khoảng một lần mỗi giây. Lỗi tạo log không được ngăn app khởi động.

Cơ chế dùng [faulthandler của Python](https://docs.python.org/3.12/library/faulthandler.html#faulthandler.dump_traceback_later).
Log stack cho biết vị trí luồng đang chờ, không tự kết luận mọi lần timeout là
deadlock. Các thay đổi không thêm model, dependency hay dịch vụ mạng.

## Tiếng ồn nền

Giữ một thay đổi nhỏ: hệ số noise-floor ở nhánh tiếp tục lời nói từ 1,35 lên
1,7. Nhánh peak hiện nhận từ 80% ngưỡng, nên trước đây chỉ cần RMS nhiễu vượt
1,08 lần nền là lại reset khoảng nghỉ; biến động thông thường của quạt có thể
giữ câu mở. Ngưỡng mới tạo biên an toàn hơn, không thêm model, FFT hay phép lọc.
Ngưỡng nền tuyệt đối cho phòng yên tĩnh vẫn giữ nguyên.

Phép đo đối chiếu 8 WAV Việt/Trung, thêm nền tổng hợp cùng seed, cùng mức nói
chuẩn hóa, 2 loại nền ×3 SNR =48 trường hợp. Tiêu chí đạt: chốt được segment và
giữ ít nhất 95% năng lượng lời nói gốc, không phải điểm ASR:

| Nền mô phỏng | SNR | Trước | Sau |
| --- | --- | ---: | ---: |
| Quạt/máy chạy đều | 20 dB | 1/8 | 8/8 |
| Nhiễu broadband | 20 dB | 1/8 | 8/8 |
| Quạt/máy chạy đều | 10 dB và 5 dB | 0/16 | 0/16 |
| Nhiễu broadband | 10 dB và 5 dB | 0/16 | 0/16 |
| Sạch/âm lượng nhỏ, nhóm control | — | 16/16 | 16/16 |

Raw: `.system_generated/noise_20261105/segmentation_probe.json`; noise tổng hợp
và active-speech RMS dùng để đặt SNR không thay cho thu âm quạt thực.

Probe ASR/LID thật bằng venv dự án trên 4 WAV: câu sạch trước/sau có transcript
giống nhau 4/4; quạt 20 dB có kết quả chốt câu 1→4/4 và nhận đúng ngôn ngữ 4/4;
broadband 20 dB cũng 1→4/4 và 4/4 đúng ngôn ngữ. Hai câu Việt dưới tiếng quạt có
transcript giống sạch; hai câu Trung giữ cùng từ, khác dấu câu. Vẫn còn lỗi sẵn
có của model, ví dụ “Bạn đã mang hộ chiếu chưa?” nhận thành “bạn xem hộ chiếu
chưa.” Không dùng probe nhỏ này để tuyên bố giảm WER/CER.

Raw: `.system_generated/noise_20261105/real_asr_probe.json`.

Đánh đổi còn lại: âm cuối quá nhỏ gần bằng nền có thể bị tính vào khoảng nghỉ.
Test giữ đuôi giọng nhỏ đã qua, nhưng không bảo đảm mọi vùng giọng. Không đổi
ngưỡng khởi phát, không thêm thời gian chờ hiệu chuẩn, không bật neural denoiser.
Một thử nghiệm phân loại nền bằng FFT giúp nhiều ca mô phỏng hơn nhưng tăng
logic và rủi ro nhầm phụ âm xát với nhiễu; không giữ trong source. Ở mức 10/5 dB,
noise lớn có thể làm nhận sai trạng thái ngay lúc mở mic; thay đổi nhỏ lần này
chưa khắc phục. Cần đo mic thật trước khi chọn phương án mạnh hơn.

## Kiểm chứng cuối

- Regression cuối: **173 test, OK, 1 skip** (`socket.sendmsg` trên Windows),
  chạy bằng venv dự án với Tcl/Tk được cấu hình như lượt kiểm tra trước.
- `pip check`: không có dependency hỏng; `git diff --check`: không có lỗi.
- Ba test GUI mới kiểm tra deadlock với khóa capture thật, đóng cửa sổ không
  chờ inference trên main thread, và burst 5.000 meter callback chỉ giữ trạng
  thái mới nhất mà vẫn hiển thị thông báo lỗi.
- Hai test watchdog chạy subprocess, xác nhận stall tạo stack và heartbeat/
  shutdown không báo hang giả. Hai test noise giữ endpoint dưới nền nhiễu và
  phần đuôi nói nhỏ. Các test cũ về audio/cancellation/TTS vẫn qua.
- Review độc lập GUI/watchdog không còn finding cần sửa. Đánh giá threshold
  noise dựa trên bộ thử đối chiếu nêu trên, không chỉ đọc hệ số trong source.

Log: `.system_generated/freeze_noise_20261105/regression_final.log`.

Lần thử trên mic/loa thật với quạt của người dùng chưa được lặp lại trong phiên
kiểm tra này. Khởi động lại app để dùng source mới; nếu còn đứng, log ở
`cache/diagnostics/` giúp phân biệt luồng Tk, inference, audio driver và tải máy.
