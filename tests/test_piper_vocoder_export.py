import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto


class VocoderExportTests(unittest.TestCase):
    def test_segment_reference_timings_are_measured_for_segment_not_inherited(self):
        from runtime.artifacts import inspect_onnx
        from runtime.export_piper_vocoder import export_vocoder
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'parent.onnx'
            # Synthetic boundary fixture for exporter control flow only.
            nodes = [helper.make_node('Identity', ['input'], ['boundary']),
                     helper.make_node('Conv', ['boundary', 'weights'], ['v0'],
                                      name='/dec/conv_pre/Conv', pads=[4, 4])]
            nodes.extend(helper.make_node('Relu', [f'v{i}'], [f'v{i+1}']) for i in range(10))
            graph = helper.make_graph(nodes, 'export boundary',
                [helper.make_tensor_value_info('input', TensorProto.FLOAT, [1, 192, 128])],
                [helper.make_tensor_value_info('v10', TensorProto.FLOAT, [1, 192, 128])],
                [numpy_helper.from_array(np.ones((192, 192, 9), np.float32), 'weights')])
            model = helper.make_model(graph, opset_imports=[helper.make_opsetid('', 17)])
            model.ir_version = 9
            onnx.save(model, source)
            prepared = root / 'prepared'
            prepared.mkdir()
            metadata = {'component': 'piper_vi', 'artifact_sha256': inspect_onnx(source)['artifact_sha256'],
                        'cal_count': 1, 'eval_count': 1, 'input_names': ['input'],
                        'local_reference_ms': [123456]}
            (prepared / 'metadata.json').write_text(json.dumps(metadata), encoding='utf-8')
            np.savez(prepared / 'inputs.npz', cal_000__input=np.ones((1, 192, 128), np.float32),
                     eval_000__input=np.ones((1, 192, 128), np.float32))
            session = SimpleNamespace(run=lambda *args: [np.ones((1, 192, 128), np.float32)],
                                      get_outputs=lambda: [SimpleNamespace(name='v10')])
            with patch('runtime.export_piper_vocoder.cpu_session', return_value=session), \
                 patch('time.perf_counter', side_effect=[10, 10.125]):
                export_vocoder(source, root / 'vocoder.onnx', prepared, root / 'data')
            exported = json.loads((root / 'data/metadata.json').read_text(encoding='utf-8'))
            self.assertEqual(exported['local_reference_ms'], [125])
            self.assertEqual(exported['scope'], 'trained_vocoder_segment_only')
            self.assertFalse(exported['full_tts_npu'])


if __name__ == '__main__':
    unittest.main()
