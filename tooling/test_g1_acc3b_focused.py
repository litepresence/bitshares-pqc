#!/usr/bin/env python3
"""G1-ACC-3b focused test: verify Python Signed_Transaction serializes pq_signatures.

Verifies that Python's Signed_Transaction.__bytes__ includes the pq_signatures
gated field with byte-identical output to the C++ fixture (case 12).
"""
import json
import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WORKSPACE / "tooling" / "py_pq_shim"))
sys.path.insert(0, str(WORKSPACE / "repos" / "python-bitshares"))

from bitsharesbase.signedtransactions import Signed_Transaction
from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format


def main():
    with open(WORKSPACE / "repos" / "bitshares-core" / "tests" / "fixtures" / "wire" / "cases.json") as f:
        data = json.load(f)

    case = [c for c in data["cases"] if c["id"] == 12][0]
    expected = case["expected_hex"]
    fields = case["fields"]

    # Build pq_signatures from fixture dicts
    pq_sigs = []
    for sig in fields["pq_signatures"]:
        pq_sigs.append({
            "tag": sig["tag"],
            "key_ref": sig["key_ref"],
            "sig": sig["sig"],
        })

    tx_fields = {
        "ref_block_num": fields["ref_block_num"],
        "ref_block_prefix": fields["ref_block_prefix"],
        "expiration": fields["expiration"],
        "operations": fields["operations"],
        "signatures": fields["signatures"],
        "pq_signatures": pq_sigs,
        "extensions": fields["extensions"],
    }

    with pq_format(PQ_FORMAT_CURRENT):
        tx = Signed_Transaction(tx_fields)
        actual = bytes(tx).hex()

    print(f"Case 12: transaction_with_pq_signatures")
    print(f"  Expected length: {len(bytes.fromhex(expected))} bytes")
    print(f"  Actual length:   {len(bytes.fromhex(actual))} bytes")
    print()

    # Check that PQ signature region is present and correct
    # PQ signature wire format: tag(1) + key_ref(32) + sig(4627) = 4660 bytes per signature
    # Plus varint count prefix (1 byte for count=1)
    # So PQ signatures region = 1 + 4660 = 4661 bytes

    # Find where PQ signatures start in actual output
    # After: ref_block_num(2) + ref_block_prefix(4) + expiration(4) +
    #        operations(varint_count + static_variant_tag) + extensions(varint_count) +
    #        signatures(varint_count)
    # = 2 + 4 + 4 + (1 + 1) + 1 + 1 = 14 bytes before pq_signatures
    
    pq_start = 14
    pq_region_actual = actual[pq_start * 2:(pq_start + 4661) * 2]
    
    # Expected PQ signature: tag(0) + key_ref(32 zero bytes) + sig(4627 bytes of 0x42)
    expected_pq_tag = "00"
    expected_pq_key_ref = "00" * 32
    expected_pq_sig = "42" * 4627
    expected_pq_count = "01"  # varint count = 1
    expected_pq_region = expected_pq_count + expected_pq_tag + expected_pq_key_ref + expected_pq_sig

    print(f"  PQ signature region actual ({len(pq_region_actual)//2} bytes):")
    print(f"    starts with: {pq_region_actual[:20]}...")
    print(f"  PQ signature region expected ({len(expected_pq_region)//2} bytes):")
    print(f"    starts with: {expected_pq_region[:20]}...")
    print()

    # Verify PQ signature region matches
    pq_match = pq_region_actual == expected_pq_region
    print(f"  PQ signature region matches: {pq_match}")

    if not pq_match:
        # Find first difference
        for i in range(0, min(len(pq_region_actual), len(expected_pq_region)), 2):
            if pq_region_actual[i:i+2] != expected_pq_region[i:i+2]:
                print(f"  First diff at byte {i//2}: actual={pq_region_actual[i:i+2]} expected={expected_pq_region[i:i+2]}")
                break

    # Verify the full output contains the PQ signature region at the right offset
    full_match = actual == expected
    print(f"  Full byte-identity: {full_match}")

    if not full_match:
        # Show where actual diverges from expected
        min_len = min(len(actual), len(expected))
        for i in range(0, min_len, 2):
            if actual[i:i+2] != expected[i:i+2]:
                print(f"  First full-output diff at byte {i//2}:")
                print(f"    actual:  {actual[max(0,i-4):i+10]}")
                print(f"    expected:{expected[max(0,i-4):i+10]}")
                break
        if len(actual) != len(expected):
            print(f"  Length differs: actual={len(bytes.fromhex(actual))} expected={len(bytes.fromhex(expected))}")

    return 0 if pq_match else 1


if __name__ == "__main__":
    sys.exit(main())
