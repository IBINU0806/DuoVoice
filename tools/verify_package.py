"""Verify offline payload hashes, source syntax and installed dependencies."""
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path


def compute_sha256(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_lfs_pointer(path):
    with Path(path).open("rb") as stream:
        return stream.read(128).startswith(b"version https://git-lfs.github.com/spec/v1")


def verify_entries(root, entries):
    """Return every missing, escaped, pointer or corrupted payload in a manifest."""
    root = Path(root).resolve()
    errors = []
    for entry in entries:
        name = entry["path"]
        path = (root / name).resolve()
        if not path.is_relative_to(root):
            errors.append(f"Path outside package: {name}")
            continue
        try:
            if not path.is_file():
                errors.append(f"Missing file: {name}")
            elif check_lfs_pointer(path):
                errors.append(f"Git LFS pointer; run git lfs pull: {name}")
            elif path.stat().st_size != entry["size_bytes"]:
                errors.append(f"Size mismatch: {name}")
            elif compute_sha256(path) != entry["sha256"]:
                errors.append(f"SHA-256 mismatch: {name}")
        except OSError as exc:
            errors.append(f"Cannot read {name}: {exc}")
    return errors


def run_checks(root_dir):
    root = Path(root_dir).resolve()
    errors = []
    print(f"DuoVoice offline verification: {root}", flush=True)
    if sys.version_info[:2] != (3, 12) or platform.system() != "Windows" or platform.architecture()[0] != "64bit":
        errors.append("Requires Windows x64 and CPython 3.12")

    # The inventory excludes itself, environments, caches and assembled NLLB.
    # The model manifest also validates the assembled NLLB weights.
    for manifest_name in ["PACKAGE_MANIFEST.json", "MODEL_MANIFEST.json"]:
        try:
            manifest = json.loads((root / "docs" / manifest_name).read_text(encoding="utf-8"))
            if manifest_name == "PACKAGE_MANIFEST.json":
                entries = [entry for group in manifest["categories"].values() for entry in group]
            else:
                entries = [dict(entry, path=f"{model['relative_path']}/{entry['filename']}")
                           for model in manifest["models"] for entry in model["files"]]
            if not entries:
                raise ValueError("Empty manifest")
            failures = verify_entries(root, entries)
            errors.extend(failures)
            print(f"{manifest_name}: {len(entries)} files, {len(failures)} errors", flush=True)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append(f"Invalid {manifest_name}: {exc}")

    ds_dir = root / "data" / "Vie-Man dataset"
    count = sum(p.is_file() for p in ds_dir.rglob("*"))
    if count != 722:
        errors.append(f"Dataset incomplete: {count} files, expected 722")

    source_files = list(root.glob("*.py"))
    for folder in ["asr", "audio", "nmt", "tts", "ui", "runtime", "benchmarks", "tools", "tests"]:
        source_files.extend((root / folder).rglob("*.py"))
    for path in source_files:
        try:
            compile(path.read_bytes(), str(path), "exec")
        except (OSError, SyntaxError) as exc:
            errors.append(f"Invalid source {path.relative_to(root)}: {exc}")
    print(f"Python syntax: {len(source_files)} files", flush=True)

    for name in ["run_gui.bat", "run_cli.bat", "setup_offline.bat", "verify_submission.bat"]:
        if not (root / name).is_file():
            errors.append(f"Missing launcher: {name}")
    if not list((root / "wheelhouse").glob("*.whl")):
        errors.append("Missing offline wheels")
    checks = [
        [sys.executable, "-m", "pip", "check"],
        [sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed", "--no-index",
         "--find-links", "wheelhouse", "--require-hashes", "-r", "requirements-offline.lock.txt"],
    ]
    for command in checks:
        result = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace")
        if result.returncode:
            errors.append(f"Dependency check failed:\n{result.stdout}\n{result.stderr}")
        else:
            print(f"Dependency check OK: {' '.join(command[3:5])}", flush=True)
    for error in errors:
        print(f"[FAIL] {error}")
    print("PASS" if not errors else f"FAIL ({len(errors)} errors)", flush=True)
    return not errors


if __name__ == "__main__":
    raise SystemExit(0 if run_checks(Path(__file__).resolve().parents[1]) else 1)
