# Chuẩn bị và chạy SDK trên KIMQ8550

User guide trong Drive yêu cầu QAIRT gồm QNN/SNPE, target Linux ARM64 và DSP Hexagon v73. Môi trường SDK phải khớp image của box. Gói mang đi có các file gốc được chọn từ QAIRT Community 2.52.0.261104, tải từ [Get Software chính thức](https://www.qualcomm.com/developer/software/qualcomm-ai-engine-direct-sdk). Đây là tài nguyên offline, chưa cài trên box; các lệnh dưới đây là công việc có điều kiện, không phải kết quả đã kiểm chứng.

## Trước khi chuyển đổi

1. Đọc `sdk/qairt/2.52.0.261104/docs/QAIRT-Docs/index.html`, `QAIRT_ReleaseNotes.txt`, LICENSE và các NOTICE. `sdk/sdk_subset.json` liệt kê nội dung đã tải; không coi tập con này là toàn bộ archive vendor. Nếu image cần SDK khác, lấy đúng phiên bản qua link trong HSPTek user guide.
2. Dùng môi trường host mà SDK đó hỗ trợ; Ubuntu x86_64 cho converter Linux không phải Linux ARM64 trên box. WSL hiện chỉ thấy `docker-desktop`, chưa có Ubuntu phát triển.
3. Nhờ kỹ thuật viên xác nhận SDK/runtime phù hợp thiết bị. Converter `x86_64-linux-clang` chạy trên host x86_64; trên box chỉ thực thi target ARM64 và nạp thư viện ARM64/v73. Menu có thể chép cả bộ tài nguyên offline sang thư mục riêng, nhưng không chạy hoặc đưa thư viện host x86_64 vào môi trường target.
4. Ghi `--help`/`--version` của tool vào results. Dùng lệnh/platform validator đúng trong PDF.

## SNPE từ ONNX

Hai component đã chọn có input float32. `deployment/COMPONENT/raw/tensor_spec.json` ghi shape/dtype; `cal.txt` và `eval.txt` không dùng chung mẫu. ONNX đầy đủ và input/reference NPZ có hash, kiểm tra bằng `component.py --backend cpu` trước.

Các DLC đã chuẩn bị nằm ở `deployment/snpe/COMPONENT/`, gồm `model_fp32_io.dlc`, `model_int8_io.dlc` và `validation.json`. Chúng được convert bằng QAIRT 2.52 và kiểm tra số học bằng SNPE CPU trên Windows. Đọc kết quả từng precision trong `validation.json`; không suy ra DSP/QCS8550 đã chạy từ việc có DLC. Raw log host nằm trong `results/sdk_host/`.

Sau khi kích hoạt SDK host đúng hướng dẫn đi kèm, các bước chuẩn là:

```bash
snpe-onnx-to-dlc --help
snpe-dlc-quantize --help
snpe-net-run --help
```

Một số QAIRT mới dùng tên `snpe-dlc-quant`; kiểm tra executable và options thực tế. Ví dụ cú pháp truyền thống, phải đối chiếu `--help` trước khi chạy:

```bash
snpe-onnx-to-dlc --input_network /PACK/deployment/piper_vi_vocoder/model.onnx --output_path /WORK/piper_fp32.dlc --preserve_io
cd /PACK/deployment/piper_vi_vocoder/raw
snpe-dlc-quantize --input_dlc /WORK/piper_fp32.dlc --input_list cal.txt --output_dlc /WORK/piper_int8.dlc
```

Đổi `/PACK` và `/WORK` thành đường dẫn thật. `--preserve_io` đã được kiểm tra với QAIRT 2.52 trên host Windows; nó giữ input layout để dùng đúng raw tensors ONNX trong gói. Không bỏ option này: converter mặc định đã đổi input Piper từ [1,192,128] thành [1,128,192]. Kiểm tra lại DLC info sau mỗi lần convert. Nếu graph prepare là yêu cầu của SDK, dùng SoC/architecture do tài liệu bản SDK và kỹ thuật viên xác nhận; không đoán mã từ tên Galaxy S23. Convert/quantize lỗi thì giữ log và dừng nhánh đó.

Chép DLC đã tạo lên thư mục riêng của đội trên box. Trên box, từ thư mục raw của component:

```bash
snpe-net-run --container /DUONG_DAN_THAT/piper_int8.dlc --input_list eval.txt --use_dsp --output_dir /DUONG_DAN_MOI/snpe_outputs
```

Chỉ thực hiện khi `--help` xác nhận các options. Giữ stdout/stderr, output tensors và profiling/diagnostic log; dùng công cụ profile viewer đúng bản SDK để kiểm tra runtime DSP. Exit code 0 hoặc có file output chưa đủ để khẳng định không fallback CPU.

Với DLC có sẵn, sau khi xác nhận runtime box tương thích với artifact QAIRT 2.52:

```bash
PACK=/data/duovoice_campus_8550
cd "$PACK/deployment/piper_vi_vocoder/raw"
snpe-net-run --container "$PACK/deployment/snpe/piper_vi_vocoder/model_int8_io.dlc" --input_list eval.txt --use_dsp --output_dir "$PACK/results/piper_snpe_dsp_01"
```

Làm tương tự cho `asr_encoder` khi bản INT8 đạt numerical screen. Nếu runtime cũ không đọc được DLC, dùng ONNX + calibration trong gói để convert lại bằng SDK tương ứng; không tự ghi đè runtime hệ thống bằng SDK mang theo. Lưu log lỗi nếu chưa thể làm tại chỗ.

Đối chiếu tên, shape, dtype và thứ tự output với `metadata.json`/`reference.npz`. Layout output do converter thay đổi phải được xác nhận bằng tài liệu/model metadata trước khi so sánh; không tự reshape/transpose để ép pass. Ngưỡng parity FP32 mặc định của runner là 0.01 relative RMSE, không tự áp dụng cho INT8 mà chưa đánh giá. Sai số component không thay thế đánh giá transcript/bản dịch/âm thanh.

## QNN EP

`component.py --backend qnn` hỗ trợ kiểm tra trực tiếp ONNX khi có ONNX Runtime build với QNN và `libQnnHtp.so` đúng ARM64. Runner tắt CPU fallback, lưu ORT profile và yêu cầu Node provider là QNN. Wheel CPU mang theo không chứa QNN; cần môi trường riêng với bản QNN phù hợp, theo [tài liệu ONNX Runtime](https://onnxruntime.ai/docs/execution-providers/QNN-ExecutionProvider.html).

Nếu thiếu SDK hoặc QNN EP tại chỗ, bộ CPU và tensors vẫn sử dụng được. Ghi nhánh accelerator là blocked/pending, giữ nguyên bằng chứng lỗi. Việc tích hợp component vào decoder/pipeline là bước sau khi parity và profile đạt trên box; không thay runtime đang hoạt động bằng component chưa kiểm chứng.
