# BSIP-152: Commitment-Mode Reveal Window

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.8, 5.3  
**Acceptance Gate:** AX-R11  

## Abstract

This BSIP defines the commitment-mode reveal window for PQ key registration. An account can register a SHA-256 commitment to a future PQ public key (commitment-mode), then later reveal the full key in a reveal transaction. This enables key rotation without exposing the PQ key until the reveal window.

## Motivation

An account may want to pre-commit to a PQ key before the hard fork activation, but not expose the full 2,592-byte ML-DSA-87 public key on-chain until necessary. The commitment-mode allows a 32-byte SHA-256 commitment to be registered early, with the full key revealed later during a defined window.

## Rationale

The commitment-mode design follows these principles:

1. **Pre-commitment without exposure:** Accounts can register a SHA-256 commitment to a future PQ key without exposing the full 2,592-byte ML-DSA-87 public key on-chain. This enables early migration without revealing the key before the hard fork.
2. **Reveal window:** A defined reveal window (from activation latch to `pq_authority_deadline`) gives accounts time to reveal their keys after the fork activates.
3. **Commitment expiry:** If a commitment is not revealed by the deadline, it expires and the account remains in legacy mode — preventing abandoned commitments from cluttering the registry.
4. **Registry integration:** Commitments and revealed keys are stored in the PQ key registry (BSIP-140), enabling discovery by other accounts and wallets.

## Specification

### Commitment Mode Registration

`account_migrate_pq_operation` supports a new `commitment_mode` field:

```cpp
struct account_migrate_pq_operation {
    // ... existing fields ...
    bool commitment_mode = false;           // if true: register commitment only
    optional<sha256_key_commitment> commitment; // SHA-256(key_bytes)
};
```

When `commitment_mode = true`:
- The operation registers `commitment` in the PQ key registry (BSIP-140)
- The full PQ key is **not** revealed
- The account's authorities are **not** updated to PQ
- The account remains in legacy mode but has a registered commitment

### Reveal Window

After activation (when `pq_serialization_active` is latched), a reveal window opens:

```cpp
struct account_migrate_pq_operation {
    // ... existing fields ...
    optional<pq_public_key_type> reveal_key; // full PQ public key
    optional<sha256_key_commitment> commitment_ref; // which commitment to reveal
};
```

**Reveal rules:**
1. `reveal_key` must hash to the registered `commitment_ref` (SHA-256(key_bytes) == commitment)
2. Reveal can only occur once per commitment
3. Reveal window: from activation latch to `pq_authority_deadline` (Fork 2 parameter)
4. After reveal, the account's authorities are updated to include the PQ key

### Commitment Expiry

If a commitment is not revealed by `pq_authority_deadline`:
- The commitment expires and is removed from the registry
- The account remains in legacy mode
- A new commitment can be registered

### Registry Integration

The PQ key registry (BSIP-140) stores both commitment-mode and revealed entries:

```cpp
struct registry_entry {
    account_id_type account;
    enum class status { committed, revealed, expired } status;
    sha256_key_commitment commitment;
    optional<pq_public_key_type> revealed_key;
    fc::time_point_sec registered_at;
    optional<fc::time_point_sec> revealed_at;
};
```

## Acceptance Criteria

- `commitment_mode = true` registers a SHA-256 commitment to a future PQ key without revealing the key
- Reveal requires `reveal_key` whose SHA-256 matches the registered `commitment_ref`
- Reveal can only occur once per commitment
- Reveal window is from activation latch to `pq_authority_deadline`
- Expired commitments (not revealed by deadline) are removed from the registry
- Account remains in legacy mode after commitment registration; authorities only update after reveal
- Registry entries support both committed and revealed states with timestamps

### Security Properties
- **Binding:** The commitment binds the account to a specific key before reveal
- **Hiding:** The full key is not on-chain until reveal (32-byte commitment vs 2,592-byte key)
- **Uniqueness:** One commitment per account at a time; new commitment replaces old

### Use Cases

1. **Pre-fork registration:** Account registers commitment months before fork; reveals after activation
2. **Key rotation:** Account registers new commitment, reveals when ready to rotate
3. **Cold storage:** Key generated offline; commitment registered online; reveal when key brought online

## Backward Compatibility

- Commitment-mode registration is a new operation variant (gated by Fork 1)
- Legacy accounts without commitments operate unchanged
- Reveal window only opens post-activation

## Test Vectors

AX-R11 passes when:
1. Commitment-mode registration stores 32-byte commitment (not full key)
2. Reveal with correct key succeeds; reveal with wrong key fails
3. Reveal after deadline fails (commitment expired)
4. Double reveal fails
5. Commitment expiry removes entry from registry

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7).

### Implementation status: IMPLEMENTED

### Code locations

- PQ commitment mode in key registry — 32-byte commitment stored instead of full PQ key
- Registry entry lifecycle — commitment expiry and removal

## Copyright

This document is licensed under the MIT license.