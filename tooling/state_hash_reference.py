#!/usr/bin/env python3
"""
state_hash_reference.py — Independent Python reference implementation
of compute_state_hash for cross-language verification (WP-X3 interop).

This implements the exact same canonical state hash algorithm as
database::compute_state_hash() in bitshares-core (libraries/chain/db_block.cpp):

  BSIP-145: Iterate over protocol space (1) then implementation
  space (2). Within each space, iterate by type_id, then by object ID.
  Pack each object under pq_format::current.
  Excluded objects:
    1.11 operation_history
    2.7  transaction_history
    2.8  block_summary
    2.9  account_history
  Hash chain ID as domain separator at the end.

The Python reference takes exported objects (as would be produced by
exporting each object's packed bytes from C++) and hashes them in the
same order and format as the C++ implementation.
"""

import hashlib
from typing import List, Dict, Any


def sha256(data: bytes) -> bytes:
    """SHA-256 hash."""
    return hashlib.sha256(data).digest()


# Excluded object types per BSIP-145 exclusion table.
EXCLUDED_TYPES = frozenset({
    (1, 11),  # operation_history
    (2, 7),   # transaction_history
    (2, 8),   # block_summary
    (2, 9),   # account_history
})


def compute_state_hash(chain_id: bytes,
                       exported_objects: List[Dict[str, Any]]) -> bytes:
    """
    Compute canonical state hash matching C++ database::compute_state_hash().

    Args:
        chain_id: 32-byte chain ID (domain separator, hashed last).
        exported_objects: List of dicts, each with:
            - space_id: uint8, object space (1=protocol, 2=implementation)
            - type_id:  uint8, object type within space
            - object_id: uint64, object instance ID
            - packed_bytes: bytes, object serialized under pq_format::current
                            (exact-size, no length prefix for PQ types)

    Returns:
        32-byte state hash digest.

    Algorithm:
      1. Filter out excluded object types.
      2. Sort remaining objects by (space_id, type_id, object_id).
      3. Hash each object's packed_bytes in order.
      4. Hash chain_id as domain separator at the end.
    """
    h = hashlib.sha256()

    # 1-2. Filter excluded types, sort by (space_id, type_id, object_id).
    valid_objects = [
        obj for obj in exported_objects
        if (obj['space_id'], obj['type_id']) not in EXCLUDED_TYPES
    ]
    valid_objects.sort(key=lambda obj: (
        obj['space_id'],
        obj['type_id'],
        obj['object_id'],
    ))

    # 3. Hash each object's packed bytes in canonical order.
    for obj in valid_objects:
        h.update(obj['packed_bytes'])

    # 4. Hash chain ID as domain separator at the end (matches C++
    // fc::raw::pack( h, get_chain_id() )).
    h.update(chain_id)

    return h.digest()


def main():
    """Demo with test vectors."""
    # Example test vector (would be populated from actual chain data export).
    test_chain_id = bytes.fromhex(
        "4018d7844c78f6a6c41c6a552b898022310fc5dec06da467ee7905a8dad512c8"
    )

    # Sample exported objects: two protocol-space objects and one impl-space.
    exported_objects = [
        {
            'space_id': 1,
            'type_id': 1,   # account object
            'object_id': 5,
            'packed_bytes': bytes.fromhex("0102030405060708"),
        },
        {
            'space_id': 1,
            'type_id': 2,   # asset object
            'object_id': 3,
            'packed_bytes': bytes.fromhex("0a0b0c0d0e0f"),
        },
        {
            'space_id': 2,
            'type_id': 1,   # implementation object
            'object_id': 1,
            'packed_bytes': bytes.fromhex("deadbeef"),
        },
        # Excluded type (should be skipped):
        {
            'space_id': 2,
            'type_id': 8,   # block_summary (excluded)
            'object_id': 99,
            'packed_bytes': bytes.fromhex("cafebabe"),
        },
    ]

    state_hash = compute_state_hash(test_chain_id, exported_objects)

    print(f"State hash: {state_hash.hex()}")
    print(f"Excluded object (block_summary) was skipped.")
    return state_hash


if __name__ == '__main__':
    main()
