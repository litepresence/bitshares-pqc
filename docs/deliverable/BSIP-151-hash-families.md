# BSIP-151: Hash-Family Separation and New-Era Identifier Floor

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.9, 4.15  
**Acceptance Gate:** AX-R22  

## Abstract

This BSIP mandates hash-family separation for all post-quantum commitments: if a PQ scheme uses SHA-2 internally, its commitments use SHA-3, and vice versa. It also establishes a 256-bit identifier floor for all new-era identifiers, while preserving legacy consensus identifiers at their historical widths.

## Motivation

A commitment that rests on one hash family is broken by one cryptanalytic advance. If ML-DSA-87 (SHA-2 based) is paired with SHA-256 commitments, a SHA-2 break collapses both. Separating the hash families ensures a break in one family leaves the other intact.

Legacy consensus identifiers (block ID, transaction ID, account ID, object ID) use 160-bit RIPEMD-160. Changing them breaks replay and every stored reference. The new-era identifiers created by this program must be at least 256 bits.

## Rationale

The hash-family separation design follows these principles:

1. **Single hash break doesn't collapse everything:** If ML-DSA-87 uses SHA-2 internally and its commitments also use SHA-2, a SHA-2 break collapses both. Pairing SHA-2 with SHA-3 commitments ensures one break leaves the other intact.
2. **SHA-3256 for commitments:** FIPS 205 SHA3-256 provides a fundamentally different construction from SHA-256 (Keccak vs Merkle-Damgård), making a break in one unlikely to affect the other.
3. **256-bit floor for new identifiers:** New-era identifiers created by this program are at least 256 bits, providing adequate collision resistance even under quantum attacks (Grover's algorithm halves the security level).
4. **Legacy identifiers preserved:** Block ID, transaction ID, account ID, object ID remain at 160 bits (RIPEMD-160) for replay compatibility — changing them would break all historical references.

## Specification

### Hash-Family Separation Rule

For every PQ commitment or pairing in consensus code:

| PQ Scheme | Internal Hash Family | Commitment Hash Family |
|-----------|---------------------|------------------------|
| ML-DSA-87 | SHA-2 (FIPS 204) | SHA-3 (SHA3-256) |
| SLH-DSA (SHA-2 params) | SHA-2 | SHA-3 |
| SLH-DSA (SHA-3 params) | SHA-3 | SHA-2 |
| ML-KEM-1024 | SHA-3 (FIPS 203) | SHA-2 (SHA-256) |
| Hybrid combiner | SHA-3 (HKDF-SHA-384) | SHA-2 (commitment) |

**Implementation:** `fc/crypto/hash_family.hpp` defines:
```cpp
enum class hash_family { sha2, sha3 };

std::vector<char> commitment_hash(const std::vector<char>& data,
                                   hash_family family,
                                   hash_family other);
```

The function returns both digests (domain-separated and concatenated): `SHA-256(domain || data) || SHA3-256(domain || data)`.

### Legacy Hash Audit

`tooling/audit_consensus_hashes.py` scans `libraries/chain`, `libraries/protocol`, `libraries/fc/src/crypto` for:
- `sha1`, `sha224`, `ripemd160` call sites

Each call site must be either:
1. **Allowed** — listed in the allow list with justification (block ID, checksum, legacy compatibility)
2. **Fixed** — migrated to SHA-256 or SHA3-256

The audit script fails on any unlisted call site.

### New-Era Identifier Floor

All identifiers **introduced by this program** are at least 256 bits:

| Identifier | Size | Hash Family |
|------------|------|-------------|
| PQ key ID (`key_id()`) | 256 bits | SHA-384(tag\|data)[:32] |
| Memo envelope ID | 256 bits | SHA-256 |
| State anchor root | 256 bits | SHA-256 |
| Recovery commitment | 256 bits | Dual (SHA-256 + SHA3-256) |
| Scheme tag | 8 bits | N/A (explicit tag byte) |
| PQ format fingerprint | 256 bits | SHA-256 |

**Legacy consensus identifiers** (unchanged, for replay compatibility):
- Block ID: 160 bits (RIPEMD-160)
- Transaction ID: 160 bits (RIPEMD-160)
- Account ID: 32 bits (object_id_type)
- Object ID: 32 bits (object_id_type)

The residual 80-bit collision bound on legacy identifiers is recorded in the security target (BSIP-149) and this BSIP. RIPEMD-160 MUST NOT be the sole reference for a new identifier.

### Commitment Construction

Every PQ commitment uses `commitment_hash(data, scheme_family, other_family)`:

```cpp
// ML-DSA-87 key commitment (uses SHA-3)
commitment_hash(key_bytes, hash_family::sha2, hash_family::sha3)

// Recovery commitment (uses both)
commitment_hash(recovery_data, hash_family::sha2, hash_family::sha3)
```

The output is both digests concatenated. Verification checks both.

## Backward Compatibility

- Legacy identifiers unchanged — replay works
- New identifiers are new fields, not replacements
- Hash-family separation only applies to new commitments

## Acceptance Criteria

AX-R22 passes when:
1. `recovery_commitment_uses_two_families`: changing SHA-2 digest changes commitment; changing SHA-3 digest changes commitment
2. `slhdsa_sha2_pairing_uses_sha3_commitments`: SLH-DSA with SHA-2 params uses SHA-3 commitments
3. `audit_consensus_hashes.py` passes: every sha1/sha224/ripemd160 call site is in allow list with justification
3. No consensus path reachable with SHA-1 as sole hash

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Task 3.6: Hash-Family Separation).

### Implementation status: IMPLEMENTED

### Code locations

- `fc/crypto/hash_family.hpp` — `hash_family` enum {sha2, sha3} and `commitment_hash()` returning dual digests
- `tooling/audit_consensus_hashes.py` — call-site audit for sha1/sha224/ripemd160 with allow list
- HTLC weak-hash rejection — sha1/ripemd160/hash160 rejected after `HARDFORK_BTS_PQ_1_TIME`

## Copyright

This document is licensed under the MIT license.