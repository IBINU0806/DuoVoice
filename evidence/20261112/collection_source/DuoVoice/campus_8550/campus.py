"""Prepare and operate a portable KIMQ8550 test pack. No device reconfiguration."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = ('asr', 'audio', 'nmt', 'tts', 'runtime', 'ui', 'benchmarks', 'docs', 'campus_8550')
ROOT_FILES = ('app.py', 'config.py', 'pipeline.py', 'dataset_loader.py', 'language_manager.py',
              'qualcomm_auth.py', 'run_qualcomm_workflow.py', 'run_offline.bat', 'run_gui.bat',
              'run_cli.bat', 'README.md', 'PIPELINE_ASSESSMENT.md', 'requirements.txt',
              'requirements-qualcomm.txt')
SOURCE_EXTENSIONS = {'.py', '.md', '.txt', '.sh', '.ps1', '.json', '.bat'}
COMPONENTS = {
    'piper_vi_vocoder': ('piper_vi_vocoder_static_fp32.onnx', 'aihub_data_v1/piper_vi_vocoder'),
    'asr_encoder': ('phowhisper_small_encoder_fp32.onnx', 'aihub_data_v1/asr_encoder'),
}


def save(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def digest(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def inside(root, relative):
    root = Path(root).resolve()
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root):
        raise ValueError(f'Path must stay in pack: {relative}')
    return path


def source_files(root):
    root = Path(root)
    files = [root / name for name in ROOT_FILES if (root / name).is_file()]
    for name in DIRECTORIES:
        files.extend(p for p in (root / name).rglob('*') if p.is_file()
                     and p.suffix in SOURCE_EXTENSIONS
                     and not any(part.startswith('.') or part in {'__pycache__', 'aihub_runs'}
                                 for part in p.relative_to(root).parts))
    return sorted(set(files))


def seal(root, metadata):
    root = Path(root)
    paths = []
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root).as_posix()
        if (path.is_file() and relative != 'manifest.json' and
                not any(part in {'results', '__pycache__', '.venv', 'cache'} for part in path.relative_to(root).parts)):
            paths.append(path)
    # SDK documentation has thousands of small files; overlap independent reads.
    def entry(path):
        return path.relative_to(root).as_posix(), {'bytes': path.stat().st_size, 'sha256': digest(path)}
    with ThreadPoolExecutor(max_workers=4) as workers:
        files = dict(workers.map(entry, paths))
    save(root / 'manifest.json', {'schema': 1, 'created_utc': datetime.now(timezone.utc).isoformat(),
                                'metadata': metadata, 'files': files})


def verify(root):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text(encoding='utf-8'))
    if not manifest.get('files'):
        raise ValueError('Empty integrity manifest')
    def check(item):
        relative, entry = item
        path = inside(root, relative)
        if not path.is_file():
            return f'Missing: {relative}'
        elif path.stat().st_size != entry['bytes'] or digest(path) != entry['sha256']:
            return f'Changed: {relative}'
        return None
    with ThreadPoolExecutor(max_workers=4) as workers:
        return [error for error in workers.map(check, manifest['files'].items()) if error]


def resolve_dataset(path):
    path = Path(path).resolve()
    rows, seen = [], set()
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        key = row['pair'], row['sample_id']
        if key in seen or row['pair'] not in {'vi-zh', 'zh-vi'}:
            raise ValueError(f'Duplicate or unsupported sample: {key}')
        seen.add(key)
        audio = inside(path.parent, row['source_audio'])
        if not audio.is_file() or digest(audio) != row['source_audio_sha256']:
            raise ValueError(f'Audio hash mismatch: {key}')
        rows.append({**row, 'source_audio': str(audio)})
    if not rows:
        raise ValueError('Empty dataset')
    return rows


def command(args, timeout=15):
    try:
        result = subprocess.run(args, capture_output=True, text=True, errors='replace', timeout=timeout)
        return {'command': args, 'exit_code': result.returncode,
                'stdout': result.stdout[-16000:], 'stderr': result.stderr[-4000:]}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {'command': args, 'exit_code': None, 'error': f'{type(exc).__name__}: {exc}'}


def probe(validate_dsp=False):
    packages = {}
    for name in ('torch', 'torchaudio', 'transformers', 'numpy', 'scipy', 'piper-tts',
                 'ctranslate2', 'faster-whisper', 'onnxruntime', 'sounddevice', 'psutil'):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    system_files = {}
    for name in ('/etc/os-release', '/etc/os-version', '/proc/meminfo',
                 '/sys/devices/soc0/machine', '/sys/devices/soc0/soc_id'):
        path = Path(name)
        if path.is_file():
            system_files[name] = path.read_text(errors='replace')[:4000]
    names = ('adb', 'ssh', 'scp', 'snpe-platform-validator', 'qnn-platform-validator',
             'snpe-net-run', 'qnn-net-run', 'snpe-onnx-to-dlc', 'snpe-dlc-quant',
             'snpe-dlc-quantize', 'qnn-onnx-converter')
    tools = {name: shutil.which(name) for name in names}
    checks = [command([sys.executable, '-m', 'pip', 'check'], 60)]
    if platform.system() == 'Linux':
        checks.extend(command(args) for args in (['ldd', '--version'], ['df', '-h'],
                                                  ['ip', '-brief', 'address'], ['aplay', '-l'], ['arecord', '-l']))
    if validate_dsp:
        checks.extend(command(args, 90) for args in
                      (['snpe-platform-validator', '--runtime', 'dsp'],
                       ['qnn-platform-validator', '--backend', 'dsp', '--testBackend']))
    return {'created_utc': datetime.now(timezone.utc).isoformat(), 'platform': platform.platform(),
            'machine': platform.machine(), 'python': sys.version, 'packages': packages,
            'system': system_files, 'tools': tools, 'checks': checks,
            'expected_from_hsptek': {'os': 'Ubuntu 22.04', 'architecture': 'aarch64',
                                     'ram_gb': 16, 'ufs_gb': 128, 'dsp': 'hexagon-v73'},
            'physical_qcs8550_verified': False,
            'note': 'Record box identity with BTC. Host architecture or validator alone does not verify DuoVoice NPU execution.'}


def build(output, assets=None):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(f'Use a new output directory: {output}')
    if ROOT.is_relative_to(output) or output.is_relative_to(ROOT / 'models'):
        raise ValueError('Output must not contain the source tree or be inside models')
    if assets is None or not Path(assets).is_dir():
        raise FileNotFoundError('Offline assets directory is required')
    assets = Path(assets).resolve()
    from campus_8550.dependencies import audit
    for profile in ('310', '312'):
        directory = assets / 'dependencies' / f'cp{profile}'
        if not (directory / 'requirements.lock.txt').is_file():
            raise FileNotFoundError(f'Missing assets: {directory}/requirements.lock.txt')
        report = audit(directory, profile, ROOT / 'campus_8550' / f'requirements-cp{profile}.txt')
        if report['missing']:
            raise ValueError(f'Incomplete offline profile cp{profile}: {report["missing"]}')
    if len(list((assets / 'documents').glob('*.pdf'))) < 4:
        raise FileNotFoundError('Missing assets: four KIMQ8550 PDF guides required')
    from runtime.artifacts import inspect_onnx
    model_roots = ('ct2/phowhisper-small-int8', 'hf/whisper-small', 'hf/nllb-200-distilled-600M')
    for relative in model_roots:
        if not (ROOT / 'models' / relative / 'config.json').is_file():
            raise FileNotFoundError(f'Missing local model config: {relative}')
    components = {}
    for name, (filename, prepared) in COMPONENTS.items():
        model, data = ROOT / 'models/deployment' / filename, ROOT / '.system_generated' / prepared
        inspection = inspect_onnx(model)
        metadata = json.loads((data / 'metadata.json').read_text(encoding='utf-8'))
        if not inspection['valid'] or inspection['artifact_sha256'] != metadata['artifact_sha256']:
            raise ValueError(f'Invalid model/prepared-data association: {name}')
        components[name] = {'model': model, 'data': data, 'inspection': inspection, 'metadata': metadata}
    for name in ('vi_VN-vais1000-medium.onnx', 'zh_CN-huayan-medium.onnx'):
        if not inspect_onnx(ROOT / 'models/tts' / name)['valid']:
            raise ValueError(f'Invalid Piper model: {name}')
    output.mkdir(parents=True)
    source = output / 'source' / 'DuoVoice'
    for path in source_files(ROOT):
        target = source / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
    for relative in model_roots:
        for path in (ROOT / 'models' / relative).rglob('*'):
            if path.is_file() and not any(part.startswith('.') for part in path.relative_to(ROOT / 'models' / relative).parts):
                target = source / path.relative_to(ROOT)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
    for name in ('vi_VN-vais1000-medium.onnx', 'zh_CN-huayan-medium.onnx'):
        for suffix in ('', '.json'):
            target = source / 'models/tts' / (name + suffix)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / 'models/tts' / (name + suffix), target)
    shutil.copy2(ROOT / 'models/README.md', source / 'models/README.md')
    # Only the project's Vietnamese/Mandarin corpus is needed. Never alter BTC originals.
    shutil.copytree(ROOT / 'data/Vie-Man dataset', source / 'data/Vie-Man dataset',
                    ignore=shutil.ignore_patterns('.DS_Store', '__MACOSX'))
    from dataset_loader import BTCDatasetLoader
    loader = BTCDatasetLoader()
    corpus = []
    for pair in ('vi-zh', 'zh-vi'):
        samples = loader.load_samples(pair)
        for row in samples:
            audio = Path(row['source_audio'])
            target = output / 'testdata/audio' / pair / audio.name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(audio, target)
            corpus.append({'sample_id': row['id'], 'pair': pair,
                           'source_audio': target.relative_to(output / 'testdata').as_posix(),
                           'source_audio_sha256': digest(target), 'source_reference': row['source'],
                           'target_reference': row['target']})
    manifest = output / 'testdata/dataset.jsonl'
    manifest.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in corpus), encoding='utf-8')
    for name, entry in components.items():
        target = output / 'deployment' / name
        target.mkdir(parents=True)
        shutil.copy2(entry['model'], target / 'model.onnx')
        for filename in entry['inspection']['external_files']:
            dst = target / filename
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry['model'].parent / filename, dst)
        for filename in ('metadata.json', 'inputs.npz', 'reference.npz'):
            shutil.copy2(entry['data'] / filename, target / filename)
        from campus_8550.component import write_raw_inputs
        write_raw_inputs(target, entry['metadata'], target / 'raw')
    if assets:
        assets = Path(assets).resolve()
        for name in ('documents', 'dependencies', 'sdk', 'bootstrap', 'protocol'):
            if (assets / name).is_dir():
                shutil.copytree(assets / name, output / name)
        if (assets / 'native').is_dir():
            shutil.copytree(assets / 'native', output / 'deployment/snpe')
    shutil.copy2(ROOT / 'campus_8550/README_VI.md', output / 'README_VI.md')
    for filename in ('transfer.ps1', 'collect.ps1', 'setup_box.sh', 'run_box.sh', 'Start-Campus.ps1', 'CHAY_CAMPUS.bat',
                     'PHASE3_READY_VI.md', 'SCENARIO_30_MIN_VI.md', 'Finish-Evidence.ps1',
                     'HOAN_THIEN_EVIDENCE.bat', 'TEMPLATE_REVIEW_VI.md', 'DRIVE_REVIEW_20261112.json'):
        shutil.copy2(ROOT / 'campus_8550' / filename, output / filename)
    if (output / 'bootstrap').is_dir():
        shutil.copy2(ROOT / 'campus_8550/bootstrap_sitecustomize.py', output / 'bootstrap/sitecustomize.py')
        windows = output / 'bootstrap/windows'
        windows.mkdir(exist_ok=True)
        for filename in ('adb.exe', 'AdbWinApi.dll', 'AdbWinUsbApi.dll'):
            shutil.copy2(ROOT / filename, windows / filename)
    (output / 'results').mkdir()
    head = command(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'])
    seal(output, {'source_commit': head.get('stdout', '').strip(), 'target': 'HSPTEK KIMQ8550 / QCS8550',
                  'pipeline_backend': 'CPU baseline; accelerator components separate',
                  'physical_hardware_test': 'pending', 'dataset_inputs': len(corpus)})
    return output


def pipeline(pack, output, context, limit, mode, playback):
    pack, output = Path(pack).resolve(), Path(output).resolve()
    if limit < 1 or (output.exists() and any(output.iterdir())):
        raise ValueError('Positive limit and a new output directory are required')
    if context == 'campus' and (platform.system() != 'Linux' or platform.machine().lower() not in {'aarch64', 'arm64'}):
        raise RuntimeError('Campus context requires Linux ARM64; use --context pc for laptop baseline')
    errors = verify(pack)
    if errors:
        raise ValueError(f'Pack integrity failed: {errors[:5]}')
    output.mkdir(parents=True, exist_ok=True)
    save(output / 'environment.json', probe())
    rows = resolve_dataset(pack / 'testdata/dataset.jsonl')
    manifest = output / 'resolved_dataset.jsonl'
    manifest.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf-8')
    from benchmarks.measure_run import run
    os.environ.update(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', DUOVOICE_ALLOW_ONLINE_TTS='0',
                      CUDA_VISIBLE_DEVICES='', PYTHONIOENCODING='utf-8')
    script = pack / 'source/DuoVoice/benchmarks/run_response_time_benchmark.py'
    args = [sys.executable, str(script), '--manifest', str(manifest), '--output-dir', str(output / 'session'),
            '--session-id', output.name, '--run-index', '1', '--limit', str(limit), '--mode', mode]
    if not playback:
        args.append('--no-playback')
    measured = run(args, output / 'measurement', deny_python_network=True)
    save(output / 'context.json', {'context': context, 'requested_backend': 'cpu', 'mode': mode,
                                 'physical_microphone': False, 'accelerator_pipeline': False,
                                 'physical_playback_requested': playback,
                                 'note': 'WAV replay; inspect session metadata for actual inference configuration.'})
    return measured['exit_code']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    prepare = commands.add_parser('build')
    prepare.add_argument('--output', type=Path, required=True)
    prepare.add_argument('--assets', type=Path)
    check = commands.add_parser('verify')
    check.add_argument('--pack', type=Path, required=True)
    environment = commands.add_parser('probe')
    environment.add_argument('--output', type=Path, required=True)
    environment.add_argument('--validate-dsp', action='store_true')
    replay = commands.add_parser('pipeline')
    replay.add_argument('--pack', type=Path, required=True)
    replay.add_argument('--output', type=Path, required=True)
    replay.add_argument('--context', choices=('pc', 'campus'), required=True)
    replay.add_argument('--limit', type=int, default=2)
    replay.add_argument('--mode', choices=('manual', 'auto'), default='manual')
    replay.add_argument('--playback', action='store_true')
    args = parser.parse_args()
    if args.action == 'build':
        print(build(args.output, args.assets))
    elif args.action == 'verify':
        errors = verify(args.pack)
        print(json.dumps({'passed': not errors, 'errors': errors}, ensure_ascii=False))
        return int(bool(errors))
    elif args.action == 'probe':
        if args.output.exists():
            raise FileExistsError(args.output)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        save(args.output, probe(args.validate_dsp))
        print(args.output)
    else:
        return pipeline(args.pack, args.output, args.context, args.limit, args.mode, args.playback)
    return 0


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT))
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Campus operation failed: {exc}', file=sys.stderr)
        raise SystemExit(1)
