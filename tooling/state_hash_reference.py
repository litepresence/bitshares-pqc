#!/usr/bin/env python3
"""
state_hash_reference.py - Independent Python reference implementation of the
BSIP-145 canonical state hash for cross-language verification.

It implements the identical algorithm as the object side of
database::compute_state_hash() in bitshares-core:

  1. Take the exact object set in protocol space (1.x.x) and implementation
     space (2.x.x). For each object, `packed_bytes` is the full object
     reflection under pq_format::current (what graphene::db::object::pack_state
     writes), not the id-only view.
  2. Drop the BSIP-145 exclusion table entries.
  3. Sort the remainder by (space_id, type_id, object_id). The C++ producer
     walks the indexes in exactly this order.
  4. SHA-256 over each packed object, concatenated, then over the 32-byte
     chain id as the domain separator.

Usage:
  state_hash_reference.py [--chain-id HEX] [dump.json]
  state_hash_reference.py --selftest

The dump is JSON: either {"chain_id": "...", "objects": [...]} or a bare list
of objects with --chain-id on the command line. Each object is:
  {"space_id": 1, "type_id": 2, "object_id": 5, "packed_bytes": "<hex>"}

The pinned --selftest vector is mirrored by the C++ test
tests/tests/state_hash_tests.cpp (two_serializers_agree_on_fixed_object_dump).
Both pins must be regenerated together if the algorithm ever changes.
"""

import argparse
import hashlib
import json
import sys
from typing import Any, Dict, List, Sequence, Tuple, Union

# BSIP-145 exclusion table: objects that are node-local or transient and must
# not influence the state anchor. Mirrors the C++ exclusion predicate.
EXCLUDED_TYPES = frozenset({
    (1, 11),  # operation_history
    (2, 7),   # transaction_history
    (2, 8),   # block_summary
    (2, 9),   # account_history
})

ObjectKey = Tuple[int, int, int]


def _as_bytes(value: Union[bytes, bytearray, str]) -> bytes:
    """Accept raw bytes or a hex string (JSON has no byte type)."""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value)
    if isinstance(value, str):
        return bytes.fromhex(value)
    raise TypeError(f"expected bytes or hex string, got {type(value).__name__}")


def _object_key(obj: Dict[str, Any]) -> ObjectKey:
    try:
        space_id = int(obj['space_id'])
        type_id = int(obj['type_id'])
        object_id = int(obj['object_id'])
    except KeyError as exc:
        raise ValueError(f"object entry missing field {exc}") from exc
    if not 0 <= space_id <= 0xFF:
        raise ValueError(f"space_id out of range: {space_id}")
    if not 0 <= type_id <= 0xFF:
        raise ValueError(f"type_id out of range: {type_id}")
    if object_id < 0:
        raise ValueError(f"object_id out of range: {object_id}")
    return space_id, type_id, object_id


def canonical_objects(exported_objects: Sequence[Dict[str, Any]]) -> List[Tuple[ObjectKey, bytes]]:
    """Filter the exclusion table, then sort by (space, type, object id)."""
    keyed: List[Tuple[ObjectKey, bytes]] = []
    for obj in exported_objects:
        key = _object_key(obj)
        if (key[0], key[1]) in EXCLUDED_TYPES:
            continue
        keyed.append((key, _as_bytes(obj['packed_bytes'])))
    keyed.sort(key=lambda item: item[0])
    for previous, current in zip(keyed, keyed[1:]):
        if previous[0] == current[0]:
            raise ValueError(f"duplicate object id in dump: {current[0]}")
    return keyed


def compute_state_hash(chain_id: Union[bytes, str],
                       exported_objects: Sequence[Dict[str, Any]]) -> bytes:
    """Return the 32-byte BSIP-145 state hash for a chain id and object dump."""
    chain_id_bytes = _as_bytes(chain_id)
    if len(chain_id_bytes) != 32:
        raise ValueError(f"chain id must be 32 bytes, got {len(chain_id_bytes)}")

    digest = hashlib.sha256()
    for _key, packed_bytes in canonical_objects(exported_objects):
        digest.update(packed_bytes)
    # Domain separator, hashed last, exactly like fc::raw::pack(h, chain_id).
    digest.update(chain_id_bytes)
    return digest.digest()


# Fixed cross-language vector. The C++ test pins the same dump and the same
# expected digest; the object order in the list is deliberately unsorted to
# prove that canonical ordering is imposed by the algorithm, not the input.
SELFTEST_CHAIN_ID = "4018d7844c78f6a6c41c6a552b898022310fc5dec06da467ee7905a8dad512c8"
SELFTEST_OBJECTS = [
    {"space_id": 2, "type_id": 1, "object_id": 1, "packed_bytes": "deadbeef"},
    {"space_id": 1, "type_id": 2, "object_id": 5, "packed_bytes": "0102030405060708"},
    {"space_id": 1, "type_id": 11, "object_id": 7, "packed_bytes": "aa"},          # excluded
    {"space_id": 1, "type_id": 3, "object_id": 3, "packed_bytes": "0a0b0c0d0e0f"},
    {"space_id": 2, "type_id": 8, "object_id": 99, "packed_bytes": "cafebabe"},    # excluded
]
SELFTEST_EXPECTED = "3ee6863cde857e4a92191e680a5dd6687d14bf71279a41a6cc132f932a2d80ec"


def selftest() -> int:
    """Check the pinned cross-language vector; nonzero exit on drift."""
    actual = compute_state_hash(SELFTEST_CHAIN_ID, SELFTEST_OBJECTS).hex()
    if actual != SELFTEST_EXPECTED:
        print(f"selftest FAILED: expected {SELFTEST_EXPECTED}, got {actual}", file=sys.stderr)
        return 1
    print(f"selftest OK: {actual}")
    return 0


def load_dump(path: str) -> Tuple[Union[bytes, str], Sequence[Dict[str, Any]]]:
    with open(path, 'r', encoding='utf-8') as handle:
        dump = json.load(handle)
    if isinstance(dump, dict):
        if 'chain_id' not in dump or 'objects' not in dump:
            raise ValueError("dump object must have 'chain_id' and 'objects'")
        return dump['chain_id'], dump['objects']
    if isinstance(dump, list):
        return "", dump  # chain id must come from --chain-id
    raise ValueError("dump must be a JSON object or list")


def main(argv: Sequence[str] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1].strip())
    parser.add_argument('dump', nargs='?', help='JSON object dump (default: built-in demo)')
    parser.add_argument('--chain-id', help='32-byte chain id as hex (overrides the dump)')
    parser.add_argument('--selftest', action='store_true',
                        help='check the pinned cross-language vector and exit')
    args = parser.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.dump:
        chain_id, objects = load_dump(args.dump)
        if args.chain_id:
            chain_id = args.chain_id
        if not chain_id:
            parser.error("chain id missing: pass --chain-id or include it in the dump")
        print(compute_state_hash(chain_id, objects).hex())
        return 0

    # Demo with the fixed cross-language vector.
    print(f"State hash: {compute_state_hash(SELFTEST_CHAIN_ID, SELFTEST_OBJECTS).hex()}")
    print("Excluded object types (operation_history, block_summary) were skipped.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
