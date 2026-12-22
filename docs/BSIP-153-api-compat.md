# BSIP-153: API Compatibility and PQ-Aware Discovery

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Interface  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.13, 4.14  
**Acceptance Gate:** AX-R13, AX-RD  

## Abstract

This BSIP specifies the API compatibility requirements for the BTS-PQ-1 hard fork. Every pre-existing RPC and wallet method signature is preserved. New PQ-aware discovery methods are added as `_pq` variants. Fee quotes must match what the chain charges. Third-party clients can discover required PQ keys before signing.

## Motivation

A hard fork that breaks client APIs causes ecosystem fragmentation. Exchanges, custodians, and wallet providers cannot upgrade instantly. By preserving all published method signatures and adding `_pq` variants for new functionality, we ensure backward compatibility while enabling PQ features.

## Rationale

The API compatibility design follows these principles:

1. **No breaking changes:** Every pre-existing RPC and wallet method signature is preserved — no removed methods, renamed arguments, changed argument counts, or changed return types. Third-party clients continue to work unchanged.
2. **Additive PQ methods:** New PQ functionality is added as `_pq` variant methods, not as modifications to existing methods. Existing code continues to work without modification.
3. **Fee quote accuracy:** `get_required_fees` computes fees under the format the chain will use for the next block, ensuring quoted fees match charged fees.
4. **Third-party discovery:** Clients that don't hold private keys can discover required PQ keys, enabling air-gapped signing workflows.

## Specification

### Arity Preservation (Hard Rule)

**No published method is ever removed, renamed, or has its argument count changed.**

The `tooling/check_api_arity.py` script diffs every reflected method in `database_api`, `wallet_api`, and `network_broadcast_api` against `docs/api-baseline.json` (generated from the pre-PQ commit `28b4bd51`). It fails on:
- Removed method
- Renamed argument
- Changed argument count
- Changed return type (for reflected methods)

### New PQ Discovery Methods

All new methods are added as `_pq` variants:

| Existing Method | PQ Variant | Purpose |
|-----------------|------------|---------|
| `get_required_signatures(trx, available_keys)` | `get_required_signatures_pq(available_keys)` | Returns `{classical: [...], pq: [...]}` |
| `get_potential_signatures(trx)` | `get_potential_signatures_pq(trx)` | Returns `{pubkeys: [...], addys: [...]}` |
| `verify_account_authority(account, trx, sigs)` | `verify_account_authority_pq(account_name_or_id, signers)` | Verifies PQ signatures against authority |
| `create_witness(owner, block_signing_key)` | `create_witness_pq(witness, witnessAccount, options)` | Creates witness with PQ key |
| `update_witness(witness, new_signing_key)` | `update_witness_pq(witness, witnessAccount, options)` | Updates witness PQ key |

### Fee Quoting Accuracy

`database_api::get_required_fees(operations, fee_asset)` **must** compute the serialized size under the format the chain will use for the next block:

```cpp
fc::raw::pq_format next_format = db.serialization_format_for_block(db.head_block_num() + 1);
fc::raw::scoped_pq_format guard(next_format);
// serialize operations and compute fee
```

This ensures the fee quoted by the API equals the fee the chain charges. The test `quoted_fee_matches_the_fee_the_chain_charges` validates this.

### Broadcast Callback Format-Keyed ID

`network_broadcast_api::broadcast_transaction_with_callback(callback, trx)` registers the callback under the transaction ID computed with the format the chain will use (same `next_format` as above). This ensures the callback fires with the correct ID.

### Wallet Weight Accumulator

The wallet's internal weight accumulator uses `uint64_t` (matching chain's `weight_type` = `uint16_t` summed into `uint64_t`). It does **not** use `BigInt` in C++. The test `weight_sum_above_65535_does_not_wrap` validates this.

### Third-Party Client Discovery

A client that does not hold the account's private keys can discover required PQ keys by:
1. Calling `get_required_signatures_pq(trx, classical_keys, {})` with empty PQ keys
2. The response lists required PQ key IDs
3. Client requests signatures from the key holder (HSM, hardware wallet, etc.)
4. Client assembles the full signature set (classical + PQ envelopes) and broadcasts

This enables air-gapped signing workflows where the PQ key never leaves the HSM.

### JSON Serialization

All PQ types have explicit JSON encoders:
- `pq_public_key_type`: base58 string with `BTSMLD` prefix
- `pq_signature_type`: base58 string with `BTSMLD` prefix + tag
- `authority` with `pq_key_auths`: includes PQ keys in JSON output

### Versioning

The API version is tracked via chain_parameters::ext.pq_serialization_active.
Opening a v1 database fails when PQ serialization is active but the block
contains legacy-format transactions.

## Backward Compatibility

- All pre-PQ method signatures unchanged
- Clients calling old methods get legacy behavior (classical-only)
- New `_pq` methods are additive
- Fee quotes use correct format automatically

## Acceptance Criteria

AX-R13 passes when:
1. `check_api_arity.py --check` passes (no arity changes)
2. `quoted_fee_matches_the_fee_the_chain_charges` passes
3. `weight_sum_above_65535_does_not_wrap` passes
4. `third_party_client_discovers_required_pq_keys` passes
5. Schema version 1 database fails when PQ serialization is active but block contains legacy-format transactions

AX-RD passes when BSIP-153 carries merged positions, vectors, and acceptance criteria.

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

- `bitshares-js` — `Types.pq_public_key`, `Types.pq_signature`, `TransactionBuilder.addPqSignature`, `getRequiredSignaturesPq`
- `python-bitshares` — PQ operation tags, PQ operations, PQ transaction builder support
- Authority satisfaction uses Python int natively (no 65535 wrap)

## Copyright

This document is licensed under the MIT license.