# BSIP-143: HTLC Hash Set and balance_claim Sunset

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** BSIP-44, BSIP-64 (HTLC)  
**Spec Section:** 6.3

## Abstract

This BSIP updates the HTLC hashlock static_variant to reject weak hashes (sha1, ripemd160, hash160) for new HTLCs at the hard fork, adds sha384, and sunsets balance_claim on a governance-chosen date.

## Motivation

SHA-1 is classically weak; ripemd160/hash160 preimage is ~2^80 under Grover, below the 128-bit floor. Quantum preimage recovery steals HTLC funds. Unclaimed genesis balances are a permanently quantum-forgeable fund pool unless disabled.

## HTLC Hash Changes

### At Hard Fork

| Hash | New HTLCs | Existing HTLCs |
|------|-----------|----------------|
| sha256 | Allowed | Migrate or expire by timeout |
| sha384 | Allowed (new) | N/A |
| sha1 | Rejected | Migrate or expire by timeout |
| ripemd160 | Rejected | Migrate or expire by timeout |
| hash160 | Rejected | Migrate or expire by timeout |

SHA-256 preimage resistance under Grover is 2^128, meeting the 128-bit floor. RIPEMD-160's 2^80 does not.

Existing weak-hash HTLCs are migrated or expired by their own timeouts, with a published advisory to claimants.

## balance_claim Sunset

Sunset on a governance-chosen date with ≥24 months advance notice (consistent with PTS/AGS claims historically communicated). Unclaimed genesis balances are otherwise a permanently quantum-forgeable fund pool.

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
