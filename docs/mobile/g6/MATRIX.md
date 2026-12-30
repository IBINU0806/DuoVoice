# G6 · Ma trận kiểm tra thiết bị (bản nháp)

`tools/mobile_eval/stability.py` là công cụ Python chuẩn, không cần gói bên ngoài. Công cụ tạo CSV chỉ có hàng tiêu đề và chấm các lượt đo do nhóm kiểm thử ghi. Công cụ không tạo dữ liệu đo giả, không chứa thông tin người tham gia và không gửi dữ liệu đi đâu.

## Tệp CSV

Dùng lệnh dưới đây để tạo tệp mới. Lệnh giữ nguyên các tệp đã có.

```powershell
python -B tools/mobile_eval/stability.py template .local/g6/device-checks.csv
```

Các cột gồm `sample_id`, `device_code`, `platform`, `direction`, `scenario`, `start_latency_ms`, `asr_ms`, `mt_ms`, `tts_ms`, `pass_fail`, `meaning_review_status` và `critical_error_review_status`. Dùng mã mẫu và mã thiết bị thay cho nội dung hội thoại hoặc thông tin cá nhân. Nền tảng là `android` hoặc `ios`. Chiều có dạng `vi>en`. Kịch bản cần ghi rõ điều kiện có thể lặp lại, chẳng hạn `offline-warm` hoặc `offline-cold`.

Một mã thiết bị đại diện cho đúng một thiết bị vật lý và chỉ được gắn với một nền tảng. Dùng mã khác nhau cho Android và iOS. `sample_id` phải duy nhất trong từng tổ hợp thiết bị, nền tảng, chiều và kịch bản. Công cụ từ chối mã thiết bị dùng chéo nền tảng và ID mẫu trùng trong cùng một ô.

`start_latency_ms` đo từ lúc người nói kết thúc câu tới lúc âm thanh đầu tiên thực sự phát ra loa, theo định nghĩa độ trễ trong roadmap. Ghi riêng thời gian ASR, dịch máy (`mt_ms`) và TTS theo mili giây. Trạng thái kỹ thuật là `pass` hoặc `fail`. Trạng thái rà nghĩa là `pass`, `fail` hoặc `pending`. Chỉ dùng `pass` khi người rà song ngữ chấm 4–5 theo thang trong roadmap. Trạng thái lỗi trọng yếu là `clear`, `open` hoặc `pending`. Để trống hoặc ghi `pending` nếu chưa đo hoặc chưa rà. Những hàng này không thể được tính là đạt.

## Chấm từng ô

```powershell
python -B tools/mobile_eval/stability.py score .local/g6/device-checks.csv
```

Mặc định, một ô là tổ hợp thiết bị, nền tảng, chiều và kịch bản. Mỗi ô cần đúng 50 hàng. Ngưỡng roadmap áp dụng riêng cho từng ô. Cần ít nhất 49/50 lượt kỹ thuật đạt. Cần ít nhất 45/50 lượt rà nghĩa đạt. Không được còn lỗi trọng yếu đang mở. Trung vị độ trễ phải không quá 2.000 ms và p95 không quá 5.000 ms. Mỗi lượt cần đủ bốn số đo thời gian. Thiếu hàng, thiếu kết quả, trạng thái chờ rà soát hoặc không đạt ngưỡng sẽ chặn ô.

Có thể đặt số ô dự kiến để phát hiện ô vắng mặt. Ví dụ này yêu cầu đúng 24 ô:

```powershell
python -B tools/mobile_eval/stability.py score .local/g6/device-checks.csv --expected-groups 24
```

## Chấm ma trận đầy đủ

```powershell
python -B tools/mobile_eval/stability.py score .local/g6/device-checks.csv --matrix
```

Chế độ ma trận yêu cầu đủ 12 chiều cho từng tổ hợp thiết bị, nền tảng và kịch bản xuất hiện trong CSV. Mỗi kịch bản cũng phải có cả Android và iOS. Hai nền tảng phải dùng mã thiết bị riêng. Vì vậy, một kịch bản có một thiết bị Android và một thiết bị iOS sẽ tạo 24 ô. Mỗi ô vẫn cần đủ 50 lượt, kết quả và trạng thái rà soát, đồng thời phải đạt các ngưỡng. Thiếu chiều, thiếu nền tảng, ID trùng, mã thiết bị dùng chéo nền tảng hoặc trạng thái `pending` đều chặn kết quả. Có thể dùng thêm `--expected-groups` nếu muốn kiểm tra số ô dự kiến.

Mã thoát là 0 khi tất cả ô được chấm đều đạt. Mã thoát là 2 khi thiếu dữ liệu, ma trận chưa đủ, có lỗi dữ liệu hoặc có ô không đạt. Dùng `--matrix` để kiểm tra độ phủ của ma trận, không chỉ các ô đã chọn.

Đây chỉ là một phần của đánh giá G6. Cột `first_listen_status` cần ít nhất 45/50 lượt `pass` khi người nghe chưa nhìn chữ có thể nhắc lại đúng ý và số ngay lần đầu. Dùng `fail` khi nghe sai và `pending` nếu chưa nghe thử. Công cụ cũng không đo phiên ổn định 30 phút, RAM, pin, nhiệt hoặc toàn bộ điều kiện phát hành. Kết quả không chứng nhận hoàn thành G6 và không tự cho phép phát hành.

## Tự kiểm tra

```powershell
python -B tools/mobile_eval/stability.py self-test
```

Tự kiểm tra dùng dữ liệu trong bộ nhớ và thư mục tạm tự xóa. Kiểm tra gồm mẫu chỉ có tiêu đề, ID trùng, mã thiết bị dùng chéo nền tảng, ma trận đầy đủ với mã thiết bị riêng cho Android và iOS, ma trận thiếu nền tảng, ma trận thiếu chiều, ô chưa rà, nhóm thiếu lượt và lỗi trọng yếu đang mở. Không tạo kết quả đo lưu lại.
