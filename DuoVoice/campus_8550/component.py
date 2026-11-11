"""Run real ONNX components with CPU or strict QNN, and prepare SDK raw inputs."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import platform
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def provider_configuration(backend, available, library):
    if backend == 'cpu':
        if 'CPUExecutionProvider' not in available:
            raise RuntimeError('CPUExecutionProvider unavailable')
        return ['CPUExecutionProvider']
    if 'QNNExecutionProvider' not in available:
        raise RuntimeError('QNNExecutionProvider unavailable; ordinary onnxruntime wheels are CPU-only')
    if library is None or not Path(library).is_file():
        raise FileNotFoundError('Pass the actual target ARM64 libQnnHtp.so via --backend-library')
    return [('QNNExecutionProvider', {'backend_path': str(Path(library).resolve()), 'profiling_level': 'basic'})]


def compare(reference, actual, tolerance):
    import numpy as np
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Tolerance must be finite and nonnegative')
    result = {'passed': True, 'relative_rmse_limit': tolerance, 'outputs': {}}
    if set(reference) != set(actual):
        return {**result, 'passed': False, 'reason': 'Output names differ'}
    for name, expected in reference.items():
        observed = actual[name]
        if not expected or len(expected) != len(observed):
            result['passed'] = False
            result['outputs'][name] = {'passed': False, 'reason': 'Sample count differs/empty'}
            continue
        rows = []
        for wanted, got in zip(expected, observed):
            wanted, got = np.asarray(wanted), np.asarray(got)
            if wanted.shape != got.shape or not np.isfinite(wanted).all() or not np.isfinite(got).all():
                row = {'passed': False, 'reason': 'Shape mismatch/nonfinite output'}
            else:
                delta = got.astype(np.float64) - wanted.astype(np.float64)
                relative = float(np.linalg.norm(delta.ravel()) / max(np.linalg.norm(wanted.ravel()), 1e-12))
                row = {'passed': relative <= tolerance, 'relative_rmse': relative,
                       'max_abs_error': float(np.max(np.abs(delta), initial=0))}
            rows.append(row)
            result['passed'] &= row['passed']
        result['outputs'][name] = rows
    return result


def write_raw_inputs(data, metadata, output):
    import numpy as np
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    specs = {}
    with np.load(Path(data) / 'inputs.npz', allow_pickle=False) as archive:
        for split in ('cal', 'eval'):
            lines = []
            for index in range(metadata[f'{split}_count']):
                paths = []
                for name in metadata['input_names']:
                    if not name.replace('_', '').isalnum():
                        raise ValueError(f'Unsupported raw input name: {name}')
                    value = archive[f'{split}_{index:03d}__{name}']
                    if value.dtype.kind not in 'fiu' or not np.isfinite(value).all():
                        raise ValueError(f'Invalid raw tensor: {name}')
                    filename = f'{split}_{index:03d}_{name}.raw'
                    value.tofile(output / filename)
                    paths.append(f'{name}:={filename}')
                    specs[name] = {'dtype': str(value.dtype), 'shape': list(value.shape)}
                lines.append(' '.join(paths))
            (output / f'{split}.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (output / 'tensor_spec.json').write_text(json.dumps(specs, indent=2), encoding='utf-8')


def run(model, data, output, backend='cpu', library=None, repeats=3, tolerance=0.01):
    import numpy as np
    import onnxruntime as ort
    from runtime.artifacts import inspect_onnx
    from campus_8550.campus import save, digest
    model, data, output = Path(model).resolve(), Path(data).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError('Use a new component output directory')
    if repeats < 1 or not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Positive repeats and finite nonnegative tolerance required')
    inspection = inspect_onnx(model)
    metadata = json.loads((data / 'metadata.json').read_text(encoding='utf-8'))
    if not inspection['valid'] or inspection['artifact_sha256'] != metadata['artifact_sha256']:
        raise ValueError('Model and prepared data identity differ')
    if set(metadata['calibration_ids']) & set(metadata['evaluation_ids']):
        raise ValueError('Calibration and evaluation overlap')
    output.mkdir(parents=True)
    report = {'schema': 1, 'started_utc': datetime.now(timezone.utc).isoformat(),
              'requested_backend': backend, 'actual_providers': [], 'passed': False,
              'platform': platform.platform(), 'machine': platform.machine(), 'python': sys.version,
              'onnxruntime': ort.__version__, 'component': metadata['component'],
              'artifact_sha256': inspection['artifact_sha256'],
              'inputs_sha256': digest(data / 'inputs.npz'), 'reference_sha256': digest(data / 'reference.npz'),
              'scope': metadata.get('scope', 'model_component_only'), 'pipeline_e2e': False,
              'physical_qcs8550_verified': False, 'timing_ms': [],
              'note': 'Component tensor parity is not full ASR, translation or speech-quality validation.'}
    try:
        providers = provider_configuration(backend, ort.get_available_providers(), library)
        if backend == 'qnn' and (platform.system() != 'Linux' or platform.machine().lower() not in {'aarch64', 'arm64'}):
            raise RuntimeError('Campus QNN execution requires Linux ARM64')
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
        options.add_session_config_entry('session.intra_op.allow_spinning', '0')
        options.enable_profiling = True
        options.profile_file_prefix = str(output / 'ort_profile')
        if backend == 'qnn':
            options.add_session_config_entry('session.disable_cpu_ep_fallback', '1')
        started = time.perf_counter()
        session = ort.InferenceSession(str(model), sess_options=options, providers=providers)
        session.disable_fallback()
        report['session_creation_ms'] = (time.perf_counter() - started) * 1000
        report['actual_providers'] = session.get_providers()
        if backend == 'qnn' and report['actual_providers'][0] != 'QNNExecutionProvider':
            raise RuntimeError('QNN session silently fell back; refusing accelerator result')
        input_names = [i.name for i in session.get_inputs()]
        output_names = [o.name for o in session.get_outputs()]
        if input_names != metadata['input_names'] or output_names != metadata['output_names']:
            raise ValueError('Runtime model IO names/order differ from prepared data')
        with np.load(data / 'inputs.npz', allow_pickle=False) as archive:
            samples = [{name: archive[f'eval_{i:03d}__{name}'].copy() for name in input_names}
                       for i in range(metadata['eval_count'])]
        if not samples:
            raise ValueError('No evaluation inputs')
        started = time.perf_counter()
        session.run(output_names, samples[0])
        report['warmup_ms'] = (time.perf_counter() - started) * 1000
        actual = {name: [] for name in output_names}
        for index, sample in enumerate(samples):
            for repeat in range(repeats):
                started = time.perf_counter()
                values = session.run(output_names, sample)
                report['timing_ms'].append({'sample': index, 'repeat': repeat,
                                           'duration': (time.perf_counter() - started) * 1000})
                if repeat == 0:
                    for name, value in zip(output_names, values):
                        actual[name].append(value)
        with np.load(data / 'reference.npz', allow_pickle=False) as archive:
            reference = {name: [archive[f'{name}__{i}'].copy() for i in range(metadata['eval_count'])]
                         for name in output_names}
        report['parity'] = compare(reference, actual, tolerance)
        report['profile_file'] = session.end_profiling()
        if backend == 'qnn':
            profile = json.loads(Path(report['profile_file']).read_text(encoding='utf-8'))
            node_providers = {e.get('args', {}).get('provider') for e in profile
                              if e.get('cat') == 'Node' and e.get('args', {}).get('provider')}
            report['profile_node_providers'] = sorted(node_providers)
            if not node_providers or node_providers != {'QNNExecutionProvider'}:
                raise RuntimeError('Profile does not establish exclusive QNN node execution')
        np.savez_compressed(output / 'outputs.npz', **{f'{n}__{i}': v for n, rows in actual.items() for i, v in enumerate(rows)})
        durations = [r['duration'] for r in report['timing_ms']]
        report.update(mean_ms=statistics.mean(durations), median_ms=statistics.median(durations),
                      passed=report['parity']['passed'])
    except Exception as exc:
        report['error'] = f'{type(exc).__name__}: {exc}'
    save(output / 'report.json', report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--backend', choices=('cpu', 'qnn'), default='cpu')
    parser.add_argument('--backend-library', type=Path)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--tolerance', type=float, default=0.01)
    args = parser.parse_args()
    report = run(args.model, args.data, args.output, args.backend, args.backend_library, args.repeats, args.tolerance)
    print(json.dumps({'passed': report['passed'], 'backend': report['requested_backend'], 'error': report.get('error')}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Component setup failed: {exc}', file=sys.stderr)
        raise SystemExit(1)
