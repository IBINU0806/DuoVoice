#!/usr/bin/env python3
"""Initialize and score an anonymous OneVoice mobile pilot CSV."""
from __future__ import annotations

import argparse
import csv
import io
import sys
from collections import Counter
from pathlib import Path

HEADER = [
    "id", "platform", "language_pair", "environment", "tasks_met", "tasks_assisted",
    "tasks_failed", "tasks_missing", "turns", "critical_open", "issue_category", "bilingual_reviewer",
]
PLATFORMS = {"android", "ios"}
LANGUAGES = {"vi", "en", "ko", "zh"}
LANGUAGE_PAIRS = {"-".join(pair) for i, a in enumerate(sorted(LANGUAGES)) for pair in [(a, b) for b in sorted(LANGUAGES)[i + 1:]]}
ENVIRONMENTS = {"quiet", "shop", "site"}
ISSUES = {"none", "translation", "speech", "delivery", "connectivity", "usability", "privacy", "other"}
YES_NO = {"yes", "no"}


class ValidationError(Exception):
    pass


def init_csv(path: Path) -> None:
    if path.exists():
        raise ValidationError(f"Refusing to overwrite existing file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream, lineterminator="\n").writerow(HEADER)
    print(f"Created header-only template: {path}")


def _integer(value: str, field: str, row_number: int, *, minimum: int = 0) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ValidationError(f"Row {row_number}: {field} must be an integer")
    if parsed < minimum:
        raise ValidationError(f"Row {row_number}: {field} must be >= {minimum}")
    return parsed


def validate_csv(text: str) -> list[dict[str, object]]:
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames != HEADER:
        raise ValidationError("CSV header must exactly match: " + ",".join(HEADER))
    raw_rows = list(reader)
    if not 20 <= len(raw_rows) <= 30:
        raise ValidationError(f"Need 20–30 participant rows; found {len(raw_rows)}")
    rows: list[dict[str, object]] = []
    seen: set[str] = set()
    reviewers_by_pair: dict[str, set[str]] = {pair: set() for pair in LANGUAGE_PAIRS}
    for row_number, raw in enumerate(raw_rows, start=2):
        if None in raw or any(value is None or not value.strip() for value in raw.values()):
            raise ValidationError(f"Row {row_number}: missing column or blank data; every field needs an explicit value")
        row = {key: value.strip() for key, value in raw.items() if key is not None}
        pid = row["id"]
        if len(pid) != 3 or not pid.startswith("U") or not pid[1:].isdigit() or not 1 <= int(pid[1:]) <= 30:
            raise ValidationError(f"Row {row_number}: id must be U01 through U30")
        if pid in seen:
            raise ValidationError(f"Row {row_number}: duplicate ID {pid}")
        seen.add(pid)
        platform = row["platform"].lower()
        if platform not in PLATFORMS:
            raise ValidationError(f"Row {row_number}: platform must be android or ios")
        pair_parts = row["language_pair"].lower().split("-")
        if len(pair_parts) != 2 or pair_parts[0] not in LANGUAGES or pair_parts[1] not in LANGUAGES or pair_parts[0] == pair_parts[1]:
            raise ValidationError("Row {row_number}: language_pair must be two distinct codes from vi,en,ko,zh")
        pair = "-".join(sorted(pair_parts))
        environment = row["environment"].lower()
        if environment not in ENVIRONMENTS:
            raise ValidationError(f"Row {row_number}: environment must be quiet, shop, or site")
        counts = {field: _integer(row[field], field, row_number) for field in (
            "tasks_met", "tasks_assisted", "tasks_failed", "tasks_missing"
        )}
        if sum(counts.values()) != 10:
            raise ValidationError(f"Row {row_number}: task outcomes must total exactly 10")
        turns = _integer(row["turns"], "turns", row_number, minimum=10)
        critical = row["critical_open"].lower()
        if critical not in YES_NO:
            raise ValidationError(f"Row {row_number}: critical_open must be yes or no")
        issue = row["issue_category"].lower()
        if issue not in ISSUES:
            raise ValidationError(f"Row {row_number}: issue_category must be one of {', '.join(sorted(ISSUES))}")
        reviewer = row["bilingual_reviewer"].lower()
        if reviewer not in YES_NO:
            raise ValidationError(f"Row {row_number}: bilingual_reviewer must be yes or no")
        if reviewer == "yes":
            reviewers_by_pair[pair].add(pid)
        rows.append({
            "id": pid, "platform": platform, "pair": pair, "environment": environment,
            **counts, "turns": turns, "critical_open": critical, "issue_category": issue,
            "bilingual_reviewer": reviewer,
        })
    if not PLATFORMS.issubset({row["platform"] for row in rows}):
        raise ValidationError("Coverage block: both android and ios must be represented")
    if not ENVIRONMENTS.issubset({row["environment"] for row in rows}):
        raise ValidationError("Coverage block: quiet, shop, and site must all be represented")
    pairs_present = {str(row["pair"]) for row in rows}
    if pairs_present != LANGUAGE_PAIRS:
        missing = ", ".join(sorted(LANGUAGE_PAIRS - pairs_present))
        raise ValidationError("Coverage block: all six unordered language pairs are required; missing: " + missing)
    underreviewed = [pair for pair, ids in reviewers_by_pair.items() if len(ids) < 2]
    if underreviewed:
        raise ValidationError("Coverage block: each pair needs two distinct rows marked bilingual_reviewer=yes: " + ", ".join(sorted(underreviewed)))
    return rows


def score_rows(rows: list[dict[str, object]]) -> tuple[int, int, bool]:
    total = len(rows)
    successful = sum(
        row["tasks_met"] == 10 and row["tasks_assisted"] == 0
        and row["tasks_failed"] == 0 and row["tasks_missing"] == 0
        for row in rows
    )
    blocked = any(row["tasks_missing"] != 0 or row["critical_open"] == "yes" for row in rows)
    return successful, total, blocked


def score_csv(path: Path) -> int:
    try:
        rows = validate_csv(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValidationError) as exc:
        print(f"BLOCKED: {exc}")
        return 2
    successful, total, blocked = score_rows(rows)
    percent = successful * 100 / total
    print(f"Reviewed participants: {total}")
    print(f"Completed all 10 tasks unaided: {successful}/{total} ({percent:.1f}%)")
    print("Denominator includes every participant row, including assisted and failed outcomes.")
    print("Platforms: " + ", ".join(f"{key}={sum(row['platform'] == key for row in rows)}" for key in sorted(PLATFORMS)))
    print("Environments: " + ", ".join(f"{key}={sum(row['environment'] == key for row in rows)}" for key in sorted(ENVIRONMENTS)))
    print("Language pairs and bilingual reviewers: " + ", ".join(
        f"{pair}={sum(row['pair'] == pair for row in rows)} rows/{sum(row['pair'] == pair and row['bilingual_reviewer'] == 'yes' for row in rows)} reviewers"
        for pair in sorted(LANGUAGE_PAIRS)
    ))
    categories = Counter(str(row["issue_category"]) for row in rows)
    print("Issue categories: " + ", ".join(f"{key}={categories[key]}" for key in sorted(categories)))
    if blocked:
        print("VERDICT: BLOCKED (missing task outcomes or at least one open critical issue)")
        return 2
    verdict = "PASS" if percent >= 80 else "FAIL"
    print(f"VERDICT: {verdict} (minimum 80%)")
    return 0 if verdict == "PASS" else 1


def self_test() -> int:
    def row(i: int, platform: str, pair: str, environment: str, *, assisted: int = 0, critical: str = "no") -> str:
        met = 10 - assisted
        return f"U{i:02d},{platform},{pair},{environment},{met},{assisted},0,0,10,{critical},none,{'yes' if i <= 2 else 'no'}"

    pairs = sorted(LANGUAGE_PAIRS)
    rows = [row(i, "android" if i % 2 else "ios", pairs[(i - 1) % len(pairs)], ("quiet", "shop", "site")[i % 3]) for i in range(1, 21)]
    # Make sure each of the six pairs has at least two distinct bilingual reviewers.
    for pair_index, pair in enumerate(pairs):
        for reviewer_slot in range(2):
            participant = pair_index * 2 + reviewer_slot + 1
            old = rows[participant - 1].split(",")
            old[2] = pair
            old[11] = "yes"
            rows[participant - 1] = ",".join(old)
    header = ",".join(HEADER)
    valid = header + "\n" + "\n".join(rows) + "\n"
    parsed = validate_csv(valid)
    assert len(parsed) == 20
    assert score_rows(parsed) == (20, 20, False)
    four_assisted = [row(i, "android" if i % 2 else "ios", pairs[(i - 1) % 6], ("quiet", "shop", "site")[i % 3], assisted=1 if i <= 4 else 0) for i in range(1, 21)]
    for pair_index, pair in enumerate(pairs):
        for reviewer_slot in range(2):
            participant = pair_index * 2 + reviewer_slot + 1
            old = four_assisted[participant - 1].split(","); old[2] = pair; old[11] = "yes"; four_assisted[participant - 1] = ",".join(old)
    four = score_rows(validate_csv(header + "\n" + "\n".join(four_assisted)) )
    assert four[:2] == (16, 20) and not four[2]
    five_assisted = four_assisted.copy()
    old = five_assisted[4].split(","); old[4], old[5] = "9", "1"; five_assisted[4] = ",".join(old)
    five = score_rows(validate_csv(header + "\n" + "\n".join(five_assisted)))
    assert five[:2] == (15, 20) and not five[2]
    blocked_rows = [dict(item) for item in parsed]
    blocked_rows[0]["critical_open"] = "yes"
    assert score_rows(blocked_rows)[2]
    invalid_cases = [
        (valid.replace(rows[0], rows[1], 1), "duplicate IDs"),
        (header + "\n" + "\n".join(rows[:19]) + "\n", "participant minimum"),
        (valid.replace(rows[0], rows[0].replace(rows[0].split(",")[2], "xx-en"), 1), "language validation"),
        (valid.replace(rows[0], rows[0].replace(",10,", ",9,"), 1), "turn minimum"),
    ]
    for content, label in invalid_cases:
        try:
            validate_csv(content)
        except ValidationError:
            pass
        else:
            raise AssertionError(f"Self-test failed: {label} was accepted")
    print("Self-test passed: coverage, validation, critical block, and 4/20=80% vs 5/20=75%")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser("init", help="create a header-only CSV template")
    init_parser.add_argument("csv_path", type=Path)
    score_parser = subparsers.add_parser("score", help="validate and summarize reviewed anonymous rows")
    score_parser.add_argument("csv_path", type=Path)
    subparsers.add_parser("self-test", help="run in-memory validation tests")
    args = parser.parse_args()
    try:
        if args.command == "init":
            init_csv(args.csv_path)
            return 0
        if args.command == "score":
            return score_csv(args.csv_path)
        return self_test()
    except ValidationError as exc:
        print(f"BLOCKED: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
