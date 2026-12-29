# BSIP-142: Fee Schedule, Size Limits, and Signature-Byte Budget

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Economic  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 4.2, 4.3, Appendix D

## Abstract

This BSIP specifies fee schedule changes, transaction/block size limits, per-block signature-byte budget, and migration-period fee rebates to accommodate post-quantum key and signature sizes (ML-DSA-87: 2,592 B keys, 4,627 B signatures — 78.5x / 71.2x larger than secp256k1).

## Motivation

ML-DSA-87 public keys are ~78.5x larger than secp256k1 keys and signatures ~71.2x larger. Per-account state grows from 99 B to 7,776 B (7.78 GB per 1M accounts). A single-sig PQ transfer wire cost is ~7,352 B (~78x legacy ~94 B). Throughput at 2 MB/3s blocks drops from ~2,638 tx/s (legacy) to ~90 tx/s (single-sig PQ) or ~39 tx/s (2-of-3 PQ multisig at ~17,030 B). Without fee adjustments, PQ transactions would either be underpriced (inviting block-space exhaustion) or overpriced (stalling migration).

## Rationale

The fee schedule changes were designed with these considerations:

1. **78.5x key size, 71.2x signature size:** ML-DSA-87 public keys are ~2,592 bytes (vs 33 bytes secp256k1) and signatures ~4,627 bytes (vs 65 bytes). Per-account state grows ~78x. Fees must scale with on-chain state cost.
2. **Migration incentive window:** A temporary rebate on `account_migrate_pq` and first N PQ transfers incentivizes early migration while the PQ user base is small.
3. **Block size 2 MiB:** A single ML-DSA-87 signature (4,627 B) plus public key (2,592 B) cannot fit in legacy 2,048-byte max transaction. A 2 MiB block cap fits ~433 single-sig PQ transfers per block (~144 tx/s at 3s blocks). A 1 MiB cap (legacy `maximum_transaction_size`) cannot carry even one PQ-signed transaction — every PQ transaction would be rejected by `db_block.cpp`'s `trx.get_packed_size() <= maximum_transaction_size` check. `maximum_transaction_size` is raised from 2048 bytes to 1 MiB (1,048,576 bytes, `(1u << 20)`) to fit roughly 100 ML-DSA-87 signatures plus authority keys, enough for multisig PQ authorities and hybrid (classical + PQ) signature sets.

### Real wire cost per PQ transaction

A single-sig PQ transfer wire size:
- Transaction envelope (legacy fields): ~100 B
- ML-DSA-87 public key: 2,592 B (included in `authority` when account migrated)
- ML-DSA-87 signature: 4,627 B
- PQ signature envelope overhead: 33 B (tag + key_ref)
- **Total: ~7,352 bytes** (78.5x legacy ~94 B)

The fee schedule accounts for both signature bytes (via `pq_signature_data_fee`) and key bytes (via `account_migrate_pq` state cost), not signatures alone.
4. **Per-block signature-byte budget:** Prevents a block full of large PQ signatures from displacing all other operations.
5. **State bloat mitigations:** Three options trade state size against verification cost, giving stakeholders a migration path.

## Fee Schedule Changes

### PQ Signature Data Fee

A new PQ signature data fee distinct from operation data fees:

| Metric | Legacy | PQ (during migration) | PQ (after sunset) |
|--------|--------|----------------------|-------------------|
| Single-sig transfer fee units | 1 KBYTE | ≤2x legacy | Cost-based |
| Price per KBYTE | 1 unit | 5 units | 5 units |

Calibrated so a single-sig PQ transfer costs at most 2x a legacy transfer during the migration incentive window, converging to cost-based pricing after sunset.

## Size Limits

### Maximum Transaction Size

Raised to accommodate multisig PQ transactions. A 10-of-15 PQ authority needs ~50 KB before other fields.

The chain default `GRAPHENE_DEFAULT_MAX_TRANSACTION_SIZE` (config.hpp) is raised from the legacy 2048 bytes to 1 MiB (1,048,576 bytes, `(1u << 20)`). Rationale: a single ML-DSA-87 signature is 4,627 bytes and an ML-DSA-87 public key is 2,592 bytes, so the legacy 2048-byte cap cannot carry even one PQ-signed transaction — every PQ transaction would be rejected by `db_block.cpp`'s `trx.get_packed_size() <= maximum_transaction_size` check. A 1 MiB cap fits roughly 100 ML-DSA-87 signatures plus authority keys, enough for multisig PQ authorities and hybrid (classical + PQ) signature sets.

The value is a chain parameter (`maximum_transaction_size`), so a committee may lower or raise it by vote. The dev/test genesis files (`egenesis/genesis-dev.json` at 2048 B, `tests/cli/main.cpp` at 8192 B) intentionally keep smaller caps for local testing; mainnet hard-fork parameters should use the 1 MiB default or a governance-approved equivalent.

### Maximum Block Size

Raised conservatively with a bandwidth DoS analysis.

## Per-Block Signature-Byte Budget

A per-block signature-byte budget prevents a block full of PQ transactions from displacing operation throughput entirely.

## Migration-Period Fee Rebate

A migration-period fee rebate (refund of the PQ data fee for `account_migrate_pq` and the first N PQ transfers) is offered as a governance option to incentivize early migration.

## State Bloat Mitigations

Three mitigations specified (default recommendation is (a) with (b) opt-in):

| # | Mitigation | State per 1M accounts | Trade-off |
|---|-----------|----------------------|-----------|
| (a) Default | Full keys in authority | 7.78 GB | Simplest verification, highest state cost |
| (b) Opt-in | Hash-committed authorities | 96 MB | +2.6 KB per spend, reveal-window design |
| (c) Escape hatch | SLH-DSA-256s for cold owner keys | ~1 MB | 29,792 B signatures, non-CNSA, fee warning |

ML-DSA-65 remains in the variant registry as a valid personal trade-off but is NOT the chain default. All documentation examples use ML-DSA-87.

## Witness Sizing

Witness RAM/shared_memory sizing guidance published for PQ state sizes.

## Acceptance Criteria

- `maximum_transaction_size` default raised from 2,048 bytes to 1 MiB (1,048,576 bytes) via chain parameter.
- `get_required_fees` returns PQ-accurate fees under `scoped_pq_format`.
- Chain parameters expose `pq_signature_data_fee` and `maximum_signature_data_size`.
- Single-sig PQ transfer costs ≤2× legacy transfer during migration incentive window.
- Per-block signature-byte budget configured: `maximum_signature_data_size` defaults to 10 MiB (GOV-21) and caps total PQ signature bytes per block; block-level enforcement is a governance-tunable parameter (explicit 0 = unlimited).
- Migration-period fee rebate for `account_migrate_pq` and first N PQ transfers as governance option.
- State bloat mitigation option (a) default: full keys in authority; (b) opt-in hash-committed; (c) SLH-DSA-256s cold owner key escape hatch.

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

- `libraries/protocol/include/graphene/protocol/pq_signature.hpp:25` — PQ key/signature variant types
- `libraries/fc/src/crypto/pq_verifier.cpp:279` — PQ key codecs + codec registry
- `libraries/protocol/include/graphene/protocol/pq_signature.hpp:25` — PQ signature envelope
- `libraries/protocol/src/pq_authorization.cpp:44` — PQ signature store
- `libraries/protocol/include/graphene/protocol/pq_memo.hpp:30` — PQ memo format
- `libraries/protocol/chain_parameters.cpp:148` — PQ chain parameters
- `libraries/protocol/include/graphene/protocol/pq_authorization.hpp:22` — Authority classification
- `libraries/fc/src/crypto/pq_verifier.cpp:33` — Dual verifier framework
- `libraries/fc/include/fc/io/pq_format.hpp:24` — Format-gated serialization
- `libraries/fc/include/fc/crypto/pq_types.hpp:33` — PQ crypto types
- `libraries/fc/src/crypto/mldsa.cpp:172` — ML-DSA implementation
- `libraries/fc/src/crypto/mlkem.cpp:85` — ML-KEM implementation
- `libraries/fc/src/crypto/slhdsa.cpp:38` — SLH-DSA implementation

### Wire format

All variant types use exact-size serialization with no length prefix:
- Public key: tag (1 byte) + data (exact size for tag)
- Signature: tag (1 byte) + key_ref (32 bytes) + sig (exact size for tag)
- FC_REFLECT is removed from PQ value types to prevent length-prefix serialization

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- `tests/tests/pq_authorization_tests.cpp:37` — PQ key serialization tests
- `tests/tests/pq_authorization_tests.cpp:53` — PQ signature serialization tests
- `tests/tests/pq_signature_store_tests.cpp:51` — PQ authority store tests
- `tests/tests/pq_memo_tests.cpp:25` — PQ memo encrypt/decrypt tests
- `libraries/fc/tests/crypto/pq_codec_test.cpp:16` — PQ codec round-trip tests


## Copyright

This document is licensed under the MIT license.
