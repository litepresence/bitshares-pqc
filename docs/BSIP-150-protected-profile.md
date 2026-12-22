# BSIP-150: Protected Account Profile — Delays, Recovery, Contest, Guardians, Vaults, Light Profile

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Governance  
**Created:** 2026-12-08  
**Replaces:** None (new)  
**Spec Section:** 4.13, 10.2 (Fork 2)  
**Acceptance Gate:** AX-R16  

## Abstract

This BSIP defines the Protected Account Profile (PAP), an optional account upgrade that adds time-delayed owner changes, recovery commitment with contest freeze, guardian set, vault accounts, and a light profile for low-value users. The PAP is gated on AX-R18 (formal model cross-check) and activated in Fork 2.

## Motivation

A stolen active key can drain an account in seconds. A stolen owner key can permanently hijack an account. The PAP adds layered defenses: time delays to detect theft, a contest mechanism to freeze malicious changes, guardians to authorize recovery, and vaults for high-value cold storage.

## Rationale

The Protected Account Profile design follows these principles:

1. **Time delays prevent instant hijack:** A stolen active key cannot instantly change owner authority — the delay gives the owner time to detect and contest.
2. **Guardians for high-value accounts:** Guardians provide a quorum-based recovery path when both owner and active keys are compromised.
3. **Vault mode for cold storage:** Vault mode requires guardian quorum for outgoing transfers, protecting against compromised signing devices.
4. **Light profile for low-value users:** Users who don't need guardians still get delay protection without the complexity of guardian management.
5. **Recovery commitment with contest:** Prevents unauthorized recovery by allowing the current owner or guardians to contest malicious recovery attempts.

## Specification

### Protected Profile Activation

An account opts into PAP via `account_update_operation` with a new `protected_profile` field:

```cpp
struct protected_profile {
    uint32_t owner_change_delay_sec = 604800;      // 7 days default
    uint32_t recovery_contest_period_sec = 86400;  // 1 day default
    flat_set<account_id_type> guardians;           // max 7
    bool vault_mode = false;                       // if true: no outgoing transfers without guardian quorum
};
```

Activation requires owner authority signature. Once active, the profile can only be modified with the same protections it enforces.

### Owner Change Delay

When `protected_profile` is active:
1. Any `account_update` changing `owner` authority is **scheduled**, not executed
2. The change takes effect after `owner_change_delay_sec` seconds
3. During the delay, the account broadcasts a "pending owner change" notification
4. The current owner or any guardian can **cancel** the change during the delay
5. If cancelled, the change is discarded and a new delay period begins

### Recovery Commitment with Contest Freeze

**Recovery process (for lost owner key):**
1. Owner submits `recovery_commitment_operation` with:
   - New owner authority (or hash commitment to it)
   - Recovery proof (signed by recovery key or guardian quorum)
2. The commitment enters a **contest period** of `recovery_contest_period_sec`
3. During contest period:
   - Current owner can **contest** by signing a challenge with the old owner key
   - Any guardian can **contest**
   - A successful contest **freezes** the recovery and requires governance arbitration
4. If uncontested, the new owner authority takes effect

### Guardian Set

- Max 7 guardians (account IDs)
- Guardians are weighted (default weight 1, sum must reach threshold)
- Guardian quorum required for:
  - Cancelling a pending owner change
  - Contesting a recovery commitment
  - Authorizing vault withdrawals (if vault_mode)

Guardians are set at profile activation and can only be changed via the owner change delay process.

### Vault Mode

When `vault_mode = true`:
- **No outgoing transfers** from the account without guardian quorum
- Incoming transfers, memos, and balance queries work normally
- Guardian quorum = sum of guardian weights ≥ threshold (default: 2 of 3)
- Vault withdrawals are signed by guardians using `guardian_signature_operation` (new op)

### Light Profile

For low-value users who want delay protection without guardians:
- `light_profile = true` implies:
  - `owner_change_delay_sec` enforced (default 7 days)
  - `recovery_contest_period_sec` enforced (default 1 day)
  - No guardians, no vault mode
  - Recovery only via recovery key (no guardian path)
- Can upgrade to full profile later (requires owner change delay)

### Stolen Key Scenarios

| Scenario | Protection |
|----------|------------|
| Active key stolen | Delay on owner change prevents immediate hijack; vault mode blocks transfers |
| Owner key stolen | Contest period allows true owner to detect and freeze recovery |
| Both stolen | Guardian quorum can freeze and recover |
| Recovery key stolen | Cannot complete recovery without owner/guardian contest |

### Vault Account Type

A new `vault_account_object` (implementation space 2.x.x) holds:
- `owner_account` (the protected account)
- `guardian_weights` (map<account_id_type, weight>)
- `threshold`
- `pending_withdrawals` (queue of guardian-signed withdrawal requests)

## Acceptance Criteria

AX-R16 passes when:

- Owner change delay enforced (change not immediate — scheduled, not applied immediately)
- Recovery commitment with contest freeze works (contest freezes, uncontested succeeds)
- Guardian quorum required for vault withdrawals
- Light profile enforces delay without guardians
- Formal model (AX-R18) verifies: stolen owner key cannot complete takeover during delay; stolen recovery key can only freeze; misconfigured guardian set cannot permanently lock without published exit path

## Backward Compatibility

- PAP is opt-in; accounts without it operate exactly as before
- All PAP operations are new (tags 80+), gated behind Fork 2 activation
- Light profile is a subset; full profile is opt-in upgrade

## Test Vectors

AX-R16 passes when:
1. Owner change delay enforced (change not immediate)
2. Recovery commitment with contest freeze works (contest freezes, uncontested succeeds)
3. Guardian quorum required for vault withdrawals
4. Light profile enforces delay without guardians
5. Formal model (AX-R18) verifies: stolen owner key cannot complete takeover during delay; stolen recovery key can only freeze; misconfigured guardian set cannot permanently lock without published exit path

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7). Gate G1 requires protected profile enforcement (WP-C3).

### Implementation status: IMPLEMENTED

### Code locations

- Core protected profile: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/account.hpp` (`protected_profile` struct, `pq_protected_profile` field)
- Core account evaluator: `repos/bitshares-core/libraries/chain/account_evaluator.cpp` (protected profile enforcement)
- Core chain parameters: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp` (`pq_protected_profile_active`)
- JS protected profile: `repos/bitshares-js/lib/serializer/src/operations.js` (`protected_profile` serializer)
- Python protected profile: `repos/python-bitshares/bitsharesbase/objects.py` (`ProtectedProfile` class)

### Wire format

Protected profile is a pq_gated optional field in account_options:
- Legacy format: emits zero bytes (field absent)
- Current format: emits `owner_change_delay_sec` (uint32), `recovery_contest_period_sec` (uint32), `guardians` (set), `vault_mode` (bool), `light_profile` (bool)

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- Core: `tests/tests/governance_invariant_tests.cpp` — protected profile enforcement (4 cases)
- Core: `tests/tests/operation_unit_tests.cpp` — protected profile serialization (15 cases)
- JS: `test/serializer/operations_test.js` — protected profile serializer round-trip
- Python: `tests/test_pq.py` — protected profile tests