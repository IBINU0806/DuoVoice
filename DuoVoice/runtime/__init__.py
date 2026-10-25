"""
Runtime Subsystem for DuoVoice
Modules:
  - QNNRuntime: Qualcomm Neural Processing SDK Execution Provider
  - ONNXRuntime: Standard ONNX Runtime provider
  - QNNModelExporter: Qualcomm AI Hub and QNN DLC compilation / INT8 quantization
"""

from .onnx_runtime import ONNXRuntime
from .qnn_runtime import QNNRuntime
from .export_qnn import QNNModelExporter

__all__ = [
    "ONNXRuntime",
    "QNNRuntime",
    "QNNModelExporter",
]
