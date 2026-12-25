#!/usr/bin/env python3
"""
tools/prepare_models.py
Standard library only, fully offline tool to verify and assemble split model parts
(e.g., NLLB pytorch_model.bin split for GitHub Free/Pro <= 1 GiB LFS limit)
into their destination monolithic weight files with atomic rename and SHA-256 verification.
"""

import hashlib
import json
import os
import sys
import time
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
if hasattr(sys.stderr, 'reconfigure'):
    try:
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass


def compute_sha256(file_path: Path, chunk_size: int = 4 * 1024 * 1024) -> str:
    """Compute SHA-256 hash in streaming chunks to avoid memory pressure."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def is_lfs_pointer(file_path: Path) -> bool:
    """Check if file is a Git LFS text pointer instead of real payload."""
    try:
        if file_path.stat().st_size > 1024:
            return False
        with open(file_path, "rb") as f:
            header = f.read(128)
            return header.startswith(b"version https://git-lfs.github.com/spec/v1")
    except Exception:
        return False


def assemble_nllb(root_dir: Path) -> bool:
    manifest_path = root_dir / "models" / "transport" / "nllb" / "parts_manifest.json"
    if not manifest_path.is_file():
        print(f"[prepare_models] Missing manifest: {manifest_path}. Restore the tracked model files.")
        return False
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    target_dir = root_dir / "models" / "hf" / "nllb-200-distilled-600M"
    target_dir.mkdir(parents=True, exist_ok=True)
    target_file = target_dir / manifest["target_file"]
    expected_full_size = manifest["full_size_bytes"]
    expected_full_sha = manifest["full_sha256"]

    # Check if destination file already exists with correct size and hash
    if target_file.is_file():
        actual_size = target_file.stat().st_size
        if actual_size == expected_full_size:
            print(f"[prepare_models] Checking existing {target_file.name} ({actual_size:,} bytes)...")
            actual_sha = compute_sha256(target_file)
            if actual_sha == expected_full_sha:
                print(f"[prepare_models] [OK] {target_file.name} is already assembled and verified (SHA-256: {actual_sha[:16]}...).")
                return True
            else:
                print(f"[prepare_models] WARNING: Existing file hash mismatch ({actual_sha} != {expected_full_sha}). Reassembling...")
        else:
            print(f"[prepare_models] Existing file size mismatch ({actual_size} != {expected_full_size}). Reassembling...")

    parts_dir = manifest_path.parent
    parts_info = manifest["parts"]
    print(f"[prepare_models] Verifying {len(parts_info)} transport parts for {manifest['model_name']}...")

    # Validate each part
    for part in parts_info:
        part_path = parts_dir / part["filename"]
        if not part_path.is_file():
            print(f"[prepare_models] ERROR: Part file missing: {part_path}")
            return False

        if is_lfs_pointer(part_path):
            print(f"[prepare_models] ERROR: {part['filename']} is a Git LFS pointer!")
            print("  Please run: 'git lfs pull' to download the actual model binary weights before running setup.")
            return False

        actual_size = part_path.stat().st_size
        if actual_size != part["size_bytes"]:
            print(f"[prepare_models] ERROR: Part {part['filename']} size mismatch: {actual_size} != {part['size_bytes']}")
            return False

        print(f"  Verifying {part['filename']} ({actual_size:,} bytes)...")
        part_sha = compute_sha256(part_path)
        if part_sha != part["sha256"]:
            print(f"[prepare_models] ERROR: Part {part['filename']} SHA-256 mismatch: {part_sha} != {part['sha256']}")
            return False

    print(f"[prepare_models] All parts verified. Assembling {target_file.name}...")
    t0 = time.time()
    tmp_target = target_dir / f"{manifest['target_file']}.tmp"

    try:
        with open(tmp_target, "wb") as out_f:
            for part in parts_info:
                part_path = parts_dir / part["filename"]
                print(f"  Appending {part['filename']}...")
                with open(part_path, "rb") as in_f:
                    while chunk := in_f.read(8 * 1024 * 1024):
                        out_f.write(chunk)

        print("[prepare_models] Verifying assembled binary SHA-256...")
        assembled_sha = compute_sha256(tmp_target)
        if assembled_sha != expected_full_sha:
            print(f"[prepare_models] ERROR: Assembled file SHA-256 mismatch!")
            print(f"  Expected: {expected_full_sha}")
            print(f"  Actual:   {assembled_sha}")
            if tmp_target.exists():
                tmp_target.unlink()
            return False

        # Atomic rename
        os.replace(tmp_target, target_file)
        elapsed = time.time() - t0
        print(f"[prepare_models] [OK] Successfully assembled {target_file.name} in {elapsed:.1f}s ({target_file.stat().st_size:,} bytes).")
        return True

    except Exception as e:
        print(f"[prepare_models] ERROR during assembly: {e}")
        if tmp_target.exists():
            try:
                tmp_target.unlink()
            except Exception:
                pass
        return False


def main():
    root_dir = Path(__file__).resolve().parent.parent
    print("=" * 65)
    print("  DUOVOICE OFFLINE MODEL REASSEMBLER")
    print(f"  Target Root: {root_dir}")
    print("=" * 65)

    success = assemble_nllb(root_dir)
    if success:
        print("\n[prepare_models] Model preparation completed successfully.")
        sys.exit(0)
    else:
        print("\n[prepare_models] Model preparation FAILED.")
        sys.exit(1)


if __name__ == "__main__":
    main()
