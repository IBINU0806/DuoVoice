# Tài liệu phát triển

| Tài liệu | Nội dung / phạm vi |
| --- | --- |
| [Ứng dụng](../README.md) | Cài đặt, model, GUI/CLI, cấu hình và troubleshooting |
| [Model](../models/README.md) | Weights thật, conversion và chạy offline |
| [Benchmark](../benchmarks/README.md) | Số liệu hiện hành, raw evidence và cách đo lại |
| [Hội thoại tự nhận Việt–Trung 05/11](CONVERSATION_UPGRADE_2026_11_05.md) | Kế hoạch, chế độ tự động, GUI, endpoint/TTS và kiểm chứng local |
| [Đơ GUI và tiếng ồn nền 05/11](FREEZE_NOISE_2026_11_05.md) | Deadlock đã tái hiện, queue Tk, log hang và đối chiếu nền quạt |
| [Đồng bộ bản nộp 05/11](RELEASE_2026_11_05.md) | Requirements, README, hash đồng bộ và kiểm chứng trước phát hành |
| [Tối ưu local 04/11](OPTIMIZATION_2026_11_04.md) | So sánh TTS/DSP trước–sau, replay nhỏ và phạm vi kiểm tra |
| [Mic và câu dài 04/11](LONG_SPEECH_2026_11_04.md) | ASR beam/prompt, sửa tiền xử lý, giới hạn dịch và phát TTS từng cụm |
| [Đối chiếu Phase 3 và kế hoạch](PHASE3_REVIEW_AND_PLAN_2026_11_04.md) | Yêu cầu Brief/template, tối ưu source đã thực hiện, bằng chứng và ba bước tiếp theo |
| [Đánh giá pipeline](../PIPELINE_ASSESSMENT.md) | Kiến trúc và giới hạn duplex/voice cloning |
| [Demo](DEMO_QUAY_VIDEO_VI.md) | Trình tự quay, phân biệt PC/cloud và điều đã đo |
| [Lời dẫn](LOI_DAN_VIDEO_VI.txt) | Nội dung tham khảo khi trình bày; số liệu phải đối chiếu benchmark hiện hành |
| [Dọn source 03/11](CLEANUP_2026_11_03.md) | Phạm vi đợt dọn và đường dẫn bản lưu local |
| [Inventory đợt dọn](CLEANUP_INVENTORY.json) | Danh sách chi tiết các mục bị đưa khỏi source trong đợt đầu |

Đợt publish tiếp theo tiếp tục loại cache WAV cũ từng bị Git theo dõi, model/tokenizer
placeholder, bản xuất text/backup tài liệu và wrapper benchmark 100 câu đã lỗi thời.
Các xóa bỏ này giữ nguyên dataset gốc, raw evidence 31/10, source chạy thật và các
script tái lập hiện hành. IDE config cá nhân giữ local và được loại khỏi Git.

Nguồn số liệu ưu tiên: `benchmarks/phase3_20261031/evidence_summary.json`, sau đó
đối chiếu raw manifest/replay/profile. Tài liệu proposal cũ trong `Word/` là bối cảnh
thiết kế, không dùng làm bằng chứng tính năng hoặc hiệu năng đã nghiệm thu.

Khi sửa runtime, kiểm tra test và replay phù hợp, ghi phép đo mới vào output mới;
không chỉnh sửa raw evidence cũ. Mọi path trong ví dụ lệnh được tính từ `DuoVoice/`
trừ khi tài liệu ghi khác. Thư mục submission local không thuộc repo làm việc.
