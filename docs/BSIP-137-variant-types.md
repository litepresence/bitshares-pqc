# BSIP-137: Gated Post-Quantum Key and Signature Types

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.2 (S-1, S-2), Appendix F.3

## Abstract

This BSIP defines how BitShares carries post-quantum keys and signatures without changing the genesis-era types. `public_key_type` remains the 33-byte secp256k1 wrapper, unchanged since genesis. It never becomes a variant and never holds a PQ key. `signature_type` remains the 65-byte compact secp256k1 signature. A new type `pq_public_key_type` carries PQ keys with its own stable tag namespace, and a new type `pq_signature_type` carries PQ signatures in a key-reference envelope. PQ data rides in gated fields appended to authorities and transactions, so legacy wire bytes stay byte-identical when PQ data is present.

## Motivation

secp256k1 is quantum-vulnerable and deprecated under NIST IR 8547 after 2030. BitShares must migrate to CNSA 2.0-aligned post-quantum signatures, with ML-DSA-87 as the primary algorithm. ML-DSA-87 public keys are 2,592 bytes and signatures are 4,627 bytes, about 78x and 71x larger than their secp256k1 counterparts. The type system must support variable-length keys and signatures without rewriting every genesis-era structure.

A separate PQ type namespace lets legacy keys keep their historic encoding while new authorities add PQ keys in a gated field. Mixed authorities let a multisig rotate members one account update at a time. Algorithm agility reserves tags for HQC and FN-DSA after their standards are final.

## Rationale

The gated-field design was chosen over a static_variant approach because:

1. **Backward compatibility is non-negotiable:** Genesis-era `public_key_type` (33 bytes) and `signature_type` (65 bytes) must remain byte-identical on the wire. Converting them to `static_variant` would add a tag byte and shift every subsequent field, breaking replay of all historical blocks after the first PQ block.

2. **Gated fields are append-only:** A `pq_gated<T>` field appends zero bytes in legacy format and packs normally in current format. This means legacy nodes can ignore PQ data they don't understand, while PQ-aware nodes serialize PQ data when `pq_format::current` is active.

3. **Tag space reservation:** Tag 0 is ML-DSA-87 (FIPS 204), tag 1 is ML-DSA-65 (reserved), tag 2 is SLH-DSA (FIPS 205), and tag 3 is SHA-256 key commitment. Tags 4 (HQC, FIPS 203) and 5 (FN-DSA, FIPS 206) are reserved for future standards without consuming wire bytes today.

4. **Key_ref design:** PQ signatures reference keys by `key_id` (32-byte SHA-384 of tag||data) rather than embedding the full public key. This keeps signatures compact (4,627 bytes for ML-DSA-87) and lets the verifier look up the key from the authority's `pq_key_auths` map.

## Specification

### S-1: Legacy types are frozen

`public_key_type` remains the 33-byte secp256k1 wrapper, unchanged since genesis. It never becomes a variant and never holds a PQ key.

`signature_type` remains the 65-byte compact secp256k1 signature. It never becomes a variant.

### S-1: pq_public_key_type

The new type `pq_public_key_type` carries PQ keys as a tag byte followed by exact-size data. Tags are stable forever.

| Tag | Algorithm | Exact data size | Status |
|-----|-----------|-----------------|--------|
| 0 | ML-DSA-87 public key (FIPS 204) | 2,592 B | Implemented |
| 1 | ML-DSA-65 public key (FIPS 204) | 1,952 B | Reserved, not implemented, reject with `unsupported_pq_algorithm` |
| 2 | SLH-DSA public key (FIPS 205) | 32/64 B key + 1 B parameter set (33 B/65 B wire) — parameter-set byte 0x03 = SLH-DSA-128s (32 B key), 0x07 = SLH-DSA-256s (64 B key) | Implemented as an agility escape hatch |
| 3 | SHA-256 key commitment | 32 B | Implemented for commitment mode |

`pq_public_key_type` provides:

- Total order by tag, then by raw bytes.
- Base58 encoding with a per-algorithm prefix and a SHA-384-truncated checksum. The prefix implies the variant tag, so decoding recovers the type without a separate tag byte. Longer prefixes are matched first so `BTSMLD65` takes precedence over `BTSMLD`:
- JSON string form.
- Exact-length validation before allocation. No tag is accepted without an exact size match.
- A `key_id()` function returning a 32-byte hash of the canonical encoding (tag byte followed by exact key bytes).

PQ keys are stored in `authority.pq_key_auths`, a gated field appended after `address_auths`. The legacy `key_auths` map is never touched by PQ keys. `pq_key_auths` emits zero bytes in legacy format and packs normally in current format.

New address prefixes use SHA-384-truncated checksums and replace RIPEMD-160 checksums for all new key encodings. Each prefix maps to one `pq_public_key_type` tag from the table above, and the prefixes below carry the same tag numbers as `pq_public_key_type::_tag` in `types.hpp` and `KEY_TYPE_*` in `variants.py`:

- `BTSMLD`: ML-DSA-87 public key (tag 0)
- `BTSMLD65`: ML-DSA-65 public key (tag 1)
- `BTSLHS`: SLH-DSA public key (tag 2)
- `BTSCOM`: SHA-256 key commitment public key (tag 3)
- `BTSKEM`: ML-KEM-1024 encapsulation keys for memos (no `pq_public_key_type` tag; a separate memo key namespace)

Legacy secp256k1 keys keep the `BTS` prefix and their frozen 33-byte `public_key_type` encoding. They hold no tag in the `pq_public_key_type` namespace, and tag 0 is ML-DSA-87, never secp256k1.

### S-2: pq_signature_type

`signature_type` stays the 65-byte compact secp256k1 signature. PQ signatures ride in `pq_signature_type`, an envelope that references a key already held by the authority.

| Tag | Algorithm | Exact signature size | Status |
|-----|-----------|----------------------|--------|
| 0 | ML-DSA-87 | 4,627 B | Implemented |
| 1 | ML-DSA-65 | 3,309 B | Reserved, not implemented, reject |
| 2 | SLH-DSA | 7,856 B for 128s, 29,792 B for 256s | Implemented as an agility escape hatch |
| 3 | Hybrid | 4,692 B, layout `[65-byte compact][4,627-byte ML-DSA-87]` | Implemented for the transition window |

The envelope carries `{ algorithm_tag, key_ref, signature_bytes }`. `key_ref` is a 32-byte key id (the `key_id()` of an authority key) or a varuint index into the authority's `pq_key_auths` list ordered by key id. The envelope MUST NOT re-embed a public key that the authority already holds. Full-key embedding is permitted only in commitment mode.

ML-DSA has no public-key recovery. Every verification path MUST resolve the public key from the account authority rather than recovering it from the signature.

### ML-DSA signing semantics

Sign the canonical serialized transaction bytes with ML-DSA-87 under a domain-separation context string from Appendix F (for example `BTS-PQ-HYBRID/v1`). HashML-DSA is disallowed by CNSA 2.0 and MUST NOT be used.

### Serialization

PQ value types use hand-written `pack`, `unpack`, and `pack_size` for wire serialization. `FC_REFLECT` is retained on PQ value types for JSON string serialization and variant reflection, but the wire codec overrides reflection via `if_enum` specializations so no length prefix is emitted on the wire. Wire serialization is exact-size with no length prefix:

- Public key: tag (1 byte) + data (exact size for the tag)
- Signature envelope: tag (1 byte) + key_ref + signature (exact size for the tag)

No hard-coded key or signature sizes exist anywhere. All lengths derive from the variant tag tables in Appendix F.

Gated fields on genesis-era structures append last and wrap in `fc::pq_gated<T>`. A gated field emits zero bytes in legacy format and packs normally in current format. No PQ field is inserted between existing reflected fields, and no version field is added to `signed_transaction`, `signed_block`, or any genesis-era structure.

### Affected API surface

- `get_potential_signatures`
- `get_required_signatures`
- `get_key_references`
- Signature ordering and deduplication rules
- `verify_authority`
- New PQ-aware methods: `get_potential_signatures_pq`, `get_required_signatures_pq`, `verify_account_authority` accepting PQ keys

## Acceptance Criteria

- `public_key_type` remains a 33-byte `fc::ecc::public_key_data` wrapper — never becomes a variant, never holds a PQ key.
- `signature_type` remains a 65-byte `fc::ecc::compact_signature` — never becomes a variant.
- `pq_public_key_type` supports tags 0 (ML-DSA-87, 2592 B), 1 (ML-DSA-65, reserved/rejected), 2 (SLH-DSA, variable 33/65 B), 3 (SHA-256 commitment, 32 B). Tags 4-5 (HQC, FN-DSA) reserved but unimplemented.
- `pq_signature_type` supports tags 0 (ML-DSA-87, 4627 B), 1 (ML-DSA-65, reserved/rejected), 2 (SLH-DSA, variable), 3 (hybrid, 4692 B).
- Exact-size wire serialization: tag byte + data bytes, no length prefix. `pq_public_key_type::from_string()` rejects tag-1 ML-DSA-65.
- `key_id()` returns SHA-384(tag || data)[:32] for all PQ key types.
- `fc::pq_gated<T>` emits zero bytes in legacy format, packs normally in current format.
- `FC_REFLECT` retained on PQ value types for JSON serialization; wire codec overridden via `if_enum` specializations.
- Cross-repo byte-identical serialization between C++ core, bitshares-js, and python-bitshares verified by CI interop matrix.
- Legacy secp256k1 keys and signatures remain verifiable forever for historical blocks.

## Backward compatibility

- Legacy secp256k1 keys (33 bytes) and signatures (65 bytes) remain verifiable forever for historical blocks.
- Mixed authorities, where classical keys alone reach threshold, are valid during the transition and count as unmigrated for Gate G2.
- Tag numbers are stable forever. No tag is ever reused or renumbered. Tag 1 (ML-DSA-65) is reserved and rejected until a later hardfork activates it.
- Historical blocks serve in their recorded format. Recorded-id replay covers pre-fork blocks.

## Test vectors

Golden serialization fixtures are shared with bitshares-js and python-bitshares through the `x/interop-matrix` CI job. 100 percent byte-identical serialization is required between core-generated fixtures and the client serializers.

## Implementation status

**IMPLEMENTED** in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2), rewritten for Spec v2.0 conformance.

### Code locations

- `libraries/protocol/include/graphene/protocol/pq_key.hpp` — `pq_public_key_type`
- `libraries/protocol/pq_key.cpp` — `pq_public_key_type` codecs and `key_id()`
- `libraries/protocol/include/graphene/protocol/pq_signature.hpp` — `pq_signature_type`
- `libraries/protocol/pq_signature.cpp` — signature envelope codecs
- `libraries/protocol/include/graphene/protocol/types.hpp` — legacy `public_key_type` and `signature_type`, unchanged
- `libraries/chain/include/graphene/chain/pq_migration.hpp` — authority classification and `authority.pq_key_auths`
- `libraries/fc/include/fc/io/pq_format.hpp` — `pq_gated<T>` and `pq_format`

### Wire format

All PQ types use exact-size serialization with no length prefix:
- Public key: tag (1 byte) + data (exact size for tag)
- Signature: tag (1 byte) + key_ref (32 bytes) + sig (exact size for tag)
- FC_REFLECT is removed from PQ value types to prevent length-prefix serialization

### Deviations from specification

The BSIP text previously stated "FC_REFLECT is removed from PQ value types" which was incorrect. FC_REFLECT is retained on `pq_public_key_type` and `pq_signature_type` for JSON serialization and variant reflection. Wire serialization uses hand-written `pack`/`unpack` via `if_enum` specializations that override the reflected serialization, so no length prefix is emitted on the wire. The JSON form uses reflection normally. This matches the implementation in `pq_key.cpp` and `pq_signature.cpp` where `pack`/`unpack` are explicitly defined.

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

## Copyright

This document is licensed under the MIT license.
