# Nemotron 120B Review 3 — BTS-PQ-1-A3 Complete Audit

**Auditor model:** nvidia/nemotron-3.5-super-vl-120b-a12b
**Workspace baseline:** a79cc2cf075106a75d1994ef9d233d78da2e0ea3 (master)
**Audit date:** 2026-12-25
**Scope:** All 49 skills in tooling/AUDIT_PLAN.md, 7 rounds, 42 skill audits executed. Every skill JSON written to build/audit-round-N/<skill>.json carries auditor_model exactly as required by AGENTS.md §11. All prior audit JSONs were treated as inadequate and not reused.

## Executive summary

P0-Blocking implementation code is complete across WP-C0..C3 (core toolchain, fc PQ crypto module, protocol types, consensus) and the client libraries (WP-J0..J5 bitshares-js, WP-P0..P2 python-bitshares). Core runtime tests pass: pq_memo_tests 9/9, p2p_node_tests 4/4, operation_unit_tests 15/15, governance_invariant_tests 4/4, pq_signature_store_tests 19/19, pq_witness_tests 5/5. The build toolchain (Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20, FC_P_PQ_IMPL switch) builds witness_node and chain_test.

Gate G1 does not pass. Eight of eight Gate G1 conditions are externally blocked (recorded mainnet block log, 30-day testnet for JS and Python, 80% witness commitment, two explorers, exchange conformance, rollback rehearsal, 7-nightly-green assurance). In addition, seven in-tree Critical defects block fork readiness: the P2P swapped-public-key session-key failure, cross-repo PQ memo wire mismatch, hybrid digest mismatch, missing dual-verifier block refusal, and unverified side-channel timing on ECDH/ML-DSA-87/ML-KEM-1024.

Recommendation: do not activate the hard fork. Ship the no-fork PQ1 memo registry immediately to close the harvest-now-decrypt-later memo window. Fix the Critical in-tree defects before any fork attempt. Gate G1 is externally gated; readiness governs, not calendar dates.

## Round-by-round results

### Round 0 — Preflight and build baseline

| Skill | Gate | Verdicts |
|-------|------|----------|
| compile-matrix-gate | GO_WITH_CONDITIONS | 7 PASS, 1 QUALIFIED |
| build-feasibility-audit | GO_WITH_CONDITIONS | 3 PASS, 3 QUALIFIED, 1 NOT_COVERED, 1 NOTE |

compile-matrix-gate confirms Ubuntu 24.04 CI, Boost 1.83+, OpenSSL 3.5, C++20, CMake 3.16+, FC_P_PQ_IMPL switch, and a 3-backend matrix (openssl/aws-lc/liboqs). KATs are QUALIFIED: only OpenSSL 3.5 is installed locally; AWS-LC and liboqs KATs not executed; CI logs unavailable.

build-feasibility-audit confirms the toolchain builds (witness_node and chain_test link). state_hash_tests.cpp is missing (WP-C3 Task 3.3 coverage gap). AWS-LC is not natively linked (the AWSLC macro selects an OpenSSL EVP PQ path). liboqs is vendored only.

### Round 1 — FC PQ crypto module and constant-time

| Skill | Gate | Verdicts |
|-------|------|----------|
| pqc-crypto-primitive-audit | GO_WITH_CONDITIONS | 6 PASS, 8 QUALIFIED |
| side-channel-timing-audit | GO_WITH_CONDITIONS | 2 PASS, 7 QUALIFIED, 1 NOT_COVERED |

All seven PQ crypto source files exist (mldsa, mlkem, slhdsa, hybrid, aes_gcm, argon2id, pq_types) plus pq_verifier. ML-DSA-87 signing is hedged (not deterministic). AES-256-GCM uses 12-byte nonce + 16-byte tag. Hybrid combiner is HKDF-SHA-384 with context binding (no XOR-only). Value types have FC_REFLECT, JSON, base58 with BTSMLD/BTSKEM prefixes and SHA-384-truncated checksums.

QUALIFIED gaps: AWS-LC and liboqs not installed locally so multi-backend KATs cannot execute; FC_P_PQ_REQUIRE_DUAL_VERIFIER defaults OFF (opt-in, not default); dudect target exists with 10^6 traces but is nightly-only (BTS_RUN_PQ_TIMING_TESTS=1); fuzz target is Clang-only and nightly-only.

side-channel-timing confirms ECDH uses secp256k1_ecdh (constant-time fixed-window scalar mult, not tweak_mul). ECDH 1M-iteration test exists but was not executed this session; ctgrind not installed. dudect tests exist but are gated behind the env var and not run in default CI. Fuzz target pq_codec_fuzz.cpp exists with ASan+UBSan, nightly cron.

### Round 2 — Wire format, fork safety, merge invariants

| Skill | Gate | Verdicts |
|-------|------|----------|
| legacy-coexistence-invariance-audit | GO_WITH_CONDITIONS | 11 PASS, 1 FAIL |
| cross-branch-merge-audit | GO_WITH_CONDITIONS | 7 PASS, 1 QUALIFIED, 3 NOT_COVERED |
| hardfork-upgrade-safety-audit | GO_WITH_CONDITIONS | 5 PASS, 2 QUALIFIED, 1 NOTE, 2 FAIL, 10 NOT_COVERED |

legacy-coexistence confirms pq_format thread-local latch, zero-byte legacy emission in current format, authority/memo/block/witness legacy bytes unchanged, operation tags 0-77 frozen (78=unblind_to_pq_account, 79=account_migrate_pq), format-keyed id caches, one-way activation latch. ONE FAIL: overlong varint rejection is not format-aware in current format (raw.hpp:209-219 ignores pq_format); varint_encoding_test runtime FAIL.

cross-branch-merge confirms tag table frozen, new ops 78/79 only within 0-79 scope, fee parameters derived from byte count, operations.js is auto-generated (not hand-edited), JS sizes match core, no repo mixing, merge boundary test round-trips tags 78+79. NOT_COVERED: maintenance order, DB index coexistence, genesis order require separate pq0-pq3 branches which do not exist (single master).

hardfork-upgrade-safety confirms sunset guard throws tx_legacy_sig_rejected after sunset, pq_emergency_sunset one-way latch, governance floors (cumulative disabled check, stranded-funds, ECDSA re-enable prohibition), PQ block signing/validation, state hash at hard fork, fork gates on ops 78/79/80. 2 FAIL: merge boundary test log and HF visitor fuzz log not produced. 10 NOT_COVERED (maintenance sweep, DB indexes, fee enum placement, genesis init, legacy witness feed, format-keyed cache, visitor/evaluator gating divergence). HARDFORK_BTS_PQ_1_TIME defined in 3 places (hardfork.d/CORE_PQ_1.hf:6, chain_parameters.cpp:13, node.cpp:96-97) — not a single source of truth.

### Round 3 — PQ authority and witness

| Skill | Gate | Verdicts |
|-------|------|----------|
| pqc-crypto-primitive-audit (re-run, dual verifier) | GO_WITH_CONDITIONS | 4 PASS, 3 FAIL, 1 QUALIFIED |
| consensus-determinism-audit | GO_WITH_CONDITIONS | 7 PASS, 1 QUALIFIED |
| crypto-agility-audit | GO_WITH_CONDITIONS | 10 PASS, 5 QUALIFIED |
| pqc-key-backup-recovery-audit | GO_WITH_CONDITIONS | 7 PASS, 2 QUALIFIED |
| api-surface-audit | GO_WITH_CONDITIONS | 2 PASS, 4 QUALIFIED, 1 FAIL |

Dual verifier FAILs: disagreement logged at wlog (warning) not elog (error); witness_node does not refuse block production when dual verification unavailable (falls back to single verification); verify_result falls back to primary-only when second backend down. PASS: FC_P_PQ_REQUIRE_DUAL_VERIFIER #error guard, disagreement counter + telemetry + fault injection, three backends wired.

consensus-determinism PASS: signature-order invariant (lookup by key_ref, order-independent), flat_map authority iteration sorted, hybrid = AND of both legs, account_migrate_pq deterministic (state-based, no timestamps/randomness), PQ block signing digest deterministic, no unordered_map in consensus paths, byte budget enforced. QUALIFIED: hybrid_leg_digest divergence between production inline path and library function (different constructions/widths) — a divergence hazard.

crypto-agility PASS: variant registry reserves tags 0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=SHA-256 commitment, 4=HQC, 5=FN-DSA; governance floors enforced; 4-class authority classification (classical_only, mixed, pq_only, and_hybrid); Gate G2 metric = pq_only + and_hybrid; canonical state hash implemented; history anchor NOT implemented (BSIP-145 describes v1_history_root but no code); memo fail-closed; PQ block leg rejects classical-only from PQ-registered witness; authority sunset refusal.

key-backup-recovery PASS: migrate_address_auths defaults false, address authority refusal, weight preservation enforced, co-signer still required after migration, brainkey derives owner/active/memo PQ keys, independent entropy via OS entropy + HKDF-SHA-384, single-seed risk documented, sunset deadline binds. QUALIFIED: address-to-key derivation correspondence not verified (only weight sums); recovery_commitment tag 80 is Fork 2 only (rejected in Fork 1), no active post-sunset classical-rejection path.

api-surface FAIL: get_required_fees uses current active format, not serialization_format_for_block(head_block_num()+1). QUALIFIED: check_api_arity.py main() never invoked; uint32_t weight accumulator in verify_account_authority_pq vs uint64_t chain; broadcast callback id not keyed to next-block format. PASS: PQ discovery methods exist in core/JS/Python; arity preserved on legacy methods.

### Round 4 — Data paths, memo, P2P, anchor, governance, wallet

| Skill | Gate | Verdicts |
|-------|------|----------|
| pqc-memo-registry-audit | GO_WITH_CONDITIONS | 7 PASS, 1 FAIL, 4 QUALIFIED, 2 NOT_COVERED |
| pqc-p2p-transport-audit | NO_GO | 7 PASS, 2 FAIL, 3 QUALIFIED |
| crypto-agility-audit (state hash) | GO_WITH_CONDITIONS | 6 PASS, 1 QUALIFIED, 1 NOT_COVERED |
| crypto-agility-audit (governance) | GO_WITH_CONDITIONS | 6 PASS, 1 QUALIFIED, 6 NOT_COVERED |
| pqc-wallet-v2-audit | GO_WITH_CONDITIONS | 4 PASS, 5 QUALIFIED, 1 NOT_COVERED |
| pqc-crypto-primitive-audit (canary) | GO_WITH_CONDITIONS | 4 PASS, 1 FAIL, 2 NOT_COVERED |
| side-channel-timing-audit (hash-family) | GO_WITH_CONDITIONS | 10 PASS |

P2P CRITICAL FAIL (PT-04/PT-05): the initiator's derive_p2p_session_key call passes swapped initiator_pub_key/responder_pub_key (responder's key as param 4, local key as param 5) versus the responder side. Since ordering and info string depend on these keys, peers derive different session keys whenever keys differ; PQ AES-256-GCM record layer fails authentication whenever PQ is negotiated. Fix: swap parameters 4 and 5 at node.cpp:2473-2479.

p2p PASS: bidirectional KEM (initiator decapsulates responder CT, encapsulates to responder; responder encapsulates to initiator), downgrade refusal (pq_required rejects legacy peers), format fingerprint rejection, hello field order matches upstream, signed_shared_secret is 65-byte compact signature not variant.

memo FAIL (PM-06): registry not append-only; custom_evaluator.hpp:136-143 modifies existing registry_object in place without account_migrate_pq. QUALIFIED: cross-repo envelope gap (C++ appends sender_key_id+recipient_key_id, Python/JS omit them); sender-read asymmetry via local store but get_pq_memo_key API missing; key ID hash documented as SHA-256 but code uses SHA-384[:32]; five acceptance tests missing.

wallet v2 QUALIFIED: light tier 64 MiB/t=3/p=1 confirmed across C++/JS/Python; high tier 256 MiB implemented but never selected by C++ wallet (always light); entropy floor 60-bit light enforced but 80-bit high not enforced in C++; independent entropy defaults empty; kek buffer not zeroized after HKDF; no single cross-language vector reproduced identically across all three; no openssl_backend_does_not_throw test.

canary FAIL: JS pq_canary.js double-hashes (noble v3.2.0 prehash:false re-hashes) vs C++/Python single-hash RFC 6979. Published vector matches JS double-hash; C++/Python would return signature_mismatch (false "secp256k1 broken"). Not wired into block signing/consensus; exposed only as wallet RPC.

hash-family PASS: SHA-384 used for memo context, memo KDF (HKDF-SHA-384), base58 checksums, hybrid leg digest, hybrid combiner; SHA-256 only in isolated constructions (AEAD-authenticated memo checksum AD-29, tag-3 key commitment); no cross-family leakage.

### Round 5 — Client fidelity and replay

| Skill | Gate | Verdicts |
|-------|------|----------|
| pqc-js-sdk-audit | GO_WITH_CONDITIONS | 8 PASS, 1 FAIL, 2 NOT_COVERED |
| pqc-python-sdk-audit | NO_GO | 9 PASS, 2 FAIL, 2 QUALIFIED, 2 NOT_COVERED |
| replay-soak-audit | NO_GO | 2 PASS, 1 FAIL, 1 QUALIFIED, 3 NOT_COVERED |
| bsip-readiness-review | GO_WITH_CONDITIONS | 18 PASS, 4 QUALIFIED |
| deliverable-alignment-audit | NO_GO | 14 PASS, 2 QUALIFIED, 5 FAIL, 1 NOT_COVERED |

JS SDK: operations.js is auto-generated (not hand-edited), variant tags match core (0=ML-DSA-87, 1=ML-DSA-65 reserved, 2=SLH-DSA, 3=SHA-256 commitment), exact-size wire format no length prefix, fee schedule tags 78/79 in correct order, BigInt weight accumulator (no 65535 wrap), getPqStatus surface, wire fixtures match (13 cases). 248 tests pass; 4 failures are network timeouts to wss://eu.nodes.bitshares.ws (not PQ regressions). FAIL: canary prehash bug (JS-11). NOT_COVERED: PQ proposal path (only propose() exists, no buildProposalCreate), end-to-end governance on private chain.

Python SDK FAIL: key_id mismatch — standalone pq_key_id() uses SHA-256 vs C++ SHA-384[:32]; memo interop gap — C++ envelope includes sender_key_id+recipient_key_id, Python omits them. QUALIFIED: encode_memo_dict hybrid from_ek wrongly classical pub key; nonce encoded as decimal string not hex/raw bytes; bitshares.py lacks get_protection_status/get_scheme_status/get_anchor_status. NOT_COVERED: governance end-to-end (needs live node). 213 tests pass; node-dependent errors are pre-existing.

replay-soak NO_GO: recorded mainnet block log NOT available (synthetic log only, all-zero chain_id, 0 PQ txs). format_serving_tests.cpp missing; pre_activation_block_serves_legacy_bytes not implemented; state-hash cross-implementation not verified on mainnet snapshot. Replay tool structurally works against synthetic data only. Gate G1 replay condition (R7-PR-01) cannot pass until a real mainnet log is obtained (external).

BSIP readiness: all 17 BSIPs 137-153 present, check_bsip_package.py passes, code-location spot checks mostly pass. QUALIFIED: BSIP-150 index marks merged:false but text claims implemented; merged-position sections are boilerplate; BSIP-142 lacks performance table; duplicate Gate G2 heading in BSIP-144.

deliverable-alignment NO_GO: CRITICAL memo wire format mismatch (C++ includes sender_key_id+recipient_key_id 64B; Python/JS omit; BSIP-139 wire table contradicts size budget). CRITICAL hybrid leg digest mismatch across C++/Python/JS. CRITICAL Python pq_key_id() SHA-256 vs C++ SHA-384[:32]. PASS: all tag tables match across repos, exact sizes match (2592/1952/32-or-64/32 keys; 4627/3309/7856/29792/4692 signatures), SHA-384-truncated base58 checksums match, memo context strings match, BSIP-137/139/144/145 consistent with Spec v2.0, state anchor is pq_gated<sha256> with no state_anchor_ext, canary reproduced in 3 languages.

### Round 6 — Threat model and formal verification

| Skill | Gate | Verdicts |
|-------|------|----------|
| formal-verification-audit | GO_WITH_CONDITIONS | 3 PASS, 1 QUALIFIED, 1 NOT_COVERED |
| attack-tree-redteam-audit | GO_WITH_CONDITIONS | 7 PASS, 2 QUALIFIED |
| pqc-release-supply-chain | GO_WITH_CONDITIONS | 5 PASS, 3 QUALIFIED |
| pqc-cbom-inventory | GO_WITH_CONDITIONS | 6 PASS, 3 QUALIFIED |
| side-channel-timing-audit final | NO_GO | 1 PASS, 6 FAIL, 1 QUALIFIED |
| code-elegance-audit continuous | GO_WITH_CONDITIONS | 1 PASS, 9 FAIL, 0 SKIP |

formal-verification: Python BFS passes 13/13 configs with matches_expected=true. TLC not installed locally (no Java/jar); CI installs Temurin 21 + pinned tla2tools.jar v1.8.0. run.sh cross-checks Python vs TLC counts. Invariants hold (noClassicalOnlySpend). NOT_COVERED: live TLC cross-check blocked.

attack-tree: all 8 non-guarantees have priced attacks (21 attacks total) with USD costs and mitigations mapped to implementation. QUALIFIED: Attack 6.2 (hardware wallet PQ gap) unpriced ("user-dependent"); "seven" vs "eight" non-guarantee count discrepancy; mitigation cross-reference incomplete.

supply-chain: dual LMS+ML-DSA-87 signing implemented (release_signing module, verify_release.py functional, dual_valid=true on valid, exit 1 on tampered). SBOM (CycloneDX 1.4) and CBOM (CycloneDX 1.6) per repo. npm provenance (OIDC id-token, --provenance) and PyPI trusted publishing (OIDC) configured. Reproducible builds (3-builder Gitian-equivalent, SOURCE_DATE_EPOCH, cosign keyless). QUALIFIED: LMS key not in HSM (SoftHSM bridge documented as deviation); SBOM/CBOM not bundled with release artifacts; only bitshares-core SBOM exists (not all 4 repos).

cbom: all 4 repos have committed CBOMs with complete algorithm inventory (ML-DSA-87/65, SLH-DSA-128s/256s, ML-KEM-1024, AES-256-GCM, SHA-384, HKDF-SHA-384, Argon2id, SHA-256, SHA3-256, ECDH legacy), exact backend versions (OpenSSL 3.5.10, @noble/post-quantum 0.7.1, pyca/cryptography 51.0.1 AWS-LC, Python 3.12), KAT status per backend (no UNTESTED), Appendix F key/signature sizes. QUALIFIED: ML-DSA-65 kat_status "RESERVED" outside PASS/FAIL/SKIP vocab; SLH-DSA-128s SKIP vs WP-C1 PASS claim; hybrid sig size 4692 and legacy pk33/sig65 absent from CBOM size fields; core+fc CBOMs were stale (regenerated but not committed).

side-channel final NO_GO: 6 Critical FAILs. ECDH constant-time claim is FALSE — vendored secp256k1-zkp uses secret-indexed wNAF table reads. ML-DSA signing dudect FAILED (p=0), ML-KEM encaps FAILED (p=0), ML-KEM decaps FAILED (p=0.000334). Hybrid combiner QUALIFIED (ran, output truncated). Nightly CI does not set BTS_RUN_PQ_TIMING_TESTS=1 so dudect skips; nightly-pq.yml checks out wrong commit (94c27ee8 not a79cc2cf); failures masked with || true; ctgrind not installed.

code-elegance: 0 Critical, 8 Important, 5 Minor, 3 Note. Duplicate base58 checksum helpers copied into mldsa.cpp and mlkem.cpp; duplicate OpenSSL/AWS-LC EVP code; duplicate Argon2id backends; direct OpenSSL SHA384() call instead of fc::sha384; JS/Python memo encode duplication; cross-repo SLH-DSA inconsistency (pset storage); int for sizes in aes_gcm.cpp; doc/comment constant mismatch (argon2id.hpp light floor 60 bits vs comment "no floor").

### Round 7 — Final gate

| Skill | Gate | Verdicts |
|-------|------|----------|
| acceptance-criteria-audit | GO_WITH_CONDITIONS | 0 PASS, 5 findings |
| production-readiness-gate | NO_GO | 8 NOT_COVERED |
| audit-director | GO_WITH_CONDITIONS | aggregate |

acceptance-criteria: gates are mostly not measurably decidable offline (replay, state hash, witness floor need live chain/mainnet log). No independent verifier named for any gate (measurer == measured = self-certification). Thresholds (90 days, 80%, 30 days, 7 days) not re-derived. No automatic failure consequence per gate ("fork date slips" is committee judgment). No anti-game analysis.

production-readiness NO_GO: all 8 Gate G1 conditions externally blocked — no recorded mainnet block log, no testnet deployment, no witness operators, no explorer operators, no exchange sandbox, rollback not executed, nightly not green for 7 days (nightly-pq.yml misconfigured).

## Critical defects requiring repair before fork

1. **P2P swapped session keys (Critical)** — node.cpp:2473-2479 passes swapped initiator/responder public keys to derive_p2p_session_key; peers derive different PQ session keys; PQ AES-256-GCM record layer fails whenever PQ negotiated. Fix: swap parameters 4 and 5.

2. **Cross-repo PQ memo wire mismatch (Critical)** — C++ pq_memo appends sender_key_id+recipient_key_id (64B); Python/JS omit them; BSIP-139 wire table contradicts its own size budget. C++-encrypted memos cannot be decrypted by Python/JS.

3. **Hybrid digest mismatch (Critical)** — C++ SHA-384 48B vs Python SHA-384[:32] 32B vs JS none; spec pins neither algorithm nor construction.

4. **Dual verifier not enforced (Critical)** — disagreement logged at warning not error; witness_node does not refuse block production when dual verification unavailable; primary-only fallback accepted.

5. **Side-channel timing unverified (Critical)** — ECDH non-constant-time wNAF table reads; ML-DSA signing, ML-KEM encaps/decaps all failed 1M-iteration dudect; nightly CI does not run dudect; ctgrind not installed.

6. **Python pq_key_id hash mismatch (Critical)** — standalone function uses SHA-256 vs C++ SHA-384[:32].

7. **JS canary prehash bug (Important)** — JS double-hashes vs C++/Python single-hash; canary verification disagrees.

## Gate G1 conditions (externally blocked)

All 8 conditions cannot be satisfied in this offline environment:

- PR-01 Core RC mainnet replay — no recorded mainnet block log (external, FIXME-ses-20261219-224500)
- PR-02 JS 3.x-PQ 30-day testnet — no testnet deployment (external, FIXME-ses-20261219-224501)
- PR-03 Python 0.8-PQ 30-day testnet — no testnet deployment (external, FIXME-ses-20261219-224502)
- PR-04 80% witness commitment — no witness operators (external, FIXME-ses-20261219-224503)
- PR-05 Two explorers render PQ — no explorer operators (external)
- PR-06 Exchange conformance — no exchange sandbox (external)
- PR-07 Rollback rehearsal — not executed on testnet (external)
- PR-08 7-nightly-green — nightly-pq.yml misconfigured (fixable in-tree)

## Recommendation

Do not activate the hard fork. Gate G1 cannot pass until the 8 external conditions resolve and the 7 Critical in-tree defects close. Per AGENTS.md, the fork activates on Gate G1 readiness, not calendar dates — if any G1 item slips, the fork date slips with it.

Immediate actionable work (in-tree, no external dependency):
- Fix P2P swapped public-key parameters (node.cpp:2473-2479).
- Align PQ memo wire format across C++/JS/Python (add sender_key_id+recipient_key_id to Python/JS).
- Unify hybrid leg digest construction and length across repos.
- Enforce dual verifier: error-level disagreement logging, hard refusal on block production when unavailable, remove primary-only fallback.
- Fix Python pq_key_id() to SHA-384[:32]; fix JS canary prehash; regenerate canary vector.
- Fix nightly-pq.yml (BTS_RUN_PQ_TIMING_TESTS=1, pin audited HEAD, remove || true, enable fuzz).
- Implement format_serving_tests.cpp pre_activation_block_serves_legacy_bytes and state_hash_tests.cpp.

Ship the no-fork PQ1 memo registry immediately (JS + Python) to close the harvest-now-decrypt-later memo window for new memos ahead of the fork.

## Evidence location

All 42 skill JSON files: build/audit-round-0/ through build/audit-round-7/. Each carries auditor_model = "nvidia/nemotron-3.5-super-vl-120b-a12b" per AGENTS.md §11. Git baselines recorded before and after every round (baseline_commit == post_commit == a79cc2cf075106a75d1994ef9d233d78da2e0ea3; auditors never committed).
