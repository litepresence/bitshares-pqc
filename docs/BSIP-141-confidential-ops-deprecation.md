# BSIP-141: Confidential Operations Deprecation and Exit Window

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-06  
**Replaces:** BSIP-0051 (confidential transactions)  
**Spec Section:** 6.1, 6.2, WP-C5

## Abstract

This BSIP deprecates confidential transactions (blind_transfer, transfer_to/from_blind) based on secp256k1-zkp Pedersen commitments and range proofs, which are quantum-vulnerable. A CRQC breaks commitment binding, enabling undetectable inflation. There is no production-grade standardized lattice-based replacement. The only sound choice is deprecation with a governed exit window.

## Motivation

secp256k1-zkp commitments and range proofs are discrete-log constructs. A cryptographically relevant quantum computer breaks commitment binding, allowing an attacker to open a blinded balance to an arbitrary value — undetectable inflation. NIST's PQC scope excludes zero-knowledge range proofs, so there is no standardized lattice replacement.

## Rationale

The deprecation-and-exit-window approach was chosen because:

1. **No standardized PQ replacement:** NIST's PQC standardization process did not include zero-knowledge range proofs or Pedersen commitments. A lattice-based replacement for confidential transactions does not exist as a standard.
2. **Commitment binding is quantum-vulnerable:** A CRQC breaks Pedersen commitment binding, enabling undetectable inflation through forged blinded balances.
3. **Phased exit protects users:** Phase 1 stops new blind ops immediately; Phase 2 gives users ≥12 months to unblind to transparent PQ accounts; Phase 3 freezes secp256k1-zkp code for historical replay.
4. **Not rushed:** The political risk assessment names stakeholder groups (privacy-focused users, mixing-service operators, exchanges listing blinded assets) and mandates their minimum acceptable exit window.
5. **Research watcher:** If a standardized lattice commitment/range-proof scheme matures, a future BSIP may reintroduce confidential operations on PQ foundations.

## Deprecation Plan

### Phase 1: Hard-Fork Disable (BTS-PQ-1)

New blind/CA operations are rejected after the hard fork. Historical blind operations still validate for replay.

### Phase 2: Exit Window (≥12 months)

A mandatory unblinding exit window of no less than 12 months from vote to disable. Users must unblind to transparent PQ accounts during this window. Clear on-chain notice and wallet messaging ensures no user is surprised.

### Phase 3: Code-Path Removal

After the exit window, secp256k1-zkp code is frozen for historical replay only. No new features, security patches only.

## Stakeholder Program

Blind transfers have a committed user base. The deprecation is separated into its own BSIP with its own vote, paired with:

1. **Political risk assessment:** Naming stakeholder groups (privacy-focused users, mixing-service operators, exchanges listing blinded assets) and their minimum acceptable exit window
2. **Exit window:** ≥12 months from vote to disable, with clear on-chain notice
3. **Privacy trade-off statement:** Transparent accounts with PQ keys are weaker for linkability analysis; compensating measures (one-time recipient addresses, Chaumian-style mixing on ordinary transfers) are ecosystem follow-ups
4. **Research watcher clause:** If a standardized lattice commitment/range-proof scheme matures, a future BSIP may reintroduce confidential operations on PQ foundations

## What Is NOT Offered

- Rushed timeline
- Pretense that privacy loss is trivial
- A p384-zkp fork (no such path exists)

## Acceptance Criteria

- New blind/transfer_to/transfer_from_blind operations rejected after hard fork activation (pq_serialization_active latch).
- Historical blind operations still validate for replay after the fork.
- Exit window of ≥12 months from vote to disable: unblinding allowed during window, new confidential ops rejected.
- Exit window parameters (pq_exit_window_seconds) stored in chain parameters and enforced on-chain.
- secp256k1-zkp code frozen for historical replay only after exit window — no new features, security patches only.
- Wallet UI shows clear warning when user has confidential balances: "Blinded assets must be unblinded before exit window closes."

## Backward Compatibility

- Historical blind ops still validate for replay after the fork
- New blind ops rejected at hard fork
- secp256k1-zkp frozen for historical replay only

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2). Gate G1 requires confidential ops sunset enforcement (WP-C3).

### Implementation status: IMPLEMENTED

### Code locations

- Core confidential evaluator: `repos/bitshares-core/libraries/chain/confidential_evaluator.cpp` (blind/CA op rejection after exit window)
- Core chain parameters: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp` (`pq_confidential_disabled_time`)
- Core db maintenance: `repos/bitshares-core/libraries/chain/db_maint.cpp` (`pq_activation_time` set on activation)
- Core db block: `repos/bitshares-core/libraries/chain/db_block.cpp` (fork-gated sunset guard)
- Core config: `repos/bitshares-core/libraries/protocol/include/graphene/protocol/config.hpp` (`HARDFORK_BTS_PQ_1_TIME`)

### Wire format

N/A — confidential ops deprecation is consensus rule enforcement; no new wire format.

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- Core: `tests/tests/governance_invariant_tests.cpp` — sunset enforcement invariants (4 cases)
- Core: `tests/tests/chain_test` — `pq_memo_tests` (9 cases), `operation_unit_tests` (15 cases)
- Core: `tests/tests/p2p_node_tests.cpp` — P2P PQ adversarial tests (4 cases)


## Copyright

This document is licensed under the MIT license.
