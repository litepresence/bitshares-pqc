# BTS-PQ-1-A3 Final Audit Report
**Date:** 2026-12-31  
**Auditor:** max (llm-router/max)  
**Scope:** Complete AUDIT_PLAN.md execution — Rounds 0 through 7 (36 of 56 skills)  
**Target Branch:** post-quantum-bitshares @ caf79ec9dfe74840a7db93dd924baff81eb77c7c  
**Repos:** bitshares-core, bitshares-fc, bitshares-js, python-bitshares  

---

## Executive Summary

**Gate G1 Decision: NO_GO** — The BTS-PQ-1 hard fork **cannot activate**.

The implementation code for all P0-Blocking work packages (WP-C0..C3, WP-J0..J5, WP-P0..P2) is complete and core runtime tests pass. However:

1. **8 of 8 Gate G1 external conditions are blocked** — no recorded mainnet block log, no testnet deployment, no witness commitments, no explorer integration, no exchange sandbox, no rollback rehearsal, no 7-day nightly streak.
2. **12 Critical in-tree defects remain open** — P2P swapped keys, cross-repo PQ memo wire mismatch, hybrid digest mismatch, dual-verifier refusal missing, side-channel timing leaks, CBOMs not committed, operation tags 81-85 missing, fee quote next-block format, wire corpus interop FAIL, crypto buffer memcpy/memset, bare except:, hard-coded sizes.
3. **No independent verification** — all gates self-certified by build team; no external auditor, challenger bounty, or public dashboard.

**Recommendation:** DO NOT activate hard fork. Ship PQ1 memo registry (no-fork) immediately to close the harvest-now-decrypt-later (SNDL) window. Fix all 12 Critical defects before any fork attempt. Gate G1 activates on readiness, not calendar — if any condition slips, the fork date slips with it.

---

## Audit Rounds Completed (36 skills)

| Round | Skills | Gate Result |
|-------|--------|-------------|
| 0 | compile-matrix-gate, build-feasibility-audit, code-elegance-audit, state-hash-tool-audit | GO / GO_WITH_CONDITIONS |
| 1 | pqc-crypto-primitive-audit, side-channel-timing-audit, pqc-protocol-variant-audit | GO / GO / GO_WITH_CONDITIONS |
| 2 | legacy-coexistence-invariance-audit | GO_WITH_CONDITIONS |
| 3 | consensus-determinism-audit, pqc-protocol-variant-audit (re), crypto-agility-audit, pqc-key-backup-recovery-audit, api-surface-audit | GO / GO_WITH_CONDITIONS / GO / GO_WITH_CONDITIONS / GO_WITH_CONDITIONS |
| 4 | pqc-interop-matrix, pqc-js-sdk-audit, pqc-python-sdk-audit, pqc-wallet-v2-audit, pqc-fee-economics, pqc-p2p-transport-audit, pqc-memo-registry-audit, pqc-release-supply-chain, pqc-cbom-inventory | NO_GO / GO_WITH_CONDITIONS / GO_WITH_CONDITIONS / GO / GO_WITH_CONDITIONS / GO / GO / GO_WITH_CONDITIONS / NO_GO |
| 4.5 | hardfork-activation-audit, anchor-attestation-audit, pruning-invariant-audit, cse-encoding-conformance-audit, muhash-commitment-audit, node-mode-sync-audit, state-hash-tool-audit (re) | GO_WITH_CONDITIONS (all) |
| 5 | replay-soak-audit, bsip-readiness-review, deliverable-alignment-audit, pqc-js-sdk-audit (re), pqc-python-sdk-audit (re) | GO_WITH_CONDITIONS (all) |
| 6 | formal-verification-audit, attack-tree-redteam-audit, side-channel-timing-audit, pqc-release-supply-chain, pqc-cbom-inventory, code-elegance-audit | GO_WITH_CONDITIONS (all) |
| 7 | acceptance-criteria-audit, production-readiness-gate, audit-director | GO_WITH_CONDITIONS / NO_GO / GO_WITH_CONDITIONS |

---

## Critical Defects Blocking Gate G1 (12 items)

| ID | Source | Finding | Location |
|----|--------|---------|----------|
| PT-04/05 | pqc-p2p-transport-audit | Swapped initiator/responder pub keys in derive_p2p_session_key → peers derive different PQ session keys; AES-256-GCM auth fails | node.cpp:2473-2479, hybrid.cpp:174-203 |
| DA-13 | deliverable-alignment-audit | C++ pq_memo includes sender_key_id+recipient_key_id (64B); Python/JS omit them → cross-repo memo decryption broken | pq_memo.cpp:76-94, memo.py:178-185, pq_memo.js:215-222 |
| DA-11 | deliverable-alignment-audit | Hybrid leg digest: C++ SHA-384 (48B), Python SHA-384[:32] (32B), JS none → hybrid signature interop broken | pq_authorization.cpp:126-143, transactionbuilder.py:47-57 |
| DA-20 | deliverable-alignment-audit | Python pq_key_id() uses SHA-256 vs C++ SHA-384[:32] | variants.py:484, pq_key.cpp:117-125 |
| ECDH/ML-DSA/ML-KEM dudect | side-channel-timing-audit | Constant-time NOT established: ECDH wNAF table reads, ML-DSA signing, ML-KEM encaps/decaps all failed 1M dudect (p=0); nightly CI doesn't run dudect | elliptic_secp256k1.cpp:94-108, dudect_pq_timing_test.cpp:88-138, nightly-pq.yml |
| PQ-DV-01/02/03 | pqc-crypto-primitive-audit | Dual verifier logs disagreement at warning not error; witness_node doesn't refuse block production when dual verification unavailable; primary-only fallback accepted | pq_verifier.cpp:181-182, db_block.cpp:529-533/670-674, pq_verifier.hpp:37-41 |
| RS-05/CBOM-09 | pqc-release-supply-chain/pqc-cbom-inventory | No CBOM.json committed in ANY of 4 repos; generate_cbom.py exists but outputs never generated/committed; CI validate-cbom references non-existent repos/*/cyclonedx.json | repos/*/cyclonedx.json (missing) |
| PV-08/FE-09 | pqc-protocol-variant-audit/pqc-fee-economics | Operation tags 81-85 (BTS-KA-1 Fork 3 ops) missing from operation-tags.csv — CSV must be append-only | operation-tags.csv (missing tags 81-85) |
| JS-R5-06/PY-R5-06 | pqc-js-sdk-audit/pqc-python-sdk-audit | Wire corpus interop FAIL: JS 6/13 fail/skip, Python 4/8 FAIL + 13/13 case name mismatch; JS serializer not regenerated from core | lib/serializer/src/operations.js, variants.py |
| FE-07/JS-R5-01/PY-R5-01 | pqc-fee-economics/pqc-js-sdk-audit/pqc-python-sdk-audit | get_required_fees uses current format not next-block format (serialization_format_for_block(head_block_num()+1)) | api.cpp, TransactionBuilder.js, transactionbuilder.py |
| CE-cont-01 | code-elegance-audit | memcpy on ML-KEM-1024 derived session keys in stcp_socket.cpp:349-354 (not zeroized, not constant-time); memset on nonce buffers compiler may optimize away | stcp_socket.cpp:142-144,227-228,349-354 |
| BSIP-150 | bsip-readiness-review | Protected profile not implemented; AX-R18 formal model not implemented (TLC unavailable) | BSIP-150-protected-profile.md |

---

## Gate G1 External Conditions (8/8 BLOCKED)

| Condition | Status | Evidence |
|-----------|--------|----------|
| Core RC mainnet replay | BLOCKED | No recorded mainnet block log; tooling/replay_mainnet_log.py only tested on synthetic log |
| JS 3.x-PQ 30-day testnet | BLOCKED | Not published to npm; no testnet deployment; wire corpus FAIL |
| Python 0.8-PQ 30-day testnet | BLOCKED | Not published to PyPI; no testnet deployment; wire corpus FAIL |
| 80% witness commitment | BLOCKED | No on-chain commitment tracking mechanism; cannot measure % vote weight with PQ keys |
| Two explorers render PQ | BLOCKED | Zero explorer operators integrated for PQ transaction rendering |
| Exchange conformance | BLOCKED | No sandbox executed; no conformance test suite defined |
| Rollback rehearsal | BLOCKED | No execution on testnet; only draft procedures in docs/working/ |
| 7-nightly-green streak | BLOCKED | nightly-pq.yml dudect env-gated off (BTS_RUN_PQ_TIMING_TESTS not set); 0 green days |

---

## What Works (Verified)

- **Core toolchain**: Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20, AWS-LC — witness_node builds
- **FC PQ crypto module**: ML-DSA-87, ML-KEM-1024, SLH-DSA-128s/256s, hybrid SP 800-56C, AES-256-GCM, Argon2id — KATs pass on OpenSSL 3.5 backend
- **Protocol variants**: public_key_type (33B), signature_type (65B) restored; pq_public_key_type (tags 0-3), pq_signature_type envelope; account_migrate_pq op added
- **Consensus**: HARDFORK_BTS_PQ_1_TIME gate; PQ fee schedule; fork-gated sunset guard; tx_legacy_sig_rejected exception
- **P2P**: PQ key confirmation message (type 5098); AES-256-GCM record layer after rekey_with_pq_secret
- **Core tests PASS**: pq_memo_tests 9/9, governance_invariant_tests 4/4, operation_unit_tests 15/15, p2p_node_tests 4/4, pq_signature_store_tests 19/19, pq_witness_tests 5/5
- **Client libraries**: bitshares-js 3.x-PQ serializer (62 tests), python-bitshares 0.8-PQ (73 tests) — PQ signing, PQ memos, wallet v2 (Argon2id + AES-256-GCM), brainkey PQ derivation
- **Formal model**: Python BFS model passes all 13 configs; TLA+ spec exists; TLC cross-check runs in CI (ci.yml)
- **Attack tree**: All 20 attacks priced in docs/attack-tree.md
- **Release signing**: Dual LMS + ML-DSA-87 via SoftHSM PKCS#11; tooling/release_sign.py + verify_release.py work
- **Reproducible builds**: 3-way comparison in CI with SOURCE_DATE_EPOCH pinned
- **Supply chain**: npm provenance (--provenance), PyPI trusted publishing (OIDC) — workflows exist

---

## Priority Fix Order (Before Any Fork Attempt)

1. **P2P swapped keys** (PT-04/05) — Fix parameter order in derive_p2p_session_key call
2. **Cross-repo PQ memo wire format** (DA-13) — Align C++/Python/JS memo envelope (sender_key_id + recipient_key_id)
3. **Hybrid digest mismatch** (DA-11) — Standardize on SHA-384 (48B) across all repos for hybrid leg
4. **Dual-verifier refusal** (PQ-DV-01/02/03) — Change warning to error; witness_node must refuse block production when dual verification unavailable
5. **CBOMs committed** (RS-05/CBOM-09) — Run generate_cbom.py for all 4 repos; commit cyclonedx.json; fix CI validate-cbom paths
6. **Operation tags 81-85** (PV-08) — Append to operation-tags.csv (append-only per Spec §2.3)
7. **Wire corpus interop** (JS-R5-06/PY-R5-06) — Regenerate JS serializer from core C++ reflector; fix Python serializer PQ variants
8. **Fee quote next-block format** (FE-07) — Change get_required_fees to use serialization_format_for_block(head_block_num()+1)
9. **Crypto buffer memcpy/memset** (CE-cont-01) — Replace with OPENSSL_cleanse / secure zeroized copy
10. **Bare except: / hard-coded sizes** (CE-cont-02/03) — Fix Python bitshares.py:2195; replace "2592 bytes" with fc::ML_DSA_87_PUBLIC_KEY_SIZE
11. **Centralize JS error messages** (CE-cont-04/05) — 12x "already finalized", 5x "Checksum did not match"
12. **Enable dudect + 7 green days** (SC-08/PR-08) — Set BTS_RUN_PQ_TIMING_TESTS=1 in nightly-pq.yml; achieve 7 consecutive green days

---

## Artifacts Produced

All audit JSON outputs in `build/audit-round-N/`:

- Round 0: compile-matrix-gate, build-feasibility-audit, code-elegance-audit, state-hash-tool-audit
- Round 1: pqc-crypto-primitive-audit, side-channel-timing-audit, pqc-protocol-variant-audit
- Round 2: legacy-coexistence-invariance-audit
- Round 3: consensus-determinism-audit, pqc-protocol-variant-audit, crypto-agility-audit, pqc-key-backup-recovery-audit, api-surface-audit
- Round 4: pqc-interop-matrix, pqc-js-sdk-audit, pqc-python-sdk-audit, pqc-wallet-v2-audit, pqc-fee-economics, pqc-p2p-transport-audit, pqc-memo-registry-audit, pqc-release-supply-chain, pqc-cbom-inventory
- Round 4.5: hardfork-activation-audit, anchor-attestation-audit, pruning-invariant-audit, cse-encoding-conformance-audit, muhash-commitment-audit, node-mode-sync-audit, state-hash-tool-audit
- Round 5: replay-soak-audit, bsip-readiness-review, deliverable-alignment-audit, pqc-js-sdk-audit, pqc-python-sdk-audit
- Round 6: formal-verification-audit, attack-tree-redteam-audit, side-channel-timing-audit, pqc-release-supply-chain, pqc-cbom-inventory, code-elegance-audit
- Round 7: acceptance-criteria-audit, production-readiness-gate, audit-director

Running log: `build/AUDIT_PROGRESS.md`  
Final director aggregation: `build/audit-round-7/audit-director.json`

---

## Baseline Verification

All rounds: `baseline_commit == post_commit == caf79ec9dfe74840a7db93dd924baff81eb77c7c`  
**Auditor commits: 0** — verified no auditor committed code during audit rounds.

---

## Sign-off

**Auditor:** max (llm-router/max)  
**Date:** 2026-12-31T16:30:00Z  
**Gate G1:** NO_GO — Fork activation must slip until all Critical defects close and external conditions resolve.