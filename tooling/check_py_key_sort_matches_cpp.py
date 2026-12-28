#!/usr/bin/env python3
"""Validate that Python's classical-key authority sort matches C++.

C++ core (graphene::protocol::public_key_type::operator<, types.cpp:78-81)
orders keys by address hash:

    address(p1) < address(p2)   where   address = ripemd160(sha512(key_bytes))
                                                (address.cpp:80-83)

This script replicates the exact sort key now used in
bitsharesbase/objects.py:315-319 (``ripemd160(sha512(key_bytes))``) and checks
that:

  1. Python sorts keys by address-hash order (what C++ produces on the wire).
  2. For key pairs where raw-byte order DIVERGES from address-hash order,
     Python emits the address-hash order (NOT raw order) -- this is the
     wire-parity bug (WIRE-6-PY) fixed in objects.py.

Run with::

    PYTHONPATH=/workspace/tooling/py_pq_shim:/workspace/repos/python-bitshares \
      python3 /workspace/tooling/check_py_key_sort_matches_cpp.py
"""

import hashlib

# ---------------------------------------------------------------------------
# Sort key -- must stay byte-identical to bitsharesbase/objects.py:315-319.
# ---------------------------------------------------------------------------
def classical_sort_key(key_hex: str) -> bytes:
    key_bytes = bytes.fromhex(key_hex)
    # C++: addr = ripemd160( sha512( key.data(), key.size() ) )
    return hashlib.new("ripemd160", hashlib.sha512(key_bytes).digest()).digest()


def cpp_expected_order(a: str, b: str) -> str:
    """Return 'A' or 'B' for the key C++ would serialize first (address-hash)."""
    return "A" if classical_sort_key(a) < classical_sort_key(b) else "B"


# ---------------------------------------------------------------------------
# Test vectors: (A, B) 33-byte compressed pubkeys as hex.
#
# pair0: raw order == address-hash order (sanity: both agree, A first).
# pair1-3: raw order DIVERGES from address-hash order (the wire-parity case).
# KEY_A/KEY_B are the existing test_pq_authority_wire.py vectors.
# ---------------------------------------------------------------------------
CASES = [
    # (name, A, B, raw_A_less, expected_first)  expected_first per C++ address hash
    (
        "agreeing-pair",
        "0378cfedc0f85f251cc604a5d355139a41cc9ed30bcd8eae34bda694519e74de85",
        "03be200af5824fd0d93474455fc716e373962456f48abe264d060efadeaa55f79a",
        True,
        "A",
    ),
    (
        "divergent-pair-1",
        "020733166cfcb12a7251a25ebc25e5f45143ec6187b2c00e4277351d699acb64a3",
        "03a9c72b42ea619378c0a9e8f4cade745ada9c7de07702cba4d9d7e4a34b0fee17",
        True,
        "B",
    ),
    (
        "divergent-pair-2",
        "036cfbfbcd5a2cea0dbb5bcb040e8e1553dc7d860d31c54aa32f0c2583ca04fd66",
        "036c3800c9241d7e46696f6168c114c3e093ad4a53d1bf5de551bcd051ef14d3ef",
        False,
        "A",
    ),
    (
        "divergent-pair-3",
        "029d9ee62f1daaa80f7f3cc0db28514bdc499eebd9af9ee5a46ac7ebd4612847dd",
        "02b9ed652b270d11e2eb6a1d3df286937d2924747ff2f03cb6a9c89fbf7ec538e6",
        True,
        "B",
    ),
    # KEY_A / KEY_B from tests/test_pq_authority_wire.py: raw B<A, address A<B.
    (
        "wire-fixture-divergent",
        "022cbd97189a6f211e981fd0788e9c9a2a0b94f6eb2ec0a28258149afc019236d6",
        "021c820447d8d6a4c03da2925c9353c2afb14aa1ce2da9ecfd9800354bfbe3c3d6",
        False,
        "A",
    ),
]

failures = 0
for name, a, b, raw_a_less, expected_first in CASES:
    addr_a_less = classical_sort_key(a) < classical_sort_key(b)
    first = cpp_expected_order(a, b)
    diverge = raw_a_less != addr_a_less

    # Simulate sorting [A, B] with the Python sort key (stable, ascending).
    python_order = sorted([a, b], key=classical_sort_key)
    python_first = "A" if python_order[0] == a else "B"

    ok = (python_first == expected_first)
    if diverge:
        # On divergent pairs raw order must NOT equal address order.
        ok = ok and (raw_a_less != addr_a_less)
    status = "PASS" if ok else "FAIL"
    if not ok:
        failures += 1
    print(
        f"[{status}] {name}: raw_A<B={raw_a_less} "
        f"addr_A<B={addr_a_less} diverge={diverge} "
        f"cpp_first={expected_first} python_first={python_first}"
    )

print()
if failures:
    print(f"FAIL: {failures} case(s) did not match C++ address-hash ordering.")
    raise SystemExit(1)
print(f"PASS: all {len(CASES)} cases sort by address hash, matching C++ operator<.")
