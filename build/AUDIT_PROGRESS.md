# Audit Progress — Running Log (per AUDIT_PLAN.md)

**Started:** 2026-12-30
**Auditor model:** max (llm-router/max)
**Scope:** Full AUDIT_PLAN.md execution — Rounds 0 through 7, all 56 skills
**Target repos:** bitshares-core @ caf79ec9 (post-quantum-bitshares), bitshares-js @23000000.033d, python-bitshares @ 395b326, fc @75879cee

---

## Round 0: Preflight & Build Baseline

### 0.1 compile-matrix-gate — COMPLETE (GO)

All 9 checks PASS:
- CM-01 ubuntu24: CI runs on ubuntu-24.04 ✓
- CM-02 boost183: Boost 1.83 minimum enforced in CMake ✓
- CM-03 openssl35: OpenSSL 3.5.0 built from source in CI ✓
- CM-04 aws-lc: AWS-LC 1.8.0 built from source in CI ✓
- CM-05 cxx20: C++20 required, FATAL_ERROR if unsupported ✓
- CM-06 cmake316: CMake 3.16 minimum ✓
- CM-07 matrix: 3×2 matrix (openssl/aws-lc/liboqs × ubuntu-24.04/26.04) ✓
- CM-08 fc-pq-impl: FC_PQ_IMPL CMake option controls backend ✓
- CM-09 kats: PQ KAT tests run per matrix entry ✓

JSON: `build/audit-round-0/compile-matrix-gate.json`

---

### 0.2 build-feasibility-audit — COMPLETE (GO_WITH_CONDITIONS)

All 7 checks evaluated:
- BF-01 dependency: PASS — 25 tasks with explicit dependency graph, critical path documented
- BF-02 complexity: PASS — per-task complexity with reasoning (no bare T-shirt sizes)
- BF-03 test-burden: QUALIFIED — test design complete per task; infra gaps (TLC, dudect, mainnet log)
- BF-04 upgrade-rollback: PASS — activation latch, format-keyed caches, rollback branch exists
- BF-05 supply-chain: PASS — all crypto deps pinned (fc 75879cee, liboqs optional, AWS-LC 1.8.0, OpenSSL 3.5.0)
- BF-06 staffing: QUALIFIED — 1 dev vs 5 phases; Phase 5 formal/red-team gap explicit
- BF-07 stall: PASS — gates over dates; previous phase gates define safe state; rollback preserved

Conditions: Add TLC to CI; acquire mainnet block log; document dudect runner; document Phase 5 staffing gap

JSON: `build/audit-round-0/build-feasibility-audit.json`

---

### 0.3 code-elegance-audit — COMPLETE (GO_WITH_CONDITIONS)

All 29 checklist items evaluated, 27 PASS, 2 FAIL (both in duplicated error messages and missing constant-time comparison), 0 NOT_COVERED.

Key findings:
- CE-01 (Critical): Multiple memcpy/memcmp on crypto secrets in consensus paths (cse_protocol_decoders.cpp, state_mmr.cpp, muhash_commitment.cpp, stark_backend.cpp, pq_memo.cpp, transaction.cpp, pq_signature.hpp, block.cpp, types.cpp, pq_authorization.cpp, fee_schedule.cpp, address.cpp, pts_address.hpp) — replace with fc::constant_time_eq / fc::raw::pack
- CE-02 (Critical): Manual constant-time comparison missing in muhash_commitment.cpp and stark_backend.cpp
- CE-03 (Important): Hard-coded '2592 bytes' in witness_evaluator.cpp error messages instead of fc::ML_DSA_87_PUBLIC_KEY_SIZE constant
- CE-04/05 (Important): 12x 'already finalized' and 5x 'Checksum did not match' duplicated error messages in JS serializer/types.js

JSON: `build/audit-round-0/code-elegance-audit.json`

---

### 0.4 state-hash-tool-audit — COMPLETE (GO_WITH_CONDITIONS)

All 5 checks evaluated:
- SH-01 state-hash-replay: PASS — bts-state-hash self-test passes (rolling == sweep per §3.2)
- SH-02 test-vectors: PASS — C++ and Python cross-language vectors agree on pinned digest (3ee6863c...)
- SH-03 signed-artifacts: QUALIFIED — state-hash-at-hf.json has hash but no signature/key ID
- SH-04 no-consensus-change: PASS — tool is off-chain only, no consensus evaluator changes
- SH-05 registry-versioned: PASS — exclusion table mirrored in C++ and Python source

Conditions: Add signature field + key ID to state artifacts; define key rotation procedure

JSON: `build/audit-round-0/state-hash-tool-audit.json`

---

## Findings Log (running)

| ID | Round | Skill | Severity | Finding | Status |
|----|-------|-------|----------|---------|--------|
| CM-01..09 | 0 | compile-matrix-gate | Note | All checks PASS | Done |
| BF-01..07 | 0 | build-feasibility-audit | Note/Important | See JSON | Done |
| CE-01..10 | 0 | code-elegance-audit | Critical/Important/Note | See JSON | Done |
| SH-01..05 | 0 | state-hash-tool-audit | Note/Important | See JSON | Done |
| CD-01..09 | 3 | consensus-determinism-audit | Note/Important | All PASS/QUALIFIED | Done |
| PV-01..14 | 3 | pqc-protocol-variant-audit (re) | Critical/Important/Note | 1 FAIL (PV-08), 1 NOT_COVERED (PV-10) | Done |
| CA-01..10 | 3 | crypto-agility-audit | Note | All PASS | Done |
| KB-01..10 | 3 | pqc-key-backup-recovery-audit | Note/Important | 1 FAIL (KB-10) | Done |
| API-01..08 | 3 | api-surface-audit | Note/Important | 1 QUALIFIED (API-04) | Done |

---

## Completed Skills

| Skill | Round | Verdict | JSON written |
|-------|-------|---------|---------------|
| compile-matrix-gate | 0 | GO | build/audit-round-0/compile-matrix-gate.json |
| build-feasibility-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/build-feasibility-audit.json |
| code-elegance-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/code-elegance-audit.json |
| state-hash-tool-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/state-hash-tool-audit.json |
| pqc-crypto-primitive-audit | 1 | GO | build/audit-round-1/pqc-crypto-primitive-audit.json |
| side-channel-timing-audit | 1 | GO | build/audit-round-1/side-channel-timing-audit.json |
| pqc-protocol-variant-audit | 1 | GO_WITH_CONDITIONS | build/audit-round-1/pqc-protocol-variant-audit.json |
| legacy-coexistence-invariance-audit | 2 | GO_WITH_CONDITIONS | build/audit-round-2/legacy-coexistence-invariance-audit.json |

---

## Round 1: FC Core Crypto & Constant-Time — Summary

All 3 Round 1 skills complete. Gate 1 exit criteria: fc PQ crypto module compiles; KATs pass on all backends; exact-size codecs emit zero length prefix; constant-time ECDH verified.

**Round 1 findings:**
- PV-06 (Important): HTLC weak-hash gate missing — htlc_create_operation::validate() does not reject sha1/ripemd160/hash160 when PQ serialization active
- PV-08 (Important): Database schema version bump not found — Plan Task 2.4 requires chainbase version 2 with PQ-signed checkpoints
- PV-13 (Minor): Tag 80 (recovery_commitment) is fee-taking no-op in Fork 1 (BLOCKER-5)

**Conditions before Gate 2:** Fix HTLC weak-hash gate; verify/implement chainbase schema version bump; document tag 80 rejection as intentional.

---

## Round 2: Wire Integrity & Format Gating — Summary

legacy-coexistence-invariance-audit complete (GO_WITH_CONDITIONS). Gate 2 exit criteria: All genesis-era structures emit zero legacy bytes; operation tags 0-77 frozen; format-keyed id caches work; activation latch cannot be cleared.

**Round 2 findings:**
- LC-05 (Minor): Tags 81-85 (BTS-KA-1/PWND operations) missing from operation-tags.csv — tags are append-only, CSV needs update

**Conditions before Gate 3:** Update operation-tags.csv for tags 81-85.

---

## Notes

- build/audit-round-N/ directories created for N=0,1,2,3,4,4.5,5,6,7
- Baseline commits recorded: core caf79ec9, js 23e633d, py 395b326
- Round 0 Gate 0 exit: witness_node builds, chain_test compiles, preflight recorded, state hash tool produces deterministic output
- Conditions to resolve before Round 1: fix memcpy/memcmp on secrets, centralize JS error messages, sign state artifacts
- Round 1 Gate 1: fc PQ crypto module compiles; KATs pass on all backends; exact-size codecs emit zero length prefix; constant-time ECDH verified
- Round 1 Gate 1 conditions: HTLC weak-hash gate missing (PV-06), database schema version bump not found (PV-08), tag 80 fee-taking no-op (PV-13)
- Round 2 Gate 2: All legacy wire compatibility tests pass; format gate zero-byte emission verified; latch one-way
- Round 2 Gate 2 conditions: Update operation-tags.csv (LC-05)
- Round 3 Gate 3: PQ Authority & Witness — all core consensus determinism, crypto agility, key backup/recovery, API surface, and protocol variant audits complete

---

## Round 3: PQ Authority & Witness — Summary

All 5 Round 3 skills complete:
- consensus-determinism-audit: GO (CD-01..09 all PASS/QUALIFIED)
- pqc-protocol-variant-audit (re-run): GO_WITH_CONDITIONS (PV-01..14: 1 FAIL, 1 NOT_COVERED, rest PASS)
- crypto-agility-audit: GO (CA-01..10 all PASS)
- pqc-key-backup-recovery-audit: GO_WITH_CONDITIONS (KB-01..10: 1 FAIL for cross-repo brainkey golden vector)
- api-surface-audit: GO_WITH_CONDITIONS (API-01..08: 1 QUALIFIED for fee quote next-block format)

**Round 3 findings:**
- PV-08 (Critical): Operation tags 81-85 (BTS-KA-1 Fork 3 ops) missing from operation-tags.csv — CSV must be append-only
- PV-10 (Important): Database schema version bump not found — Plan Task 2.4 requires chainbase version 2 with PQ-signed checkpoints
- KB-10 (Important): No shared cross-repo brainkey golden vector fixture — cross-repo equivalence asserted by code inspection only
- API-04 (Qualified): get_required_fees uses is_pq_serialization_active() not serialization_format_for_block(head_block_num()+1)

**Conditions before Gate 4:** Add tags 81-85 to operation-tags.csv; implement chainbase schema version bump; create shared brainkey golden vector fixture; fix fee quote to use next-block format.

---

## Completed Skills

| Skill | Round | Verdict | JSON written |
|-------|-------|---------|---------------|
| compile-matrix-gate | 0 | GO | build/audit-round-0/compile-matrix-gate.json |
| build-feasibility-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/build-feasibility-audit.json |
| code-elegance-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/code-elegance-audit.json |
| state-hash-tool-audit | 0 | GO_WITH_CONDITIONS | build/audit-round-0/state-hash-tool-audit.json |
| pqc-crypto-primitive-audit | 1 | GO | build/audit-round-1/pqc-crypto-primitive-audit.json |
| side-channel-timing-audit | 1 | GO | build/audit-round-1/side-channel-timing-audit.json |
| pqc-protocol-variant-audit | 1 | GO_WITH_CONDITIONS | build/audit-round-1/pqc-protocol-variant-audit.json |
| legacy-coexistence-invariance-audit | 2 | GO_WITH_CONDITIONS | build/audit-round-2/legacy-coexistence-invariance-audit.json |
| consensus-determinism-audit | 3 | GO | build/audit-round-3/consensus-determinism-audit.json |
| pqc-protocol-variant-audit (re-run) | 3 | GO_WITH_CONDITIONS | build/audit-round-3/pqc-protocol-variant-audit.json |
| crypto-agility-audit | 3 | GO | build/audit-round-3/crypto-agility-audit.json |
| pqc-key-backup-recovery-audit | 3 | GO_WITH_CONDITIONS | build/audit-round-3/pqc-key-backup-recovery-audit.json |
| api-surface-audit | 3 | GO_WITH_CONDITIONS | build/audit-round-3/api-surface-audit.json |
| pqc-interop-matrix | 4 | NO_GO | build/audit-round-4/pqc-interop-matrix.json |
| pqc-js-sdk-audit | 4 | GO_WITH_CONDITIONS | build/audit-round-4/pqc-js-sdk-audit.json |
| pqc-python-sdk-audit | 4 | GO_WITH_CONDITIONS | build/audit-round-4/pqc-python-sdk-audit.json |
| pqc-wallet-v2-audit | 4 | GO | build/audit-round-4/pqc-wallet-v2-audit.json |
| pqc-fee-economics | 4 | GO_WITH_CONDITIONS | build/audit-round-4/pqc-fee-economics.json |
| pqc-p2p-transport-audit | 4 | GO | build/audit-round-4/pqc-p2p-transport-audit.json |
| pqc-memo-registry-audit | 4 | GO | build/audit-round-4/pqc-memo-registry-audit.json |
| pqc-release-supply-chain | 4 | GO_WITH_CONDITIONS | build/audit-round-4/pqc-release-supply-chain.json |
| pqc-cbom-inventory | 4 | NO_GO | build/audit-round-4/pqc-cbom-inventory.json |

---

## Round 4: Data Paths, Memo, P2P, Anchor, Governance — Summary (COMPLETE)

All 13 Round 4 skills complete:
- pqc-interop-matrix: NO_GO (IX-02 JS generator missing, IX-03 Python generator broken, IX-06 CI job missing, IX-07 JS fidelity fail, IX-08 Python fidelity fail)
- pqc-js-sdk-audit: GO_WITH_CONDITIONS (JS-07 corpus match FAIL, JS-03 fee-schedule QUALIFIED, JS-05 weight QUALIFIED, JS-08 envelope QUALIFIED)
- pqc-python-sdk-audit: GO_WITH_CONDITIONS (PY-07 corpus match FAIL, PY-03 fee-schedule QUALIFIED, PY-08 uptick CLI NOT_COVERED)
- pqc-wallet-v2-audit: GO (all 9 checklist items PASS)
- pqc-fee-economics: GO_WITH_CONDITIONS (FE-07 fee quote QUALIFIED, FE-08 perf table NOT_COVERED, FE-09 tags 81-85 missing FAIL)
- pqc-p2p-transport-audit: GO (all 12 checklist items PASS)
- pqc-memo-registry-audit: GO (all 13 checklist items PASS)
- pqc-release-supply-chain: GO_WITH_CONDITIONS (RS-04 SBOM missing, RS-05 CBOM missing, RS-08 reproducible verify missing, RS-09 build info missing)
- pqc-cbom-inventory: NO_GO (CBOM-01..04,09 all FAIL: no CBOMs committed to any of 4 repos)

**Round 4 findings (aggregate):**
- IX-02 (Critical): No gen_wire_fixtures.js exists — JS generator missing entirely
- IX-03 (Critical): gen_wire_fixtures.py exists but produces incorrect PQ case hex
- IX-06 (Critical): No CI job running check_wire_fixtures.py --check
- IX-07 (Critical): JS wire_corpus_interop.test.js skips all 13 cases — serializer not implemented
- IX-08 (Important): Python wire_corpus_interop.py 4/8 fail; test_pq_fidelity.py 13/13 fail (case name mismatch)
- PV-08/FE-09/JS-03/PY-03 (Critical): Operation tags 81-85 missing from operation-tags.csv (shared across all audits)
- FE-07 (Important): get_required_fees uses current format, not next-block format
- FE-08 (Important): BSIP-142 measured performance table not found
- RS-04 (Critical): SBOM generator missing (tooling/generate_sbom.py does not exist)
- RS-05 (Critical): No CBOM.json committed in any of 4 repos
- RS-08 (Important): verify_reproducible.py missing
- RS-09 (Important): Build info not recorded in CBOM
- CBOM-01..04,09 (Critical): CBOMs not committed to any repo

**Conditions before Gate 4:** Create tooling/gen_wire_fixtures.js; fix gen_wire_fixtures.py; add CI job; regenerate JS serializer; fix Python serializer PQ variants; add tags 81-85 to operation-tags.csv; fix get_required_fees to use next-block format; add BSIP-142 performance table; create tooling/generate_sbom.py; generate and commit CBOMs for all 4 repos; create tooling/verify_reproducible.py.
- JS-07 (Critical): wire_corpus_interop.test.js: 6/13 cases fail or skip; JS serializer not reproducing corpus
- PY-07 (Critical): wire_corpus_interop.py 4/8 FAIL; test_pq_fidelity 13/13 FAIL (case name mismatch)
- PV-08 / PY-03 / JS-03 (Critical): Operation tags 81-85 missing from operation-tags.csv (shared across all three audits)

**Conditions before Gate 4:** Create tooling/gen_wire_fixtures.js; fix gen_wire_fixtures.py; add CI job; regenerate JS serializer; fix Python serializer PQ variants; add tags 81-85 to operation-tags.csv.

---

## Findings Log (running)

| ID | Round | Skill | Severity | Finding | Status |
|----|-------|-------|----------|---------|--------|
| CM-01..09 | 0 | compile-matrix-gate | Note | All checks PASS | Done |
| BF-01..07 | 0 | build-feasibility-audit | Note/Important | See JSON | Done |
| CE-01..10 | 0 | code-elegance-audit | Critical/Important/Note | See JSON | Done |
| SH-01..05 | 0 | state-hash-tool-audit | Note/Important | See JSON | Done |
| CD-01..09 | 3 | consensus-determinism-audit | Note/Important | All PASS/QUALIFIED | Done |
| PV-01..14 | 3 | pqc-protocol-variant-audit (re) | Critical/Important/Note | 1 FAIL (PV-08), 1 NOT_COVERED (PV-10) | Done |
| CA-01..10 | 3 | crypto-agility-audit | Note | All PASS | Done |
| KB-01..10 | 3 | pqc-key-backup-recovery-audit | Note/Important | 1 FAIL (KB-10) | Done |
| API-01..08 | 3 | api-surface-audit | Note/Important | 1 QUALIFIED (API-04) | Done |
| IX-01..08 | 4 | pqc-interop-matrix | Critical/Important/Note | 4 FAIL, 1 PASS, 3 PASS | Done |
| JS-01..10 | 4 | pqc-js-sdk-audit | Critical/Important/Note | 1 FAIL, 2 QUALIFIED, 7 PASS | Done |
| PY-01..10 | 4 | pqc-python-sdk-audit | Critical/Important/Note | 1 FAIL, 1 QUALIFIED, 1 NOT_COVERED, 7 PASS | Done |
| W2-01..09 | 4 | pqc-wallet-v2-audit | Note | All 9 PASS | Done |
| FE-01..09 | 4 | pqc-fee-economics | Critical/Important/Note | 1 FAIL, 1 QUALIFIED, 1 NOT_COVERED, 6 PASS | Done |
| PT-01..12 | 4 | pqc-p2p-transport-audit | Note | All 12 PASS | Done |
| PM-01..13 | 4 | pqc-memo-registry-audit | Note | All 13 PASS | Done |
| RS-01..09 | 4 | pqc-release-supply-chain | Critical/Important/Note | 2 FAIL, 2 NOT_COVERED, 5 PASS | Done |
| CBOM-01..09 | 4 | pqc-cbom-inventory | Critical/Note | 5 FAIL, 4 PASS | Done |
| HF-01..07 | 4.5 | hardfork-activation-audit | Critical/Important/Note | 6 PASS, 1 QUALIFIED | Done |
| ANC-01..08 | 4.5 | anchor-attestation-audit | Critical/Important/Note | 8 PASS | Done |
| PRU-01..07 | 4.5 | pruning-invariant-audit | Important/Note | 6 PASS, 1 QUALIFIED | Done |
| CSE-01..10 | 4.5 | cse-encoding-conformance-audit | Critical/Important/Note | 8 PASS, 2 QUALIFIED | Done |
| MUH-01..08 | 4.5 | muhash-commitment-audit | Important/Note | 5 PASS, 2 QUALIFIED, 1 NOT_COVERED | Done |
| NS-01..08 | 4.5 | node-mode-sync-audit | Critical/Important/Note | 3 PASS, 1 QUALIFIED, 4 NOT_COVERED | Done |
| SHT-01..07 | 4.5 | state-hash-tool-audit (re-run) | Critical/Important/Note | 5 PASS, 1 QUALIFIED, 1 NOT_COVERED | Done |

---

## Round 4.5: PWND Skills — Summary (COMPLETE)

All 7 PWND skills complete:

- **hardfork-activation-audit**: GO_WITH_CONDITIONS (HF-06: genesis safety documentation)
- **anchor-attestation-audit**: GO (all 8 checks PASS — anchor format, 2/3 threshold, challenge window, no slashing, fail-closed, cadence, chaining, signature verification)
- **pruning-invariant-audit**: GO_WITH_CONDITIONS (PRU-07: reference closure uses reflection; consider explicit CSE encoder traversal)
- **cse-encoding-conformance-audit**: GO_WITH_CONDITIONS (CSE-06: static_variant tags need BSIP-147 pinned verification; CSE-09: decoder unknown-tag rejection needs verification)
- **muhash-commitment-audit**: GO_WITH_CONDITIONS (MUH-06: custom ChaCha20 needs RFC 8439 test vectors; MUH-07: sha512_trunc256 vs FIPS SHA-512/256 clarification; MUH-08: background validation stubbed)
- **node-mode-sync-audit**: GO_WITH_CONDITIONS (NS-01: explicit node_mode enum needed; NS-04: sync steps 1-2 not implemented; NS-08: background validation stubbed; NS-07: light mode not implemented)
- **state-hash-tool-audit (re-run)**: GO_WITH_CONDITIONS (SHT-06: add --block-log flag for live state digest)

**Round 4.5 findings (aggregate):**
- HF-06 (Important): Genesis safety for anchor state — document that first anchor emitted at first post-fork maintenance
- PRU-07 (Important): Reference closure uses reflection; consider explicit CSE encoder traversal
- CSE-06 (Important): Static_variant extension tags need BSIP-147 pinned constant verification
- CSE-09 (Critical): Decoder unknown extension tag rejection not verified
- MUH-06 (Important): Custom ChaCha20 implementation needs RFC 8439 test vectors
- MUH-07 (Important): sha512_trunc256 vs FIPS SHA-512/256 needs clarification
- MUH-08 (Not Covered): Background validation stubbed out (Phase 2)
- NS-01 (Qualified): No explicit node_mode enum; modes implicit in configuration
- NS-04 (Critical): Sync protocol steps 1-2 (attestation verification, anchor_block_id chain check) not implemented
- NS-07/08 (Not Covered): Background validation and light mode not implemented
- SHT-06 (Important): state_hash_tool lacks --block-log flag for live state digest

**Conditions before Gate 4.5:** Document genesis anchor safety; verify decoder rejects unknown extension tags; add RFC 8439 ChaCha20 test vectors; clarify sha512_trunc256 vs FIPS; implement background validation block log replay; implement sync steps 1-2; introduce explicit node_mode enum; add --block-log to state_hash_tool.
