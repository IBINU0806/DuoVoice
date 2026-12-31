# OneVoice · Bộ câu giao tiếp tại xưởng và công trường

Bản dự thảo dạng văn bản, ngày 25/12/2026. Bốn cột vi, en, ko, zh lần lượt là tiếng Việt, Anh, Hàn và Trung phổ thông giản thể. Mọi câu đều cần người song ngữ duyệt. Không dùng làm quy trình an toàn, lệnh vận hành hoặc bằng chứng chất lượng dịch thực tế.

| Tệp | Phạm vi |
| --- | --- |
| work60 | 60 ý giao tiếp viết riêng, một bộ bốn ngôn ngữ mỗi ý. Có trong app |
| work720 | Mỗi ý triển khai thành 12 chiều dịch, dùng kiểm tra đúng câu và chọn đúng tiếng |
| quick40, quick120 | Chọn 40 ý trong work60, gán 10 câu nguồn mỗi tiếng. Mỗi câu có ba đích. Chỉ dùng thử nhanh |
| test200 | 40 khung câu × 5 biến thể số. Từ 0.8 một số khung đã trở thành mẫu công việc, chỉ dùng làm hồi quy. Có 50 câu nguồn mỗi tiếng. Cột family dùng để nhóm các biến thể có cùng khung |
| test600 | Mỗi câu test200 dịch sang ba tiếng còn lại. Có 50 lượt mỗi chiều. Chạy ở chế độ nhập tự do trên Android và iOS, tổng 1.200 lượt |
| holdout-v1.csv | Bộ dự thảo bổ sung gồm 24 câu nguồn mới, 6 câu mỗi tiếng, tương đương 72 hướng dịch. Chỉ nằm trong gói thử. Chưa duyệt nghĩa hoặc thu giọng. |
| work.js | 12 mẫu điền số trong app. Các trường là chuỗi từ 1–6 chữ số, cho phép số 0 ở đầu. Không áp dụng cho phép tính, số âm hay số thập phân. |

Không cộng các hàng trên để suy ra số câu độc lập. Tập test chỉ kiểm tra giữ số, đơn vị, ý nghĩa và phủ định với biến thể 3, 7, 13, 15, 50. Chưa có giọng ghi thật, tiếng ồn, đánh giá bản ngữ hoặc tập kiểm định độc lập G6. Không sử dụng biến thể cùng khung ở hai phía huấn luyện và kiểm định.

Tạo lại từ thư mục gốc bằng `python -B mobile/data/generate.py`. Dữ liệu gốc là `mobile/web/phrases.js` và `mobile/data/probes.csv`. Đầu ra ở `.local/work-data/`. Giữ đánh giá thủ công ở tệp riêng vì công cụ sẽ ghi lại các CSV và ZIP cùng tên. Câu mẫu phải có cùng thứ tự trên các máy phiên bản OV1. Khi sửa câu hoặc sắp xếp lại cần tăng phiên bản giao thức.

Khi thu giọng, dùng mã người đọc ẩn danh, đồng thuận cụ thể cho mục đích nội bộ và thời hạn xóa. Không ghi tại nơi làm việc khi chưa được phép. Không đưa thông tin khách hàng, tên công ty, số lô thật hoặc chi tiết kỹ thuật riêng vào mẫu. Dùng người nói và nội dung khác cho G6. Đo trong phòng yên tĩnh và tiếng nền đã được phép sử dụng, không tạo tình huống nguy hiểm tại hiện trường.
