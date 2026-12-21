# BSIP-147: Canonical PQ Encoding Rules and Hybrid No-Downgrade Rule

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.1, 4.2  
**Acceptance Gate:** AX-R2, AX-R3  

## Abstract

This BSIP specifies the canonical encoding rules for all post-quantum types and the hybrid no-downgrade rule: a PQ signature or key MUST never be accepted in legacy format, and a legacy signature or key MUST never be accepted when the PQ format is active for that authority.

## Motivation

Variable-length encodings, ambiguous tag placement, and silent downgrades are the primary sources of consensus bugs in protocol upgrades. By mandating exact-size canonical encodings and an explicit no-downgrade rule, we eliminate these bug classes by construction.

## Rationale

The canonical encoding design follows these principles:

1. **Exact-size, no length prefix:** Variable-length encodings with length prefixes create ambiguity — a corrupt length field can cause the decoder to read into the next field. Fixed sizes with explicit tags eliminate this class of bug.
2. **Legacy types never become variants:** Converting `public_key_type` (33 bytes) to `static_variant` would add a tag byte and shift every subsequent field, breaking wire compatibility with all genesis-era blocks.
3. **No-downgrade rule:** Once an authority has migrated to PQ keys, legacy signatures from that authority are rejected. This prevents downgrade attacks where an attacker strips PQ signatures from a transaction, leaving only classical signatures that the chain might still accept.
4. **Tag space reservation:** Tag 1 (ML-DSA-65) reserved but rejected; tags 4-5 (HQC, FN-DSA) reserved for future standards.

## Specification

### Canonical Encoding Rules

Every PQ type has a fixed wire size with **no length prefix**:

| Type | Tag | Exact Wire Size |
|------|-----|-----------------|
| `mldsa87_public_key` | 0 | 2,592 B |
| `mldsa65_public_key` | 1 | 1,952 B (reserved, reject) |
| `slhdsa_public_key` | 2 | 32/64 B key + 1 B parameter set (33 B/65 B wire) — parameter-set byte selects |
| `sha256_key_commitment` | 3 | 32 B |
| `mldsa87_signature` | 0 | 4,627 B |
| `mldsa65_signature` | 1 | 3,309 B (reserved, reject) |
| `slhdsa_signature` | 2 | 7,856 B (128s, pset 0x03) or 29,792 B (256s, pset 0x07) — parameter-set byte selects |
| `hybrid_signature` | 3 | 4,692 B (65 B compact + 4,627 B ML-DSA-87) |
| `mlkem_encapsulation_key` | — | 1,568 B |
| `mlkem_ciphertext` | — | 1,568 B |
| `mlkem_decapsulation_key` | — | 3,168 B |

**Encoding format:** `[tag_byte][exact_data_bytes]` — no varint length, no padding.

**Decoding:** `unpack` asserts `stream.remaining() >= expected_size` before reading. Rejects truncated or overlong input.

### Legacy Type Preservation

| Type | Wire Size | Never |
|------|-----------|-------|
| `public_key_type` (secp256k1) | 33 B | Becomes variant, grows by tag |
| `signature_type` (compact secp256k1) | 65 B | Becomes variant, grows by tag |

The legacy types are **not** converted to variants. They remain fixed-size wrappers. PQ keys/signatures use new types (`pq_public_key_type`, `pq_signature_type`).

### Hybrid No-Downgrade Rule

When an authority contains PQ keys (`pq_key_auths` non-empty) and the `pq_serialization_active` latch is set:

1. **Legacy signatures from that authority are rejected** — the signer must use a PQ or hybrid signature
2. **Hybrid signatures are required to have both legs valid** — a hybrid envelope with invalid PQ leg is rejected, even if classical leg is valid
3. **PQ signatures cannot satisfy classical key slots** — and vice versa

This rule is enforced in `authority_checker` and `pq_signature_store::verify()`.

### Format Gating

The `fc::pq_gated<T>` wrapper enforces format isolation:

- **Legacy format** (`pq_format::legacy`): gated fields emit **zero bytes**, `pack_size == 0`
- **Current format** (`pq_format::current`): gated fields emit normal encoding

A structure with gated fields packs identically in legacy format whether the gated field is populated or not.

### Error Codes

| Code | Condition |
|------|-----------|
| `unsupported_pq_algorithm` | Reserved tag (1 = ML-DSA-65) or tag with no compiled backend |
| `pq_signature_size_mismatch` | Declared tag and byte length disagree |
| `pq_signature_count_exceeded` | More envelopes than `maximum_signature_count` |
| `pq_signature_budget_exceeded` | Total signature bytes > `maximum_signature_data_size` |
| `pq_duplicate_key_reference` | Two envelopes name the same key_id |
| `pq_serialization_latch` | Committee update tries to clear `pq_serialization_active` |

## Backward Compatibility

- Legacy transactions with legacy signatures continue to work pre-activation
- Pre-activation blocks serve in legacy format (zero PQ bytes)
- Post-activation, authorities without PQ keys still accept legacy signatures
- The no-downgrade rule only applies to authorities that have migrated to PQ

## Acceptance Criteria

AX-R2, AX-R3 pass when:
1. Every PQ type round-trips with exact size (no length prefix)
2. Legacy authority with PQ keys present packs identically to without in legacy format
3. Hybrid signature with invalid PQ leg rejected
4. Legacy signature from PQ authority rejected after latch
5. Reserved tag 1 rejected with `unsupported_pq_algorithm`

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7).

### Implementation status: IMPLEMENTED

### Code locations

- `fc/io/pq_codec.hpp` — exact-size canonical pack/unpack/pack_size for all PQ types
- `fc/io/pq_format.hpp` — thread-local `pq_format` and `pq_gated<T>` serialization gate
- `signed_block_header` / `signed_transaction` / `authority` — gated PQ fields appended last in reflection

## Copyright

This document is licensed under the MIT license.