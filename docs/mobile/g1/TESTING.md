# Chạy lại kiểm thử G0 và G1

Chạy từ thư mục gốc. Mọi kết quả ghi vào `.local/`. Dùng bản sao riêng khi ghi nhận xét, vì công cụ tạo lại kết quả thô mỗi lần chạy. Tệp `work-reviews.csv` được giữ khi chạy lại. Không đưa giọng người tham gia hoặc bảng đồng thuận vào bộ thử tự động.

## Kiểm thử không cần điện thoại

Cần Python 3, Node, playwright-core và Chrome. Đặt NODE_PATH tới node_modules nếu dùng thư mục cục bộ. Trên máy Windows của dự án, chạy trong PowerShell.

~~~powershell
$env:NODE_PATH = "$PWD\.local\g1tools\webtest\node_modules"
$env:CHROME_PATH = "C:\Program Files\Google\Chrome\Application\chrome.exe"
python -B mobile/data/generate.py
python -B tools/mobile_eval/quick_g0.py --work
node mobile/tests/g0.test.js
node mobile/tests/meaning.test.js
node mobile/tests/protocol.test.js
node mobile/tests/web.test.js
node mobile/tests/group.test.js
~~~

- G0 mô phỏng gián đoạn khi tải, thử lại, tắt mạng, hai lựa chọn quyền mic, sửa số lượng và đổi lượt ở 12 chiều.
- G1 kiểm tra câu mẫu, định dạng thông điệp Android và iOS, đối chiếu số, phủ định, hủy đọc, phản hồi muộn, giới hạn phòng và xác nhận của đúng người nhận. Bài nhóm dùng 31 trang Chrome, không dùng sóng Bluetooth.
- Để kiểm tra đường truyền thật, ghi số máy mời, số vào được, số nhận đủ, số nghe được, số xác nhận đúng và độ trễ từng lượt ở 2, 5, 11, 20, 30 người nghe. Bắt đầu với phòng đôi. Thử trùng mã, không trùng mã, vào sau, rời phòng và vào lại. Chấp nhận mã khi hai màn hình trùng nhau. Dùng tin giả, không dùng cho điều phối vận hành.

## Dữ liệu âm thanh tổng hợp

Môi trường thử có eSpeak NG, espeakng-loader, NumPy, SciPy, psutil, soundfile và faster-whisper. Thư mục `.local/g1/asr-tiny` và `asr-base` chứa trọng số tương ứng cho faster-whisper, đã tải trước. Chỉ chạy bước này để tạo bộ đo mới. Nếu thay tệp âm thanh hoặc model, chạy lại toàn bộ bước Android trước khi so sánh.

~~~powershell
.\DuoVoice\myenv\Scripts\python.exe -B tools/mobile_eval/synthetic_g1.py synth
.\DuoVoice\myenv\Scripts\python.exe -B tools/mobile_eval/synthetic_g1.py tiny
.\DuoVoice\myenv\Scripts\python.exe -B tools/mobile_eval/synthetic_g1.py base
python -B tools/mobile_eval/android_input.py
~~~

Lệnh cuối chuẩn bị 720 lượt văn bản, thêm 80 bản chép lời nếu đã có kết quả Windows và sao chép 40 WAV 16 kHz mono vào androidTest. Chạy lại sau khi dọn thư mục build. Không đưa mẫu cá nhân vào đây.

## Android giả lập riêng

Dùng JDK 17, SDK 35, Gradle 8.11.1, máy ảo AOSP x86-64 và giọng ngoại tuyến đã cài. Đợt thử này dùng [eSpeak NG 1.52.0](https://github.com/espeak-ng/espeak-ng/releases). Cấu hình ANDROID_HOME và PATH cho adb. Kiểm tra `adb devices` và chỉ định chính xác máy ảo. Ví dụ dưới đây dùng emulator-5576.

~~~powershell
.\.local\g1tools\gradle-8.11.1\bin\gradle.bat -p mobile/android :app:assembleDebug :app:assembleDebugAndroidTest
adb -s emulator-5576 install -r mobile/android/app/build/outputs/apk/debug/app-debug.apk
adb -s emulator-5576 install -r mobile/android/app/build/outputs/apk/androidTest/debug/app-debug-androidTest.apk
~~~

Chạy từng pha bằng `adb -s emulator-5576 shell am instrument -w -e phase ui app.onevoice.work.test/app.onevoice.work.PilotRunner`, thay `ui` bằng tên pha. Kiểm tra `INSTRUMENTATION_CODE: -1` và không có exception. Chỉ lấy tệp sau khi pha đó thành công. Tệp `files/g1-ui.json` nằm trong vùng riêng của app, đọc bằng `adb -s emulator-5576 shell run-as app.onevoice.work cat files/g1-ui.json`. Lưu nguyên JSON bằng UTF-8. Không dùng chuyển hướng UTF-16 của Windows PowerShell 5.

| Pha | Chuẩn bị | Tên bản sao trong .local/g1 |
| --- | --- | --- |
| prepare | Wi-Fi. Trên máy ảo mới, tải ba gói, xóa rồi tải lại gói Hàn nếu chưa có trước lượt chạy | prepare.json |
| offline | Dừng hẳn ứng dụng sau khi tải, bật chế độ máy bay và tắt cả Wi-Fi | offline-latest.json |
| ui | Vẫn tắt mạng, đã cấp mic cho app trong máy ảo. Dùng ảnh AOSP thiếu Google Play services. Thu hồi quyền sau thử | ui-latest.json |
| tiny, base | Chạy riêng từng model qua bộ đo Android có Sherpa, vẫn tắt mạng | android-tiny.json, android-base.json |

Pha ui giả định đã tải gói và thử trường hợp ML Kit làm mất số 3 trong câu hỏi về thùng hàng. Nếu bản model mới dịch đúng số, xem lại câu trả về trước khi kết luận ứng dụng sai. Bài web mô phỏng riêng lỗi mất số để kiểm tra cơ chế cảnh báo độc lập với model.

Hai pha giọng cần `.local/g1/sherpa.aar` (sherpa-onnx 1.12.20), build lại gói androidTest với `-PpilotAsr` và cài lại gói test. Trong `files/` riêng của app thử cần đủ `tiny-encoder.int8.onnx`, `tiny-decoder.int8.onnx`, `tiny-tokens.txt` và ba tệp tương ứng tiền tố `base-`. Không phân phối các tệp này trong APK. Khôi phục mạng của máy ảo sau khi đo. Các thành phần thử cục bộ và khóa ký không lưu trên Git.

## Tổng hợp kết quả

Khi đã có đủ dữ liệu, chạy `python -X utf8 -B tools/mobile_eval/report_g1.py`. Công cụ dùng Python chuẩn và Node, đối chiếu mã câu với bộ đầu vào rồi áp quy tắc cảnh báo đang chạy trong app. Nó xuất `.local/OneVoice-G1-results.zip` gồm số đo, 720 dòng dịch, 160 dòng nhận giọng và kết quả giao diện Android. Không chứa âm thanh.

Sao chép **translations.csv** trước khi chấm. Lọc `digits_changed=True` và `flags` trước, sau đó kiểm tra cả các câu chưa được cảnh báo. Với từng chiều, người song ngữ đối chiếu câu gốc, tham chiếu dự thảo và kết quả, đánh dấu ý nghĩa, đơn vị, phủ định, mã người duyệt và lý do. Cần đánh giá riêng các câu có thể gây hiểu sai ca, số lượng hay vị trí. Không dùng các khung đã sửa để công bố độ chính xác trên tập độc lập.
