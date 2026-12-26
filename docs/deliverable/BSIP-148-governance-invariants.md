# BSIP-148: Governance-Bounded Crypto-Agility and Consensus Invariants

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Governance  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.12, 4.14  
**Acceptance Gate:** AX-R14  

## Abstract

This BSIP defines the governance invariants that bound crypto-agility. The committee cannot disable the last approved PQ family, cannot re-enable ECDSA-only authorities after sunset, and cannot clear the serialization latch. These invariants are enforced in the committee evaluator, not merely documented.

## Motivation

Crypto-agility without bounds is a backdoor. A majority of witnesses could vote to disable ML-DSA-87, instantly making every PQ-only account unspendable. This BSIP moves the agility bounds from policy into consensus code.

## Rationale

The governance-bound authority model follows these principles:

1. **Crypto-agility without bounds is a backdoor:** A majority of witnesses could vote to disable ML-DSA-87, instantly making every PQ-only account unspendable. Moving agility bounds from policy into consensus code prevents this.
2. **Sunset irreversibility:** Once ECDSA-only authorities are sunset, they cannot be re-enabled — this prevents a "re-enable ECDSA" attack after migration.
3. **Serialized latch:** The `pq_serialization_active` latch is one-way — once set by governance, it cannot be cleared. This prevents rollback attacks.
4. **No stranded funds:** Disabling a PQ scheme only succeeds when no active account uses that scheme exclusively, preventing stranded funds.

## Specification

### Invariant 1: Last Approved PQ Family Cannot Be Disabled

The `chain_parameters::ext` gains a new field:

```cpp
optional<uint32_t> disabled_pq_schemes; // bit set over pq_public_key_type tags, appended last
```

The enforcement is implemented inline in `committee_member_evaluator::do_evaluate()` (not in a separate `validate_pq_governance_change` function):
- The new `disabled_pq_schemes` would clear the last bit corresponding to an approved PQ family (tags 0, 2, 3 for ML-DSA-87, SLH-DSA, commitment)

### Invariant 2: ECDSA-Only Authority Cannot Be Re-enabled After Sunset

After the sunset deadline `T` (Gate G2), the evaluator rejects any parameter update that would:
- Allow a new account to be created with ECDSA-only authority
- Allow an existing authority to remove its last PQ key and become ECDSA-only

### Invariant 3: Serialization Latch Cannot Be Cleared

The `pq_serialization_active` parameter (added in BSIP-139/147) is a one-way latch:
- Once set to `true` by committee vote, it can never be set back to `false`
- Any committee update attempting to clear it is rejected with `pq_serialization_latch`

### Invariant 4: Disabling a Scheme Does Not Strand Funds

Before disabling a PQ scheme (setting its bit in `disabled_pq_schemes`), the evaluator verifies:
- No active account has an authority where the **only** PQ keys are of the scheme being disabled
- If such accounts exist, the update is rejected with `pq_scheme_disable_would_strand_funds`

### Permitted Agility Changes

The following are still allowed:
- Adding a new PQ family (new tag, new backend) via hard fork
- Disabling a PQ scheme that has zero accounts using it
- Adjusting fee parameters, size limits, signature budgets
- Updating the `disabled_pq_schemes` bit set within the above constraints

### Enforcement Point

All invariants are checked inline in:
`committee_member_evaluator::do_evaluate(const committee_member_update_global_parameters_operation& o)`

The one-way latch checks (Invariants 1-3) and the stranded-funds scan (Invariant 4) are performed in `do_evaluate()` before any parameter update is applied, at `repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:76-182`.

## Backward Compatibility

- Pre-sunset: all invariants enforced except #2 (ECDSA-only re-enable)
- Post-sunset: all invariants enforced
- The invariants are consensus rules; a fork that violates them produces invalid blocks

## Acceptance Criteria

AX-R14 passes when, on a private chain with unanimous witness vote:
1. Vote to disable last PQ family → rejected
2. Vote to clear `pq_serialization_active` → rejected (`pq_serialization_latch`)
3. Vote to allow ECDSA-only authority after sunset → rejected
4. Vote to disable a scheme with zero accounts using it → succeeds
5. Vote to adjust fee parameters → succeeds

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Task 3.4: Governance Invariants).

### Implementation status: IMPLEMENTED

### Code locations

- `chain_parameters::ext` — `disabled_pq_schemes` bitmask and `pq_emergency_sunset` one-way latch
- `committee_member_evaluator::do_evaluate()` — rejects disabling last PQ family or clearing the sunset latch (lines 76-182)
- `committee_member_update_global_parameters_evaluator` — enforces one-way latch on `pq_emergency_sunset`

## Copyright

This document is licensed under the MIT license.