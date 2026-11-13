"""Benchmark the prepared DLC components on DSP and retain native profiling evidence."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from campus_8550.campus import digest, save, verify
from campus_8550.evidence import NetworkMonitor, require_target


def parse_profile(text):
    layer = re.findall(r'^\s*\d+: .+ : [\d.]+ (\w+) : ([^\r\n]+)', text, re.MULTILINE)
    subnet = re.findall(r'Subnet \d+ \(([^)]+)\)', text)
    runtimes = sorted(set(value.strip() for value in [runtime for _, runtime in layer] + subnet))
    units = sorted(set(unit for unit, _ in layer))
    numbered_rows = re.findall(r'^\s*\d+:.*$', text, re.MULTILINE)
    total = re.search(r'Total Inference Time:\s*([\d.]+) us', text)
    return {'runtimes': runtimes, 'layer_count': len(layer), 'layer_timing_units': units,
            'total_inference_us': float(total.group(1)) if total else None,
            'exclusive_dsp_verified': bool(layer) and len(layer) == len(numbered_rows) and bool(total) and set(units).issubset({'us', 'cycles'}) and
                all(re.fullmatch(r'(?:DSP|HTP)(?:_[A-Z0-9]+)?', value) for value in runtimes),
            'scope': 'SDK model component inference, not voice-to-voice pipeline latency'}


def run(pack, output):
    import numpy as np
    from benchmarks.measure_run import run as measure
    from campus_8550.component import compare
    require_target('campus')
    pack, output = Path(pack).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError('Use a new native measurement directory')
    errors = verify(pack)
    if errors:
        raise ValueError(f'Pack integrity failed: {errors[:3]}')
    output.mkdir(parents=True)
    monitor = NetworkMonitor(output / 'network_samples.jsonl', True)
    monitor.start()
    report = {'requested_backend': 'DSP', 'passed': False, 'components': {},
              'pipeline_e2e': False, 'sdk': '2.52.0.261104', 'errors': []}
    original_cwd = Path.cwd()
    try:
        sdk = pack / 'sdk/qairt/2.52.0.261104'
        binaries = sdk / 'bin/aarch64-oe-linux-gcc11.2'
        for name in ('snpe-net-run', 'snpe-platform-validator', 'snpe-diagview'):
            path = binaries / name
            if not path.is_file():
                raise FileNotFoundError(path)
            path.chmod(path.stat().st_mode | 0o100)
        os.environ['LD_LIBRARY_PATH'] = str(sdk / 'lib/aarch64-oe-linux-gcc11.2') + ':' + os.environ.get('LD_LIBRARY_PATH', '')
        os.environ['ADSP_LIBRARY_PATH'] = str(sdk / 'lib/hexagon-v73/unsigned') + ';/usr/lib/rfsa/adsp;/dsp;/vendor/lib/rfsa/adsp'
        with (output / 'validator.log').open('w', encoding='utf-8') as log:
            validation = subprocess.run([str(binaries / 'snpe-platform-validator'), '--runtime', 'dsp'],
                                        stdout=log, stderr=subprocess.STDOUT, timeout=90)
        if validation.returncode:
            raise RuntimeError('Private SDK DSP validator failed; keep validator.log and ask campus technical support. CPU evidence remains separate.')
        for name in ('piper_vi_vocoder', 'asr_encoder'):
            destination = output / name
            destination.mkdir()
            model = pack / 'deployment/snpe' / name / 'model_int8_io.dlc'
            identity = json.loads((model.parent / 'validation.json').read_text(encoding='utf-8'))
            if digest(model) != identity['artifacts'][model.name]:
                raise ValueError('Compiled DLC differs from host validation receipt')
            data = pack / 'deployment' / name
            meta = json.loads((data / 'metadata.json').read_text(encoding='utf-8'))
            os.chdir(data / 'raw')
            command = [str(binaries / 'snpe-net-run'), '--container', str(model), '--input_list', 'eval.txt',
                       '--use_dsp', '--profiling_level', 'detailed', '--output_dir', str(destination / 'native_outputs')]
            measurement = measure(command, destination / 'measurement', deny_python_network=False)
            row = {'command': command, 'measurement': measurement, 'passed': False, 'profiles': []}
            report['components'][name] = row
            if measurement['exit_code']:
                row['error'] = 'snpe-net-run failed; inspect raw stderr/stdout'
                continue
            for index, source in enumerate(sorted((destination / 'native_outputs').glob('SNPEDiag*.log'))):
                text = destination / f'profile_{index:02d}.txt'
                with text.open('w', encoding='utf-8') as log:
                    result = subprocess.run([str(binaries / 'snpe-diagview'), '--input_log', str(source),
                                             '--output', str(destination / f'profile_{index:02d}.csv')],
                                            stdout=log, stderr=subprocess.STDOUT, timeout=60)
                profile = parse_profile(text.read_text(encoding='utf-8', errors='replace'))
                profile['diagview_exit_code'] = result.returncode
                row['profiles'].append(profile)
            with np.load(data / 'reference.npz', allow_pickle=False) as archive:
                expected = {key: [archive[f'{key}__{i}'].reshape(-1) for i in range(meta['eval_count'])]
                            for key in meta['output_names']}
            observed = {key: [np.fromfile(path, dtype=np.float32) for path in
                             sorted((destination / 'native_outputs').glob(f'Result_*/{key}.raw'))]
                        for key in meta['output_names']}
            row['parity'] = compare(expected, observed, 0.25)
            row['parity_scope'] = 'Element order preserved by converter --preserve_io; Piper DLC adds only singleton output axes. Numerical screen, not ASR/speech quality.'
            row['passed'] = row['parity']['passed'] and bool(row['profiles']) and all(
                p['exclusive_dsp_verified'] and p['diagview_exit_code'] == 0 for p in row['profiles'])
        report['passed'] = len(report['components']) == 2 and all(r['passed'] for r in report['components'].values())
    except Exception as exc:
        report['errors'].append(f'{type(exc).__name__}: {exc}')
    finally:
        os.chdir(original_cwd)
        observation = monitor.stop()
        report['network'] = observation
        report['passed'] &= observation['all_observed_disconnected']
        save(output / 'native_summary.json', report)
    print(json.dumps({'passed': report['passed'], 'errors': report['errors'], 'scope': 'components only'}))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pack', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        raise SystemExit(run(args.pack, args.output))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Native benchmark stopped: {exc}', file=sys.stderr)
        raise SystemExit(1)
