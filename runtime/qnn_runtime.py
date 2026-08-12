"""
QNN Runtime Wrapper
Qualcomm Neural Network (QNN) execution provider for ONNX Runtime.
Used for NPU-accelerated inference on Snapdragon devices.
"""

import os
from pathlib import Path
from typing import Optional, List


class QNNRuntime:
    """
    Manages QNN EP context: HTP backend, profiling, and DLC caching.
    """

    def __init__(
        self,
        qnn_sdk_path: Optional[Path] = None,
        backend_path: Optional[str] = None,
        profiling_level: str = "basic"
    ):
        self.sdk_path = qnn_sdk_path or self._discover_sdk()
        self.backend_path = backend_path or self._default_backend()
        self.profiling_level = profiling_level
        self._validate_environment()

    def _discover_sdk(self) -> Optional[Path]:
        env = os.environ.get("QNN_SDK_ROOT")
        if env:
            return Path(env)
        # Common install paths
        candidates = [
            Path("/opt/qcom/aistack/qnn"),
            Path("C:/Qualcomm/QNN_SDK"),
        ]
        for c in candidates:
            if c.exists():
                return c
        return None

    def _default_backend(self) -> str:
        # HTP (Hexagon Tensor Processor) backend library
        if self.sdk_path:
            lib_path = self.sdk_path / "lib" / "x86_64-linux-clang" / "libQnnHtp.so"
            if lib_path.exists():
                return str(lib_path)
        return "libQnnHtp.so"

    def _validate_environment(self):
        if self.sdk_path is None or not self.sdk_path.exists():
            print("[QNNRuntime] Warning: QNN SDK not found. CPU fallback will be used.")

    def get_provider_options(self) -> dict:
        """Return kwargs for ONNX Runtime SessionOptions."""
        return {
            "backend_path": self.backend_path,
            "profiling_level": self.profiling_level,
            "qnn_context_cache_enable": True,
            "qnn_context_cache_path": str(Path(__file__).parent.parent / "cache" / "qnn_context.bin"),
        }

    def is_available(self) -> bool:
        try:
            import onnxruntime as ort
            return "QNNExecutionProvider" in ort.get_available_providers()
        except Exception:
            return False
