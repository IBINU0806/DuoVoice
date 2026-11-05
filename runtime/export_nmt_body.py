"""Move NLLB's large trained token embedding lookup to the host.

The extracted encoder body preserves positional encoding and attention masking.
It is a component experiment; token lookup and autoregressive decoding remain
outside QNN. Parent parity is checked against recorded full-encoder references.
"""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto
from onnx.utils import Extractor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runtime.artifacts import inspect_onnx, sha256_file
from runtime.prepare_aihub_data import cpu_session
from runtime.aihub_workflow import compare_outputs


def export_body(source, output, prepared_data, destination):
    source, output, prepared_data, destination = map(Path, [source, output, prepared_data, destination])
    embedding_path = output.with_suffix('.embedding.npy')
    if output.exists() or embedding_path.exists() or (destination / 'metadata.json').exists():
        raise ValueError('Use fresh output paths to preserve export provenance')
    parent = inspect_onnx(source)
    metadata = json.loads((prepared_data / 'metadata.json').read_text(encoding='utf-8'))
    if not parent['valid'] or metadata['artifact_sha256'] != parent['artifact_sha256']:
        raise ValueError('Invalid encoder or prepared tensors belong to a different model')
    if 'IsNaN' in parent['ops']:
        raise ValueError('SDPA IsNaN is unsupported on quantized QNN; re-export NLLB with eager attention into a fresh output directory')
    if metadata['component'] != 'nmt_encoder':
        raise ValueError('Expected NLLB encoder preparation')
    model = onnx.load(source)
    gather = next(node for node in model.graph.node if node.name == '/encoder/embed_tokens/Gather')
    if gather.op_type != 'Gather' or gather.input[1] != 'input_ids':
        raise ValueError('Unsupported embedding boundary')
    weight = next(value for value in model.graph.initializer if value.name == gather.input[0])
    matrix = numpy_helper.to_array(weight)
    if matrix.ndim != 2 or matrix.dtype != np.float32:
        raise ValueError('Expected trained FLOAT32 embedding matrix')
    shape = parent['inputs']['input_ids']['shape'] + [matrix.shape[1]]
    boundary = gather.output[0]
    model.graph.value_info.append(helper.make_tensor_value_info(boundary, TensorProto.FLOAT, shape))
    candidates = [boundary] + list(parent['inputs'])
    sliced = Extractor(model).extract_model(candidates, list(parent['outputs']))
    used = {name for node in sliced.graph.node for name in node.input} | {v.name for v in sliced.graph.output}
    inputs = [value for value in sliced.graph.input if value.name in used]
    del sliced.graph.input[:]
    sliced.graph.input.extend(inputs)
    for value in sliced.graph.input:
        if value.name == boundary:
            value.name = 'token_embeddings'
    for node in sliced.graph.node:
        for index, name in enumerate(node.input):
            if name == boundary:
                node.input[index] = 'token_embeddings'
    if any(value.name == weight.name for value in sliced.graph.initializer):
        raise ValueError('Embedding matrix was not removed from the encoder body')
    output.parent.mkdir(parents=True, exist_ok=True)
    onnx.save(sliced, output)
    np.save(embedding_path, matrix)
    embedding_shape = list(matrix.shape)
    del model, sliced, matrix, weight, gather
    inspection = inspect_onnx(output)
    if not inspection['valid']:
        raise ValueError(inspection.get('reason'))
    matrix = np.load(embedding_path, mmap_mode='r', allow_pickle=False)
    session = cpu_session(output)
    packed, references, timings = {}, {}, []
    with np.load(prepared_data / 'inputs.npz', allow_pickle=False) as archive:
        for split in ['cal', 'eval']:
            for index in range(metadata[f'{split}_count']):
                ids = archive[f'{split}_{index:03d}__input_ids']
                if ids.size and (ids.min() < 0 or ids.max() >= matrix.shape[0]):
                    raise ValueError('Token ID outside trained embedding vocabulary')
                entries = {'token_embeddings': np.asarray(matrix[ids])}
                entries.update({name: archive[f'{split}_{index:03d}__{name}']
                                for name in inspection['inputs'] if name != 'token_embeddings'})
                for name, value in entries.items():
                    packed[f'{split}_{index:03d}__{name}'] = value
                if split == 'eval':
                    started = time.perf_counter()
                    values = session.run(metadata['output_names'], entries)
                    timings.append((time.perf_counter() - started) * 1000)
                    for name, value in zip(metadata['output_names'], values):
                        references[f'{name}__{index}'] = value
    count = metadata['eval_count']
    with np.load(prepared_data / 'reference.npz', allow_pickle=False) as archive:
        expected = {name: [archive[f'{name}__{i}'] for i in range(count)] for name in metadata['output_names']}
        actual = {name: [references[f'{name}__{i}'] for i in range(count)] for name in metadata['output_names']}
        parity = compare_outputs(expected, actual, 1e-5)
    if not parity['passed']:
        raise ValueError(f'Extracted body does not match parent encoder: {parity}')
    destination.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(destination / 'inputs.npz', **packed)
    np.savez_compressed(destination / 'reference.npz', **references)
    info = {**metadata, 'component': 'nmt_encoder_body', 'scope': 'encoder_body_with_host_embedding_lookup',
            'full_token_encoder_on_device': False, 'input_names': list(inspection['inputs']),
            'artifact_sha256': inspection['artifact_sha256'], 'parent_artifact_sha256': parent['artifact_sha256'],
            'host_embedding_path': str(embedding_path.resolve()), 'host_embedding_sha256': sha256_file(embedding_path),
            'host_embedding_shape': embedding_shape, 'local_reference_ms': timings,
            'parent_encoder_parity': parity}
    (destination / 'metadata.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    output.with_suffix('.provenance.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"Exported encoder body: {inspection['bytes']} bytes; host embedding {embedding_shape}", flush=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--prepared-data', type=Path, required=True)
    parser.add_argument('--data-output', type=Path, required=True)
    args = parser.parse_args()
    export_body(args.source, args.output, args.prepared_data, args.data_output)


if __name__ == '__main__':
    main()
