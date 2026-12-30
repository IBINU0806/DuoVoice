# G8 · Kiểm tra trước phát hành

**Trạng thái 30/12/2026** · Chưa mở phát hành. Gói thử 0.7.0 dành cho kiểm tra nội bộ. Không dùng khóa debug làm khóa phát hành. Không đưa khóa, mật khẩu, tài khoản thử hay thông tin người tham gia lên Git.

## P41 · Tạo và kiểm tra bản dựng

Từ thư mục gốc, thiết lập JDK 17 và Android SDK 36 theo [hướng dẫn mobile](../../../mobile/README.md), sau đó chạy trên Windows.

~~~powershell
.\mobile\android\gradlew.bat -p mobile/android :app:lintDebug :app:assembleRelease :app:bundleRelease
python -B tools/mobile_eval/release_check.py mobile/android/app/build/outputs/apk/release/app-release-unsigned.apk mobile/android/app/build/outputs/bundle/release/app-release.aab
~~~

Công cụ kiểm tra ZIP, tài nguyên web, dấu hiệu tệp thử và căn chỉnh LOAD của thư viện ELF 64-bit. Bỏ qua đúng hai baseline profile do Android thêm khi đối chiếu tài nguyên APK. Bản dựng nội bộ đã kiểm tra cả arm64-v8a và x86_64 ở 16.384 byte. Cần chạy trên thiết bị dùng trang 16 KB và kiểm tra APK phân phối thật theo [hướng dẫn Android](https://developer.android.com/guide/practices/page-sizes).

Đã đặt target API 36 theo [yêu cầu Google Play](https://developer.android.com/google/play/requirements/target-sdk). Kiểm tra lại ngay trước ngày nộp. iOS còn chờ xác nhận build, quyền ký, archive, cài mới và nâng cấp. Tham chiếu [yêu cầu Apple](https://developer.apple.com/news/upcoming-requirements/) về Xcode 26 và SDK iOS 26 trở lên. Công cụ Python không xác minh chữ ký hay quyết định khả năng duyệt kho.

## P42–P43 · Điều kiện gửi

- Hoàn tất [ma trận thiết bị](../g6/MATRIX.md) và [thử nghiệm kín](../g7/README.md). Khép mọi lỗi sai hướng, số, mã, quyền mic, mất dữ liệu và kết nối. Kiểm thử bản đã ký với chính model dự kiến phát hành.
- Đối chiếu luồng dữ liệu thực với chính sách riêng tư, tờ khai SDK, thông báo giấy phép và quyền phân phối giọng. Nội dung đã chép có thể còn trong clipboard. Xác minh dữ liệu sử dụng của Google và các SDK trên cả hai nền tảng. Không tuyên bố ứng dụng tuyệt đối không liên lạc với mạng.
- Chuẩn bị mô tả, ảnh thật, thông tin hỗ trợ và hướng dẫn thử cho cả bốn ngôn ngữ. Ghi điều kiện tải trước qua Wi-Fi, dịch vụ giọng tùy thiết bị, Nearby và giới hạn phòng đã đo. Không quảng bá 30 người hay dịch giọng đủ 12 chiều khi thiếu số liệu máy thật.
- Chỉ gửi khi chủ dự án phê duyệt riêng phiên bản, khóa ký, quốc gia, tài khoản và phạm vi phát hành. Cài lại từ kho rồi thử ngắt mạng, đổi quyền mic và thu hồi lịch sử.

## P44–P45 · Khi phát hiện sự cố

Ghi phiên bản, nền tảng, mã tình huống và bước tái hiện bằng dữ liệu giả. Không tự đính kèm câu người dùng. Nếu thu âm ngoài ý muốn, lộ dữ liệu, dịch nhầm chiều hoặc sai con số trọng yếu, dừng mở rộng phân phối, cách ly chức năng và kiểm tra bản sửa với dữ liệu hồi quy cùng mẫu độc lập. Khi cần trở về mã ổn định, phát hành lại từ nguồn đã kiểm chứng với số build cao hơn và đúng khóa. Không dựa vào khả năng hạ phiên bản tại máy người dùng.

Trong 48 giờ đầu sau khi thực sự phát hành, rà lỗi cài mới, nâng cấp, crash, tải gói, giọng đọc, sai chiều và quyền mic. Trong tuần đầu, phân loại phản hồi theo hệ điều hành và cặp tiếng. Chưa có hoạt động giám sát kho hoặc dữ liệu phát hành thực.
