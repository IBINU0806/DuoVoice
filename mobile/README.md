# OneVoice Work · bản thử 0.15.1-pilot

Dành cho người lao động, tổ trưởng và quản lý tại nhà máy, xưởng, kho và công trường. Bản thử dùng khi tất cả thiết bị mở ứng dụng ở tiền cảnh. Xiaomi 17T là máy chính do chủ dự án chọn. Chưa xác nhận phiên bản HyperOS, Android, dung lượng trống hay gói giọng của máy này.

Bản thử đã có [mẫu câu và kết quả đo](../docs/mobile/iterations/14.md), [kiểm tra giọng](../docs/mobile/iterations/13.md), [thử lại bản dịch](../docs/mobile/iterations/12.md), [thử giao diện](../docs/mobile/iterations/11.md), [sổ câu dự phòng](../docs/mobile/iterations/10.md) và [theo dõi phòng nhóm](../docs/mobile/iterations/09.md). Chưa mở beta hay phát hành lên cửa hàng.

## Hội thoại một chạm

Chọn **Dùng chung máy**, chọn cặp tiếng ở hai ô trên cùng rồi bấm **Bắt đầu hội thoại**. Nói từng câu, ngắt khoảng một giây. Khi thấy Đang nghe, người tiếp theo có thể nói một trong hai tiếng. **Đọc bản dịch** chỉ điều khiển loa. Nếu nhận nhầm, chọn tiếng muốn nói lại cho riêng lượt tới. Nhấn **Dừng hội thoại** khi xong.

Bản Android 0.15.1 cục bộ kèm Whisper Base. Nếu máy chưa có gói dịch cho cặp vừa chọn, nút **Tải gói và bắt đầu** cho phép chuẩn bị hai chiều qua Wi-Fi và mở mic khi kiểm tra thành công. Bộ dịch cần chuẩn bị trên Wi-Fi một lần. Mã nguồn có thêm bản nhẹ dùng nhận dạng của hệ điều hành. Xem [cách build và giới hạn kiểm thử](../docs/mobile/iterations/15.md).

## Thử Android trên một máy

Bản debug cục bộ là `.local/OneVoice-Work-0.15.1-debug.apk`. Chỉ cài APK ứng dụng. Gói androidTest dùng riêng cho máy ảo. Sau khi cài, chọn **Chuẩn bị ngoại tuyến** trên Wi-Fi, bấm **Tải và thử 12 chiều**, đợi 12/12 rồi ngắt mạng và thử lại. Bấm **Kiểm tra giọng trên máy** để xem giọng đọc và khả năng nhận dạng. Thử nghe từng giọng và kiểm tra mic 5 giây. Nếu chỉ dùng hai tiếng, chọn một trong sáu cặp rồi bấm **Chỉ chuẩn bị cặp đang chọn** và đợi 2/2. Có thể dừng kiểm tra và xóa từng gói đã tải. Gói dùng chung nhiều chiều. Sau khi xóa cần chạy bước chuẩn bị lại. Gói giọng đọc và nhận dạng phụ thuộc hệ điều hành. Câu mẫu dùng được ngay. Chỉ bật Bluetooth và Wi-Fi cho thử phòng gần khi có đủ máy.

Khi số, mã hàng, đơn vị đo hoặc dấu hiệu phủ định thay đổi trong bản dịch tự do, app tạm chặn nghe và nút xác nhận đã hiểu. Đối chiếu với người nói trước khi mở lại. Nếu sai, yêu cầu người gửi sửa và gửi lại. Quy tắc này có thể bỏ sót lỗi hoặc cảnh báo thừa. Người vào phòng muộn không nhận tin cũ.

## Dùng khi mất kết nối

- Gõ vài từ ở mục Câu mẫu để tìm trong sáu nhóm. Tiếng Việt có thể bỏ dấu. Chọn câu, kiểm tra rồi mới bấm gửi.
- Nếu dịch tự do gặp lỗi, bấm **Dịch lại** trên thẻ. Khi có Wi-Fi, có thể chọn tải gói và thử lại ngay tại đó. Nội dung đang soạn được giữ nguyên. Kết quả đến muộn không tự đọc.
- Nếu Android chỉ hiện sổ câu song ngữ, kiểm tra Android System WebView rồi mở lại ứng dụng. Chế độ dự phòng không có mic hay kết nối phòng.
- Trong phòng phát, quản lý có thể gửi lại lượt gần nhất cho các máy chưa báo nhận. Người nghe có thể xin nhắc lại. Báo nhận chỉ xác nhận máy đã nhận chữ. Người nghe tự bấm xác nhận đã hiểu.

## Mẫu điền số

Mở **Mẫu điền số**, chọn một trong 24 tình huống và điền số thùng, ca, kệ hoặc mã đơn. Kiểm tra câu xem trước rồi bấm **Đưa vào câu gốc**. Người gửi vẫn phải nhấn Dịch hoặc Gửi. Trên máy nhận cùng phiên bản, mẫu khớp chính xác hoạt động ngay cả khi chưa tải gói. Câu thêm ý hoặc phủ định không khớp sẽ qua dịch máy nếu có gói. Bản dịch mẫu chưa được người song ngữ chứng nhận.

## Tùy chọn hội thoại

Trong Dùng chung máy, mở **Tùy chọn hội thoại** để xoay bản dịch, đổi cỡ chữ và bật lịch sử tạm nếu cả hai đồng ý. Khi bật, tối đa 20 lượt trong RAM tồn tại qua thao tác Thoát trong 15 phút. Tắt tùy chọn để xóa chúng. Hội thoại phòng nhóm không thêm vào lịch sử. Nút phản hồi chỉ chép mã lỗi và cặp ngôn ngữ vào bộ nhớ tạm.

**Gợi ý tiếng đang nói** là thử nghiệm Android 14+ nếu dịch vụ nhận giọng hỗ trợ. Xem lại ngôn ngữ và nội dung trước khi xác nhận. Các khoảng lặng thử nghiệm 350, 450 và 650 ms tùy thuộc dịch vụ Android. Giữ giá trị Theo máy nếu chưa thử với giọng của mình.

## Dùng thử

1. Chọn ngôn ngữ của bạn ở góc phải trên mỗi máy. Ngôn ngữ này dùng cho giao diện, giọng nhập và bản dịch nhận về.
2. **Dùng chung máy** khi chỉ có một điện thoại. Chọn tiếng đích và chạm nút nói có tên ngôn ngữ tương ứng. Chạm lần nữa để kết thúc, hoặc Hủy để bỏ lượt. Kiểm tra câu gốc rồi nhấn Dịch. Nếu không có dịch vụ nhận giọng ngoại tuyến, hãy chọn câu mẫu hoặc gõ. Chạm Sửa câu để khôi phục đúng chiều dịch. Nút Chép bản dịch đưa chữ vào bộ nhớ tạm của điện thoại và nội dung này có thể còn sau khi thoát phòng.
3. **Tạo phòng đôi** trên máy thứ nhất. Máy thứ hai chọn **Tìm phòng gần đây** và đúng tên OV1-P. Bật Bluetooth, Wi-Fi và các quyền hệ thống theo yêu cầu. So mã xác nhận trực tiếp trên hai màn hình. Chỉ khi trùng mới chấp nhận ở cả hai máy. Mỗi bên có thể gửi câu và nghe bằng tiếng mình.
4. **Quản lý phát nhóm** mở phòng OV1-C. Người nghe chọn phòng và xác minh từng cặp với quản lý. Người nghe chỉ có thể xác nhận đã hiểu. Quản lý xem số kết nối, máy đã nhận gói và số người đã bấm hiểu cho thông báo mới nhất. Máy nhận gói chưa chắc đã dịch hoặc phát thành công. Chờ xác nhận rồi mới gửi thông báo tiếp theo.
5. Chạm **Nói**, đọc một câu ngắn, chờ chuyển thành chữ. Kiểm tra số, đơn vị, phủ định và người nhận trước khi bấm gửi. Nếu nhận giọng ngoại tuyến không khả dụng, dùng bàn phím hoặc chọn câu mẫu. Mỗi lượt tối đa 420 ký tự. Tắt tự đọc nếu không muốn phát loa.
6. Thoát phòng trước khi rời vị trí. Khi app vào nền hoặc hệ điều hành đóng phiên, cần ghép lại. Không có khôi phục nội dung cũ. Trong bản thử hãy dùng cùng phiên bản app.

**Giới hạn quan trọng.** Dùng thử với nội dung giả, ở nơi an toàn, có sự cho phép. Đây là bản dịch theo lượt, không truyền âm thanh trực tiếp. Bản dịch và câu soạn sẵn chưa được người song ngữ chứng nhận. Không dùng cho báo động, điều khiển máy, chỉ dẫn khẩn cấp hoặc phê duyệt an toàn. Đối chiếu với người có trách nhiệm tại chỗ.

## Kiến trúc và yêu cầu

- Giao diện HTML/CSS/JS đóng gói trong app, dùng chung bốn tiếng. Lớp Java trên Android và Swift trên iOS tích hợp SDK thiết bị. Đây là lựa chọn thử nghiệm thay cho kế hoạch Flutter ban đầu để có thể thử giao thức và APK trên Windows. Không mở nội dung web bên ngoài qua cầu nối.
- [Nearby Connections](https://developers.google.com/nearby/connections/overview) dùng kết hợp Bluetooth, BLE và Wi-Fi. [Star](https://developers.google.com/nearby/connections/strategies) cho phép một máy trung tâm với nhiều máy nhận. Không có cam kết 30 máy, khoảng cách, kết nối chỉ qua Bluetooth hoặc hoạt động xuyên vách. Giới hạn trong mã là 1 máy khách cho phòng đôi và 30 cho phòng nhóm. Thực tế phụ thuộc thiết bị và môi trường.
- Giao thức OV1 dùng văn bản UTF-8, phiên qua mã xác minh của SDK và số thứ tự từng kết nối. Chặn tin ứng dụng từ người nghe trong phòng nhóm, bỏ bản trùng và tin sai định dạng. Mã phòng chỉ giúp tìm máy. Bất cứ ai cũng có thể mở phòng, chưa có tài khoản hoặc phân quyền quản lý doanh nghiệp. Chỉ xác nhận máy của đúng người. Không có bảo đảm giao tin, lưu hàng đợi bền vững hoặc gửi bù cho người đến sau.
- [60 câu mẫu](web/phrases.js) có sẵn, không tải model. Câu nhập tự do dùng [ML Kit Translation](https://developers.google.com/ml-kit/language/translation) trên máy nhận. Cần chuẩn bị trước bằng cách nhập một câu bất kỳ theo từng chiều trên Wi-Fi có Internet. Chờ kết quả, thử lại khi tắt Internet. Với các cặp không có tiếng Anh, ML Kit dịch qua tiếng Anh. Đối chiếu [yêu cầu ghi công](https://developers.google.com/ml-kit/language/translation/translation-terms) trước khi phát hành.
- Android dùng nhận dạng trên thiết bị từ API 31 khi dịch vụ và gói giọng hỗ trợ. iOS yêu cầu hỗ trợ nhận dạng cục bộ theo ngôn ngữ. Giọng đọc do hệ điều hành cung cấp, cần thử từng giọng khi mất mạng. Không tải giọng trong app. Khi lỗi, đọc chữ trên màn hình.
- Mic chỉ mở khi chủ động nhấn. App không ghi audio ra tệp hoặc gửi audio cho thiết bị khác. SDK có thể truyền số liệu sử dụng khi có mạng. Đọc [ML Kit](https://developers.google.com/ml-kit/terms) và [Nearby](https://developers.google.com/nearby/connections/overview) trước khi triển khai nội bộ. Chưa kiểm toán lưu lượng, lưu tạm hệ thống hoặc chính sách doanh nghiệp.

## Build từ mã nguồn

**Android.** Dùng Java 17, Android SDK 36, Gradle wrapper trong `mobile/android`. Trong PowerShell từ gốc repo, nếu đã chuẩn bị SDK như máy phát triển hiện tại, chạy như dưới đây.

~~~powershell
$env:ANDROID_HOME = "$PWD\.local\g1tools\sdk"
$env:ANDROID_USER_HOME = "$PWD\.local\g1tools\android-user"
$env:GRADLE_USER_HOME = "$PWD\.local\g1tools\gradle-cache"
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
.\mobile\android\gradlew.bat -p mobile/android :app:assembleDebug
~~~

APK thử ở `mobile/android/app/build/outputs/apk/debug/app-debug.apk`. Chỉ cài bản debug cho thử nghiệm có kiểm soát. Tránh chia sẻ khóa ký debug hoặc đưa SDK và cache vào Git.

**iOS.** Trên Mac có Xcode, XcodeGen và CocoaPods, chạy `cd mobile/ios`, `xcodegen generate`, `pod install`, mở `OneVoice.xcworkspace`. Cấu hình Team, Bundle ID khả dụng, quyền Hotspot Configuration và Access Wi-Fi Information theo [hướng dẫn Nearby](https://developers.google.com/nearby/connections/swift/get-started). Giữ service ID của hai nền tảng đồng nhất. Nếu đổi service ID, cập nhật cả Bonjour. Dùng thiết bị thật để build, ký và ghép thử. Đã build cho iOS Simulator trên runner macOS của GitHub ở mốc G6. Chưa ký IPA hoặc thử trên iPhone.

**Kiểm tra từ gốc repo.** Chạy `node mobile/tests/protocol.test.js` và `python -B mobile/data/generate.py`. Để chạy `node mobile/tests/web.test.js`, cần playwright-core và Chrome, truyền đường dẫn tệp thực thi qua CHROME_PATH và đặt NODE_PATH tới node_modules nếu cài riêng. Bài kiểm tra trình duyệt mô phỏng cầu nối native.

## Mục tiêu thử thiết bị

**Ngày 29/12/2026** · [Kết quả và giới hạn G0–G1](../docs/mobile/g1/RESULTS.md) · [Cách chạy lại](../docs/mobile/g1/TESTING.md). APK debug đã thử trên Android 15 giả lập AOSP x86-64. Chưa chạy trên Xiaomi 17T hoặc iPhone. Không đóng gói Whisper và eSpeak trong ứng dụng. Cầu nối giả dùng để kiểm tra giao diện, chưa xác nhận được sóng vô tuyến hoặc chất lượng giọng.

| Máy | Điều kiện cần thử |
| --- | --- |
| Xiaomi 17T | Đúng bản Android và HyperOS thực tế, quyền máy gần, gói giọng, mic, thông báo khi app chuyển nền, tiết kiệm pin |
| Android 8–11 | Cài và mở bản thử, văn bản, câu mẫu, giọng đọc, Nearby khi có Google Play services. Không bật nhận dạng cục bộ của bản thử |
| Android 12 trở lên | Kiểm tra bổ sung nhận dạng tại máy, quyền Bluetooth và Wi-Fi. Thử riêng máy RAM thấp, ROM hãng khác và máy không có Google Play services |
| iOS 16 trở lên | Build và ký thử trên Mac, thử iPhone đời cũ và mới, đối chiếu mã xác nhận Android ⇄ iPhone và iPhone ⇄ iPhone |
| Nhóm thực địa | Thử 2, 5, 11, 20, 30 người nghe. Đo tỷ lệ vào phòng, nhận đủ, p50/p95 đến lúc hiển thị và phát tiếng, lỗi khi có nhiễu, vách kim loại, người rời và tham gia lại |

Nếu một phòng không đủ 30 máy, chia tổ nhỏ với người phụ trách riêng. Bước kỹ thuật tiếp theo là thử máy chủ nội bộ qua Wi-Fi LAN với quyền vào phòng và xác thực riêng. Chưa có đường truyền dự phòng này trong bản hiện tại.
