#!/usr/bin/env python3
"""G1-ACC-3a: Python side — PublicKeyVariant.from_object base58 decoding +
authority serialization byte-identity with JS.

Run: cd /workspace/repos/python-bitshares && python3 /workspace/tooling/g1_acc_3a_py_test.py
"""

import hashlib
import sys
from binascii import hexlify, unhexlify

sys.path.insert(0, "/workspace/repos/python-bitshares")

from bitsharesbase.pq.variants import (
    PublicKeyVariant,
    KEY_TYPE_MLDSA_87,
    KEY_TYPE_SHA256_COMMITMENT,
    KEY_TYPE_MLDSA_65,
    _base58_check_encode,
    PREFIX_MLDSA_87,
    PREFIX_SHA256_COMMITMENT,
)
from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format
from bitsharesbase.objects import Permission

passed = 0
failed = 0


def assert_eq(a, b, msg):
    global passed, failed
    if a != b:
        failed += 1
        print(f"  FAIL: {msg} (expected {b!r}, got {a!r})")
    else:
        passed += 1
        print(f"  pass: {msg}")


def assert_true(cond, msg):
    global passed, failed
    if not cond:
        failed += 1
        print(f"  FAIL: {msg}")
    else:
        passed += 1
        print(f"  pass: {msg}")


def assert_raises(fn, exc_type, msg_pattern, msg):
    global passed, failed
    try:
        fn()
        failed += 1
        print(f"  FAIL: {msg} (expected {exc_type.__name__})")
    except exc_type as e:
        if msg_pattern in str(e):
            passed += 1
            print(f"  pass: {msg}")
        else:
            failed += 1
            print(f"  FAIL: {msg} (wrong error: {e})")


print("=== G1-ACC-3a Python: PublicKeyVariant.from_object base58 decoding ===")

# Test 1: BTSMLD (tag 0, 2592 bytes)
data2592 = bytes([0x42]) * 2592
pk0 = PublicKeyVariant((KEY_TYPE_MLDSA_87, data2592))
b58_0 = pk0.to_public_key_string()
pk0_back = PublicKeyVariant.from_object(b58_0)
assert_eq(pk0_back.type, 0, "BTSMLD decodes to tag 0")
assert_true(pk0_back.data == data2592, "BTSMLD decodes to correct 2592-byte data")

# Test 2: BTSCOM (tag 3, 32 bytes)
data32 = bytes([0x42]) * 32
pk3 = PublicKeyVariant((KEY_TYPE_SHA256_COMMITMENT, data32))
b58_3 = pk3.to_public_key_string()
pk3_back = PublicKeyVariant.from_object(b58_3)
assert_eq(pk3_back.type, 3, "BTSCOM decodes to tag 3")
assert_true(pk3_back.data == data32, "BTSCOM decodes to correct 32-byte data")

# Test 3: Reject reserved tag 1 (BTSMLD65)
data1952 = bytes([0x42]) * 1952
pk1 = PublicKeyVariant((KEY_TYPE_MLDSA_65, data1952))
b58_1 = pk1.to_public_key_string()
assert_raises(
    lambda: PublicKeyVariant.from_object(b58_1),
    ValueError,
    "reserved tag",
    "BTSMLD65 (tag 1) is rejected",
)

# Test 4: Reject unknown prefix
assert_raises(
    lambda: PublicKeyVariant.from_object("BTSXXXX1234567890"),
    ValueError,
    "unknown base58 key prefix",
    "unknown prefix is rejected",
)

# Test 5: Reject wrong size for tag 0 (32 bytes instead of 2592)
assert_raises(
    lambda: PublicKeyVariant((KEY_TYPE_MLDSA_87, bytes([0x42]) * 32)),
    ValueError,
    "must be 2592 bytes",
    "32-byte tag 0 key is rejected at construction",
)

print("\n=== G1-ACC-3a Python: Permission construction from base58 PQ key auths ===")

# Construct Permission from base58 PQ key string in pq_key_auths
with pq_format(PQ_FORMAT_CURRENT):
    perm_from_b58 = Permission(
        weight_threshold=1,
        account_auths=[],
        key_auths=[],
        address_auths=[],
        pq_key_auths=[[b58_0, 1]],
    )
    hex_b58 = bytes(perm_from_b58).hex()

# Construct Permission from PublicKeyVariant tuple form (existing path)
with pq_format(PQ_FORMAT_CURRENT):
    perm_from_tuple = Permission(
        weight_threshold=1,
        account_auths=[],
        key_auths=[],
        address_auths=[],
        pq_key_auths=[[(KEY_TYPE_MLDSA_87, data2592), 1]],
    )
    hex_tuple = bytes(perm_from_tuple).hex()

assert_eq(hex_b58, hex_tuple, "base58 string and (type,data) form produce identical Permission bytes")
print("  hex: " + hex_b58)

print(f"\n=== Results: {passed} passed, {failed} failed ===")
sys.exit(1 if failed > 0 else 0)
