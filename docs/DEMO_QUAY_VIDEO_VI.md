# Quay demo với source hiện hành

1. Mở README của source hoặc bản nộp; chạy bộ test bằng môi trường tương ứng.
2. Mở GUI, chờ Ready và chọn đúng microphone/loa. Thử cả hai chiều Việt ↔ Trung.
3. Thử file thật bằng `benchmarks/run_pipeline_replay.py --pair both --limit 2 --playback`
   với `--output` trỏ tới thư mục mới. Giữ transcript/dịch sai và log lỗi nếu có.
4. Khi trình bày số liệu, dùng bảng đầy đủ tại `../evidence/README.md`:
   360 đầu vào, 387 đoạn; waveform mean 3.985,27 ms, playback mean 4.605,46 ms.
   Không dùng số liệu cache hay profile encoder để gọi là E2E speech translation.
5. QDC/ADB chỉ chứng minh những gì quan sát trực tiếp: kết nối, nhận dạng phần cứng,
   copy file, hash. Muốn chứng minh inference phải có runner và output thực.
6. AI Hub là component benchmark; giữ các gate FAIL. Không tuyên bố toàn pipeline
   đã chạy trên Snapdragon, acoustic full-duplex hay voice cloning.
7. Replay có guard Python không thay thế video ngắt mạng vật lý. Hai người nói thật,
   nội dung hội thoại và kiểm tra dịch song ngữ cần được thực hiện trong buổi quay.

Đọc `PIPELINE_ASSESSMENT.md` ở thư mục gốc và evidence index để trả lời về giới hạn.
