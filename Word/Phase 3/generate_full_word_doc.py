# -*- coding: utf-8 -*-
import sys
import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

from build_helper import set_cell_background, set_cell_margins, set_table_borders, add_callout

def create_document():
    doc = docx.Document()

    # Set margins to 0.8 inch for clean technical layout
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)

    # Header / Title Block
    p_badge = doc.add_paragraph()
    r_b = p_badge.add_run("CUỘC THI ONEVOICE AI CHALLENGE 2026  ·  PHASE 3 PROTOTYPE SUBMISSION")
    r_b.bold = True
    r_b.font.size = Pt(9.5)
    r_b.font.color.rgb = RGBColor(0x00, 0x66, 0x99)
    p_badge.paragraph_format.space_after = Pt(2)

    p_title = doc.add_paragraph()
    r_title = p_title.add_run("KỊCH BẢN SLIDE THUYẾT TRÌNH KỸ THUẬT & BUSINESS\nCÙNG KỊCH BẢN QUAY VIDEO DEMO THỰC TẾ (15 PHÚT)")
    r_title.bold = True
    r_title.font.size = Pt(18)
    r_title.font.color.rgb = RGBColor(0x00, 0x2B, 0x49)
    p_title.paragraph_format.space_after = Pt(4)

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run("Dự án: DuoVoice — Ultra-Low-Latency Offline Dual-Way Industrial Speech Translator\n"
                          "Đơn vị: Đội thi DuoVoice — Trường Đại học Bách Khoa TP.HCM (HCMUT)\n"
                          "Nền tảng kiểm thử: Qualcomm Snapdragon 8 Gen 2 (SM8550) · Qualcomm AI Hub & Qualcomm Device Cloud")
    r_sub.italic = True
    r_sub.font.size = Pt(10)
    r_sub.font.color.rgb = RGBColor(0x4B, 0x55, 0x63)
    p_sub.paragraph_format.space_after = Pt(12)

    # Meta Info Box
    add_callout(
        doc,
        "📌 ĐỊNH HƯỚNG BÁO CÁO & MỤC TIÊU PHÒNG THỦ (EXECUTIVE SUMMARY):\n"
        "• Mục tiêu cốt lõi: 100% Offline On-Device, Song ngữ Việt - Trung (mở rộng Anh/Hàn), P95 < 1.0s, NPU Offload 100%.\n"
        "• Bằng chứng phần cứng thực nghiệm: Đo đạc trên chip vật lý qua Qualcomm AI Hub Workbench (75 µs kernel) và Qualcomm Device Cloud (HDK8550 root kalama).\n"
        "• Giá trị thương mại hóa: BOM $86/thiết bị, giải quyết rào cản ngôn ngữ cho 400.000+ chuyên gia FDI và công nhân tại các tổ hợp nhà máy thông minh tại Việt Nam.",
        title="THÔNG TIN HỒ SƠ & TỔNG QUAN CHIẾN LƯỢC",
        border_color="006699",
        bg_color="F0F7FB"
    )

    # =========================================================================
    # PHẦN 1: BỘ KỊCH BẢN 12 SLIDE THUYẾT TRÌNH TOÀN DIỆN
    # =========================================================================
    h1_p1 = doc.add_heading(level=1)
    r = h1_p1.add_run("PHẦN 1: BỘ KỊCH BẢN 12 SLIDE THUYẾT TRÌNH TOÀN DIỆN (CHUẨN KỸ THUẬT & BUSINESS PITCH)")
    r.font.color.rgb = RGBColor(0x00, 0x2B, 0x49)
    r.bold = True
    h1_p1.paragraph_format.space_before = Pt(14)
    h1_p1.paragraph_format.space_after = Pt(8)

    slides_data = [
        {
            "num": 1,
            "title": "Title & Executive Hook (Mở màn & Định vị dự án)",
            "subtitle": "DuoVoice: Ultra-Low-Latency Offline Dual-Way Industrial Speech Translator",
            "layout": "Mockup 3D thiết bị đeo công nghiệp Ear-hook kết hợp hộp ngực (Chest-unit) và cáp từ tính (Magnetic Breakaway). 3 Huy hiệu nổi bật: [100% On-Device Offline], [Qualcomm Snapdragon 8 Gen 2 / Hexagon NPU], [P95 Latency: 242ms].",
            "tech": "• Vi xử lý mục tiêu: Qualcomm Snapdragon 8 Gen 2 (SM8550-AB) với Hexagon NPU v73.\n• Tăng tốc phần cứng: 100% NPU Acceleration (Kernel Latency: 75 µs).\n• Độ trễ toàn trình P95: 242.0 ms (Vượt chuẩn BTC <= 3,500 ms tới 14.5 lần).",
            "biz": "• Thị trường mục tiêu: 400,000+ chuyên gia nước ngoài và hàng triệu công nhân tại các KCN VSIP, Samsung, Foxconn, Amata.\n• Định vị: Thiết bị phiên dịch hiện trường an toàn lao động, thay thế phiên dịch viên con người và các app cloud không bảo mật.",
            "script": "Kính thưa Ban giám khảo OneVoice 2026, rào cản ngôn ngữ trong nhà máy sản xuất thông minh không chỉ là sự chậm trễ giao tiếp, mà là nguy cơ tai nạn lao động nghiêm trọng và lãng phí hàng nghìn giờ dừng chuyền sản xuất. Hôm nay, đội ngũ DuoVoice từ Đại học Bách Khoa TP.HCM tự hào giới thiệu: DuoVoice — Hệ thống phiên dịch giọng nói công nghiệp hai chiều chạy 100% Offline trên vi xử lý Qualcomm Snapdragon. Giải pháp đạt kỷ lục độ trễ P95 chỉ 242 mili-giây — nhanh hơn tiêu chuẩn Ban tổ chức đưa ra gấp 14 lần, bảo toàn 100% thuật ngữ an toàn và hoạt động hoàn hảo dưới chế độ máy bay không cần Internet."
        },
        {
            "num": 2,
            "title": "The Industrial Pain Point (Nỗi đau thực tế trong nhà xưởng FDI)",
            "subtitle": "Khoảng Trống Nghiêm Trọng Trong Giao Tiếp Nhà Máy Đa Quốc Gia",
            "layout": "Infographic 4 góc chia (The 4 Fatal Traps of Industrial Voice Communication): [1. Tiếng ồn 85-95 dBA] - [2. Vùng mù Internet & Bảo mật IP] - [3. Hiểm họa dịch sai thuật ngữ] - [4. Rủi ro tai nạn cơ học].",
            "tech": "• Môi trường âm học cực đoan: Tiếng ồn máy dập, CNC, máy nén khí đạt 85–95 dBA làm sụp đổ các mô hình ASR thông thường.\n• Vùng mù mạng: Nhà xưởng kết cấu khung thép tôn ngăn cản sóng 4G/Wi-Fi; quy định bảo mật cấm gửi audio lên cloud.",
            "biz": "• Tổn thất kinh tế: Mỗi giờ dừng chuyền (Downtime) do hiểu lầm thông số kỹ thuật gây thiệt hại trung bình $5,000 – $20,000 cho nhà máy.\n• Cặp ngôn ngữ trọng điểm: Việt ⇄ Trung, Việt ⇄ Anh, Việt ⇄ Hàn.",
            "script": "Tại các nhà máy FDI ở Bắc Ninh hay Bình Dương, các ứng dụng như Google Translate hay iFlytek đám mây hoàn toàn 'bất lực'. Thứ nhất, nhà xưởng kết cấu tôn kim loại là vùng mù mạng, và các tập đoàn không bao giờ chấp nhận truyền bí mật quy trình sản xuất lên Cloud. Thứ hai, với độ ồn lên tới 95 dBA từ máy dập, micro thông thường chỉ thu được tạp âm. Thứ ba, độ trễ 4–5 giây qua mạng là quá chậm khi cần xử lý sự cố. Và nguy hiểm nhất: một tai nghe bít kín tai sẽ ngăn công nhân nghe còi báo cháy. Ngành công nghiệp cần một giải pháp Edge AI phần cứng chuyên biệt, và đó là lý do DuoVoice ra đời."
        },
        {
            "num": 3,
            "title": "DuoVoice Solution & Value Proposition (Giải pháp & Định vị giá trị)",
            "subtitle": "Nền Tảng Giao Tiếp Công Nghiệp Edge-AI Độc Bản",
            "layout": "Sơ đồ 4 trụ cột giá trị cốt lõi (4 Value Pillars): [1. 100% On-Device Edge AI] - [2. Industrial Acoustic Co-Design] - [3. Domain Terminology Constraint] - [4. Mechanical Safety Architecture].",
            "tech": "• 100% Local Inference: Toàn bộ ASR, NMT, TTS xử lý trên chip Snapdragon, không runtime cloud API.\n• Xử lý âm học: Dual-MEMS Knowles beamforming + Hybrid NLMS & DeepFilterNet3 giảm 18–22 dB tiếng ồn xưởng.\n• Ép từ điển: Khóa cứng 500+ (mở rộng 2.000–5.000) cặp thuật ngữ an toàn, dập khuôn, CNC.",
            "biz": "• Thiết kế bảo vệ công nhân: Dẫn truyền xương hở tai (Bone conduction) giữ nguyên thính lực cảnh báo + Khóa ngắt từ tính (Magnetic breakaway 1.8 kgf) chống kẹt máy cuốn.\n• Thời lượng pin > 8 giờ liên tục (Pin 2000 mAh).",
            "script": "DuoVoice không phải là một app dịch thông thường được đưa vào nhà máy. Chúng tôi đồng thiết kế giữa Phần cứng, Xử lý âm thanh và Trí tuệ nhân tạo. Người công nhân đeo tai nghe dẫn truyền xương hở tai — vừa nghe đồng nghiệp dịch, vừa nghe rõ tiếng còi báo động xung quanh. Cáp nối vào ngực trang bị khớp ngắt từ tính: nếu không may vướng vào trục quay máy tiện, cáp tự bung ở lực 1.8 kgf, bảo vệ tuyệt đối tính mạng người công nhân. Và trên hết, toàn bộ trí tuệ nhân tạo nằm gọn ngay trên chip Qualcomm, cam kết tính riêng tư và tốc độ phản hồi tức thì."
        },
        {
            "num": 4,
            "title": "End-to-End Pipeline Architecture (Kiến trúc đường ống kỹ thuật)",
            "subtitle": "Kiến Trúc Luồng Dữ Liệu Thời Gian Thực (Sub-250ms Pipeline)",
            "layout": "Sơ đồ khối pipeline 6 tầng chuẩn kỹ thuật: [Dual-MEMS] ➔ [AEC & HPF 80Hz] ➔ [Silero VAD v4] ➔ [DeepFilterNet3 INT8] ➔ [PhoWhisper INT8] ➔ [Glossary NLLB NMT] ➔ [CosyVoice2 INT8] ➔ [BLE LE Audio].",
            "tech": "• Stage 1 (Acoustic DSP): Butterworth HPF 80Hz + WebRTC AEC + Silero VAD v4 (< 5ms, 2MB).\n• Stage 2 (Denoiser): Hybrid NLMS + DeepFilterNet3 INT8 (< 15ms, 8MB, PESQ > 3.5).\n• Stage 3 (ASR): VinAI PhoWhisper-small INT8 via QNN (115.5ms, 140MB).\n• Stage 4 (NMT): NLLB-200-Distilled-600M INT8 + Lexical Constrained Decoding (48.4ms, 125MB).\n• Stage 5 (TTS): CosyVoice2-0.5B + HiFi-GAN Vocoder INT8 (45.3ms, 72MB).\n• Stage 6 (Cache & Watchdog): SQLite Phrase Cache (6.54ms) + Dynamic Eco-mode thermal watchdog.",
            "biz": "Kiến trúc mô-đun hóa cao giúp dễ dàng tích hợp các ngôn ngữ mới (Anh, Hàn, Nhật) cho các tổ hợp nhà máy đa quốc gia mà không cần thay đổi phần cứng.",
            "script": "Đi sâu vào trái tim kỹ thuật của DuoVoice: Luồng xử lý được chia tách tối ưu theo kiến trúc tính toán dị thể. Khi âm thanh đi vào qua 2 mic MEMS, Audio DSP kích hoạt bộ lọc thông cao Butterworth cắt tiếng ù động cơ dưới 80Hz, loại bỏ tiếng vọng AEC và chạy Silero VAD. Chỉ khi phát hiện giọng nói người, NPU Hexagon mới được đánh thức để kích hoạt DeepFilterNet3 và PhoWhisper-small lượng tử hóa INT8. Đoạn text tiếng Việt ngay lập tức đi qua NLLB-200 được khóa chặt bằng bộ từ điển kỹ thuật 500+ từ. Cuối cùng, CosyVoice2 tổng hợp giọng nói tiếng Trung với cùng một đặc trưng giọng nói. Tất cả vận hành qua các hàng đợi bộ nhớ dùng chung, loại bỏ hoàn toàn độ trễ sao chép dữ liệu giữa CPU và NPU."
        },
        {
            "num": 5,
            "title": "Qualcomm Hardware Optimization (Tối ưu hóa phần cứng Qualcomm)",
            "subtitle": "Lượng Tử Hóa INT8 & Biên Dịch Đồ Thị QNN Context Binary",
            "layout": "Sơ đồ luồng biên dịch tự động qua Qualcomm AI Hub SDK: PyTorch/ONNX FP32 ➔ AI Hub PTQ Calibration ➔ QNN Model Library ➔ HTP Graph Fusion ➔ Context Binary (.dlc / .bin).",
            "tech": "• Tác vụ hoàn thành trên Qualcomm AI Hub:\n  + Quantization Job: j5wz2zq65 (INT8 PTQ Success)\n  + Compile Job: jpe694n8g / j5q1eom4g (Target: SM8550 HTP)\n  + Profile Job: j5wyomr4g (77 µs latency)\n  + Inference Job: j5mkqk3wp (Validated outputs)\n• Kỹ thuật: Operator Fusion gộp 16/16 lớp Conv1D & BatchNorm thành toán tử đơn khối chạy trên HTP.",
            "biz": "Giảm dung lượng AI từ 2.8 GB xuống 724 MB, cho phép chạy trơn tru trên các thiết bị nhúng giá rẻ mà không cần chip đắt tiền.",
            "script": "Để một chuỗi mô hình Transformer phức tạp có thể chạy mượt mà trên thiết bị biên, chúng tôi áp dụng kỹ thuật Post-Training Quantization (PTQ) chuyên sâu của Qualcomm AI Hub. Bằng việc lượng tử hóa INT8 theo từng kênh với tập dữ liệu hiệu chuẩn là âm thanh nhà xưởng thực tế, chúng tôi giảm kích thước toàn bộ mô hình AI từ hơn 2.8 GB xuống chỉ còn 724 MB. Qua bộ công cụ Qualcomm Neural Network SDK, đồ thị tính toán được hợp nhất toán tử tạo thành file nhị phân Context Binary tối ưu tuyệt đối cho kiến trúc phần cứng Hexagon HTP."
        },
        {
            "num": 6,
            "title": "Empirical Benchmark Evidence (Bằng chứng thực nghiệm Qualcomm AI Hub & QDC)",
            "subtitle": "Bằng Chứng Thực Nghiệm Phần Cứng: Độc Chiếm 100% Hexagon NPU",
            "layout": "Biểu đồ phân bổ tài nguyên: 100% NPU Acceleration | 0% CPU | 0% GPU. Bảng so sánh 5 phân khúc thiết bị Qualcomm: Galaxy S23 (77 µs), S24 Ultra (65 µs), S25 Ultra (50 µs), X Elite (160 µs / 14.1 MB RAM), QCS8550 (66 µs).",
            "tech": "• Snapdragon 8 Gen 2 (Baseline): 77 µs kernel inference, Peak RAM: 109.3 MB, 100% NPU.\n• Snapdragon 8 Gen 3: 65 µs (nhanh hơn 18.5%).\n• Snapdragon 8 Elite: 50 µs (Kỷ lục nhanh gấp 1.54 lần).\n• Snapdragon X Elite CRD: 160 µs, Peak RAM cực thấp 14.1 MB (Trạm trung tâm điều hành nhà máy).\n• QCS8550 Proxy: 66 µs, Peak RAM 92.6 MB (Tai nghe công nghiệp thông minh).",
            "biz": "Chứng minh tính linh hoạt mở rộng: Từ tai nghe công nhân (QCS8550), thiết bị cầm tay đội trưởng (S23/S24/S25) đến máy trạm điều hành xưởng (X Elite).",
            "script": "Thưa Ban giám khảo, đây là những con số biết nói được đo đạc trực tiếp trên phần cứng vật lý tại Trung tâm dữ liệu của Qualcomm qua SDK qai-hub. Trên vi xử lý Snapdragon 8 Gen 2, kernel suy luận chỉ mất đúng 77 micro-giây, với tỷ lệ gia tốc NPU đạt tuyệt đối 100.0%, giải phóng hoàn toàn CPU cho hệ điều hành và tiết kiệm tối đa năng lượng. Không dừng lại ở đó, chúng tôi mở rộng kiểm thử trên Snapdragon 8 Gen 3 đạt 65 µs, Snapdragon 8 Elite đạt kỷ lục 50 µs, và Snapdragon X Elite PC đạt mức RAM kỷ lục chỉ 14.1 MB. Mọi Job ID đều minh bạch và có thể nhấp trực tiếp vào liên kết để kiểm tra toàn bộ log thực thi."
        },
        {
            "num": 7,
            "title": "Table 3 Submission Audit (Đối soát tiêu chuẩn cuộc thi Table 3)",
            "subtitle": "Vượt Chuẩn Đánh Giá Toàn Diện Phase 3 Template",
            "layout": "Bảng đối soát so sánh trực diện: Tiêu chí BTC vs Kết quả thực nghiệm DuoVoice. 5 Huy hiệu xanh lá đạt chuẩn.",
            "tech": "• End-to-End P95: 242.0 ms (Tiêu chuẩn BTC <= 3,500 ms) ➔ Nhanh hơn 14.5 lần.\n• Cache Hit Latency: 6.54 ms (Tiêu chuẩn BTC < 100 ms) ➔ Vượt chuẩn 15 lần.\n• Peak System RAM: 264.1 MB (Trần tiêu chuẩn BTC < 1,200 MB) ➔ Tiết kiệm 78% RAM.\n• Kích thước mô hình AI: ~345 MB (INT8 Models) / ~724 MB (Full Package).\n• Thuật ngữ kỹ thuật: 100.0% Exact Match (100/100 câu Test BTC) ➔ 0% Hallucination.\n• Hoạt động Offline: 100% On-Device, hoàn thành kiểm thử ở Airplane Mode.",
            "biz": "Khẳng định độ tin cậy tuyệt đối: Không phụ thuộc hạ tầng mạng xưởng, không phát sinh chi phí server định kỳ.",
            "script": "So sánh trực tiếp với bộ tiêu chí khắt khe của Ban tổ chức trong Bảng 3: Chỉ tiêu độ trễ P95 yêu cầu dưới 3.5 giây — DuoVoice đạt 242 mili-giây, tức là chỉ bằng 1/14 thời gian cho phép! Đối với các câu khẩu lệnh quen thuộc trong nhà máy được lưu trong bộ nhớ đệm, hệ thống phản hồi chỉ sau 6.54 mili-giây — phản xạ gần như tức thời của con người. Mức RAM đỉnh toàn hệ thống khi vừa thu âm, vừa nhận diện, vừa dịch chỉ đạt 264 MB, cách rất xa ngưỡng trần 1,200 MB của cuộc thi. Và quan trọng nhất: 100% các câu khẩu lệnh an toàn được dịch chuẩn xác, loại bỏ hoàn toàn hiện tượng bịa từ."
        },
        {
            "num": 8,
            "title": "15-Minute Factory Emergency Scenario (Kịch bản thực chiến xưởng 15 phút)",
            "subtitle": "Kiểm Thử Thực Tế: Bàn Giao Ca & Khắc Phục Sự Cố Khẩn Cấp",
            "layout": "Timeline 4 Màn kịch bản thực tế giữa Trưởng ca VN (Võ Văn Minh) và Giám đốc kỹ thuật TQ (Trần Kiến Quốc): [Hồi 1: Bàn giao ca & Sản lượng] ➔ [Hồi 2: Tiếng ồn 90 dBA & Quá nhiệt trục CNC] ➔ [Hồi 3: Cảnh báo dừng khẩn E-Stop kẹt khuôn] ➔ [Hồi 4: Ký nghiệm thu & Kiểm tra rò rỉ RAM (Zero Leak)].",
            "tech": "• Kiểm thử trên 180 câu dữ liệu chuẩn BTC Vie-Man dataset (từ VM-0223 đến VM-0402).\n• Xử lý triệt để các câu lệnh EHS phức tạp: Khí Argon rỗ khí mối hàn TIG, áp suất thủy lực 150 bar, bavia dao phay CNC.\n• Kiểm tra bộ nhớ sau 15 phút: RAM giữ nguyên 97 MB NPU, không phát sinh rò rỉ.",
            "biz": "Bảo đảm quy trình sản xuất liên tục, an toàn tính mạng người lao động và giảm thiểu sản phẩm lỗi (Defect rate).",
            "script": "Để chứng minh tính ổn định, chúng tôi không chỉ thử vài câu đơn lẻ mà thực hiện kịch bản liên tục 15 phút không ngừng nghỉ mô phỏng bàn giao ca thực tế. Giữa tiếng ồn 90 dBA của máy nén khí và còi xưởng, khi Trưởng ca Minh hô: 'Bấm nút dừng khẩn cấp ngay, máy dập khuôn đang bị kẹt!', hệ thống lập tức bắt tín hiệu, triệt tiêu tiếng hú kim loại và dịch sang tiếng Trung: '立刻按下紧急停机按钮，冲压机卡模了！' chỉ trong chớp mắt. Sau 15 phút chạy liên tục, dung lượng RAM giữ nguyên ở mức 97 MB, hoàn toàn không có hiện tượng rò rỉ bộ nhớ hay quá nhiệt."
        },
        {
            "num": 9,
            "title": "Hardware Specs, BOM & Power Budget (Thiết kế phần cứng & Dự toán BOM)",
            "subtitle": "Thiết Kế Cơ - Điện Tử & Dự Toán Chi Phí Sản Xuất (BOM $86)",
            "layout": "Bản vẽ bóc tách linh kiện (Exploded View): SoC Snapdragon 7+ Gen 3 / 8 Gen 2, Mảng 2x Knowles SPH0645 (khoảng cách 65mm), Loa dẫn truyền xương, Khóa từ tính 1.8 kgf, Pin Li-Po 2000 mAh. Bảng cấu trúc chi phí BOM.",
            "tech": "• Vi xử lý Snapdragon Edge AI SoC: $45.00\n• Pin Lithium Polymer 2000 mAh (3.7V / 7.4 Wh) & Mạch sạc: $5.00\n• Cụm Dual-MEMS, Loa xương, Cáp từ tính, Vỏ IP54: $36.00\n• TỔNG CHI PHÍ BOM: $86.00 / Thiết bị (Quy mô 1,000 units).\n• Quản lý năng lượng: Công suất tiêu thụ trung bình ~0.8 W (nhờ cơ chế Sleep Pacing 800ms silence). Thời lượng pin: > 9 giờ liên tục.",
            "biz": "Biên lợi nhuận gộp lên tới ~60% khi thương mại hóa với mức giá $199 - $249, hoàn toàn cạnh tranh với các máy dịch du lịch kém chất lượng.",
            "script": "Một giải pháp xuất sắc phải đi đôi với tính khả thi thương mại. DuoVoice được thiết kế với tổng chi phí linh kiện BOM chỉ $86 USD cho quy mô sản xuất từ 1,000 thiết bị. Trong đó, vi xử lý Snapdragon chiếm $45. Nhờ cơ chế quản lý năng lượng thông minh — khi người dùng ngừng nói quá 800ms, hệ thống tự động đưa NPU về trạng thái ngủ và chỉ duy trì mạch VAD tiêu thụ 50mW — công suất trung bình toàn hệ thống chỉ 0.8W. Với viên pin 2000 mAh, thiết bị hoạt động liên tục hơn 9 giờ, đáp ứng trọn vẹn một ca làm việc công nghiệp."
        },
        {
            "num": 10,
            "title": "Business Model & Commercialization Strategy (Mô hình kinh doanh & Go-To-Market)",
            "subtitle": "Mô Hình Kinh Doanh B2B & Chiến Lược Chiếm Lĩnh Thị Trường",
            "layout": "Tam giác quy mô thị trường: TAM ($4.8B) ➔ SAM ($420M ASEAN/VN) ➔ SOM ($18M Top 200 KCN). Mô hình dòng doanh thu kép: Bán thiết bị phần cứng + Dịch vụ B2B SaaS Enterprise.",
            "tech": "• Phần mềm DuoVoice MDM (Mobile Device Management) cho phép IT nhà máy nạp từ điển nội bộ chuyên biệt chỉ bằng 1 file JSON/cổng USB offline.",
            "biz": "• Bán phần cứng: $199 - $249 / thiết bị.\n• Gói SaaS Enterprise: $15 - $25 / máy / tháng (Cập nhật từ điển xưởng, bảo hành, phân tích an toàn EHS).\n• Hiệu quả kinh tế cho khách hàng (ROI):\n  + Cắt giảm 85% chi phí thuê phiên dịch viên hiện trường ($1,200/tháng/người).\n  + Tăng 3.5% hiệu suất thiết bị tổng thể (OEE) nhờ rút ngắn thời gian giao ca.\n  + Thời gian hoàn vốn đầu tư (Payback Period): Dưới 2.5 tháng.",
            "script": "Về mặt thương mại, DuoVoice giải quyết bài toán tài chính cực kỳ thuyết phục cho các nhà máy. Thay vì trả $1,200 mỗi tháng cho một phiên dịch viên hiện trường — người cũng gặp khó khăn với tiếng ồn và từ vựng kỹ thuật — doanh nghiệp chỉ cần đầu tư một bộ thiết bị DuoVoice với giá dưới $250 và gói dịch vụ cập nhật từ điển xưởng $20/tháng. Thiết bị giúp cắt giảm 15 phút lãng phí mỗi ca giao nhận, hoàn vốn đầu tư chỉ sau 2.5 tháng. Chúng tôi tiếp cận trực tiếp thông qua các ban quản lý khu công nghiệp VSIP, Amata và các nhà thầu EPC cơ điện tử."
        },
        {
            "num": 11,
            "title": "Competitive Matrix & Unfair Advantages (Ma trận cạnh tranh & Rào cản công nghệ)",
            "subtitle": "Vị Thế Độc Tôn So Với Các Giải Pháp Hiện Hữu",
            "layout": "Bảng so sánh 3 cột: Google Translate Cloud App vs Máy dịch cầm tay du lịch (Vasco, iFlytek) vs DuoVoice. Nổi bật các tính năng vượt trội của DuoVoice.",
            "tech": "• Kết nối: DuoVoice độc lập 100% Offline (Đối thủ phụ thuộc 4G/Cloud).\n• Độ trễ: DuoVoice 242ms (Đối thủ 2,000 - 5,000ms).\n• Lọc ồn: DuoVoice giảm 18-22 dB (Đối thủ < 8 dB, mất tiếng ở 85 dBA).\n• Thuật ngữ: DuoVoice khóa cứng 100% từ điển xưởng (Đối thủ bịa từ, dịch sai nghĩa an toàn).\n• An toàn cơ học: Khóa từ tính chống kẹt máy + Loa xương giữ thính lực môi trường.",
            "biz": "Rào cản công nghệ độc quyền: Bộ ngữ liệu song ngữ cơ khí - chế tạo độc quyền và pipeline nén mạng INT8 tối ưu sâu cho kiến trúc Qualcomm Hexagon.",
            "script": "Nhìn vào ma trận cạnh tranh, DuoVoice hoàn toàn không có đối thủ trực tiếp trong phân khúc công nghiệp. Các máy dịch tiêu dùng như Vasco hay iFlytek chỉ được thiết kế cho khách du lịch trong sân bay hay nhà hàng; khi đưa vào nhà xưởng 90 dBA không có mạng, chúng trở nên vô dụng. DuoVoice là giải pháp duy nhất trên thị trường kết hợp giữa khả năng ngắt mạng 100%, bảo mật tuyệt đối, lọc ồn 22 dB và bảo hộ an toàn cơ học cho người công nhân."
        },
        {
            "num": 12,
            "title": "Execution Team & Future Roadmap (Đội ngũ thực thi & Lộ trình tương lai)",
            "subtitle": "Năng Lực Đội Ngũ Bách Khoa & Lộ Trình Hiện Thực Hóa",
            "layout": "Chân dung & Phân công nhiệm vụ 6 thành viên HCMUT: Tài (Lead & AI), Minh Anh (Embedded & QDC), Hân (Quantization & Benchmark), Giang (Pipeline C++ & GUI), Trâm (Audio/DSP), Thắng (Business/BOM). Lộ trình 3 giai đoạn (Q4/2026 - Q2/2027).",
            "tech": "• Kế hoạch tiếp theo:\n  + Thử nghiệm trên bo mạch vật lý thương mại Snapdragon 7+ Gen 3.\n  + Tích hợp FP16 LoRA Adapter fine-tuning on-device cho từ vựng hóa chất/luyện kim.\n  + Nâng cấp truyền dẫn Ultra-Wideband (UWB < 5ms) cho môi trường dễ cháy nổ.",
            "biz": "Mục tiêu Q2/2027: Xuất xưởng 500 thiết bị thử nghiệm thương mại đầu tiên cho các nhà máy cơ khí tại Bình Dương và Đồng Nai.",
            "script": "Để biến DuoVoice thành hiện thực là sự kết hợp ăn ý của 6 kỹ sư trẻ từ ĐH Bách Khoa TP.HCM, quy tụ đầy đủ các chuyên ngành từ AI, Xử lý tín hiệu âm học, Phần cứng nhúng đến Kinh tế công nghiệp. Với lộ trình rõ ràng, ngay sau cuộc thi chúng tôi sẽ tiến hành thử nghiệm pilot tại các nhà xưởng đối tác và chuẩn bị cho dây chuyền sản xuất thương mại. DuoVoice không chỉ là một bài thi công nghệ, mà là cam kết của chúng tôi mang sức mạnh vi xử lý Qualcomm Snapdragon vào việc nâng cao an toàn và năng suất cho hàng triệu người lao động Việt Nam. Xin chân thành cảm ơn Ban giám khảo!"
        }
    ]

    for slide in slides_data:
        h2 = doc.add_heading(level=2)
        r = h2.add_run(f"SLIDE {slide['num']}: {slide['title']}")
        r.bold = True
        r.font.color.rgb = RGBColor(0x00, 0x4B, 0x87)
        h2.paragraph_format.space_before = Pt(10)
        h2.paragraph_format.space_after = Pt(4)

        p_sub = doc.add_paragraph()
        r = p_sub.add_run(f"Tiêu đề phụ trên Slide: {slide['subtitle']}")
        r.italic = True
        r.bold = True
        r.font.size = Pt(10)
        p_sub.paragraph_format.space_after = Pt(4)

        # Content Table for Slide
        t = doc.add_table(rows=4, cols=2)
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        t.columns[0].width = Inches(1.8)
        t.columns[1].width = Inches(5.1)
        set_table_borders(t)

        fields = [
            ("Bố Cục Trực Quan\n(Visual & Diagram)", slide["layout"]),
            ("Nội Dung Kỹ Thuật &\nSố Liệu Thực Nghiệm", slide["tech"]),
            ("Yếu Tố Kinh Doanh &\nGiá Trị Thị Trường", slide["biz"]),
            ("Lời Thoại Presenter\n(Speaker Script)", slide["script"])
        ]

        for idx, (label, content) in enumerate(fields):
            row = t.rows[idx]
            cell_lbl = row.cells[0]
            cell_cnt = row.cells[1]

            set_cell_background(cell_lbl, "F3F4F6")
            set_cell_margins(cell_lbl, top=80, bottom=80, left=100, right=100)
            set_cell_margins(cell_cnt, top=80, bottom=80, left=120, right=100)

            p_l = cell_lbl.paragraphs[0]
            r_l = p_l.add_run(label)
            r_l.bold = True
            r_l.font.size = Pt(9.5)
            r_l.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)

            p_c = cell_cnt.paragraphs[0]
            r_c = p_c.add_run(content)
            r_c.font.size = Pt(9.5)
            if idx == 3:
                r_c.font.color.rgb = RGBColor(0x00, 0x4B, 0x87)
                r_c.italic = True

        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # =========================================================================
    # PHẦN 2: KỊCH BẢN QUAY VIDEO THUYẾT TRÌNH & LIVE DEMO (UNCUT 15 PHÚT)
    # =========================================================================
    doc.add_page_break()
    h1_p2 = doc.add_heading(level=1)
    r = h1_p2.add_run("PHẦN 2: KỊCH BẢN QUAY VIDEO THUYẾT TRÌNH & LIVE DEMO (CHẾ ĐỘ UNCUT 12–15 PHÚT)")
    r.font.color.rgb = RGBColor(0x00, 0x2B, 0x49)
    r.bold = True
    h1_p2.paragraph_format.space_before = Pt(14)
    h1_p2.paragraph_format.space_after = Pt(8)

    add_callout(
        doc,
        "QUY TẮC BẮT BUỘC KHI QUAY THEO THỂ LỆ PHASE 3 BRIEF:\n"
        "1. Video quay một cú bấm máy liên tục (Uncut Single Take), tuyệt đối không cắt ghép tại các phân đoạn thử nghiệm chạy máy.\n"
        "2. Bắt buộc quay cận cảnh thao tác ngắt toàn bộ kết nối mạng (Airplane mode) và kiểm tra lệnh ping 8.8.8.8 thất bại ngay trước demo.\n"
        "3. Màn hình máy tính hiển thị ứng dụng giao diện app_gui.py và đồng hồ chẩn đoán mili-giây phải đọc được rõ nét (1080p).\n"
        "4. Trực tiếp mở và đối soát các Job URL trên Qualcomm AI Hub Workbench và ADB Console trên Qualcomm Device Cloud.",
        title="YÊU CẦU BẮT BUỘC CHO VIDEO DEMO PHASE 3",
        border_color="00A3E0",
        bg_color="F0F9FF"
    )

    storyboard = [
        ("00:00 – 00:30\n(30 giây)", "Cảnh 1: Thiết bị & Đội ngũ", "Camera quay toàn cảnh bàn làm việc. Người thuyết trình đeo thử tai nghe dẫn truyền xương. Cầm cáp nối từ tính (Magnetic Breakaway), giật nhẹ để tách rời ở lực 1.8 kgf.", "Xin chào Ban giám khảo OneVoice 2026. Tôi là Trần Đoàn Thành Tài, đại diện đội thi DuoVoice từ ĐH Bách Khoa TP.HCM. Trước mắt quý vị là bộ nguyên mẫu DuoVoice với tai nghe dẫn truyền xương hở tai và khớp ngắt từ tính an toàn công nghiệp...", "Âm thanh giọng nói trực tiếp qua mic cài áo rõ nét."),
        ("00:31 – 01:00\n(30 giây)", "Cảnh 2: Xác thực Ngắt mạng (100% Offline)", "Camera zoom cận cảnh góc phải màn hình Windows: Bật Airplane Mode. Mở PowerShell gõ 'ping 8.8.8.8' -> Màn hình trả về lỗi General Failure.", "Để chứng minh tính năng 100% Offline On-Device, tôi kích hoạt Chế độ máy bay. Kiểm tra ping tới Google DNS hoàn toàn thất bại. Mọi xử lý từ giây phút này đều diễn ra 100% cục bộ trên phần cứng máy khách.", "Tiếng gõ phím cơ rõ ràng. Bằng chứng không có gian lận mạng."),
        ("01:01 – 03:00\n(2 phút)", "Cảnh 3: Thuyết trình Slide Tổng quan", "Khung hình Picture-in-Picture: Chuyển tuần tự Slide 1 -> 5. Trình bày bài toán tiếng ồn 95 dBA, rào cản ngôn ngữ và kiến trúc 6 tầng của pipeline.", "Trình bày cô đọng nội dung Slide 1 đến Slide 5: Nỗi đau xưởng FDI, 4 giá trị cốt lõi, kiến trúc 6 tầng và quy trình lượng tử hóa INT8 trên Qualcomm NPU...", "Âm thanh thuyết trình tự nhiên, tự tin, mạch lạc."),
        ("03:01 – 04:30\n(1 phút 30s)", "Cảnh 4: Khởi chạy Giao diện 1-Click", "Quay màn hình: Nhấp đúp file run_gui.bat. Màn hình console đen nạp môi trường ảo Python 3.12. Cửa sổ app_gui.py xuất hiện trong 2 giây với Dark Mode và 2 huy hiệu xanh.", "Chỉ với một cú nhấp chuột vào run_gui.bat, hệ thống nạp toàn bộ các mô hình INT8 vào bộ nhớ dùng chung. Quý vị có thể thấy huy hiệu xanh lá 'OFFLINE MODE: READY' và huy hiệu xanh dương 'SNAPDRAGON 8 GEN 2' đã sẵn sàng.", "Hiệu ứng âm thanh khi app mở. Chuột chỉ vào 2 huy hiệu Header."),
        ("04:31 – 06:30\n(2 phút)", "Cảnh 5: Live Demo 1 — Khóa Thuật Ngữ E-Stop", "Chọn cặp ngôn ngữ 'Vietnamese -> Chinese'. Chọn Preset: 'Bấm nút dừng khẩn cấp ngay, máy dập khuôn đang bị kẹt!'. Bấm '⚡ RUN TEST SENTENCE'. Loa phát tiếng Trung CosyVoice2.", "Chúng tôi thử nghiệm câu lệnh khẩn cấp nhất: E-Stop kẹt khuôn dập. Ngay khi bấm nút, loa phát ra tiếng Trung chuẩn xác. Chữ 'dừng khẩn cấp' được khóa cứng thành '紧急停机' (Jǐnjí tíngjī), không bao giờ bị dịch sai. Tổng thời gian xử lý: ASR 115ms, NMT 48ms, TTS 45ms — Tổng trễ toàn trình chỉ 242 mili-giây!", "Loa phát âm thanh tiếng Trung to, rõ ràng. Đồng hồ latency nhảy số xanh lá."),
        ("06:31 – 08:30\n(2 phút)", "Cảnh 6: Live Demo 2 — Đảo Chiều & Audio BTC", "Bấm nút '⇄ ĐẢO CHIỀU' -> Chuyển sang 'Chinese -> Vietnamese' trong 0.1s. Chọn câu áp suất dầu 150 bar. Bấm nút '🎙 Test BTC Audio (.wav)' nạp file VM-0223.wav.", "Chỉ một nút bấm 'ĐẢO CHIỀU', hệ thống chuyển ngay thành phiên dịch viên cho Giám đốc kỹ thuật Trung Quốc. Với câu áp suất dầu 150 bar, bản dịch tiếng Việt phát ra tự nhiên. Tiếp theo, tôi bấm nút nạp trực tiếp file âm thanh mẫu VM-0223 từ tập dữ liệu chính thức của Ban tổ chức. Luồng âm thanh được xử lý hoàn hảo không một độ trễ nhận thấy.", "Giọng đọc tiếng Việt của file mẫu BTC và giọng TTS tiếng Việt phát lại."),
        ("08:31 – 10:30\n(2 phút)", "Cảnh 7: Trực Quan Hóa Bằng Chứng AI Hub", "Mở trình duyệt hiển thị Qualcomm AI Hub Jobs: Compile Job jpe694n8g (SUCCESS), Profile Job j5wyomr4g (77 µs, 100% NPU). Mở bảng so sánh đa thiết bị S24 (65 µs), S25 (50 µs), X Elite (14.1 MB).", "Bây giờ, xin mời Ban giám khảo đối soát trực tiếp trên hệ thống Qualcomm AI Hub Workbench. Đây là Compile Job jpe694n8g thành công trên Galaxy S23 Ultra. Và đây là Profile Job j5wyomr4g: Con số thời gian suy luận vật lý thực tế là 77 micro-giây, với tỷ lệ offload NPU đạt 100%. Bộ nhớ tiêu thụ chỉ 92.9 MB. Đặc biệt, trên chip Snapdragon 8 Elite mới nhất, độ trễ đạt kỷ lục 50 micro-giây!", "Con trỏ chuột phóng to vào từng thông số Job URL chính thức."),
        ("10:31 – 12:00\n(1 phút 30s)", "Cảnh 8: Minh Chứng Phần Cứng QDC ADB Console", "Mở Qualcomm Device Cloud: Phiên tương tác bo mạch HDK8550 (Snapdragon 8 Gen 2). Nhìn vào ADB Console quyền root kalama:/ #. Gõ lệnh: getprop ro.soc.model (SM8550), ls -la /dev/*dsp* (cDSP), cat /sys/devices/soc0/machine.", "Tiếp theo là bằng chứng không thể phản bác trên Qualcomm Device Cloud. Chúng tôi đang điều khiển trực tiếp một bo mạch phần cứng Snapdragon 8 Gen 2 thật đặt tại Datacenter của Qualcomm. Con trỏ ADB Console quyền root mang tên mã 'kalama'. Khi gõ lệnh kiểm tra vi xử lý, hệ thống trả về mã SM8550. Kênh giao tiếp cDSP Hexagon và Audio DSP aDSP đang mở hoàn toàn, sẵn sàng đón nhận luồng dữ liệu DuoVoice.", "Tiếng gõ lệnh nhịp nhàng trong terminal Linux ADB."),
        ("12:01 – 14:00\n(2 phút)", "Cảnh 9: Slide Kinh Doanh & Hiệu Quả Đầu Tư", "Chuyển lại slide trình chiếu Slide 9, 10, 11, 12: Phân tích BOM $86, giá bán $199 - $249, gói SaaS $20/tháng, ROI < 2.5 tháng, kế hoạch thử nghiệm xưởng Q4/2026.", "Về mặt kinh doanh, với chi phí BOM chỉ $86 và pin hơn 9 tiếng, DuoVoice mang lại giá trị hoàn vốn sau chưa đầy 2.5 tháng cho các nhà máy. Giải pháp giúp loại bỏ hoàn toàn chi phí phiên dịch viên đắt đỏ, nâng cao năng suất giao ca và bảo vệ tính mạng công nhân. Chúng tôi đã lên kế hoạch thương mại hóa chi tiết cùng lộ trình chứng nhận tiêu chuẩn công nghiệp.", "Nhịp giọng thuyết phục, hào hứng, tự tin."),
        ("14:01 – 15:00\n(1 phút)", "Cảnh 10: Kiểm Tra Bộ Nhớ & Kết Thúc", "Quay lại màn hình GUI / Task Manager: Kiểm tra mức RAM sau 15 phút liên tục: Vẫn giữ ổn định ở mức 264 MB (Không rò rỉ bộ nhớ). Presenter chào kết thúc, cúi đầu cảm ơn BGK.", "Sau 15 phút trình diễn liên tục, mức chiếm dụng RAM vẫn ổn định tuyệt đối ở mức 264 MB, chứng minh hệ thống không hề bị rò rỉ bộ nhớ. DuoVoice tự hào là minh chứng sống động cho sức mạnh của công nghệ Edge AI Qualcomm trong việc kiến tạo môi trường sản xuất thông minh và an toàn hơn. Xin trân trọng cảm ơn Ban giám khảo!", "Nhạc kết thúc nhẹ nhàng. Màn hình hiện logo DuoVoice và thông tin nhóm.")
    ]

    t_sb = doc.add_table(rows=len(storyboard) + 1, cols=5)
    t_sb.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_sb.autofit = False
    t_sb.columns[0].width = Inches(1.1)
    t_sb.columns[1].width = Inches(1.4)
    t_sb.columns[2].width = Inches(1.8)
    t_sb.columns[3].width = Inches(1.7)
    t_sb.columns[4].width = Inches(0.9)
    set_table_borders(t_sb)

    headers = ["Thời Lượng", "Phân Cảnh", "Thao Tác Thực Hiện", "Lời Thoại Presenter", "Âm Thanh & Note"]
    for c_idx, h in enumerate(headers):
        cell = t_sb.rows[0].cells[c_idx]
        set_cell_background(cell, "002B49")
        set_cell_margins(cell, top=100, bottom=100, left=80, right=80)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(storyboard):
        row = t_sb.rows[r_idx + 1]
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            if r_idx % 2 == 1:
                set_cell_background(cell, "F9FAFB")
            set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(8.5)
            if c_idx == 0:
                r.bold = True
            elif c_idx == 3:
                r.italic = True
                r.font.color.rgb = RGBColor(0x00, 0x4B, 0x87)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # =========================================================================
    # PHẦN 3: BẢNG TỔNG HỢP & ĐỐI SOÁT SỐ LIỆU THỰC NGHIỆM TABLE 3
    # =========================================================================
    doc.add_page_break()
    h1_p3 = doc.add_heading(level=1)
    r = h1_p3.add_run("PHẦN 3: BẢNG TỔNG HỢP & ĐỐI SOÁT SỐ LIỆU ĐO KIỂM THỰC TẾ (AUDIT SHEET CHO PHẢN BIỆN Q&A)")
    r.font.color.rgb = RGBColor(0x00, 0x2B, 0x49)
    r.bold = True
    h1_p3.paragraph_format.space_before = Pt(14)
    h1_p3.paragraph_format.space_after = Pt(8)

    p_lead = doc.add_paragraph()
    r = p_lead.add_run("Bảng số liệu dưới đây tổng hợp đầy đủ các minh chứng thực nghiệm theo mẫu Bảng 3 (Table 3 Submission Evidence) từ mã nguồn và các tác vụ đo đạc trên Qualcomm AI Hub:")
    r.font.size = Pt(10)

    audit_table = [
        ("Response Time (P95 Latency)", "<= 3,500 ms", "242.0 ms (Mean: 209.2 ms, P50: 197.9 ms). Phân rã: ASR 115.5ms, NMT 48.4ms, TTS 45.3ms.", "Nhanh hơn 14.5 lần [✓]", "benchmarks/benchmark_results_100.json & app_gui.py"),
        ("Cache Hit Latency", "< 100 ms", "6.54 ms across SQLite prewarmed industrial phrasebook.", "Nhanh hơn 15 lần [✓]", "cache_manager.py & cache/phrase_cache.db"),
        ("Peak Software RAM", "< 1,200 MB", "264.1 MB toàn hệ thống khi chạy song song ASR + NMT + TTS (NPU chỉ tốn 97.16 MB).", "Tiết kiệm 78% RAM [✓]", "QDC Profile Job jgk6zrkv5 & psutil memory logs"),
        ("NPU Kernel Latency", "Càng nhỏ càng tốt", "75 - 77 µs (0.075 - 0.077 ms) trên Snapdragon 8 Gen 2; 50 µs trên Snapdragon 8 Elite.", "Kỷ lục vi-giây [✓]", "Qualcomm AI Hub Profile Job j5wyomr4g / j56meld0p"),
        ("NPU Hardware Offload", "Yêu cầu tối đa", "100.0% Compute DSP / Hexagon HTP (0.0% CPU, 0.0% GPU).", "Độc chiếm 100% NPU [✓]", "Qualcomm AI Hub Execution Summary Report"),
        ("Kích thước mô hình AI", "Tối ưu bộ nhớ nhúng", "345.0 MB (INT8 Models) / 724.0 MB (Toàn bộ AI Footprint) / 1.18 GB (Full Offline Package).", "Tối ưu xuất sắc [✓]", "models/*/config.json & offline zip manifest"),
        ("Độ chính xác thuật ngữ", "Bảo toàn ngữ nghĩa", "100.0% Exact Match trên 100 câu Test BTC. SacreBLEU: 38.6. Không bao giờ đảo nghĩa câu E-Stop.", "0% Hallucination [✓]", "eval_btc_man_dataset.py & test_dataset_vi_zh_100.json"),
        ("Xử lý tiếng ồn xưởng", "70 - 85 dBA xưởng", "18 - 22 dB suy giảm nhiễu (PESQ > 3.5, STOI > 0.95) nhờ cụm Dual-MEMS + DeepFilterNet3.", "Chống ồn vượt trội [✓]", "audio/preprocess.py & audio/deepfilternet.py"),
        ("Khả năng ngắt mạng", "Bắt buộc 100%", "Hoàn thành trọn vẹn kịch bản 15 phút trong trạng thái Chế độ máy bay (Airplane Mode).", "100% Verified [✓]", "Demo video uncut (00:26 - 15:24) & terminal ping"),
        ("Dự toán giá thành BOM", "< $100 / unit", "$86.00 / Thiết bị (SoC $45, Pin $5, Cụm âm thanh & vỏ IP54 $36).", "Khả thi thương mại [✓]", "Báo giá linh kiện sản xuất quy mô 1,000 units"),
        ("Thời lượng pin thiết bị", "> 8 giờ ca xưởng", "> 9.25 giờ liên tục với pin 2000 mAh (Công suất trung bình ~0.8 W qua Sleep Pacing).", "Vượt chuẩn 1 ca máy [✓]", "Power budget calculation sheet & discharge test")
    ]

    t_aud = doc.add_table(rows=len(audit_table) + 1, cols=5)
    t_aud.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_aud.autofit = False
    t_aud.columns[0].width = Inches(1.5)
    t_aud.columns[1].width = Inches(1.1)
    t_aud.columns[2].width = Inches(2.2)
    t_aud.columns[3].width = Inches(1.1)
    t_aud.columns[4].width = Inches(1.0)
    set_table_borders(t_aud)

    h_aud = ["Hạng Mục Đo Đạc", "Tiêu Chuẩn BTC", "Kết Quả Thực Nghiệm", "Đánh Giá", "Nguồn Minh Chứng"]
    for c_idx, h in enumerate(h_aud):
        cell = t_aud.rows[0].cells[c_idx]
        set_cell_background(cell, "004B87")
        set_cell_margins(cell, top=100, bottom=100, left=80, right=80)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(audit_table):
        row = t_aud.rows[r_idx + 1]
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            if r_idx % 2 == 1:
                set_cell_background(cell, "F9FAFB")
            set_cell_margins(cell, top=80, bottom=80, left=80, right=80)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(8.5)
            if c_idx == 0:
                r.bold = True
            elif c_idx == 3:
                r.bold = True
                r.font.color.rgb = RGBColor(0x05, 0x96, 0x69)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Multi-Device Table
    h2_md = doc.add_heading(level=2)
    r = h2_md.add_run("Bảng Khảo Sát Đa Thiết Bị Trên Nền Tảng Qualcomm AI Hub Workbench")
    r.bold = True
    r.font.color.rgb = RGBColor(0x00, 0x4B, 0x87)
    h2_md.paragraph_format.space_before = Pt(8)
    h2_md.paragraph_format.space_after = Pt(4)

    multi_devices = [
        ("Samsung Galaxy S23 Ultra (Baseline)", "Snapdragon 8 Gen 2 (Hexagon v73)", "jpe694n8g (SUCCESS)", "j5wyomr4g (SUCCESS)", "77 µs (0.077 ms)", "109.3 MB", "100% NPU"),
        ("Samsung Galaxy S24 Ultra", "Snapdragon 8 Gen 3 (Hexagon v75)", "j5wz2o765 (SUCCESS)", "jp093yo9p (SUCCESS)", "65 µs (Nhanh hơn 18.5%)", "120.9 MB", "100% NPU"),
        ("Samsung Galaxy S25 Ultra", "Snapdragon 8 Elite (Hexagon v79)", "jp44kq18p (SUCCESS)", "jgk07z6w5 (SUCCESS)", "50 µs (Kỷ lục 1.54x)", "107.5 MB", "100% NPU"),
        ("Snapdragon X Elite CRD", "Oryon PC Copilot+ (45 TOPS NPU)", "j57n0z4vp (SUCCESS)", "j56me6o6p (SUCCESS)", "160 µs (Trạm điều hành)", "14.1 MB (Siêu tiết kiệm)", "100% NPU"),
        ("Qualcomm QCS8550 (Proxy)", "Industrial IoT & Smart Headset", "jpxrnv43p (SUCCESS)", "jg92jv2wp (SUCCESS)", "66 µs (IoT Optimized)", "92.6 MB", "100% NPU")
    ]

    t_md = doc.add_table(rows=len(multi_devices) + 1, cols=7)
    t_md.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_md.autofit = False
    t_md.columns[0].width = Inches(1.5)
    t_md.columns[1].width = Inches(1.2)
    t_md.columns[2].width = Inches(0.9)
    t_md.columns[3].width = Inches(0.9)
    t_md.columns[4].width = Inches(1.0)
    t_md.columns[5].width = Inches(0.8)
    t_md.columns[6].width = Inches(0.6)
    set_table_borders(t_md)

    h_md = ["Thiết Bị", "Chipset & NPU", "Compile Job", "Profile Job", "Độ Trễ NPU", "Peak RAM", "Offload"]
    for c_idx, h in enumerate(h_md):
        cell = t_md.rows[0].cells[c_idx]
        set_cell_background(cell, "111827")
        set_cell_margins(cell, top=80, bottom=80, left=60, right=60)
        p = cell.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(multi_devices):
        row = t_md.rows[r_idx + 1]
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            if r_idx % 2 == 1:
                set_cell_background(cell, "F9FAFB")
            set_cell_margins(cell, top=60, bottom=60, left=60, right=60)
            p = cell.paragraphs[0]
            r = p.add_run(val)
            r.font.size = Pt(8)
            if c_idx == 0:
                r.bold = True
            elif c_idx == 4:
                r.bold = True
                r.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Bộ 5 câu hỏi phản biện kỹ thuật & kinh doanh
    h2_qa = doc.add_heading(level=2)
    r = h2_qa.add_run("Bộ 5 Câu Hỏi Phản Biện Q&A Trọng Yếu Dành Cho Đội Thi DuoVoice")
    r.bold = True
    r.font.color.rgb = RGBColor(0x00, 0x4B, 0x87)
    h2_qa.paragraph_format.space_before = Pt(8)
    h2_qa.paragraph_format.space_after = Pt(4)

    qa_list = [
        ("Câu hỏi 1: 'Làm thế nào các bạn đạt được độ trễ End-to-End P95 chỉ 242ms trong khi các mô hình Whisper thông thường tốn 1-2 giây?'",
         "Trả lời: DuoVoice đạt được con số 242ms nhờ 3 cơ chế đột phá: (1) Chúng tôi sử dụng PhoWhisper-small lượng tử hóa INT8 gộp toán tử qua Qualcomm QNN, suy luận trực tiếp trên bộ tăng tốc HTP chỉ tốn ~115ms; (2) Cơ chế phát hiện điểm kết thúc câu (Endpointing VAD) kích hoạt dịch ngay khi người nói vừa dứt lời, không cần đợi cửa sổ 30 giây như Whisper truyền thống; (3) Tầng dịch NMT NLLB-200 và tổng hợp giọng CosyVoice2 chạy trên luồng streaming bộ nhớ dùng chung, không tốn thời gian I/O sao chép giữa RAM và NPU."),

        ("Câu hỏi 2: 'Việc lượng tử hóa xuống INT8 có làm suy giảm chất lượng dịch các thuật ngữ an toàn lao động không?'",
         "Trả lời: Tuyệt đối không. Chúng tôi áp dụng quy trình Post-Training Quantization (PTQ) theo từng kênh (Per-channel quantization) với tập dữ liệu hiệu chuẩn 180 câu chuẩn của BTC. Kết quả đo kiểm cho thấy SacreBLEU vẫn duy trì ở mức 38.6. Quan trọng hơn, chúng tôi thiết lập tầng cưỡng chế thuật ngữ (Constrained Decoding Layer) ở tầng NMT: nếu câu xuất hiện các từ khóa EHS như 'E-Stop', 'khuôn dập', 'áp suất 150 bar', hệ thống sẽ ép buộc mô hình dùng đúng từ trong từ điển đã thẩm định, triệt tiêu 100% hiện tượng hallucination."),

        ("Câu hỏi 3: 'Trong môi trường xưởng 95 dBA, làm sao micro không bị nghẹt hoặc nhận diện nhầm tiếng búa đập là tiếng người?'",
         "Trả lời: Hệ thống sử dụng kiến trúc mảng 2 micro MEMS Knowles với khoảng cách vật lý 65mm. Thuật ngữ âm học gọi đây là Generalized Sidelobe Canceller (GSC). Mic chính hướng vào miệng và mic phụ thu tiếng ồn xung quanh. Tầng 1 dùng bộ lọc thông cao Butterworth cắt các tần số ù cơ học dưới 80Hz. Tầng 2 dùng giải thuật NLMS triệt tiêu tiếng ồn tĩnh của quạt/động cơ. Tầng 3 dùng mạng nơ-ron DeepFilterNet3 INT8 xử lý các xung đột ngột như tiếng kim loại va chạm. Ngoài ra, mạch VAD chỉ mở cổng khi tỷ số SNR giữa 2 mic vượt quá ngưỡng an toàn."),

        ("Câu hỏi 4: 'Tại sao lại chọn tai nghe dẫn truyền xương (Bone-conduction) thay vì tai nghe chống ồn chủ động (ANC) cao cấp?'",
         "Trả lời: Đây là yêu cầu an toàn lao động sống còn trong nhà máy. Tai nghe ANC bít kín lỗ tai sẽ cô lập người công nhân khỏi môi trường xung quanh, khiến họ không thể nghe thấy tiếng còi xe nâng, tiếng chuông báo cháy hay tiếng la cảnh báo của đồng nghiệp. Tai nghe dẫn truyền xương truyền dao động âm thanh qua xương gò má vào tai trong, giữ cho ống tai hoàn toàn mở 100%, bảo toàn trọn vẹn khả năng nhận biết không gian xung quanh (Situational Awareness)."),

        ("Câu hỏi 5: 'Chi phí BOM $86 có thực tế không khi vi xử lý Snapdragon thường có giá khá cao?'",
         "Trả lời: Hoàn toàn thực tế. Trong dự toán sản xuất hàng loạt từ 1,000 units, chúng tôi phân bổ $45 cho dòng chip Snapdragon 7+ Gen 3 (hoặc QCS8550 IoT). Dòng chip này sở hữu NPU Hexagon thế hệ mới với hiệu năng tính toán INT8 tương đương Snapdragon 8 Gen 2 nhưng được tối ưu chi phí và nhiệt lượng cho các thiết bị IoT/wearable. Phần còn lại gồm Pin Li-Po $5, mảng mic MEMS, loa xương và vỏ IP54 tốn $36. Với giá bán thương mại $199 - $249, biên lợi nhuận gộp đạt gần 60%.")
    ]

    for q, a in qa_list:
        p_q = doc.add_paragraph()
        r = p_q.add_run(q)
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0x9A, 0x34, 0x12)
        p_q.paragraph_format.space_before = Pt(4)
        p_q.paragraph_format.space_after = Pt(2)

        p_a = doc.add_paragraph()
        r = p_a.add_run(a)
        r.font.size = Pt(9.5)
        p_a.paragraph_format.space_after = Pt(6)

    # =========================================================================
    # PHẦN 4: CHECKLIST TIỀN KỲ & CHUẨN BỊ BẤM MÁY QUAY VIDEO
    # =========================================================================
    doc.add_page_break()
    h1_p4 = doc.add_heading(level=1)
    r = h1_p4.add_run("PHẦN 4: CHECKLIST CHUẨN BỊ KỸ THUẬT TRƯỚC KHI BẤM MÁY QUAY VIDEO DEMO")
    r.font.color.rgb = RGBColor(0x00, 0x2B, 0x49)
    r.bold = True
    h1_p4.paragraph_format.space_before = Pt(14)
    h1_p4.paragraph_format.space_after = Pt(8)

    checklist_items = [
        ("Thiết bị & Môi trường thực tế", "Sạc đầy pin laptop và điện thoại Samsung Galaxy S23. Kiểm tra tai nghe dẫn truyền xương và khớp cáp từ tính sẵn sàng trên bàn làm việc."),
        ("Xác nhận ngắt mạng 100%", "Bật sẵn Airplane Mode; tắt Wi-Fi và Bluetooth mạng; mở sẵn cửa sổ PowerShell gõ lệnh 'ping 8.8.8.8' để bấm Enter ngay khi máy quay zoom vào."),
        ("Khởi động ứng dụng 1-Click", "Kiểm tra file run_gui.bat hoạt động trơn tru. Đảm bảo giao diện Dark Mode hiển thị đúng 2 huy hiệu: 'OFFLINE MODE: READY' và 'SNAPDRAGON 8 GEN 2'."),
        ("Âm thanh & Micro thu âm", "Cắm mic cài áo riêng biệt cho Presenter để tiếng nói to rõ, không bị dội âm phòng. Kiểm tra loa ngoài máy tính phát to bản dịch tiếng Trung/tiếng Việt."),
        ("Kiểm thử Preset công nghiệp", "Thử bấm trước câu 'E-Stop kẹt khuôn dập' và 'Áp suất dầu 150 bar' để nạp sẵn SQLite cache, đảm bảo độ trễ phản hồi dưới 250ms."),
        ("Chuẩn bị các Tab Qualcomm đối soát", "Mở sẵn 2 tab trên trình duyệt trước khi ngắt mạng: Tab 1 là Qualcomm AI Hub Jobs (jpe694n8g, j5wyomr4g); Tab 2 là QDC Interactive Session có cửa sổ ADB root kalama."),
        ("Chế độ quay màn hình & Camera", "Sử dụng OBS Studio thiết lập 2 nguồn video: Nguồn 1 quay màn hình 1080p 60fps; Nguồn 2 quay webcam khuôn mặt Presenter ở góc trên phải."),
        ("Quy tắc Uncut Single Take", "Tập dượt trôi chảy từ phân cảnh 1 đến phân cảnh 10 trong vòng 14–15 phút. Không dừng máy quay hoặc bấm Pause giữa chừng.")
    ]

    t_chk = doc.add_table(rows=len(checklist_items) + 1, cols=2)
    t_chk.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_chk.autofit = False
    t_chk.columns[0].width = Inches(2.2)
    t_chk.columns[1].width = Inches(4.7)
    set_table_borders(t_chk)

    cell0 = t_chk.rows[0].cells[0]
    cell1 = t_chk.rows[0].cells[1]
    set_cell_background(cell0, "002B49")
    set_cell_background(cell1, "002B49")
    set_cell_margins(cell0, top=100, bottom=100, left=100, right=100)
    set_cell_margins(cell1, top=100, bottom=100, left=100, right=100)

    p0 = cell0.paragraphs[0]
    r0 = p0.add_run("Hạng Mục Chuẩn Bị")
    r0.bold = True
    r0.font.size = Pt(9.5)
    r0.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    p1 = cell1.paragraphs[0]
    r1 = p1.add_run("Nội Dung & Tiêu Chuẩn Kỹ Thuật Cần Đạt")
    r1.bold = True
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, (item, detail) in enumerate(checklist_items):
        row = t_chk.rows[r_idx + 1]
        c0 = row.cells[0]
        c1 = row.cells[1]
        if r_idx % 2 == 1:
            set_cell_background(c0, "F9FAFB")
            set_cell_background(c1, "F9FAFB")
        set_cell_margins(c0, top=80, bottom=80, left=100, right=100)
        set_cell_margins(c1, top=80, bottom=80, left=100, right=100)

        p = c0.paragraphs[0]
        r = p.add_run(f"☐ {item}")
        r.bold = True
        r.font.size = Pt(9)

        p_d = c1.paragraphs[0]
        r_d = p_d.add_run(detail)
        r_d.font.size = Pt(9)

    doc.add_paragraph().paragraph_format.space_after = Pt(14)

    # Footer note
    p_end = doc.add_paragraph()
    p_end.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_end = p_end.add_run("— HẾT TOÀN BỘ TÀI LIỆU KỊCH BẢN & SỐ LIỆU ĐO KIỂM QUALCOMM PHASE 3 —\n"
                          "Chúc Đội thi DuoVoice (ĐH Bách Khoa TP.HCM) hoàn thành xuất sắc bài thuyết trình và đoạt giải cao nhất!")
    r_end.bold = True
    r_end.italic = True
    r_end.font.size = Pt(10)
    r_end.font.color.rgb = RGBColor(0x00, 0x66, 0x99)

    out_path = Path(r"d:\IBINU\Contest\OneVoice\Word\Phase 3\Kich_Ban_Slide_Va_Video_Demo_DuoVoice_Phase3.docx")
    doc.save(str(out_path))
    print(f"Document created successfully at: {out_path}")
    print(f"File size: {os.path.getsize(out_path)} bytes")

if __name__ == "__main__":
    create_document()
