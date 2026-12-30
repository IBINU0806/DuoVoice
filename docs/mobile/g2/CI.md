# CI mobile

Workflow `.github/workflows/mobile-ci.yml` chạy khi có thay đổi trong `mobile/`, trong chính workflow hoặc tài liệu CI. Có thể chạy thủ công từ GitHub Actions.

Workflow chạy mọi bài kiểm thử JavaScript lần lượt trong thư mục mobile/tests, build APK debug bằng Gradle wrapper với Java 17 và Android SDK 35, rồi tạo project iOS bằng XcodeGen, cài CocoaPods và build cho iOS Simulator với tắt ký mã. Build iOS chỉ xác nhận biên dịch. Bước này không tạo IPA, không kiểm tra thiết bị thật hay quyền ký phát hành.

CI chỉ cần quyền `contents: read`, không dùng secrets, không upload artifact và không cache dữ liệu ứng dụng. Cache Gradle do `setup-java` quản lý chỉ phục vụ dependency build. Các bước tải công cụ và thư viện cần kết nối mạng của runner GitHub. Nếu dependency upstream hoặc phiên bản runner thay đổi, build có thể cần cập nhật.
