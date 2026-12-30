#!/usr/bin/env python3
"""Generate a blank G6 device-check CSV template and score supplied rows."""
from __future__ import annotations

import argparse
import csv
import math
import statistics
import sys
import tempfile
from pathlib import Path

FIELDS = [
    "sample_id",
    "device_code",
    "platform",
    "direction",
    "scenario",
    "start_latency_ms",
    "asr_ms",
    "mt_ms",
    "tts_ms",
    "pass_fail",
    "meaning_review_status",
    "first_listen_status",
    "critical_error_review_status",
]
PLATFORMS = {"android", "ios"}
LANGUAGES = {"vi", "en", "ko", "zh"}
PASS_FAIL = {"pass", "fail"}
REVIEW = {"pass", "fail", "pending"}
CRITICAL = {"clear", "open", "pending"}


def make_template(path: Path) -> None:
    """Write only the header; no planned or fabricated measurements."""
    if path.exists():
        raise FileExistsError(f"refusing to overwrite existing file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", newline="", encoding="utf-8-sig") as handle:
        csv.DictWriter(handle, fieldnames=FIELDS).writeheader()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("CSV header must exactly match: " + ",".join(FIELDS))
        rows = []
        seen_sample_ids: dict[tuple[str, str, str, str], set[str]] = {}
        platform_by_device: dict[str, str] = {}
        for line, raw in enumerate(reader, start=2):
            row = {field: (raw.get(field) or "").strip() for field in FIELDS}
            if None in raw:
                raise ValueError(f"line {line}: extra CSV fields")
            for field in ("sample_id", "device_code", "scenario"):
                if not row[field]:
                    raise ValueError(f"line {line}: {field} is required")
            if row["platform"].lower() not in PLATFORMS:
                raise ValueError(f"line {line}: platform must be android or ios")
            row["platform"] = row["platform"].lower()
            previous_platform = platform_by_device.setdefault(row["device_code"], row["platform"])
            if previous_platform != row["platform"]:
                raise ValueError(f"line {line}: device_code {row['device_code']!r} is already assigned to {previous_platform}")
            parts = row["direction"].lower().split(">")
            if len(parts) != 2 or any(p not in LANGUAGES for p in parts) or parts[0] == parts[1]:
                raise ValueError(f"line {line}: direction must look like vi>en")
            row["direction"] = ">".join(parts)
            group_key = (row["device_code"], row["platform"], row["direction"], row["scenario"])
            ids = seen_sample_ids.setdefault(group_key, set())
            if row["sample_id"] in ids:
                raise ValueError(f"line {line}: duplicate sample_id {row['sample_id']!r} in device/platform/direction/scenario group")
            ids.add(row["sample_id"])
            for field in ("start_latency_ms", "asr_ms", "mt_ms", "tts_ms"):
                if row[field]:
                    try:
                        value = int(row[field])
                    except ValueError as exc:
                        raise ValueError(f"line {line}: {field} must be a non-negative integer or blank") from exc
                    if value < 0:
                        raise ValueError(f"line {line}: {field} must be non-negative")
                    row[field] = str(value)
            row["pass_fail"] = row["pass_fail"].lower()
            if row["pass_fail"] and row["pass_fail"] not in PASS_FAIL:
                raise ValueError(f"line {line}: pass_fail must be pass or fail")
            row["meaning_review_status"] = row["meaning_review_status"].lower()
            if row["meaning_review_status"] and row["meaning_review_status"] not in REVIEW:
                raise ValueError(f"line {line}: meaning_review_status must be pass, fail, or pending")
            row["critical_error_review_status"] = row["critical_error_review_status"].lower()
            if row["critical_error_review_status"] and row["critical_error_review_status"] not in CRITICAL:
                raise ValueError(f"line {line}: critical_error_review_status must be clear, open, or pending")
            row["first_listen_status"] = row["first_listen_status"].lower()
            if row["first_listen_status"] and row["first_listen_status"] not in REVIEW:
                raise ValueError(f"line {line}: first_listen_status must be pass, fail, or pending")
            rows.append(row)
    return rows


def percentile95(values: list[int]) -> float:
    """Nearest-rank 95th percentile."""
    ordered = sorted(values)
    return float(ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)])


def score(rows: list[dict[str, str]], target: int = 50, expected_groups: int | None = None, matrix: bool = False) -> tuple[str, bool]:
    if target <= 0:
        raise ValueError("target must be positive")
    groups: dict[tuple[str, str, str, str], list[dict[str, str]]] = {}
    for row in rows:
        key = (row["device_code"], row["platform"], row["direction"], row["scenario"])
        groups.setdefault(key, []).append(row)
    out: list[str] = []
    ready = bool(groups)
    if not groups:
        out.append("BLOCKED: no measurement rows; nothing can pass.")
    if expected_groups is not None and len(groups) != expected_groups:
        ready = False
        out.append(f"BLOCKED: found {len(groups)} groups; expected {expected_groups}.")
    if matrix:
        directions = {f"{src}>{dst}" for src in sorted(LANGUAGES) for dst in sorted(LANGUAGES) if src != dst}
        device_platform_scenarios = {(device, platform, scenario) for device, platform, _, scenario in groups}
        expected_cells = {(device, platform, direction, scenario)
                          for device, platform, scenario in device_platform_scenarios
                          for direction in directions}
        missing_cells = sorted(expected_cells - set(groups))
        if missing_cells:
            ready = False
            out.append(f"BLOCKED: matrix is missing {len(missing_cells)} direction cell(s) for observed device/platform/scenario combinations.")
            out.extend(f"  MISSING: {device}/{platform}/{direction}/{scenario}" for device, platform, direction, scenario in missing_cells)
        scenario_platforms: dict[str, set[str]] = {}
        for _, platform, scenario in device_platform_scenarios:
            scenario_platforms.setdefault(scenario, set()).add(platform)
        missing_platforms = [(scenario, platform) for scenario, platforms in scenario_platforms.items()
                             for platform in sorted(PLATFORMS - platforms)]
        if missing_platforms:
            ready = False
            out.append(f"BLOCKED: {len(missing_platforms)} platform/scenario combination(s) are absent.")
            out.extend(f"  MISSING PLATFORM: {platform}/{scenario}" for scenario, platform in sorted(missing_platforms))
        if not device_platform_scenarios:
            ready = False
            out.append("BLOCKED: matrix has no device/platform/scenario combinations.")
        elif not missing_cells and not missing_platforms:
            out.append(f"MATRIX COVERAGE: all 12 directions are present for {len(device_platform_scenarios)} device/platform/scenario combination(s), and both platforms are present for every scenario.")
    for key in sorted(groups):
        device, platform, direction, scenario = key
        sample = groups[key]
        n = len(sample)
        pass_rows = sum(r["pass_fail"] == "pass" for r in sample)
        fail_rows = sum(r["pass_fail"] == "fail" for r in sample)
        missing_technical = n - pass_rows - fail_rows
        meaning_pass = sum(r["meaning_review_status"] == "pass" for r in sample)
        meaning_fail = sum(r["meaning_review_status"] == "fail" for r in sample)
        meaning_missing = sum(r["meaning_review_status"] != "pass" and r["meaning_review_status"] != "fail" for r in sample)
        critical_open = sum(r["critical_error_review_status"] == "open" for r in sample)
        critical_missing = sum(r["critical_error_review_status"] != "clear" and r["critical_error_review_status"] != "open" for r in sample)
        latency_values = [int(r["start_latency_ms"]) for r in sample if r["start_latency_ms"]]
        timing_missing = sum(not all(r[f] for f in ("start_latency_ms", "asr_ms", "mt_ms", "tts_ms")) for r in sample)
        first_pass = sum(r["first_listen_status"] == "pass" for r in sample)
        hearing_ok = first_pass >= math.ceil(target * .9) and all(r["first_listen_status"] in PASS_FAIL for r in sample)
        complete = n == target and missing_technical == 0 and meaning_missing == 0 and critical_missing == 0 and timing_missing == 0
        technical_ok = pass_rows >= math.ceil(target * 0.98)  # roadmap: at least 49/50
        meaning_ok = meaning_pass >= math.ceil(target * 0.90)  # roadmap: at least 45/50 at 4-5 equivalent
        critical_ok = critical_open == 0
        latency_ok = len(latency_values) == target and statistics.median(latency_values) <= 2000 and percentile95(latency_values) <= 5000
        cell_ok = complete and hearing_ok and technical_ok and meaning_ok and critical_ok and latency_ok
        ready = ready and cell_ok
        label = f"{device}/{platform}/{direction}/{scenario}"
        out.append(f"{label}: {n}/{target} rows; technical {pass_rows} pass/{fail_rows} fail/{missing_technical} missing; meaning {meaning_pass} pass/{meaning_fail} fail/{meaning_missing} missing; critical {critical_open} open/{critical_missing} missing.")
        out.append(f"  First listen: {first_pass}/{target}, {'PASS' if hearing_ok else 'BLOCKED'}")
        if latency_values:
            out.append(f"  speech-end-to-audio-start latency: median {statistics.median(latency_values):g} ms; p95 {percentile95(latency_values):g} ms (target <=2000 / <=5000).")
        else:
            out.append("  speech-end-to-audio-start latency: missing.")
        if timing_missing:
            out.append(f"  stage timings incomplete on {timing_missing} row(s); ASR/MT/TTS values are reported inputs, not pass criteria here.")
        if n < target:
            out.append(f"  INCOMPLETE: {target - n} required row(s) absent; missing rows do not count as passes.")
        if n > target:
            out.append(f"  BLOCKED: {n - target} extra row(s); expected exactly {target} per cell.")
        if missing_technical or meaning_missing or critical_missing or timing_missing:
            out.append("  INCOMPLETE: required review, result, or timing fields are blank/pending.")
        if not technical_ok:
            out.append("  FAIL: technical target is at least 49/50 passes.")
        if not meaning_ok:
            out.append("  FAIL: meaning target is at least 45/50 reviewed passes.")
        if not critical_ok:
            out.append("  FAIL: confirmed critical errors remain open.")
        if latency_values and not latency_ok:
            out.append("  FAIL: latency target is median <=2000 ms and p95 <=5000 ms.")
    out.append("NOTE: this subset does not measure 30-minute stability, heat or battery drain. Review hardware trials before release.")
    return "\n".join(out), ready


def self_test() -> None:
    base = {
        "sample_id": "S1", "device_code": "D1", "platform": "android", "direction": "vi>en", "scenario": "offline-warm",
        "start_latency_ms": "1500", "asr_ms": "400", "mt_ms": "300", "tts_ms": "500", "pass_fail": "pass",
        "meaning_review_status": "pass", "first_listen_status": "pass", "critical_error_review_status": "clear",
    }
    text, ready = score([dict(base, sample_id=f"S{i:02d}") for i in range(1, 51)])
    assert ready and "50/50 rows" in text
    text, ready = score([dict(base, sample_id=f"S{i:02d}") for i in range(1, 50)])
    assert not ready and "INCOMPLETE" in text and "49/50 rows" in text
    open_rows = [dict(base, sample_id=f"S{i:02d}", critical_error_review_status="open" if i == 1 else "clear") for i in range(1, 51)]
    text, ready = score(open_rows)
    assert not ready and "1 open" in text
    for bad in ("pending", "fail"):
        _, ready = score([dict(base, sample_id=str(i), first_listen_status=bad if i<6 else "pass") for i in range(50)])
        assert not ready
    matrix_rows = [dict(base, sample_id=f"{device}-{platform}-{direction}-{i}", device_code=device,
                        platform=platform, direction=direction)
                   for device, platform in (("D1", "android"), ("D2", "ios"))
                   for src in sorted(LANGUAGES) for dst in sorted(LANGUAGES) if src != dst
                   for direction in (f"{src}>{dst}",) for i in range(1, 51)]
    text, ready = score(matrix_rows, matrix=True)
    assert ready and "all 12 directions are present" in text and "both platforms are present" in text
    partial_matrix = [r for r in matrix_rows if r["platform"] == "android"]
    text, ready = score(partial_matrix, matrix=True)
    assert not ready and "MISSING PLATFORM: ios/offline-warm" in text
    missing_direction_matrix = [r for r in matrix_rows if not (r["platform"] == "ios" and r["direction"] == "en>ko")]
    text, ready = score(missing_direction_matrix, matrix=True)
    assert not ready and "MISSING: D2/ios/en>ko/offline-warm" in text
    unreviewed_matrix = [dict(r, meaning_review_status="pending") if r["direction"] == "en>ko" and r["platform"] == "android" and r["sample_id"].endswith("-1") else dict(r) for r in matrix_rows]
    text, ready = score(unreviewed_matrix, matrix=True)
    assert not ready and "meaning 49 pass/0 fail/1 missing" in text
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "template.csv"
        make_template(path)
        with path.open(encoding="utf-8-sig", newline="") as handle:
            assert next(csv.reader(handle)) == FIELDS
        try:
            make_template(path)
        except FileExistsError:
            pass
        else:
            raise AssertionError("template generator must not overwrite")
        duplicate_path = Path(temp) / "duplicate.csv"
        with duplicate_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow(base)
            writer.writerow(base)
        try:
            read_rows(duplicate_path)
        except ValueError as exc:
            assert "duplicate sample_id" in str(exc)
        else:
            raise AssertionError("duplicate sample IDs in a cell must be rejected")
        cross_platform_path = Path(temp) / "cross-platform-device.csv"
        with cross_platform_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerow(base)
            writer.writerow(dict(base, sample_id="S2", platform="ios"))
        try:
            read_rows(cross_platform_path)
        except ValueError as exc:
            assert "already assigned to android" in str(exc)
        else:
            raise AssertionError("one device code cannot represent both platforms")
    print("PASS stability self-test: blank template, duplicate IDs, cross-platform code, full/partial matrix, unreviewed cell and critical error")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    template_parser = commands.add_parser("template", help="write a header-only blank CSV")
    template_parser.add_argument("path", type=Path)
    score_parser = commands.add_parser("score", help="score a completed CSV")
    score_parser.add_argument("path", type=Path)
    score_parser.add_argument("--target", type=int, default=50, help="required rows per device/platform/direction/scenario group (default: 50)")
    score_parser.add_argument("--expected-groups", type=int, help="block if the number of observed groups differs")
    score_parser.add_argument("--matrix", action="store_true", help="require all directions per device/platform and both platforms per scenario")
    commands.add_parser("self-test", help="run local stdlib-only checks")
    args = parser.parse_args(argv)
    try:
        if args.command == "self-test":
            self_test()
            return 0
        if args.command == "template":
            make_template(args.path)
            print(f"Wrote blank template: {args.path}")
            return 0
        rows = read_rows(args.path)
        report, ready = score(rows, args.target, args.expected_groups, args.matrix)
        print(report)
        return 0 if ready else 2
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
