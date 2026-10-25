"""
ONNX Runtime Wrapper
General-purpose CPU/CUDA/DirectML execution provider manager.
"""

from typing import List, Optional
import onnxruntime as ort


class ONNXRuntime:
    """
    Configures ONNX Runtime sessions for cross-platform deployment.
    """

    @staticmethod
    def get_providers(prefer_cuda: bool = True) -> List[str]:
        """Return best available provider list."""
        available = ort.get_available_providers()
        
        if prefer_cuda and "CUDAExecutionProvider" in available:
            return ["CUDAExecutionProvider", "CPUExecutionProvider"]
        if "DmlExecutionProvider" in available:
            return ["DmlExecutionProvider", "CPUExecutionProvider"]
        return ["CPUExecutionProvider"]

    @staticmethod
    def create_session_options(
        intra_threads: int = 4,
        inter_threads: int = 2,
        optimization_level: str = "all"
    ) -> ort.SessionOptions:
        """Build standardized SessionOptions."""
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = intra_threads
        opts.inter_op_num_threads = inter_threads
        
        level_map = {
            "disable": ort.GraphOptimizationLevel.ORT_DISABLE_ALL,
            "basic": ort.GraphOptimizationLevel.ORT_ENABLE_BASIC,
            "extended": ort.GraphOptimizationLevel.ORT_ENABLE_EXTENDED,
            "all": ort.GraphOptimizationLevel.ORT_ENABLE_ALL,
        }
        opts.graph_optimization_level = level_map.get(optimization_level, ort.GraphOptimizationLevel.ORT_ENABLE_ALL)
        return opts

    @staticmethod
    def log_capabilities():
        """Print available providers and versions for debugging."""
        print(f"[ONNXRuntime] Version: {ort.__version__}")
        print(f"[ONNXRuntime] Providers: {ort.get_available_providers()}")
