# BTS-PQ-1 Repair Coordination Plan
**Agent Swarm Dispatch Document** — Derived from audit findings + BTS-PQ-1-A3 Repair Implementation Plan (2026-12-08)

---

## Executive Summary

**14 Critical findings** from comprehensive audit (round 13) block Gate G1. Partitioned into **10 disjoint work groups** with zero file overlap for parallel agent execution.

**Gate Decision: NO_GO** — All CR-* findings must be FIXED before Gate G1.

---

## Work Group Assignment Matrix

| Group | Name | Critical Findings | Plan Tasks | Files Owned | Depends On | Skills Required |
|-------|------|-------------------|------------|-------------|------------|-----------------|
| **G1** | FC Crypto Primitives | CR-02, CR-03, CR-04, CR-05, CR-08, CR-10 | 0.2, 1.1, 2.1 | `libraries/fc/src/crypto/*`, `libraries/fc/include/fc/crypto/*`, `libraries/fc/tests/crypto/*` | — | `pqc-crypto-primitive-audit`, `side-channel-timing-audit` |
| **G2** | Protocol Wire & Types | CR-06, CR-07 | 1.3, 1.4, 1.5, 1.6 | `libraries/protocol/include/graphene/protocol/types.hpp`, `pq_key.hpp`, `pq_signature.hpp`, `operations.hpp`, `authority.hpp`, `memo.hpp`, `block.hpp`, `witness.hpp`, `types.cpp`, `pq_key.cpp`, `pq_signature.cpp`, `libraries/net/core_messages.hpp`, `core_messages.cpp`, `node.cpp` | G1 | `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit` |
| **G3** | Consensus Authority | CR-01, CR-06(scope), CR-07(store) | 2.2, 2.3 | `libraries/protocol/transaction.cpp`, `pq_authorization.cpp`, `libraries/chain/db_block.cpp`, `libraries/chain/proposal_object.cpp`, `libraries/protocol/include/graphene/protocol/transaction.hpp`, `authority.hpp` | G1, G2 | `consensus-determinism-audit`, `pqc-protocol-variant-audit` |
| **G4** | PQ Memo (Cross-Repo) | CR-11 | 3.1 | `libraries/protocol/pq_memo.cpp`, `pq_memo.hpp`, `memo.hpp`, `libraries/wallet/wallet.cpp`, `python-bitshares/bitshares/memo.py`, `bitshares-js/lib/chain/pq_memo.js` | G1, G2 | `pqc-memo-registry-audit`, `pqc-interop-matrix` |
| **G5** | P2P Transport | CR-13 | 3.2 | `libraries/net/stcp_socket.cpp`, `stcp_socket.hpp`, `node.cpp` | G1, G2 | `pqc-p2p-transport-audit`, `side-channel-timing-audit` |
| **G6** | Argon2id & Wallet V2 | CR-09, CR-14 | 3.7, 4.1, 4.2 | `libraries/fc/src/crypto/argon2id.cpp`, `argon2id.hpp`, `bitshares-js/lib/wallet/WalletV2.js`, `python-bitshares/bitshares/wallet.py`, `python-bitshares/bitsharesbase/pq/brainkey.py` | G1 | `pqc-wallet-v2-audit`, `pqc-crypto-primitive-audit` |
| **G7** | Test Infra & Wire Corpus | CR-12 | 0.1, 1.7, 1.8, 1.9 | `tests/tests/pq_*.cpp`, `serialization_tests.cpp`, `state_hash_tests.cpp`, `wire_compat_tests.cpp`, `tooling/gen_wire_fixtures.*`, `check_wire_fixtures.py`, `tests/fixtures/wire/` | G1-G6 | `test-vacuity-audit`, `acceptance-criteria-audit`, `compile-matrix-gate` |
| **G8** | State Hash, Gov, Canary | (spec tasks) | 3.3, 3.4, 3.5, 3.6 | `libraries/chain/database.cpp`, `db_block.cpp`, `committee_member_evaluator.cpp`, `account_evaluator.cpp`, `chain_parameters.hpp/cpp`, `libraries/fc/include/fc/crypto/hash_family.hpp` | G1, G2, G3 | `hardfork-upgrade-safety-audit`, `crypto-agility-audit`, `bsip-readiness-review` |
| **G9** | Client Fidelity (JS/Py) | CR-11(cross-repo), CR-14 | 4.1, 4.2 | `bitshares-js/lib/*`, `python-bitshares/bitsharesbase/*`, `python-bitshares/bitshares/*` | G1, G2, G4, G6, G7 | `pqc-js-sdk-audit`, `pqc-python-sdk-audit`, `api-surface-audit` |
| **G10** | Replay & BSIP Package | (external G1) | 4.3, 4.4 | `tooling/replay_mainnet_log.py`, `docs/evidence/replay-scope.md`, `docs/BSIP-*.md`, `bsip-index.json`, `check_bsip_package.py` | G1-G9 | `replay-soak-audit`, `bsip-readiness-review`, `production-readiness-gate` |

---

## Parallel Execution Schedule

```
WEEK 1 (Phase 0-1):     G1 ──────────────────────────────────►
                          │                                   │
WEEK 2 (Phase 1-2):      G2 ◄────────────────────────────────┤
                          │                                   │
WEEK 3 (Phase 2):        G3 ◄────────────────────────────────┤
                          │                                   │
WEEK 4 (Phase 3):        G4 │ G5 │ G6 ───────────────────────┤ (PARALLEL)
                          │   │   │                            │
WEEK 5 (Phase 3-4):      G7 │   │   G8 ◄──────────────────────┤
                          │   │   │                           │
WEEK 6 (Phase 4):        G9 ◄──────┴──────────────────────────┤
                          │                                   │
WEEK 7 (Phase 4):        G10 ◄────────────────────────────────┘
```

**Groups that CAN run simultaneously (disjoint files):**
- G4, G5, G6 (after G1+G2 complete)
- G7 (continuous, runs throughout as test enabler)
- G8 (after G3)
- G9 (after G4, G6, G7)
- G10 (last, after all code complete)

---

## Dispatcher Instructions

### For Each Group
1. **Create branch**: `core/pqr<group>-<slug>` (or `fc/`, `js/`, `py/` prefix per repo)
2. **Assign agent**: One agent per group (or per repo within group if multi-repo)
3. **Pre-flight**: Run `git rev-parse HEAD` → record as baseline
4. **Implement**: Follow plan task cards literally — one task, one commit
5. **Verify**: Run named tests; paste command, exit code, cases, last 3 lines in commit body
6. **Audit**: Dispatch read-only auditor subagent with matching skill
7. **Aggregate**: Auditor returns JSON to `build/audit-round-N/<skill>.json`
8. **Close**: Fix Critical/Important findings before gate

### Branch Naming Convention
```
core/pqr1-fc-crypto           # G1
core/pqr2-protocol-wire       # G2
core/pqr3-consensus-authority # G3
core/pqr4-pq-memo             # G4 (core)
js/pqr4-pq-memo               # G4 (js)
py/pqr4-pq-memo               # G4 (python)
core/pqr5-p2p-transport       # G5
core/pqr6-argon2id-wallet     # G6 (core)
js/pqr6-wallet-v2             # G6 (js)
py/pqr6-wallet-v2             # G6 (python)
core/pqr7-test-infra          # G7
core/pqr8-state-gov-canary    # G8
js/pqr9-client-fidelity       # G9 (js)
py/pqr9-client-fidelity       # G9 (python)
core/pqr10-replay-bsip        # G10
```

### Gate Checkpoints (No Merge Until Green)
| Gate | Groups Required | Acceptance Criteria |
|------|-----------------|---------------------|
| Phase 0→1 | G1 | `chain_test` builds; `ecdh_ct_*` passes; pin check passes |
| Phase 1→2 | G1, G2 | AX-R3, AX-R4, AX-R5 pass; wire corpus matches C++/JS/Py |
| Phase 2→3 | G1, G2, G3 | AX-R7, AX-R8, AX-R9, AX-R12, AX-R13 pass |
| Phase 3→4 | G1-G8 | AX-R10, AX-R11, AX-R14, AX-R17, AX-R21, AX-R22 pass |
| Phase 4→5 | G1-G10 | AX-RJ, AX-RP, AX-R23, AX-RD pass; R7-PR-01..04, PO-02, RS-12-001 |

---

## File Ownership Lock (Prevents Races)

| Path | Owner Group | Notes |
|------|-------------|-------|
| `libraries/fc/src/crypto/*` | G1 only | Foundation crypto |
| `libraries/fc/include/fc/crypto/*` | G1 only | |
| `libraries/fc/tests/crypto/*` | G1, G7 | G7 enables tests |
| `libraries/protocol/include/graphene/protocol/types.hpp` | G2 only | Legacy types restored |
| `libraries/protocol/include/graphene/protocol/pq_key.hpp` | G2 only | |
| `libraries/protocol/include/graphene/protocol/pq_signature.hpp` | G2 only | |
| `libraries/protocol/include/graphene/protocol/operations.hpp` | G2 only | Tag table frozen |
| `libraries/protocol/include/graphene/protocol/authority.hpp` | G2, G3 | G2 adds gated field; G3 uses it |
| `libraries/protocol/include/graphene/protocol/memo.hpp` | G2, G4 | G2 adds gated field; G4 uses it |
| `libraries/protocol/include/graphene/protocol/block.hpp` | G2 only | |
| `libraries/protocol/include/graphene/protocol/witness.hpp` | G2 only | |
| `libraries/protocol/transaction.cpp` | G2, G3 | G2 restores types; G3 adds PQ verify |
| `libraries/protocol/pq_authorization.cpp` | G3 only | New file |
| `libraries/protocol/pq_memo.cpp` | G4 only | |
| `libraries/protocol/pq_memo.hpp` | G4 only | |
| `libraries/chain/db_block.cpp` | G3, G8 | G3 sunset guard; G8 state hash |
| `libraries/chain/committee_member_evaluator.cpp` | G8 only | |
| `libraries/chain/account_evaluator.cpp` | G8 only | |
| `libraries/chain/database.cpp` | G8 only | |
| `libraries/net/stcp_socket.cpp` | G5 only | |
| `libraries/net/node.cpp` | G2, G5 | G2 hello_message; G5 PQ handshake |
| `libraries/wallet/wallet.cpp` | G4, G8 | G4 PQ memo key; G8 canary |
| `libraries/fc/src/crypto/argon2id.cpp` | G6 only | |
| `bitshares-js/lib/wallet/WalletV2.js` | G6, G9 | G6 entropy; G9 fidelity |
| `bitshares-js/lib/chain/pq_memo.js` | G4, G9 | G4 cross-repo align; G9 fidelity |
| `python-bitshares/bitshares/memo.py` | G4, G9 | |
| `python-bitshares/bitshares/wallet.py` | G6, G9 | |
| `tests/tests/pq_*.cpp` | G7 only | G7 enables all |
| `tooling/gen_wire_fixtures.*` | G7 only | |

---

## Audit Skill Mapping Per Group

| Group | Primary Skills | Evidence Output |
|-------|----------------|-----------------|
| G1 | `pqc-crypto-primitive-audit`, `side-channel-timing-audit` | `build/audit-round-N/pqc-crypto-primitive-audit.json`, `side-channel-timing-audit.json` |
| G2 | `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit` | `pqc-protocol-variant-audit.json`, `legacy-coexistence-invariance-audit.json` |
| G3 | `consensus-determinism-audit`, `pqc-protocol-variant-audit` | `consensus-determinism-audit.json`, `pqc-protocol-variant-audit.json` |
| G4 | `pqc-memo-registry-audit`, `pqc-interop-matrix` | `pqc-memo-registry-audit.json`, `pqc-interop-matrix.json` |
| G5 | `pqc-p2p-transport-audit`, `side-channel-timing-audit` | `pqc-p2p-transport-audit.json`, `side-channel-timing-audit.json` |
| G6 | `pqc-wallet-v2-audit`, `pqc-crypto-primitive-audit` | `pqc-wallet-v2-audit.json`, `pqc-crypto-primitive-audit.json` |
| G7 | `test-vacuity-audit`, `acceptance-criteria-audit`, `compile-matrix-gate` | `test-vacuity-audit.json`, `acceptance-criteria-audit.json`, `compile-matrix-gate.json` |
| G8 | `hardfork-upgrade-safety-audit`, `crypto-agility-audit`, `bsip-readiness-review` | `hardfork-upgrade-safety-audit.json`, `crypto-agility-audit.json`, `bsip-readiness-review.json` |
| G9 | `pqc-js-sdk-audit`, `pqc-python-sdk-audit`, `api-surface-audit` | `pqc-js-sdk-audit.json`, `pqc-python-sdk-audit.json`, `api-surface-audit.json` |
| G10 | `replay-soak-audit`, `bsip-readiness-review`, `production-readiness-gate` | `replay-soak-audit.json`, `bsip-readiness-review.json`, `production-readiness-gate.json` |

---

## Critical Finding → Fix Traceability

| CR-ID | Finding | Group | Plan Task | Verification Test |
|-------|---------|-------|-----------|-------------------|
| CR-01 | Sunset guard bypass | G3 | 2.3 | `pq_authority_tests/pq_only_account_transfers` |
| CR-02 | Dual verifier sham | G1 | 2.1 | `pq_dual_verifier_*`; `dual_verification_available()==true` |
| CR-03 | AWS-LC backend broken | G1 | 2.1 | Compiles under `FC_PQ_BACKEND_AWSLC`; `aws_lc_mldsa87_verify` exists |
| CR-04 | Seed keygen broken | G1 | 1.1 | `from_seed()` works on all backends; deterministic vectors match |
| CR-05 | Call-once cache bug | G1 | 1.1 | Copy/move assign + sign() works; no throw |
| CR-06 | Hybrid digest circularity | G2, G3 | 1.4, 2.2 | `full_tx_digest` excludes `pq_signatures`; `pq_leg_digest` covers all ops |
| CR-07 | Unknown PQ tag throws | G2, G3 | 1.4, 2.2 | Switch default `break`; store rejects unknown tags |
| CR-08 | Thread-unsafe ML-KEM | G1 | 1.1 | Mutex/thread_local on EVP_PKEY_CTX; no races under stress |
| CR-09 | Argon2id floor incomplete | G6 | 3.7 | `t=3,p=1` enforced; 80-bit entropy floor for high tier |
| CR-10 | Hedged signing unverified | G1 | 1.1, 2.1 | OpenSSL provider hedged verified or RFC 6979 implemented |
| CR-11 | Memo context mismatch | G4, G9 | 3.1, 4.1, 4.2 | C++/JS/Py produce identical AES keys for same inputs |
| CR-12 | PQ tests disabled | G7 | 0.1, 1.3-3.3 | All `pq_*` suites enabled and passing |
| CR-13 | P2P key derivation fails | G5 | 3.2 | `p2p_pq_tests/both_peers_derive_the_same_key` passes |
| CR-14 | JS WalletV2 passphrase | G6, G9 | 3.7, 4.1 | Test fixtures use compliant passphrases; entropy matches spec |

---

## External Gate G1 Conditions (G10 + Ops)

| Condition | Description | Owner |
|-----------|-------------|-------|
| R7-PR-01 | Mainnet replay passes (real block log) | G10 + Infra |
| R7-PR-02 | 30-day testnet with PQ hardfork completes | G10 + Infra |
| R7-PR-03 | Witness PQ registrations collected (80%+) | G10 + Community |
| R7-PR-04 | Rollback rehearsal conducted | G10 + Ops |
| PO-02 | Exchange conformance verified | G9 + Exchanges |
| RS-12-001 | Real mainnet block log replay passes | G10 |

---

## Communication Protocol

1. **Agent starts work**: Posts `🟡 GROUP <N> STARTED <branch>` to coordination channel
2. **Task complete**: Posts `🟢 TASK <task-id> DONE <commit-hash> <test-output>`
3. **Blocked**: Posts `🔴 GROUP <N> BLOCKED <reason> <files-affected>` → dispatcher reassigns or escalates
4. **Audit complete**: Auditor posts `📊 AUDIT <skill> <group> <PASS|FAIL> <critical-count>`
5. **Gate decision**: Dispatcher posts `✅ GATE <phase> <GO|NO_GO> <conditions>`

---

## Quick Start Commands

```bash
# Preflight (all groups)
cd /workspace/repos/bitshares-core
git status && git log --oneline -3
./_build/tests/chain_test --list_content 2>&1 | grep -E "pq_|wire_|activation" | wc -l

# Group 1 (FC Crypto)
cd _build && make -j3 all_tests && ./libraries/fc/tests/all_tests --run_test=pq_* --run_test=ecdh_*

# Group 2 (Protocol Wire)
cd _build && make -j3 chain_test && ./tests/chain_test --run_test=wire_corpus_matches

# Group 3 (Authority)
cd _build && make -j3 chain_test && ./tests/chain_test --run_test=pq_authority_*

# Group 4 (Memo - Core)
cd _build && make -j3 chain_test && ./tests/chain_test --run_test=pq_memo_*

# Group 5 (P2P)
cd _build && make -j3 chain_test && ./tests/chain_test --run_test=p2p_pq_*

# Group 6 (Argon2id)
cd _build && make -j3 all_tests && ./libraries/fc/tests/all_tests --run_test=argon2id_*

# Group 7 (Tests)
cd _build && make -j3 chain_test && ./tests/chain_test --run_test=pq_* --log_level=test_suite

# Group 9 (JS)
cd /workspace/repos/bitshares-js && npm test -- --grep pq

# Group 9 (Python)
cd /workspace/repos/python-bitshares && python -m pytest tests/test_pq_wallet.py -v
```

---

**Document Version**: 1.0  
**Generated**: 2026-12-22  
**From Audit Round**: 13 (`nvidia/nemotron-3-ultra-550b-a55b`)  
**Plan Source**: `docs/working/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md`
