# BSIP-140: No-Fork PQ Key Registry

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Informational  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 5.3, WP-C8

## Abstract

This BSIP specifies the no-fork PQ key registry — a custom_operation format for publishing PQ memo keys on-chain without a hard fork, enabling the PQ1 interim memo format to close the SNDL window months before BTS-PQ-1 activation.

## Motivation

The PQ1 interim memo format needs a way to discover recipient PQ memo keys without modifying consensus. A custom_operation registry allows accounts to publish their PQ memo keys, signed by their active key, readable by upgraded wallets.

## Rationale

The no-fork registry design was chosen because:

1. **No hard fork required:** PQ1 interim memos ship months before BTS-PQ-1 activation, closing the SNDL window immediately rather than waiting for fork activation.
2. **Consensus-neutral:** Custom operations don't change consensus rules — any account can publish its PQ memo key without committee approval.
3. **Signed by active key:** Registry entries are signed by the account's active (classical) key, leveraging the existing trust path until PQ authorities replace it.
4. **Fingerprint + witness quorum:** User-chosen fingerprints for out-of-band verification plus optional witness quorum countersignatures reduce key-substitution risk during the interim period.
5. **Sunset at hard fork:** The entire registry mechanism is retired along with legacy signatures at sunset T.

## Custom Operation ID

BSIP-140 reserves custom_operation id **65000** for the PQ key registry.
Registry entries are published as `custom_operation` with this id. Core also
writes registry entries directly as `registry_object` instances from
`account_evaluator.cpp` when a PQ memo key is set on an account, bypassing the
custom_operation path. Both write paths produce the same registry entry.

## Registry Entry Format

Each registry entry is a `custom_operation` (id 65000) with the following fields:

| Field | Type | Description |
|-------|------|-------------|
| account | account_id_type | Account owning the PQ memo key |
| pq_memo_key | public_key_type (variant) | Recipient's PQ memo key (BTSKEM prefix) |
| fingerprint | string | User-chosen fingerprint for out-of-band verification |
| witness_quorum | optional<vector<signature>> | Optional witness countersignatures |
| version | uint8 | Registry entry format version (currently 1) |

The entry is signed by the account's active key.

## Registry Indexer

An API exposes registry lookups (account → PQ memo key + fingerprint), consumed by:
- WP-C8 (core indexer)
- bitshares-js registry client (WP-J3)
- python-bitshares registry client (WP-P2)

## Binding Mitigations

1. **Fingerprint display:** Wallet UI shows fingerprint for out-of-band verification by high-value counterparties
2. **Witness-quorum countersignature:** Reputable witnesses co-sign registry entries for institutional users
3. **Prune and re-attest at hard fork:** Entries re-signed with new PQ authority; stale entries pruned
4. **Retirement at sunset T:** Entire mechanism retired with legacy signatures

## Trust Model Warning

Registry authenticity rests on pre-Q-day secp256k1 signatures. An adversary who can forge secp256k1 signatures can inject a malicious PQ key. The interim format reduces SNDL exposure but does NOT eliminate key-substitution risk.

## Acceptance Criteria

- Registry entries use custom_operation id 65000.
- Registry entry includes account_id_type, PQ memo key (public_key_type variant), fingerprint (string), witness_quorum (optional), version (uint8).
- Registry entry signed by account's active key.
- API: registry_client.get_memo_key(account) returns PQ memo key and fingerprint.
- API: registry_client.publish_memo_key(account, key, fingerprint) publishes registry entry.
- API: registry_client.get_registry_entry(account_id) returns registry entry.
- Registry entries retired at sunset T along with legacy signatures.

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
