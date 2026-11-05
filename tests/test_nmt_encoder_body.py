import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto


class NMTBodyExportTests(unittest.TestCase):
    def test_known_unsupported_sdpa_isnan_requires_fresh_eager_export(self):
        from tests.test_aihub_artifacts import model_fixture
        from runtime.artifacts import inspect_onnx
        from runtime.export_nmt_body import export_body
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'encoder.onnx'
            model_fixture(source)
            model = onnx.load(source)
            model.graph.node.append(helper.make_node('IsNaN', ['x'], ['unsupported_guard']))
            onnx.save(model, source)
            (root / 'metadata.json').write_text(json.dumps({'component': 'nmt_encoder',
                'artifact_sha256': inspect_onnx(source)['artifact_sha256']}))
            with self.assertRaisesRegex(ValueError, 'IsNaN'):
                export_body(source, root / 'body.onnx', root, root / 'data')

    def test_embedding_is_moved_to_host_without_changing_encoder_output(self):
        from runtime.export_nmt_body import export_body
        from runtime.artifacts import inspect_onnx
        from runtime.prepare_aihub_data import cpu_session
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'encoder.onnx'
            nodes = [helper.make_node('Gather', ['embedding', 'input_ids'], ['embedded'],
                                      name='/encoder/embed_tokens/Gather'),
                     helper.make_node('Transpose', ['embedded'], ['channels'], perm=[0, 2, 1]),
                     helper.make_node('Conv', ['channels', 'kernel'], ['v0'], pads=[8, 8])]
            nodes.extend(helper.make_node('Relu', [f'v{i}'], [f'v{i+1}']) for i in range(10))
            model = helper.make_model(helper.make_graph(nodes, 'synthetic export boundary only',
                [helper.make_tensor_value_info('input_ids', TensorProto.INT64, [1, 128])],
                [helper.make_tensor_value_info('v10', TensorProto.FLOAT, [1, 128, 128])],
                [numpy_helper.from_array(np.full((5000, 128), .1, np.float32), 'embedding'),
                 numpy_helper.from_array(np.full((128, 128, 17), .001, np.float32), 'kernel')]),
                opset_imports=[helper.make_opsetid('', 17)])
            model.ir_version = 9
            onnx.save(model, source)
            prepared = root / 'prepared'
            prepared.mkdir()
            ids = np.arange(128, dtype=np.int64).reshape(1, 128)
            values = cpu_session(source).run(None, {'input_ids': ids})[0]
            np.savez(prepared / 'inputs.npz', cal_000__input_ids=ids, eval_000__input_ids=ids + 1)
            np.savez(prepared / 'reference.npz', v10__0=values)
            metadata = {'component': 'nmt_encoder', 'artifact_sha256': inspect_onnx(source)['artifact_sha256'],
                        'cal_count': 1, 'eval_count': 1, 'input_names': ['input_ids'], 'output_names': ['v10']}
            (prepared / 'metadata.json').write_text(json.dumps(metadata))
            info = export_body(source, root / 'body.onnx', prepared, root / 'data')
            sliced = onnx.load(root / 'body.onnx')
            self.assertNotIn('embedding', [v.name for v in sliced.graph.initializer])
            self.assertEqual([v.name for v in sliced.graph.input], ['token_embeddings'])
            self.assertTrue(info['parent_encoder_parity']['passed'])
            self.assertFalse(info['full_token_encoder_on_device'])
            with np.load(root / 'data/inputs.npz') as arrays:
                np.testing.assert_array_equal(arrays['eval_000__token_embeddings'], np.full((1, 128, 128), .1, np.float32))
            np.testing.assert_array_equal(np.load(root / 'body.embedding.npy', mmap_mode='r'), np.full((5000, 128), .1, np.float32))


if __name__ == '__main__':
    unittest.main()
