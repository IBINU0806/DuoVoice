"""Record logical model/installation file sizes; never load a model."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

DEFAULT_GROUPS = [
    {'name': 'vi_asr', 'path': 'models/ct2/phowhisper-small-int8'},
    {'name': 'zh_asr', 'path': 'models/hf/whisper-small'},
    {'name': 'nmt', 'path': 'models/hf/nllb-200-distilled-600M'},
    {'name': 'tts', 'path': 'models/tts'},
]
WEIGHTS = {'.bin', '.safetensors', '.onnx', '.pt', '.pth', '.dlc'}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def collect_sizes(project, installation, output, manifest=None):
    project, installation, output = map(lambda p: Path(p).resolve(), (project, installation, output))
    if output.exists() and any(output.iterdir()):
        raise ValueError(f'Output must be empty: {output}')
    if not installation.is_dir():
        raise FileNotFoundError(installation)
    groups = json.loads(Path(manifest).read_text(encoding='utf-8-sig')) if manifest else DEFAULT_GROUPS
    inventory, result = {}, {}
    for group in groups:
        root = project / group['path']
        files = sorted(p for p in (root.rglob('*') if root.is_dir() else [root]) if p.is_file())
        resources = weights = 0
        for path in files:
            stat = path.stat()
            resources += stat.st_size
            weights += stat.st_size if path.suffix.lower() in WEIGHTS else 0
            inventory[str(path.resolve())] = {
                'path': str(path.resolve()), 'bytes': stat.st_size,
                'mtime_utc': datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                'sha256': digest(path), 'weight_file': path.suffix.lower() in WEIGHTS}
        result[group['name']] = {'path': str(root), 'weight_bytes': weights,
                                  'resource_bytes': resources, 'n_files': len(files),
                                  'weight_MB': weights / 1e6, 'resource_MB': resources / 1e6,
                                  'status': 'available' if files else 'missing'}
    install_files = [p for p in installation.rglob('*') if p.is_file()
                     and not p.resolve().is_relative_to(output) and '.git' not in p.parts]
    installation_bytes = sum(p.stat().st_size for p in install_files)
    model_bytes = sum(r['bytes'] for r in inventory.values())
    return {'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'unit': 'bytes',
            'definition': 'Logical file bytes; MB=10^6, GB=10^9, MiB=2^20, GiB=2^30. Disk allocation and runtime RAM differ.',
            'model_groups': result, 'all_model_resources_bytes': model_bytes, 'all_model_resources_GB': model_bytes / 1e9,
            'installation': {'root': str(installation), 'logical_bytes': installation_bytes, 'logical_GB': installation_bytes / 1e9,
                             'n_files': len(install_files), 'excluded': [str(output), '.git']},
            'files': list(inventory.values())}


def write_outputs(project, installation, output, manifest=None):
    result = collect_sizes(project, installation, output, manifest)
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / 'model_sizes.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    (output / 'file_sizes.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in result['files']), encoding='utf-8')
    lines = ['# Model size', '', result['definition'], '', '| Group | Weight MB | Resources MB | Status |', '|---|---:|---:|---|']
    for name, g in result['model_groups'].items():
        lines.append(f"| {name} | {g['weight_bytes']/1e6:.3f} | {g['resource_bytes']/1e6:.3f} | {g['status']} |")
    lines += ['', f"Installation logical bytes: {result['installation']['logical_bytes']}; root: {result['installation']['root']}",
              'Model resources include tokenizer/config files. These are files present on disk, not proof of which backend loaded them.']
    (output / 'model_sizes_report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (output / 'checksums.sha256').write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(output.iterdir()) if p.is_file()), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--installation', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    write_outputs(args.project, args.installation, args.output_dir, args.manifest)
