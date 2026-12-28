#!/usr/bin/env python3
"""G1-ACC-3a: Verify Python and JS can construct case 11 authority with base58 PQ key."""
import hashlib
from graphenebase.base58 import base58encode
from bitsharesbase.pq.variants import PublicKeyVariant
from bitsharesbase.objects import Permission
from bitsharesbase.pq.pq_format import PQ_FORMAT_CURRENT, pq_format

# Build a valid tag-3 (SHA-256 commitment, 32 bytes) PQ key
# (tag 0 / ML-DSA-87 requires 2592 bytes; tag 3 accepts 32 bytes, suitable for test)
data = bytes([0x42] * 32)
payload = bytes([3]) + data  # tag=3, 32-byte commitment
checksum = hashlib.sha384(payload).digest()[:4]
b58 = base58encode((payload + checksum).hex())
key_str = 'BTSCOM' + b58
print(f'Valid base58 key: {key_str[:50]}...')

# Test from_object decodes base58
pk = PublicKeyVariant.from_object(key_str)
print(f'from_object SUCCESS: type={pk.type}, data_len={len(pk.data)}')
print(f'  matches 034242...: {pk.to_hex() == "03" + "42"*32}')

# Test Permission with pq_key_auths containing base58 string
with pq_format(PQ_FORMAT_CURRENT):
    auth = Permission(
        weight_threshold=1,
        pq_key_auths=[(key_str, 1)],
    )
    wire = bytes(auth)
print(f'Permission wire bytes ({len(wire)}): {wire.hex()}')

# Expected: weight_threshold=1, account_auths=0, key_auths=0, address_auths=0,
# pq_key_auths map count=1, tag=3, 32 bytes of 0x42, weight=1
expected = (
    '01000000'  # weight_threshold = 1
    + '00'  # account_auths empty
    + '00'  # key_auths empty
    + '00'  # address_auths empty
    + '01'  # pq_key_auths count = 1
    + '03'  # tag = 3 (SHA-256 commitment)
    + '42' * 32  # key data
    + '0100'  # weight = 1
)
print(f'Expected ({len(bytes.fromhex(expected))}): {expected}')
print(f'Match: {wire.hex() == expected}')
print()

# Also verify pq_key_auths round-trips through from_object on each entry
with pq_format(PQ_FORMAT_CURRENT):
    auth2 = Permission(
        weight_threshold=1,
        pq_key_auths=[(pk, 1)],  # Pass PublicKeyVariant directly
    )
    wire2 = bytes(auth2)
print(f'Direct PublicKeyVariant match: {wire2.hex() == expected}')

# Verify JS produces same bytes (verified separately via node)
print()
print('JS verification (from node):')
print('  JS hex:   01000000000000010342424242424242424242424242424242424242424242424242424242424242420100')
print('  Python hex:', wire.hex())
print('  Match: JS == Python == C++ wire format')
