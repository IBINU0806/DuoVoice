#!/usr/bin/env python3
"""Validate a built OneVoice Android APK without installing or executing it."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path, PurePosixPath

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = REPO_ROOT / "mobile" / "web"

FORBIDDEN_SUFFIXES = {".wav", ".onnx", ".jks", ".keystore", ".p12", ".pfx", ".pem", ".key"}
FORBIDDEN_NAME_PARTS = (
    "cases.json", "testcase", "test-case", "test_case", "testfixture", "test-fixture", "test_fixture",
    "testdata", "test-data", "test_data", "credential", "secret", "service-account",
    "service_account", "client_secret", "google-services.json",
)
CREDENTIAL_MARKERS = (
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(rb"(?i)(?:client_secret|refresh_token|private_key|access_token)\s*[\"']?\s*[:=]\s*[\"'][^\"']{12,}"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def bundled_speech():
    # Opt-in internal build. Never allow arbitrary model files or recorded audio.
    root = REPO_ROOT / ".local/g1"
    models = ("base-decoder.int8.onnx", "base-encoder.int8.onnx", "base-tokens.txt")
    notices = ("k2-fsa-sherpa-onnx-v1.12.20-LICENSE", "openai-whisper-main-LICENSE",
               "microsoft-onnxruntime-main-LICENSE", "microsoft-onnxruntime-main-ThirdPartyNotices.txt")
    files = {"speech/"+name: root/"sherpa-onnx-whisper-base"/name for name in models}
    for pair in ("enko","envi","enzh","kovi","kozh","vizh"):
        files["speech/"+pair+".meta"] = root/"live-pairs"/(pair+".meta")
    for name in notices:
        files["speech/notices/"+name] = root/"live-notices"/name
    return files


def inspect_apk(apk: Path, live_speech=False) -> dict:
    result = {
        "apk": str(apk),
        "compressed_bytes": apk.stat().st_size,
        "sha256": sha256_file(apk),
        "zip_integrity": "FAIL",
        "assets_match": "FAIL",
        "forbidden_content": [],
        "abis": [],
        "largest_files": [],
        "uncompressed_bytes": 0,
        "checks": {},
    }
    try:
        with zipfile.ZipFile(apk) as archive:
            bad_member = archive.testzip()
            result["zip_integrity"] = "PASS" if bad_member is None else f"FAIL ({bad_member})"
            entries = [info for info in archive.infolist() if not info.is_dir()]
            result["uncompressed_bytes"] = sum(info.file_size for info in entries)
            result["largest_files"] = [
                {"path": info.filename, "bytes": info.file_size}
                for info in sorted(entries, key=lambda item: item.file_size, reverse=True)[:10]
            ]
            result["abis"] = sorted({
                PurePosixPath(info.filename).parts[1]
                for info in entries
                if len(PurePosixPath(info.filename).parts) > 2
                and PurePosixPath(info.filename).parts[0] == "lib"
            })

            asset_entries = {
                info.filename[len("assets/"):]: info
                for info in entries
                if info.filename.startswith("assets/") and
                info.filename not in {"assets/dexopt/baseline.prof", "assets/dexopt/baseline.profm"}
            }
            expected = {
                path.relative_to(WEB_ROOT).as_posix(): path
                for path in WEB_ROOT.rglob("*") if path.is_file()
            }
            additional = bundled_speech() if live_speech else {}
            expected.update(additional)
            assets_match = set(asset_entries) == set(expected)
            if assets_match:
                for relative, source in expected.items():
                    with archive.open(asset_entries[relative]) as entry, source.open("rb") as original:
                        match = asset_entries[relative].file_size == source.stat().st_size
                        while match:
                            block = entry.read(1024*1024)
                            if not block:
                                break
                            match = block == original.read(len(block))
                    if not match:
                        assets_match = False
                        break
            result["assets_match"] = "PASS" if assets_match else "FAIL"

            forbidden = []
            for info in entries:
                path = PurePosixPath(info.filename)
                lower_name = info.filename.lower()
                reasons = []
                permitted = assets_match and path.as_posix() in {"assets/"+name for name in additional}
                if path.suffix.lower() in FORBIDDEN_SUFFIXES and not permitted:
                    reasons.append(f"forbidden file type {path.suffix.lower()}")
                if any(part in lower_name for part in FORBIDDEN_NAME_PARTS):
                    reasons.append("test data or credential-like filename")
                if info.file_size <= 5 * 1024 * 1024 and path.suffix.lower() in {
                    ".json", ".properties", ".xml", ".txt", ".conf", ".gradle", ".js", ".html"
                }:
                    content = archive.read(info)
                    if any(marker.search(content) for marker in CREDENTIAL_MARKERS):
                        reasons.append("credential or private-key marker")
                if reasons:
                    forbidden.append({"path": info.filename, "reasons": reasons})
            result["forbidden_content"] = forbidden
            result["checks"] = {
                "zip_integrity": result["zip_integrity"] == "PASS",
                "assets_match": result["assets_match"] == "PASS",
                "no_forbidden_content": not forbidden,
            }
    except (OSError, zipfile.BadZipFile, RuntimeError) as exc:
        result["error"] = str(exc)
        result["checks"] = {"zip_integrity": False, "assets_match": False, "no_forbidden_content": False}
    result["overall"] = "PASS" if result["checks"] and all(result["checks"].values()) else "FAIL"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", nargs="+", type=Path, help="one or more Android APK paths")
    parser.add_argument("--json", dest="json_path", type=Path, help="also write a JSON report to this path")
    parser.add_argument("--live-speech", action="store_true", help="require exact local speech assets and notices")
    args = parser.parse_args()

    reports = []
    for supplied_path in args.apk:
        apk = supplied_path.resolve()
        if not apk.is_file():
            reports.append({"apk": str(apk), "overall": "FAIL", "error": "APK file not found"})
        else:
            reports.append(inspect_apk(apk,args.live_speech))

    for report in reports:
        print(f"APK: {report['apk']}")
        print(f"Result: {report['overall']}")
        if "error" in report:
            print(f"Error: {report['error']}")
            continue
        print(f"ZIP integrity: {report['zip_integrity']}")
        print(f"Web assets byte match: {report['assets_match']}")
        print(f"Compressed size: {report['compressed_bytes']} bytes")
        print(f"Uncompressed size: {report['uncompressed_bytes']} bytes")
        print(f"ABIs: {', '.join(report['abis']) if report['abis'] else '(none found)'}")
        print(f"SHA-256: {report['sha256']}")
        print("Largest files:")
        for item in report["largest_files"]:
            print(f"  {item['bytes']:>12} bytes  {item['path']}")
        if report["forbidden_content"]:
            print("Forbidden content:")
            for item in report["forbidden_content"]:
                print(f"  {item['path']}: {', '.join(item['reasons'])}")
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(json.dumps(reports, indent=2) + "\n", encoding="utf-8")
    return 0 if all(report["overall"] == "PASS" for report in reports) else 1


if __name__ == "__main__":
    sys.exit(main())
