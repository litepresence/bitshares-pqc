#!/usr/bin/env python3
"""Check that operation tags are append-only: tags 0-77 frozen, new ops at 78+."""

import csv
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = REPO_ROOT / "docs" / "working" / "operation-tags.csv"
OPS_HPP = REPO_ROOT / "repos" / "bitshares-core" / "libraries" / "protocol" / "include" / "graphene" / "protocol" / "operations.hpp"

FROZEN_TAGS = set(range(0, 78))  # tags 0-77 are frozen
EXPECTED_TAGS = {
    78: "unblind_to_pq_account_operation",
    79: "account_migrate_pq_operation",
    80: "recovery_commitment_operation",
}


def parse_operations_hpp(path: Path) -> dict[int, str]:
    """Parse operations.hpp and return {tag: operation_name}."""
    tags = {}
    pattern = re.compile(r"/\*\s*(\d+)\s*\*/\s*([a-z_]+_operation)")
    with open(path) as f:
        for line in f:
            m = pattern.search(line)
            if m:
                tag = int(m.group(1))
                name = m.group(2)
                if tag in tags:
                    print(f"ERROR: Duplicate tag {tag}: {tags[tag]} and {name}", file=sys.stderr)
                    sys.exit(1)
                tags[tag] = name
    return tags


def parse_csv(path: Path) -> dict[int, str]:
    """Parse operation-tags.csv and return {tag: operation_name}."""
    tags = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tag = int(row["tag"])
            name = row["operation"]
            if tag in tags:
                print(f"ERROR: CSV duplicate tag {tag}: {tags[tag]} and {name}", file=sys.stderr)
                sys.exit(1)
            tags[tag] = name
    return tags


def main() -> int:
    errors = []

    cpp_tags = parse_operations_hpp(OPS_HPP)
    csv_tags = parse_csv(CSV_PATH)

    # Check for duplicate tags in C++
    seen = set()
    for tag in cpp_tags:
        if tag in seen:
            errors.append(f"Duplicate tag {tag} in operations.hpp")
        seen.add(tag)

    # Check tags 0-77 are frozen
    for tag in range(0, 78):
        if tag in cpp_tags:
            if tag not in csv_tags:
                errors.append(f"Tag {tag} ({cpp_tags[tag]}) missing from CSV")
            elif csv_tags[tag] != cpp_tags[tag]:
                errors.append(
                    f"Tag {tag}: CSV has {csv_tags[tag]}, operations.hpp has {cpp_tags[tag]}"
                )
        else:
            errors.append(f"Tag {tag} missing from operations.hpp")

    # Check new tags match expectations
    for tag, expected_name in EXPECTED_TAGS.items():
        if tag not in cpp_tags:
            errors.append(f"Tag {tag} ({expected_name}) missing from operations.hpp")
        elif cpp_tags[tag] != expected_name:
            errors.append(
                f"Tag {tag}: expected {expected_name}, got {cpp_tags[tag]}"
            )

    # Check CSV matches C++ for all tags
    for tag in cpp_tags:
        if tag not in csv_tags:
            errors.append(f"Tag {tag} ({cpp_tags[tag]}) missing from CSV")
        elif csv_tags[tag] != cpp_tags[tag]:
            errors.append(
                f"Tag {tag}: CSV has {csv_tags[tag]}, operations.hpp has {cpp_tags[tag]}"
            )

    if errors:
        print("operation-tags check FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"operation-tags check OK: {len(cpp_tags)} tags (0-77 frozen, 78-80 new)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
