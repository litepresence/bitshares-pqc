# post-quantum-bitshares Workspace — Deviation Register

This workspace carries the BTS-PQ-1 program (migrating BitShares from secp256k1 to CNSA 2.0 PQ suite) and BTS-PQ-S1 stealth/Track-B feature amendment.

## Specification Precedence (Binding)

1. External Standards (FIPS 203/204/205, SP 800-56C, CNSA 2.0, NIST IR 8547)
2. BTS-PQ-1 Base Specification (BitShares_PQC_Build_Specification.md)
3. BTS-PQ-1-A3 Consolidated Repair Specification (docs/working/BTS-PQ-1-A3-Repair-Specification.md)
4. BTS-KA-1 Fork 3 Build Spec (docs/deliverable/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md)
5. **BTS-PQ-S1 Stealth Merge Specification (BTS-PQ-S1_FINAL_stealth_merge_plan.md)** — Rank 5, subordinate to BTS-PQ-1
6. BTS-PQ-1-A3 Repair Implementation Plan (docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md)
7. Audit Plan (tooling/AUDIT_PLAN.md)
8. Individual Skills (skills/*/SKILL.md)

## External Standards Deviations

| ID | Standard | Deviation | Rationale | Status |
|----|----------|-----------|-----------|--------|
| D-WS-01 | NIST IR 8547 | secp256k1 treated as untrusted today (not after 2030) | Harvest-now-decrypt-later threat model requires immediate PQ memo registry | Implemented |
| D-WS-02 | CNSA 2.0 | Direct migration to ML-DSA-87/ML-KEM-1024 (no P-384/P-521 intermediate) | P-384/P-521 still quantum-vulnerable; hybrid transition with both legs verified | Implemented |
| D-WS-03 | SP 800-208 | LMS used for release signing only (not consensus) | LMS stateful; release signing is offline operation with key management | Implemented |

## A3 Repair Specification Deviations

| ID | A3 Section | Deviation | Rationale | Status |
|----|------------|-----------|-----------|--------|
| D-WS-04 | §2.1 | PQ1 interim memo registry (no-fork) shipped ahead of hard fork | Close SNDL memo window early; JS + Python released months before fork | Implemented |
| D-WS-05 | §3.4 | Confidential operations deprecated with governed 12-month+ exit window | BSIP-141 Phase 1; S1 ladder mutually exclusive with exit window | Implemented |
| D-WS-06 | §5.1 | Gate G1 activates on readiness, not calendar date | Hard fork date slips if any G1 item slips; governance decision | Binding |

## S1 Stealth/Track-B Deviations

| ID | Spec | Deviation | Rationale | Status |
|----|------|-----------|-----------|--------|
| D-WS-07 | BTS-PQ-S1 | HARDFORK_STEALTH_TIME placeholder (1940630400) | Requires two human reviewers (EXT-1); actual activation by committee vote | Blocked |
| D-WS-08 | BTS-PQ-S1 | Swap operations (stealth 117, op 125) removed | V4 swap (S14) deleted; stealth_explicit_spend replaces swap logic | Implemented |
| D-WS-09 | BTS-PQ-S1 | BSIP 104-109 remapped to 112-116 (117 reserved, swap removed) | New numbering for S1 stealth BSIPs; old numbers retired | Updated |

## BTS-KA-1 Fork 3 Deviations

| ID | Spec | Deviation | Rationale | Status |
|----|------|-----------|-----------|--------|
| D-KA-01 | BTS-PQ-1-A3 §R5 | Sidepath fees in BTS → burn (no asset fee-share/referral payouts) | TEMP_ACCOUNT fee routing bypasses account_statistics and issuer fee-share; for BTS-denominated fees equals burn. For UIA-denominated sidepath fees, key-space ops waive asset fee-share explicitly. No on-chain mechanism exists to route issuer/referral shares from TEMP_ACCOUNT without new object types. | Implemented (documented) |
| D-KA-02 | BTS-PQ-1-A3 §R4 | Sidepath gating model: ops 91-94 gated on `pq_key_addressing_active` one-way latch (not `pq_serialization_active`) at evaluator `do_evaluate()` time | `hardfork_visitor.hpp` gates `pq_ops` on `pq_serialization_active` only; evaluators independently assert `get_pq_key_addressing_active()`. Zero compile-time macro gates — all gating is runtime `FC_ASSERT`. | Implemented (verified) |
| D-KA-03 | BTS-PQ-1-A3 §R4 / §6 | Op-space freeze at tag 129: no operation tags >129 | Tags 0-129 final; BSIP-158 sidepath ops occupy 91-94 (not 126-129 as RS-1 spec text mislabels). Renumbering core would be breaking consensus change — out of scope. Tags 126-129 reserved for future use only with new CEO decision + new spec. | Implemented (documented) |
| D-KA-04 | BSIP-156 | bech32m `bts1...` addresses only; legacy 40-char hex PQ key address removed | Wallet and CLI accept `bts1...` bech32m (BIP-350) over 20-byte SHA-384 PQ key hash. Legacy hex fallback removed from key-addressed transfer paths. | Implemented (verified) |

## Cross-Repo Consistency

| Component | Branch | Commit | Status |
|-----------|--------|--------|--------|
| bitshares-core | post-quantum-bitshares | 55e1a33a | Ready |
| bitshares-fc | post-quantum-bitshares | 4d8bf24 | Ready (submodule pinned) |
| bitshares-js | post-quantum-bitshares | 3277e58 | Ready |
| python-bitshares | post-quantum-bitshares | f448a1a | Ready |
| workspace (this) | master | dae9578 | Ready |

## Gate G1 Status (NOT PASSED)

### Implementation Complete (P0-Blocking)
- WP-C0: Toolchain (Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20)
- WP-C1: fc PQ crypto module (ML-DSA-87, ML-KEM-1024, SLH-DSA, hybrid, AES-256-GCM, Argon2id)
- WP-C2: Protocol variant types, account_migrate_pq, HTLC hash variant, P2P PQ key confirmation
- WP-C3: HARDFORK_BTS_PQ_1_TIME gate, PQ fee schedule, sunset guard, tx_legacy_sig_rejected
- WP-J0..J5: JS SDK revival, variant serialization, PQ memo/signing, PQ UI kit, 3.x-PQ release
- WP-P0..P2: Python SDK revival, variant serialization, PQ memo/signing, wallet v2
- WP-S1-A..H: Stealth merge, tests, genesis, compile, JS/Python serialization, wire byte-identity

### External Conditions (All Blocked)
| Condition | Description | Blocker |
|-----------|-------------|---------|
| R7-PR-01 | Mainnet replay validated | Requires production mainnet block log |
| R7-PR-02 | 30-day testnet use | Requires JS 3.x-PQ + Python 0.8-PQ released |
| R7-PR-03 | 80% witnesses committed | External governance coordination |
| R7-PR-04 | Two explorers rendering PQ txs | External infrastructure |
| PO-02 | Exchange conformance passing | External exchange integration |
| RS-12-001 | Real mainnet block log | Requires production mainnet access |

### Critical Findings Open (Phase M)
| ID | Finding | Status |
|----|---------|--------|
| BLOCKER-3 | PQ op gates use compile-time macro not on-chain latch | Open |
| BLOCKER-5 | recovery_commitment tag 80 is fee-taking no-op | Open |
| BLOCKER-6 | account_migrate_pq checks new authority not current state | Open |
| AR9-009 | Witness PQ registration optional, no post-activation floor | Open |
| AR9-019 | JS scoped_pq_format default emits PQ fields on pre-latch chains | Open |
| M-11 | Python bare except / hard-coded sizes | Open |
| M-12 | Centralize JS error messages | Open |
| M-13 | Enable dudect + 7 green days | Open |
| M-14 | Protected profile (BSIP-150) not implemented | FIXME/S16 out-of-scope |

## Build Commands

```bash
# Core
cd /workspace/repos/bitshares-core
nice -n 19 cmake --build _build -j3 --target chain_test
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=pq_memo_tests

# JS
cd /workspace/repos/bitshares-js
npm ci && npm run lint && npm run typecheck && npm test

# Python
cd /workspace/repos/python-bitshares
pip install -e . pytest
PYTHONPATH=. python3 -m pytest tests/ -v --timeout=120
```

## Push Procedure

All pushes go through git proxy: `http://github-git-auth:8084/litepresence/<repo>.git`

```bash
# Consolidate locally first
git fetch http://github-git-auth:8084/litepresence/bitshares-core.git post-quantum-bitshares
git merge --no-ff FETCH_HEAD

# Push via proxy
git push http://github-git-auth:8084/litepresence/bitshares-core.git post-quantum-bitshares:refs/heads/post-quantum-bitshares

# Verify
loc=$(git rev-parse HEAD)
rem=$(git ls-remote http://github-git-auth:8084/litepresence/bitshares-core.git refs/heads/post-quantum-bitshares | awk '{print $1}')
[ "$loc" = "$rem" ] && echo MATCH || echo MISMATCH
```