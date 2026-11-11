"""Audit downloaded wheels against Linux ARM64 markers and make SHA-256 locks."""
import argparse
from email.parser import BytesParser
import hashlib
import json
from pathlib import Path
import zipfile

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.tags import cpython_tags, compatible_tags


def audit(directory, python, requirements=None):
    version = f'{python[0]}.{python[1:]}'
    environment = {'implementation_name': 'cpython', 'implementation_version': version + '.0',
                   'os_name': 'posix', 'platform_machine': 'aarch64', 'platform_release': '',
                   'platform_system': 'Linux', 'platform_version': '', 'python_full_version': version + '.0',
                   'platform_python_implementation': 'CPython', 'python_version': version,
                   'sys_platform': 'linux', 'extra': ''}
    platforms = [f'manylinux_2_{minor}_aarch64' for minor in range(35, 16, -1)] + ['manylinux2014_aarch64', 'linux_aarch64']
    pyversion = (int(python[0]), int(python[1:]))
    tags = set(cpython_tags(pyversion, abis=[f'cp{python}'], platforms=platforms))
    tags.update(compatible_tags(pyversion, interpreter=f'cp{python}', platforms=platforms))
    packages = {}
    for path in sorted(Path(directory).glob('*.whl')):
        if not parse_wheel_filename(path.name)[3] & tags:
            raise ValueError(f'Target-incompatible wheel: {path.name}')
        with zipfile.ZipFile(path) as wheel:
            name = next(n for n in wheel.namelist() if n.endswith('.dist-info/METADATA'))
            metadata = BytesParser().parsebytes(wheel.read(name))
        key = canonicalize_name(metadata['Name'])
        if key in packages:
            raise ValueError(f'Multiple wheels for {key}; use a clean profile directory')
        if version not in SpecifierSet(metadata.get('Requires-Python', '')):
            raise ValueError(f'{path.name} requires Python {metadata["Requires-Python"]}')
        packages[key] = {'name': metadata['Name'], 'version': metadata['Version'],
                         'file': path.name, 'requires': metadata.get_all('Requires-Dist', [])}
    if not packages:
        raise ValueError('No wheels downloaded')
    missing, extras = set(), {name: set() for name in packages}
    if requirements:
        for line in Path(requirements).read_text(encoding='utf-8').splitlines():
            line = line.split('#', 1)[0].strip()
            if not line:
                continue
            requirement = Requirement(line)
            target = canonicalize_name(requirement.name)
            if target not in packages or packages[target]['version'] not in requirement.specifier:
                missing.add(str(requirement))
    changed = True
    while changed:
        changed = False
        for name, package in packages.items():
            for raw in package['requires']:
                requirement = Requirement(raw)
                if requirement.marker and not any(requirement.marker.evaluate({**environment, 'extra': extra})
                                                   for extra in {'', *extras[name]}):
                    continue
                target = canonicalize_name(requirement.name)
                if target not in packages or packages[target]['version'] not in requirement.specifier:
                    missing.add(str(requirement).split(';')[0].strip())
                elif not requirement.extras.issubset(extras[target]):
                    extras[target].update(requirement.extras)
                    changed = True
    return {'target': 'Linux aarch64', 'python': version, 'packages': packages,
            'missing': sorted(missing), 'installation_verified_on_target': False}


def write_lock(directory, python, requirements=None):
    directory = Path(directory)
    report = audit(directory, python, requirements)
    (directory / 'audit.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if report['missing']:
        raise ValueError(f'Missing target dependencies: {report["missing"]}')
    lines = ['# Linux ARM64 CPython ' + report['python'] + '; generated from downloaded wheel METADATA.']
    for _, package in sorted(report['packages'].items()):
        digest = hashlib.sha256((directory / package['file']).read_bytes()).hexdigest()
        lines.append(f'{package["name"]}=={package["version"]} --hash=sha256:{digest}')
    (directory / 'requirements.lock.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, required=True)
    parser.add_argument('--python', choices=('310', '312'), required=True)
    args = parser.parse_args()
    report = write_lock(args.directory, args.python, Path(__file__).with_name(f'requirements-cp{args.python}.txt'))
    print(f'{len(report["packages"])} wheels; target dependency closure complete; on-box install still pending')


if __name__ == '__main__':
    main()
