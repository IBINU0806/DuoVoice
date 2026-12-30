"""Inspect an unsigned Android build locally. Does not sign, publish or upload."""
import argparse
import json
import struct
from pathlib import Path
from zipfile import ZipFile

from check_mobile import inspect_apk, sha256_file, WEB_ROOT


def load_alignments(binary):
    if binary[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected a 64-bit little-endian ELF file")
    start = struct.unpack_from("<Q", binary, 32)[0]
    size, count = struct.unpack_from("<HH", binary, 54)
    if size < 56 or start + size * count > len(binary):
        raise ValueError("invalid ELF program header table")
    return [struct.unpack_from("<Q", binary, pos + 48)[0]
            for pos in range(start, start + size * count, size)
            if struct.unpack_from("<I", binary, pos)[0] == 1]


def inspect_bundle(path):
    with ZipFile(path) as archive:
        if archive.testzip() or "base/manifest/AndroidManifest.xml" not in archive.namelist():
            raise ValueError("incomplete Android App Bundle")
        assets = {name.removeprefix("base/assets/"):name for name in archive.namelist()
                  if name.startswith("base/assets/") and not name.endswith("/")}
        expected = {file.relative_to(WEB_ROOT).as_posix():file
                    for file in WEB_ROOT.rglob("*") if file.is_file()}
        matches = assets.keys() == expected.keys() and all(
            archive.read(name)==expected[key].read_bytes() for key,name in assets.items())
        libs = {}
        for name in archive.namelist():
            if name.endswith(".so") and name.startswith(("base/lib/arm64-v8a/", "base/lib/x86_64/")):
                libs[name] = min(load_alignments(archive.read(name)), default=0)
        return dict(sha256=sha256_file(path), web_assets_match=matches, elf_min_alignments=libs,
                    arm64=any("arm64-v8a/" in name for name in libs),
                    elf_16k=bool(libs) and all(a>=16384 and (a & (a-1))==0 for a in libs.values()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk",type=Path)
    parser.add_argument("bundle",type=Path)
    args=parser.parse_args()
    apk=inspect_apk(args.apk)
    bundle=inspect_bundle(args.bundle)
    valid=apk["overall"]=="PASS" and bundle["web_assets_match"] and bundle["arm64"] and bundle["elf_16k"]
    print(json.dumps(dict(apk=apk,bundle=bundle,static_checks=valid),indent=2))
    return 0 if valid else 1


if __name__=="__main__":
    raise SystemExit(main())
