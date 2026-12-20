# BSIP-138: PQ Key Derivation from Brainkeys

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Informational  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.3, Appendix D

## Abstract

This BSIP specifies deterministic post-quantum key derivation from the existing 16-word brainkey via HKDF-SHA-384. Users keep their existing backup phrase — wallets derive PQ keys, not re-back-up. This is the single most important UX decision in the BTS-PQ-1 migration.

## Motivation

Most migration campaigns fail because users lose keys during migration. By deriving PQ keys from the existing brainkey, any user who can restore their wallet today can migrate tomorrow without creating a new backup. FIPS 204 key generation is deterministic from a 32-byte seed; FIPS 203 from a 64-byte seed — both can be derived from the brainkey via HKDF-SHA-384.

## Rationale

The brainkey-derived PQ key design was chosen over alternatives because:

1. **No new backup phrase:** Users keep their existing 16-word brainkey. Deriving PQ keys deterministically from it means no new backup is required — the single biggest migration barrier is eliminated.
2. **HKDF-SHA-384 is CNSA 2.0 aligned:** Provides 192-bit security, appropriate for CNSA 2.0 post-quantum migration.
3. **Role separation:** Deriving separate seeds for owner, active, and memo roles prevents cross-role key reuse. A compromised memo key cannot be used for owner or active operations.
4. **Chain binding:** Using chain_id as salt prevents cross-chain key reuse. Keys derived on BitShares mainnet cannot be used on a testnet or fork.
5. **Deterministic:** Same inputs always produce identical keys, enabling offline key generation and cross-repo verification.
6. **No extra_entropy by default:** The independent entropy path exists for high-value accounts but is optional. This balances usability (no new entropy to manage) with security (independent entropy available when needed).

## Specification

### Normative Pseudocode (all repos implement identically)

```
role_info = 'BTS-PQ-v1' || varuint(account_index) || role
# role: 'owner' | 'active' | 'memo'

mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=32)
mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed)  # deterministic (FIPS 204)

mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=64)
(ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed)  # dk only for memo keys
```

### Parameters

| Parameter | Value | Purpose |
|-----------|-------|---------|
| KDF | HKDF-SHA-384 | Key derivation function |
| Salt | chain_id | Binds keys to specific BitShares chain |
| Info prefix | `BTS-PQ-v1` | Domain separation |
| account_index | varuint | Multiple accounts per brainkey |
| Role | `owner` \| `active` \| `memo` | Role separation |
| ML-DSA seed length | L=32 | FIPS 204 requirement |
| ML-KEM seed length | L=64 | FIPS 203 requirement |

### Key Properties

1. **Deterministic:** Same brainkey + chain_id + account_index + role always yields identical keys
2. **Role-separated:** owner, active, and memo derive distinct keys — no role shares a seed
3. **Chain-bound:** chain_id as salt prevents cross-chain key reuse
4. **No re-backup:** Users keep existing 16-word brainkey — no new backup phrase required
5. **Cross-repo identical:** Core C++, bitshares-js, python-bitshares, and BouncyCastle reference produce identical derived keys from identical inputs (verified by x/interop-matrix CI job)

### Test Vectors

Golden vectors are specified in BSIP-138 and shared across all four implementations via build/fixtures/. The x/interop-matrix CI job verifies identical derived keys across core/JS/Python/reference.

## Acceptance Criteria

- `derive_pq_keys_from_brainkey(brainkey, chain_id, account_index, role)` produces identical ML-DSA-87 (32-byte seed) and ML-KEM-1024 (64-byte seed) outputs across C++ core, bitshares-js, python-bitshares, and BouncyCastle reference implementations from identical inputs.
- Same brainkey + chain_id + account_index + role always yields identical PQ keys (deterministic derivation).
- Different roles (owner, active, memo) derive different keys from the same brainkey.
- Same brainkey + chain_id + account_index but different role produces different keys.
- Chain separation: same brainkey on different chains (different chain_id) derives different keys.
- Brainkey with 16 words and account_index=0, role=owner produces the published golden vectors in build/fixtures/.
- `extra_entropy` parameter, when supplied, changes the derived keys (independent entropy path).
- All four repos pass cross-repo KDF vector verification via the x/interop-matrix CI job.

## Backward Compatibility

- Users keep their existing 16-word brainkey — no migration of backup phrase needed
- Legacy secp256k1 keys derived from the same brainkey continue to work during transition
- PQ keys are derived in addition to, not replacing, legacy keys until migration

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

-  - PQ key/signature variant types
-  - PQ key codecs
-  - PQ signature envelope
-  - PQ signature store
-  - PQ memo format
-  - PQ chain parameters
-  - Authority classification
-  - Dual verifier framework
-  - Format-gated serialization
-  - PQ crypto types
-  - ML-DSA implementation
-  - ML-KEM implementation
-  - SLH-DSA implementation

### Wire format

All variant types use exact-size serialization with no length prefix:
- Public key: tag (1 byte) + data (exact size for tag)
- Signature: tag (1 byte) + key_ref (32 bytes) + sig (exact size for tag)
- FC_REFLECT is removed from PQ value types to prevent length-prefix serialization

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

-  - PQ key serialization tests
-  - PQ signature serialization tests
-  - PQ authority store tests
-  - PQ memo encrypt/decrypt tests
-  - PQ codec round-trip tests


## Copyright

This document is licensed under the MIT license.
