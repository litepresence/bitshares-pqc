#!/usr/bin/env python3
"""G1-ACC-3b Case 12: verify Signed_Transaction.__bytes__ serializes pq_signatures.

Constructs a Signed_Transaction with pq_signatures (case 12 wire fixture) in
Python and asserts the serialized bytes match core's expected_hex, including
the PQ signature envelope bytes (tag || key_ref(32) || sig(N)).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
CASES_PATH = (
    WORKSPACE / "repos" / "bitshares-core" / "tests" / "fixtures" / "wire" / "cases.json"
)
PY_REPO = WORKSPACE / "repos" / "python-bitshares"

sys.path.insert(0, str(PY_REPO))

from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format  # noqa: E402
from bitsharesbase.signedtransactions import Signed_Transaction  # noqa: E402


def main() -> int:
    with open(CASES_PATH) as f:
        cases = {c["id"]: c for c in json.load(f)["cases"]}
    case = cases[12]
    expected = bytes.fromhex(case["expected_hex"])

    with pq_format(PQ_FORMAT_CURRENT):
        obj = Signed_Transaction(case["fields"])
        actual = bytes(obj)

    ok = actual == expected
    print("case 12: transaction_with_pq_signatures")
    print(f"  expected_len={len(expected)} actual_len={len(actual)} match={ok}")
    if not ok:
        print(f"  expected={expected.hex()[:120]}...")
        print(f"  actual   ={actual.hex()[:120]}...")
        # Show where pq_signatures bytes (0x42 sig run) appear in actual.
        idx = actual.find(b"\x42" * 16)
        print(f"  first 0x42-run in actual at byte offset {idx}")
        eidx = expected.find(b"\x42" * 16)
        print(f"  first 0x42-run in expected at byte offset {eidx}")
        return 1

    # Negative assertion: the PQ signature envelope must actually be present
    # (tag 0 + 32-byte zero key_ref + 4627-byte sig of 0x42).
    sig_marker = b"\x00" + (b"\x00" * 32) + (b"\x42" * 4627)
    assert sig_marker in actual, "PQ signature envelope not found in serialized bytes"
    print("  PQ signature envelope present in serialized bytes: OK")
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
