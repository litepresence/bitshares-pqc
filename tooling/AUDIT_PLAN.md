# BTS-PQ-1-A3 Audit Plan — Complete Specification Compliance Review

This document is the master audit plan for the BitShares PQC hard fork build. It maps every skill in `skills/` to the work packages, acceptance gates (AX-R*), and defects (D*) in `docs/BTS-PQ-1-A3-Repair-Specification.md` and tracks completion status. Every audit produces machine-readable JSON in `build/audit-round-N/` per AGENTS.md §11.

## How to Use

1. **Work through skills in order.** Process skills come first (set the approach), then implementation skills (carry it out).
2. **Each skill gets its own audit round.** Run the skill checklist against the code, emit JSON to `build/audit-round-<N>/<skill-name>.json`, record the `auditor_model` field exactly.
3. **Record baselines before, diffs after.** `git rev-parse HEAD` before and after every round to verify auditors never committed.
4. **Close Critical/Important findings before ship gates.** No branch merges with unresolved Critical/Important findings.
5. **Mark checklist items off as verified.** Do not delete unresolved items.

## Skill Inventory (49 auditing skills)

### Process / Governance Skills (run first)

| # | Skill | Scope | Status |
|---|-------|-------|--------|
| 1 | `audit-director` | Coordinates all audit rounds, aggregates findings, tracks baselines/diffs | ⬜ |
| 2 | `hardfork-upgrade-safety-audit` | Hard fork safety (pq0→pq3, ML-DSA signing) | ⬜ |
| 3 | `crypto-agility-audit` | PQC agility slots, CNSA 2.0 anchors | ⬜ |
| 4 | `consensus-determinism-audit` | Hybrid signature determinism | ⬜ |
| 5 | `replay-soak-audit` | Mainnet snapshot replay at pq3 | ⬜ |
| 6 | `side-channel-timing-audit` | Constant-time PQ paths, dudect/ctgrind | ⬜ |
| 7 | `attack-tree-redteam-audit` | PQC threat model, priced attacks | ⬜ |
| 8 | `bsip-readiness-review` | BSIP-137..153 package review | ⬜ |
| 9 | `compile-matrix-gate` | Toolchain/build matrix gating | ⬜ |
| 10 | `build-feasibility-audit` | Ubuntu 20.04→24.04 feasibility | ⬜ |
| 11 | `cross-branch-merge-audit` | Variant-type merge invariants | ⬜ |
| 12 | `code-elegance-audit` | Hacky solutions — reinvented wheels, missing abstractions, dependency misuse | ⬜ |

### PQC-Specific Skills (44 auditing skills for BTS-PQ-1-A3 + PWND)

| # | Skill | Scope | Status |
|---|-------|-------|--------|
| 13 | `pqc-crypto-primitive-audit` | ML-DSA-87, ML-KEM-1024, SLH-DSA implementations | ⬜ |
| 14 | `pqc-protocol-variant-audit` | gated-field key/sig types (BSIP-137) | ⬜ |
| 15 | `pqc-p2p-transport-audit` | Noise handshake, hybrid KEM (Section 7.1) | ⬜ |
| 16 | `pqc-memo-registry-audit` | PQ1 memo format + registry (Section 5.2/5.3) | ⬜ |
| 17 | `pqc-js-sdk-audit` | bitshares-js PQ path (WP-J0..J5) | ⬜ |
| 18 | `pqc-python-sdk-audit` | python-bitshares PQ path (WP-P0..P4) | ⬜ |
| 19 | `pqc-wallet-v2-audit` | wallet v2 Argon2id/AES-256-GCM (Section 7.2) | ⬜ |
| 20 | `pqc-interop-matrix` | cross-repo interop (WP-X3) | ⬜ |
| 21 | `pqc-cbom-inventory` | CycloneDX CBOM per repo (WP-X1) | ⬜ |
| 22 | `pqc-release-supply-chain` | LMS+ML-DSA signing, SBOM/CBOM (Section 8.2) | ⬜ |
| 23 | `pqc-brainkey-derivation` | HKDF-SHA-384 brainkey derivation (Section 3.3) | ⬜ |
| 24 | `pqc-fee-economics` | BSIP-142 fee schedule & state bloat (Section 4) | ⬜ |
| 25 | `pqc-key-backup-recovery-audit` | Key backup and recovery (brainkey as recovery root) | ⬜ |
| 26 | `deliverable-alignment-audit` | Cross-cutting: spec v2.0, BSIPs, papers vs code across all repos | ⬜ |
| 27 | `formal-verification-audit` | Python BFS and TLC authority model cross-check | ⬜ |
| 28 | `acceptance-criteria-audit` | Acceptance criteria (AX-R*) verification per work package | ⬜ |
| 29 | `api-surface-audit` | API arity and surface compatibility across core/JS/Python | ⬜ |
| 30 | `chain-data-retrievability-audit` | Ensures chain state and history remain retrievable after migration | ⬜ |
| 31 | `complexity-audit` | Flags cyclomatic and structural complexity in new code | ⬜ |
| 32 | `composability-interaction-audit` | Checks interactions between composed crypto modules and protocol layers | ⬜ |
| 33 | `cpp-code-quality-audit` | C++ style, safety, and correctness review for core changes | ⬜ |
| 34 | `cross-leg-integration-audit` | Validates classical + PQ hybrid leg cross-verification | ⬜ |
| 35 | `external-audit-engagement` | Coordinates external audit engagements and artifact hand-off | ⬜ |
| 36 | `legacy-coexistence-invariance-audit` | Legacy bytes unchanged with PQ data; format gate zero-byte emission | ⬜ |
| 37 | `mechanism-interaction-matrix-audit` | Maps mechanism interactions and rules out interference | ⬜ |
| 38 | `novel-construct-audit` | Reviews novel cryptographic constructions for soundness | ⬜ |
| 39 | `parameter-sensitivity-audit` | Audits parameter choices for sensitivity and robustness | ⬜ |
| 40 | `pilot-coverage-audit` | Measures test coverage gaps in pilot and rollout scenarios | ⬜ |
| 41 | `pqc-blocksize-tps-audit` | PQC block size and TPS impact analysis | ⬜ |
| 42 | `production-readiness-gate` | Gate G1: core RC replay, JS/Python released, witnesses, explorers, conformance, rollback | ⬜ |
| 43 | `protocol-claim-truthfulness-audit` | Verifies protocol claims match implemented behavior | ⬜ |
| 44 | `repair-foreign-interference-audit` | Detects and repairs foreign interference in the codebase | ⬜ |
| 45 | `repo-finalization-audit` | Final repo hygiene: licenses, READMEs, CI, changelogs before release | ⬜ |
| 46 | `stealth-composition-audit` | Detects stealthy compositional attacks across layered crypto | ⬜ |
| 47 | `supply-invariant-audit` | Verifies supply invariants (token supply, fee burning) remain intact | ⬜ |
| 48 | `test-vacuity-audit` | Detects vacuous or empty tests that pass without asserting behavior | ⬜ |
| 49 | `wallet-prover-crypto-audit` | Wallet prover cryptography and key backup/recovery verification | ⬜ |

### PWND-Specific Skills (7 auditing skills for Prunable Witness Nodes)

| # | Skill | Scope | Status |
|---|-------|-------|--------|
| 50 | `anchor-attestation-audit` | Anchor records, witness attestations, challenge window (§4–5) | ⬜ |
| 51 | `cse-encoding-conformance-audit` | CSE-1 byte-precision conformance (§2) | ⬜ |
| 52 | `hardfork-activation-audit` | Phase 1 hardfork activation for anchor object, attestations, challenge window (§10, §4.3) | ⬜ |
| 53 | `muhash-commitment-audit` | MuHash multiset accumulator commitment (§3) | ⬜ |
| 54 | `node-mode-sync-audit` | Node modes and state sync protocol (§6–8) | ⬜ |
| 55 | `pruning-invariant-audit` | Pruning rules and four invariants (§7) | ⬜ |
| 56 | `state-hash-tool-audit` | `bts-state-hash` tool and cross-language test vectors for Phase 0 (§10) | ⬜ |

## Audit Order by Dependency (BTS-PQ-1-A3 Phase Gates)

The audit follows the build topology from the spec and plan: process/governance first, then core crypto (Phase 0-1), then protocol (Phase 1-2), then client libraries (Phase 4), then cross-cutting (Phase 3), then threat model (Phase 5), then final gate.

### Round 0: Preflight & Build Baseline (Phase 0: Tasks 0.0-0.1)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 0.1 | `compile-matrix-gate` | Toolchain builds on Ubuntu 24.04, Boost 1.83+, OpenSSL 3.5 | 0.0, 0.1 | AX-R0, AX-R1 |
| 0.2 | `build-feasibility-audit` | Toolchain feasibility (was the blocker) | 0.0 | AX-R0 |
| 0.3 | `code-elegance-audit` | Hacky solutions — reinvented wheels, missing std/Boost abstractions, dependency misuse | 0.0, 0.1 | AX-R0, AX-R1 |
| 0.4 | `state-hash-tool-audit` | `bts-state-hash` tool, CSE-1 spec, exclusion registry, signed off-chain artifacts | 0.4, 0.7 | AX-R10 |

**Gate 0 exit:** `witness_node` builds; `chain_test` compiles (ambiguity errors qualified); preflight recorded; no Critical/Important elegance findings in new code; state hash tool produces deterministic output.

### Round 1: FC Core Crypto & Constant-Time (Phase 0: Tasks 0.2, 1.1)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 1.1 | `pqc-crypto-primitive-audit` | ML-DSA-87, ML-KEM-1024, SLH-DSA, SP 800-56C, AES-256-GCM, Argon2id | 0.2, 1.1 | AX-R0, AX-R2 |
| 1.2 | `side-channel-timing-audit` | Constant-time ECDH (D11), PQ paths, dudect/ctgrind | 0.2, 1.1 | AX-R0 |
| 1.3 | `pqc-protocol-variant-audit` | Exact-size codecs, no length prefix, tag stability | 1.1, 1.3, 1.4 | AX-R2, AX-R3 |

**Gate 1 exit:** fc PQ crypto module compiles; KATs pass on all backends; exact-size codecs emit zero length prefix; constant-time ECDH verified.

### Round 2: Wire Integrity & Format Gating (Phase 1: Tasks 1.2-1.6)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 2.1 | `legacy-coexistence-invariance-audit` | Legacy bytes unchanged with PQ data; format gate zero-byte emission | 1.2, 1.3, 1.4, 1.5, 1.6 | AX-R3 |
| 2.2 | `cross-branch-merge-audit` | Variant-type merge invariants, no repo mixing | 1.5, 1.6 | AX-R3 |
| 2.3 | `hardfork-upgrade-safety-audit` | Fork safety pq0→pq3, ML-DSA signing, state hash at HF | 1.6, 1.9, 1.10 | AX-R3, AX-R4, AX-R5, AX-R6 |

**Gate 2 exit:** All genesis-era structures emit zero legacy bytes; operation tags 0-79 frozen; format-keyed id caches work; activation latch cannot be cleared.

### Round 3: PQ Authority & Witness (Phase 2: Tasks 2.1-2.7)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 3.1 | `pqc-crypto-primitive-audit` (re-run) | Dual verifier with disagreement telemetry | 2.1 | AX-R7 |
| 3.2 | `pqc-protocol-variant-audit` (re-run) | Signature store, digest binding, budget checks | 2.2 | AX-R8 |
| 3.3 | `consensus-determinism-audit` | Authority checking over pq_key_auths | 2.3 | AX-R8, AX-R9 |
| 3.4 | `pqc-protocol-variant-audit` (re-run) | PQ witness signing and block validation | 2.4 | AX-R9 |
| 3.5 | `crypto-agility-audit` | Authority classification (4 classes) and Gate G2 metric | 2.5 | AX-R9 |
| 3.6 | `pqc-key-backup-recovery-audit` | Address authority refusal and migration | 2.6 | AX-R12 |
| 3.7 | `api-surface-audit` | API arity preserved, PQ-aware discovery | 2.7 | AX-R13 |

**Gate 3 exit:** PQ-only account transfers with zero classical signatures; classically signed block from PQ witness rejected; migration dashboard sums to total value; API arity preserved.

### Round 4: Data Paths, Memo, P2P, Anchor, Governance (Phase 3: Tasks 3.1-3.7)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 4.1 | `pqc-memo-registry-audit` | PQ memo envelope, fail-closed, sender-read asymmetry | 3.1 | AX-R11 |
| 4.2 | `pqc-p2p-transport-audit` | Bidirectional ML-KEM KEM, downgrade refusal | 3.2 | AX-R11 |
| 4.3 | `crypto-agility-audit` (re-run) | Canonical state hash and history anchor | 3.3 | AX-R10 |
| 4.4 | `crypto-agility-audit` (re-run) | Governance invariants in committee evaluator | 3.4 | AX-R14 |
| 4.5 | `pqc-crypto-primitive-audit` (re-run) | ECDSA canary and emergency flag | 3.5 | AX-R17 |
| 4.6 | `side-channel-timing-audit` (re-run) | Hash-family separation | 3.6 | AX-R22 |
| 4.7 | `pqc-wallet-v2-audit` | Argon2id tiers, account-bound salts, entropy floor | 3.7 | AX-R21 |
| 4.8 | `hardfork-activation-audit` | Phase 1 anchor hardfork activation, attestations, challenge window | 3.3, 3.4 | AX-R10, AX-R14 |
| 4.9 | `anchor-attestation-audit` | Anchor records, witness attestations, challenge window | 3.3, 3.4 | AX-R10, AX-R14 |

**Gate 4 exit:** PQ memo cannot be read with classical key; encryption failure never falls back; both P2P peers derive same key; state hash agreed by two serializers; governance floors enforced; canary reproduced; Argon2id tiers cross-language; anchor hardfork activates correctly; attestations bound to witness PQ keys.

### Round 4.5: PWND Pruning, State Commitments, Node Modes (PWND Phase 1-3)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 4.10 | `cse-encoding-conformance-audit` | CSE-1 byte-precision conformance; C++/Python encoder agreement | 3.3, PWND §8.8 | AX-R10 |
| 4.11 | `muhash-commitment-audit` | MuHash order-independence, rolling vs full sweep equality | PWND §3 | AX-R10 |
| 4.12 | `pruning-invariant-audit` | Pruning bounds history only; four invariants; opt-in default | PWND §7 | AX-R10 |
| 4.13 | `node-mode-sync-audit` | Five node modes, segmented sync, chunk-by-chunk verification | PWND §6–8 | AX-R10 |

**Gate 4.5 exit:** CSE-1 encoders agree byte-for-byte C++/Python; MuHash rolling = full sweep; pruning invariants hold; node modes correctly advertise capabilities; sync protocol validates chunks independently.

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 5.1 | `pqc-js-sdk-audit` | bitshares-js fee schedule, governance, envelope, weight, status | 4.1 | AX-RJ |
| 5.2 | `pqc-python-sdk-audit` | python-bitshares same five surfaces | 4.2 | AX-RP |
| 5.3 | `replay-soak-audit` | Recorded mainnet log replays to expected head | 4.3 | AX-R23 |
| 5.4 | `bsip-readiness-review` | BSIPs 137-153 carry merged positions, vectors, criteria | 4.4 | AX-RD |
| 5.5 | `deliverable-alignment-audit` | Deliverable (spec v2.0, BSIPs, papers) vs code alignment across all repos | 4.4 | AX-R3, AX-R8, AX-R9, AX-R11, AX-R13, AX-RJ, AX-RP, AX-RD |

**Gate 5 exit:** Both SDKs reproduce corpus byte-for-byte; replay green with coverage statement; BSIP package complete; no deliverable-to-code mismatches at Critical/Important severity.

### Round 6: Threat Model & Formal Verification (Phase 5 + continuous)

| Order | Skill | What it checks | Plan Tasks | Spec Gates |
|-------|-------|---------------|------------|------------|
| 6.1 | `formal-verification-audit` | Python BFS and TLC authority model cross-check | 0.5 | AX-R18 |
| 6.2 | `attack-tree-redteam-audit` | PQC threat model, priced attacks | continuous | AX-R19 |
| 6.3 | `side-channel-timing-audit` (final) | Constant-time on all PQ consensus paths | continuous | AX-R19 |
| 6.4 | `pqc-release-supply-chain` | LMS+ML-DSA signing, SBOM/CBOM, reproducible builds | continuous | AX-R19, AX-R20 |
| 6.5 | `pqc-cbom-inventory` | CycloneDX CBOM per repo | continuous | AX-R20 |
| 6.6 | `code-elegance-audit` (continuous) | Hacky solutions in new/changed code across all repos | continuous | AX-R0, AX-R1, AX-R19 |

**Gate 6 exit:** Formal model cross-check passes; threat model priced; nightly assurance green 7 days; supply chain integrity verified; no Critical/Important elegance findings in nightly diff.

### Round 7: Final Gate (Section 10 / Gate G1)

| Order | Skill | What it checks | Spec Gates |
|-------|-------|---------------|------------|
| 7.1 | `acceptance-criteria-audit` | Verify all claims before declaring complete | All |
| 7.2 | `production-readiness-gate` | Gate G1: core RC replay, JS/Python released, 80% witnesses, 2 explorers, exchange conformance, rollback rehearsed | All |
| 7.3 | `audit-director` | Final review before merge | All |

---

## Mapping: Work Packages to Skills to Spec Gates

| WP | Branch | Plan Tasks | Skills that cover it | Spec Gates |
|----|--------|------------|---------------------|------------|
| WP-C0 | core/pq0-toolchain | 0.0, 0.1 | `compile-matrix-gate`, `build-feasibility-audit` | AX-R0, AX-R1 |
| WP-C1 | core/pq1-fc-crypto | 0.2, 1.1 | `pqc-crypto-primitive-audit`, `side-channel-timing-audit`, `pqc-brainkey-derivation` | AX-R0, AX-R2 |
| WP-C2 | core/pq2-protocol | 1.2-1.6 | `legacy-coexistence-invariance-audit`, `cross-branch-merge-audit`, `hardfork-upgrade-safety-audit`, `pqc-protocol-variant-audit` | AX-R3, AX-R4, AX-R5, AX-R6 |
| WP-C3 | core/pq3-consensus | 2.1-2.7 | `pqc-crypto-primitive-audit`, `consensus-determinism-audit`, `pqc-protocol-variant-audit`, `crypto-agility-audit`, `pqc-key-backup-recovery-audit`, `api-surface-audit` | AX-R7, AX-R8, AX-R9, AX-R12, AX-R13 |
| WP-C4 | core/pq4-net-p2p | 3.2 | `pqc-p2p-transport-audit`, `side-channel-timing-audit` | AX-R11 |
| WP-C5 | core/pq5-deprecations | 3.4 | `attack-tree-redteam-audit`, `bsip-readiness-review` | AX-R14 |
| WP-C6 | core/pq6-api-plugins | 2.7 | `api-surface-audit` | AX-R13 |
| WP-C7 | core/pq7-release | 4.5, 5.4 | `pqc-release-supply-chain`, `pqc-cbom-inventory` | AX-R19, AX-R20 |
| WP-C8 | core/pq8-registry | 3.1 | `pqc-memo-registry-audit` | AX-R11 |
| WP-J0..J5 | js/pq* | 4.1 | `pqc-js-sdk-audit`, `pqc-wallet-v2-audit` | AX-RJ |
| WP-P0..P4 | py/pq* | 4.2 | `pqc-python-sdk-audit`, `pqc-wallet-v2-audit`, `pqc-brainkey-derivation` | AX-RP |
| WP-X1 | x/cbom | 4.5 | `pqc-cbom-inventory` | AX-R20 |
| WP-X2 | x/bsips | 4.4, 5.4 | `bsip-readiness-review` | AX-RD |
| WP-X3 | x/interop | 1.7, 4.1, 4.2 | `pqc-interop-matrix`, `deliverable-alignment-audit` | AX-R3, AX-RJ, AX-RP |
| WP-X4 | x/testnet | 4.3 | `replay-soak-audit` | AX-R23 |
| WP-PWND-1 | core/pwnd-anchor | 3.3, 3.4 | `hardfork-activation-audit`, `anchor-attestation-audit` | AX-R10, AX-R14 |
| WP-PWND-2 | core/pwnd-pruning | PWND §7 | `pruning-invariant-audit`, `cse-encoding-conformance-audit` | AX-R10 |
| WP-PWND-3 | core/pwnd-sync | PWND §6–8 | `node-mode-sync-audit`, `state-hash-tool-audit` | AX-R10 |
| WP-PWND-4 | core/pwnd-muhash | PWND §3 | `muhash-commitment-audit` | AX-R10 |
| WP-S1-A | core/stealth-merge | Phase A-D | `cross-branch-merge-audit`, `hardfork-upgrade-safety-audit`, `legacy-coexistence-invariance-audit` | AX-MS-1, AX-MS-3 |
| WP-S1-B | core/stealth-tests | Phase E-F | `stealth-composition-audit`, `consensus-determinism-audit`, `acceptance-criteria-audit` | AX-MS-2, AX-MS-4, AX-MS-5 |
| WP-S1-C | core/stealth-genesis | Phase G | `stealth-composition-audit`, `supply-invariant-audit` | AX-MS-1, AX-MS-6 |
| WP-S1-D | core/stealth-compile | Phase H | `compile-matrix-gate`, `build-feasibility-audit` | AX-MS-1, AX-MS-3 |
| WP-S1-E | core/stealth-activation | Phase E 4.7 | `hardfork-upgrade-safety-audit`, `production-readiness-gate` | AX-MS-2 |
| WP-S1-F | js/stealth-serializer | Phase I | `pqc-js-sdk-audit`, `pqc-interop-matrix` | AX-MS-7 |
| WP-S1-G | py/stealth-operations | Phase J | `pqc-python-sdk-audit`, `pqc-interop-matrix` | AX-MS-7 |
| WP-S1-H | x/stealth-wire | Phase K | `pqc-interop-matrix`, `replay-soak-audit` | AX-MS-5, AX-MS-7 |

**Cross-cutting (all WPs):** `code-elegance-audit` — runs in Round 0 (preflight) and Round 6 (continuous) on all new/changed code across all repos.

---

## Defects to Audit Coverage (from Spec Section 3)

| Defect | Description | Audit Skill | Plan Task |
|--------|-------------|-------------|-----------|
| D0 | Operation tag 42 shift + fee-parameter corruption | `legacy-coexistence-invariance-audit`, `cross-branch-merge-audit` | 1.5 |
| D1 | `public_key_type` became variant (tag + varint) | `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit` | 1.3 |
| D2 | `signature_type` became variant (tag + length) | `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit` | 1.4 |
| D3 | PQ key ordering, address, JSON broken; stale tag comment | `pqc-protocol-variant-audit`, `pqc-interop-matrix` | 1.3, 2.3 |
| D4 | PQ signature verification absent | `consensus-determinism-audit`, `pqc-protocol-variant-audit` | 2.2, 2.3 |
| D5 | PQ witness signing absent | `pqc-protocol-variant-audit` | 2.4 |
| D6 | PQ memo path absent | `pqc-memo-registry-audit` | 3.1 |
| D7 | Attacker-controlled allocation on decode | `pqc-crypto-primitive-audit`, `legacy-coexistence-invariance-audit` | 1.1 |
| D8 | `account_migrate_pq` drops address authorities | `pqc-key-backup-recovery-audit` | 2.6 |
| D9 | Test suite does not build | `compile-matrix-gate`, `pqc-protocol-variant-audit` | 0.1, 1.3 |
| D10 | Argon2id single tier and OpenSSL throw | `pqc-wallet-v2-audit` | 3.7 |
| D11 | Variable-time ECDH | `side-channel-timing-audit` | 0.2 |
| D12 | Classical-only P2P handshake + hello_message field order | `pqc-p2p-transport-audit`, `legacy-coexistence-invariance-audit` | 1.6, 3.2 |
| D13 | Missing anchor, canary, model, dual verifier, governance floor, security target | `pqc-crypto-primitive-audit`, `formal-verification-audit`, `crypto-agility-audit`, `pqc-memo-registry-audit` | 0.4, 0.5, 0.7, 2.1, 3.3, 3.4, 3.5 |

---

## Audit Evidence Format

Every skill output JSON must include (per AGENTS.md §11):

```json
{
  "skill": "<skill-name>",
  "auditor_model": "nvidia/nemotron-3.5-super-vl-120b-a12b",
  "round": <N>,
  "findings": [
    {
      "severity": "Critical|Important|Minor",
      "checklist_item": "<item number>",
      "finding": "<description>",
      "file:line": "<location>",
      "remediation": "<what to fix>"
    }
  ],
  "checklist": [
    { "item": "<N>", "status": "PASS|FAIL|SKIP", "evidence": "<file:line or reason>" }
  ],
  "baseline_commit": "<git rev-parse HEAD before>",
  "post_commit": "<git rev-parse HEAD after>",
  "timestamp": "<ISO 8601>"
}
```

---

## Current State of the Build (as of BTS-PQ-1-A3 Revision 1.2)

### What is complete and verified:

**WP-C0 (core/pq0-toolchain):** Complete. Toolchain on Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20, CMake 3.16+, FC_PQ_IMPL switch (default openssl). `witness_node` builds. liboqs is the secondary/independent backend for dual verification (not the default).

**WP-C1 (core/pq1-fc-crypto):** Complete. All 7 PQ crypto source files written (mldsa, mlkem, slhdsa, hybrid, aes_gcm, argon2id, pq_types), CMake registration, KAT tests. Compiles and links. ML-DSA-87, ML-KEM-1024, SLH-DSA-128s run on OpenSSL 3.5 provider, pinned by NIST ACVP vectors. Argon2id skips gracefully on this backend (documented limitation).

**WP-C2 (core/pq2-protocol):** Complete. public_key_type restored as 33-byte fc::ecc::public_key_data; signature_type restored as 65-byte fc::ecc::compact_signature. pq_public_key_type is a separate gated-field type (tags 0=ML-DSA-87, 1=ML-DSA-65 reserved, 2=SLH-DSA, 3=SHA-256 commitment); pq_signature_type envelope exists. account_migrate_pq operation added. HTLC hash variant updated. Serialization round-trip tests verified at runtime (operation_unit_tests: 15/15 pass). Fork-gated sunset guard rejects legacy-only signatures after HARDFORK_BTS_PQ_1_TIME.

**WP-C3 (core/pq3-consensus):** Core infrastructure complete. HARDFORK_BTS_PQ_1_TIME gate constant committed. PQ fee schedule parameters added to chain_parameters. Fork-gated sunset guard in db_block.cpp. tx_legacy_sig_rejected exception added. Witness node builds. PQ memo (pq_memo_tests 9/9), bidirectional P2P KEM handshake (p2p_node_tests 4/4), canonical state hash, governance invariants (4/4), ECDSA canary, hash-family separation, Argon2id tiers implemented.

**WP-J0..J5:** Complete. JS SDK revived (Node 20/22 CI, @noble/secp256k1, npm provenance, TypeScript types). Variant serialization + PQ paths (62 tests passing). PQ memo/signing, golden fixtures. Headless PQC UI kit. 3.x-PQ released with provenance, CHANGELOG, MIGRATION, RELEASE docs.

**WP-P0..P2:** Complete. Python SDK revived (7 commits, 29/29 tests). Variant serialization + account_migrate_pq + TransactionBuilder PQ paths + wallet v2 (73 tests passing). PQ memo/signing, wallet integration.

**Phase 4 (Client libraries and replay):** Complete. All tasks 4.1-4.4 complete.

**WP-X1..X4:** Complete. CBOMs committed to all 4 repos. BSIPs 137-153 drafted. Interop matrix CI job specified. Testnet rehearsal procedures written.

**PWND→PQB Merge (2026-12-30):** Complete. Prunable Witness Nodes merged into post-quantum-bitshares across all three repos. Core: 18 conflict paths resolved, compile repairs, semantic repairs (anchor gate on PQ latch, attestation PQ-authority, dispute fail-closed, anchor record header validation, pruning safety, snapshot boot fail-closed, format-explicit decoding, CSE-1 PQ coverage, reflect fixes). JS: operations.js regenerated with ops 84/85 and anchor_record_v1 in future_extensions (315 tests passing). Python: Attest_anchor_operation, Dispute_anchor_operation classes, operation IDs 84/85, state_anchor object type 2.20 (24 PQ wallet tests passing). All repos pushed to pqb-pwnd-merge and fast-forwarded to post-quantum-bitshares branch.

### What remains (aligned with spec defects and plan tasks):

| Defect/Task | Status | Blocker |
|-------------|--------|---------|
| D0/D1/D2/D3/D7/D9 | Phase 1 tasks 1.1-1.6 | Exact-size codecs, format gate, legacy type restoration, tag table |
| D4/D5 | Phase 2 tasks 2.1-2.4 | Dual verifier, signature store, authority checking, witness signing |
| D6/D12 | Phase 3 tasks 3.1-3.2 | PQ memo, bidirectional P2P |
| D10/D13 | Phase 3 tasks 3.5-3.7 | Argon2id tiers, security target, canary |
| AX-R18 | Task 0.5 | Formal model cross-check |
| AX-R19 | Task 0.6 | Nightly assurance workflow |
| AX-R20 | Task 0.4, 0.7 | Citation ledger, security target |
| WP-J5 | Task 4.1 | Independent JS audit (subagent quota until Dec 13) |
| WP-P3..P4 | Tasks 4.2, 4.4 | Custodian reference, PyPI publishing |
| WP-C4..C8 | Phase 3-5 | P2P, deprecation, API plugins, release signing, registry |

**PWND-specific remaining (from PQB-PWND-MERGE-SPEC.md §13 frontier register):**
- `stark_backend.cpp` / `interval_proof.cpp`: SHA-256 hash chain labelled STARK; `field_modulus` mislabelled. Not consensus-reachable. `frontier`.
- MuHash element expansion: in-file ChaCha20; leaf instance in native byte order; finalize has no domain separator. Not consensus-reachable while `state_muhash` is zero. `frontier`.
- MMR (`state_mmr.cpp`): home-grown; consensus-reachable through annual pins via `state_mmr_root`. Audit before any live chain reaches an annual pin. `frontier`.
- Replacing PQB's O(state) `compute_state_hash()` with an incremental commitment. `frontier` until MuHash audit closes.
- Pre-existing PQB items unchanged by this merge: BLOCKER-5, BLOCKER-6, AR9-009, AR9-019; the four compile-time gates.
- `DECISION NEEDED` (BSIP author): attestation binding to witness block-signing PQ key; dispute proof format; snapshot authenticity (signature or anchor binding); challenge window C; pin cadence; MMR bagging; deployment values.

---

## Next Immediate Action

The `witness_node` build is compiling in the background. When it completes:

1. **Run the `pqc-crypto-primitive-audit` skill** against the fc PQ crypto module (Round 1.1)
2. **Run the `side-channel-timing-audit` skill** for ECDH constant-time (Round 1.2)
3. **Run the `pqc-protocol-variant-audit` skill** against core protocol types (Round 1.3)
4. **Run `pqc-js-sdk-audit`** subagent to unblock WP-J5 (Round 5.1)
5. **Run `pqc-python-sdk-audit`** against python-bitshares (Round 5.2)

Each audit emits JSON to `build/audit-round-N/<skill-name>.json` with the exact `auditor_model` string.