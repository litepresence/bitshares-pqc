#!/usr/bin/env python3
"""Check wire fixtures: verify cases.json is valid and all 13 cases are defined."""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = REPO_ROOT / "repos" / "bitshares-core" / "tests" / "fixtures" / "wire" / "cases.json"

# Required case IDs (1-13)
REQUIRED_CASES = {
    1: "legacy_transfer_operation",
    2: "legacy_account_create_operation",
    3: "legacy_account_update_operation",
    4: "legacy_witness_create_operation",
    5: "legacy_signed_transaction",
    6: "legacy_signed_block_header",
    7: "pq_public_key_mldsa87",
    8: "pq_signature_mldsa87",
    9: "account_migrate_pq_operation",
    10: "unblind_to_pq_account_operation",
    11: "authority_with_pq_key_auths",
    12: "transaction_with_pq_signatures",
    13: "signed_block_header_with_pq_witness_signature",
}

# Formats that must be used for each case
REQUIRED_FORMATS = {
    1: "legacy",
    2: "legacy",
    3: "legacy",
    4: "legacy",
    5: "legacy",
    6: "legacy",
    7: "current",
    8: "current",
    9: "current",
    10: "current",
    11: "current",
    12: "current",
    13: "current",
}


def main() -> int:
    errors = []

    with open(CASES_PATH) as f:
        data = json.load(f)

    if data.get("version") != 1:
        errors.append(f"Expected version 1, got {data.get('version')}")

    cases = data.get("cases", [])
    case_ids = set()
    case_names = set()

    for case in cases:
        cid = case.get("id")
        name = case.get("name")
        fmt = case.get("format")

        if cid in case_ids:
            errors.append(f"Duplicate case ID: {cid}")
        case_ids.add(cid)

        if name in case_names:
            errors.append(f"Duplicate case name: {name}")
        case_names.add(name)

        if cid in REQUIRED_CASES:
            expected_name = REQUIRED_CASES[cid]
            if name != expected_name:
                errors.append(f"Case {cid}: expected name '{expected_name}', got '{name}'")

        if cid in REQUIRED_FORMATS:
            expected_fmt = REQUIRED_FORMATS[cid]
            if fmt != expected_fmt:
                errors.append(f"Case {cid} ({name}): expected format '{expected_fmt}', got '{fmt}'")

        # Check expected_hex presence and validity
        if "expected_hex" not in case:
            errors.append(f"Case {cid} ({name}): missing expected_hex")
        else:
            eh = case["expected_hex"]
            if not isinstance(eh, str):
                errors.append(f"Case {cid} ({name}): expected_hex must be a string")
            else:
                # Reject all-zero placeholder
                if eh == "0" * len(eh) or set(eh) == {"0"}:
                    errors.append(f"Case {cid} ({name}): expected_hex is all-zero placeholder")
                # Must be valid hex
                try:
                    bytes.fromhex(eh)
                except ValueError:
                    errors.append(f"Case {cid} ({name}): expected_hex is not valid hex")
                # Must be non-empty
                if len(eh) == 0:
                    errors.append(f"Case {cid} ({name}): expected_hex must not be empty")

    # Check all required cases are present
    for cid, expected_name in REQUIRED_CASES.items():
        if cid not in case_ids:
            errors.append(f"Missing required case {cid}: {expected_name}")

    if errors:
        print("Wire fixture check FAILED:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"Wire fixture check OK: {len(cases)} cases, no all-zero placeholders")
    return 0


if __name__ == "__main__":
    sys.exit(main())
