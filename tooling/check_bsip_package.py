#!/usr/bin/env python3
"""
tooling/check_bsip_package.py — Validate the BSIP package.

Checks that:
1. All BSIPs 137-153 have a markdown file in docs/
2. Each BSIP file has a "## Merged position" section
3. Each BSIP cites gate IDs that exist in the spec's acceptance index
4. bsip-index.json is valid and complete
"""

import json
import sys
import re
from pathlib import Path

DOCS_DIR = Path(__file__).parent.parent / "docs"
INDEX_FILE = DOCS_DIR / "bsip-index.json"

BSIP_RANGE = range(137, 154)  # 137 through 153 inclusive


def load_index():
    """Load and parse bsip-index.json."""
    try:
        with open(INDEX_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERROR: {INDEX_FILE} not found")
        return None
    except json.JSONDecodeError as e:
        print(f"ERROR: {INDEX_FILE} invalid JSON: {e}")
        return None


def check_file_exists(bsip_num):
    """Check if BSIP markdown file exists."""
    file_path = DOCS_DIR / f"BSIP-{bsip_num}-*.md"
    matches = list(DOCS_DIR.glob(f"BSIP-{bsip_num}-*.md"))
    if not matches:
        return False, f"BSIP-{bsip_num} file not found in docs/"
    return True, matches[0].name


def check_merged_position(file_path):
    """Check if file contains '## Merged position' section."""
    try:
        with open(file_path) as f:
            content = f.read()
    except FileNotFoundError:
        return False, "File not found"

    # Look for the merged position section (case-insensitive, flexible spacing)
    pattern = r'##\s*Merged\s+position'
    if re.search(pattern, content, re.IGNORECASE):
        return True, "Found"
    return False, "Missing '## Merged position' section"


def check_gate_ids(index):
    """Validate that all cited gate IDs exist in acceptance_gates."""
    known_gates = set(index.get("acceptance_gates", {}).keys())
    errors = []

    for bsip in index.get("bsips", []):
        for gate in bsip.get("gates", []):
            if gate not in known_gates:
                errors.append(f"BSIP-{bsip['number']}: cites unknown gate '{gate}'")

    return len(errors) == 0, errors


def check_index_completeness(index):
    """Check that index covers all BSIPs 137-153."""
    indexed_numbers = {bsip["number"] for bsip in index.get("bsips", [])}
    expected_numbers = set(BSIP_RANGE)
    missing = expected_numbers - indexed_numbers
    extra = indexed_numbers - expected_numbers

    errors = []
    for n in sorted(missing):
        errors.append(f"BSIP-{n} missing from index")
    for n in sorted(extra):
        errors.append(f"BSIP-{n} in index but outside expected range 137-153")

    return len(errors) == 0, errors


def main():
    print("Checking BSIP package...")

    index = load_index()
    if not index:
        return 1

    all_ok = True

    # Check index completeness
    ok, errors = check_index_completeness(index)
    if not ok:
        print("INDEX COMPLETENESS FAILURES:")
        for e in errors:
            print(f"  - {e}")
        all_ok = False
    else:
        print("✓ Index covers all BSIPs 137-153")

    # Check gate ID validity
    ok, errors = check_gate_ids(index)
    if not ok:
        print("GATE ID FAILURES:")
        for e in errors:
            print(f"  - {e}")
        all_ok = False
    else:
        print("✓ All cited gate IDs exist in acceptance_gates")

    # Check each BSIP file
    print("\nChecking individual BSIP files...")
    for bsip_num in BSIP_RANGE:
        exists, result = check_file_exists(bsip_num)
        if not exists:
            print(f"  BSIP-{bsip_num}: ✗ {result}")
            all_ok = False
            continue

        file_path = DOCS_DIR / result
        ok, msg = check_merged_position(file_path)
        if not ok:
            print(f"  BSIP-{bsip_num} ({result}): ✗ {msg}")
            all_ok = False
        else:
            print(f"  BSIP-{bsip_num} ({result}): ✓ {msg}")

    print()
    if all_ok:
        print("✓ All BSIP package checks PASSED")
        return 0
    else:
        print("✗ BSIP package checks FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
