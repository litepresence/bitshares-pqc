# BTS-PQ-1 Repair Coordination Plan v2

**Basis:** audit round 14 (2026-12-23), comprehensive re-audit at workspace HEAD `df6ccf3`.
**Aggregate evidence:** `build/SUMMARY_subq-savant-1.4-free_ses_d600bb85fffeQWJfmYqBrwcqAT.json`
(every finding has an `R14-xxx` id; per-skill JSONs live in `build/audit-round-14/`).
**Work queue:** `TODO.md` round-14 items `R14-01`..`R14-24` map to the groups below.

## Rules

1. **Disjoint at file level.** No file path is owned by two groups. When two concerns live in
   the same file (for example format pinning and the state anchor in `db_block.cpp`), the file
   goes to exactly one group and the other group lists it under *Depends on*.
2. **Prerequisite order.** A group appears before every group that depends on it. When two
   groups are independent, the one that unblocks more downstream groups ranks higher.
3. **One repo per branch.** No branch mixes repos; SDK groups work only in their SDK repo.
4. **Gates over claims.** A group is done only when its acceptance test runs green at the
   group's tip, re-audited by the skills listed for it. No group closes on source inspection
   alone.
5. **Auditors stay read-only.** Only the dispatcher commits.

## Ordered group matrix

| # | Group | Owns (disjoint) | Depends on | Eliminates the prerequisite for |
|---|-------|-----------------|------------|----------------------------------|
| P0 | build-substrate | fc submodule pin + gitlink, `CMakeLists.txt`, `CMakeModules/PQ/*`, build/CI workflows, `Dockerfile`, `tooling/check_submodule_pins.py` | - | every build, every CI gate |
| P1 | wire-codecs | `libraries/fc/include/fc/io/{raw,pq_format}.hpp`, `libraries/protocol/{pq_key,pq_codec,pq_signature,types}`, `elliptic_secp256k1.cpp`, `memo.hpp`, `account.hpp`, shared wire corpus + generators | P0 | every byte-level fix (digest, SDKs, replay) |
| P2 | tx-digest | `libraries/protocol/transaction.{hpp,cpp}`, `pq_authorization.{hpp,cpp}`, `proposal_object.cpp` | P1 | wallet signing, block pre-verification, SDK signing |
| P3 | test-harness | `tests/tests/pq_*` shared harness files, `tests/fuzz/*`, `tooling/check_{operation_tags,wire_fixtures,api_arity}.py`, `docs/api-baseline.json`, `tests/fixtures/wire/` | P1 | every gate claim (trustworthy PASS/FAIL) |
| P4 | block-pipeline | `libraries/chain/db_block.cpp`, `libraries/protocol/block.{hpp,cpp}`, `fork_database.cpp`, `libraries/app/application.cpp`, `libraries/chain/include/graphene/chain/index.hpp`, `global_property_object.hpp`, `tests/tests/state_hash_tests.cpp` | P1, P2 | replay, restart correctness, anchor validation |
| P5 | authority-account | `libraries/chain/account_evaluator.cpp`, `libraries/protocol/include/graphene/protocol/authority.hpp`, `tests/tests/pq_address_migration_tests.cpp` | P1 | account migration, governance changes, formal model |
| P6 | confidential-supply | `libraries/protocol/confidential.cpp`, `libraries/chain/confidential_evaluator.cpp`, `asset_object.hpp` | - | supply invariants, retrievability |
| P7 | wallet-custody | `libraries/wallet/wallet.cpp`, `wallet_sign.cpp`, `wallet_account.cpp`, `wallet_api_impl.cpp`, `wallet_structs.hpp`, `libraries/protocol/pq_memo.{hpp,cpp}` | P2 | PQ memo, key backup, SDK wallet parity |
| P8 | p2p-transport | `stcp_socket.{cpp,hpp}`, `peer_connection.{cpp,hpp}`, `node.cpp`, `core_messages.{hpp,cpp}`, `message_oriented_connection.{hpp,cpp}`, `message.hpp`, `node_impl.hxx` | P1, P2 | PQ memo delivery, registry sync, downgrade refusal |
| P9 | consensus-hardening | `db_maint.cpp`, `db_witness_schedule.cpp`, `committee_member_evaluator.cpp`, `chain_parameters.{hpp,cpp}`, `witness_evaluator.cpp`, `evaluator.hpp`, `small_objects.cpp` | P4 | liveness, one-way latches, fee/byte budget, witness deadlines |
| P10 | crypto-assurance | `libraries/fc/src/crypto/*`, `vendor/secp256k1-zkp/src/{ecdh_impl.h,ecmult_impl.h}`, `libraries/wallet/stealth_prover.cpp` | - | constant-time and dual-verifier trust for Gate G1 |
| P11 | js-sdk | `repos/bitshares-js/lib/**`, `repos/bitshares-js/test/**` | P1, P2, P3 | JS release evidence |
| P12 | python-sdk | `repos/python-bitshares/bitshares/**`, `bitsharesbase/**`, `tests/**` | P1, P2, P3 | Python release evidence |
| P13 | formal-model | `formal/pq_authority/**` | P5, P9 | AX-R18 formal assurance |
| P14 | replay-evidence | `tooling/replay_mainnet_log.py`, `tooling/gen_synthetic_block_log.py`, `tooling/state_hash_reference.py`, `docs/evidence/**`, `.github/workflows/replay.yml` | P1-P10 | Gate G1(a) / AX-R23 |
| P15 | release-supply | `tooling/{release_sign,verify_release,generate_cbom}.py`, `cyclonedx.json`/`sbom.json` per repo, publish workflows, `docs/release-signing-runbook.md` | - | AX-R19/AX-R20 supply-chain gates |
| P16 | governance-docs | `docs/BSIP-*.md`, `docs/bsip-index.json`, `tooling/check_bsip_package.py`, `AGENTS.md` status claims | - | BSIP readiness, claim truthfulness |
| P17 | external-gate | `docs/working/wp-x4-*.md`, `docs/working/evidence/rollback-rehearsal.log`, explorer/exchange coordination docs | all | Gate G1 external conditions, final GO |

---

## P0 - build-substrate

**Eliminates:** every build and CI gate downstream. Nothing else can be trusted until the tree that compiles is the tree that was audited.

- fc submodule is dirty (9 modified + 1 untracked) and its pin `6c25693` is unpublished; the delivered `bitshares-fc` clone (`5c3b2e90`) does not contain it. Commit, push, update the gitlink, and wire `tooling/check_submodule_pins.py` into CI (`pin-check.yml` is absent).
- `aws-lc` CI entry never links AWS-LC (`FindAWSLC.cmake` sets `AWSLC_INCLUDE_DIRS`/`AWSLC_LIBRARIES`; nothing consumes them; fc links system OpenSSL 3.0 instead).
- `openssl` CI entry cannot configure with the default `FC_PQ_REQUIRE_DUAL_VERIFIER=ON` and no liboqs; `Findoqs.cmake` sets `oqs_INCLUDE_DIRS` while fc checks `OQS_INCLUDE_DIR`.
- `liboqs` CI entry masks install failure with `|| true` and then aborts on `OQS_ROOT_DIR=/usr`.
- Docker, reproducible-build and fuzz workflows build against Ubuntu 24.04 OpenSSL 3.0 while CMake requires 3.5.

**Acceptance:** all three backend matrix entries configure, compile and run the PQ KAT suite in CI; pin check green; submodule pin published.
**Re-audit:** `compile-matrix-gate`, `build-feasibility-audit`.

## P1 - wire-codecs

**Eliminates:** the byte-level prerequisite for every other group. Genesis-era types must stay byte-identical forever.

- `operation_unit_tests` fails 3 legacy cases: `public_key_type_legacy_wire_serialization_test` (`unsupported_pq_algorithm`, `pq_key.hpp:51`) and `memo_data_legacy_bytes_match_upstream` / `account_options_legacy_bytes_match_upstream` (`my->_key != empty_pub`, `elliptic_secp256k1.cpp:157-161`). Restore the upstream zero-encoding for empty keys.
- SLH-DSA parameter byte: `0x03/0x07` on wire (`pq_key.hpp:44-49`, `pq_codec.hpp:96`) vs `0x00/0x01` in base58 (`pq_key.cpp:45-47`). One table for wire, base58 and `key_id`.
- Reserved ML-DSA-65 tag 1 is accepted by key/signature unpack and stored in authorities; reject with `unsupported_pq_algorithm` at ingestion.
- Canonical wire corpus is all-zero placeholders; generators are broken or absent (`gen_wire_fixtures.js` missing; `gen_wire_fixtures.py` uses an unimported name and never compares repos).

**Acceptance:** operation_unit_tests green; `check_wire_fixtures.py` fails on any placeholder; core/JS/Python produce identical bytes for the mandated case types.
**Re-audit:** `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit`, `cross-branch-merge-audit`.

## P2 - tx-digest

**Eliminates:** the signing prerequisite for wallet, block pre-verification and both SDKs.

- Five incompatible PQ digests exist: wallet (`wallet_sign.cpp:540-547`), tag 0 verifier (`transaction.cpp:236-243`), hybrid classical leg over a self-referential `full_tx_digest` (`transaction.cpp:326-328,759-770`), block pre-verifier (`db_block.cpp:1362-1379`), Python client (`transactionbuilder.py:47-60,320-327`). No signature satisfies two.
- Verification is order-dependent on the `pq_signatures` array; no shuffle test exists.
- `pq_leg_digest` packs in legacy format, excluding all gated PQ fields from the signed scope.

**Acceptance:** one digest helper per language, pinned by shared KAT vectors for tag 0 and tag 3; shuffle test; wallet-signed PQ transfer verifies end to end.
**Re-audit:** `consensus-determinism-audit`, `cross-leg-integration-audit`, `novel-construct-audit`.

## P3 - test-harness

**Eliminates:** the verification prerequisite. A gate whose test cannot fail certifies nothing.

- AX-R10 tests are `BOOST_CHECK_MESSAGE(true, ...)` placeholders (`state_hash_tests.cpp:225-245`).
- `pq_authority_tests` has no `BOOST_AUTO_TEST_SUITE`, so `--run_test` selects nothing (director rc=200).
- e2e negatives accept any exception from unfunded accounts (`pq_authority_e2e_tests.cpp:196,253,309`).
- Dual-verifier tests cannot detect a broken verifier; 5/6 P2P PQ tests are tautologies.
- `check_operation_tags.py` cannot run (wrong CSV path); `check_api_arity.py` never reads `docs/api-baseline.json` and exits 1 at tip.

**Acceptance:** every named AX gate test exists, runs by name, and can fail for its named defect (prove by reverting the fix once); checkers runnable in CI.
**Re-audit:** `test-vacuity-audit`, `acceptance-criteria-audit`, `api-surface-audit`.

## P4 - block-pipeline

**Eliminates:** the chain-halt and restart prerequisites for replay.

- Post-activation block linkage computes fork-db ids under ambient legacy format (`application.cpp:683-691`, `db_block.cpp:220`, `fork_database.cpp:80-85`, `block.cpp:46-62`).
- State anchor: `compute_state_hash()` packs object ids, not contents (`object.hpp:155`), so the Python reference can never agree; producer hashes post-tx state, validator pre-tx; the stored anchor is re-emitted but asserted against a fresh full-state hash, so the second anchored block halts the chain (`db_block.cpp:644,805,1288-1291`); the PQ path skips the 10-minute delay; per-block O(state) serialization is a DoS (`db_block.cpp:1435-1478`).
- Object DB persistence runs under legacy format and drops PQ fields on restart (`index.hpp:368-381`); block-id/signee/precompute caches are not format-keyed.

**Acceptance:** two consecutive anchored blocks accepted; restart round-trip preserves PQ state; anchor validated only where emitted; incremental or checkpoint-only anchor cost.
**Re-audit:** `hardfork-upgrade-safety-audit`, `composability-interaction-audit`, `legacy-coexistence-invariance-audit`.

## P5 - authority-account

**Eliminates:** the account-lock prerequisite for migration and governance.

- `account_migrate_pq` clears `key_auths` after the only impossibility check, so a threshold reachable via key_auths plus address_auths becomes impossible and the account locks forever (`account_evaluator.cpp:514-517,535-538,581,590`).
- `migrate_address_auths` applies `address_keys` to both owner and active and clears key_auths; no address-to-replacement correspondence check (`account_evaluator.cpp:574-598`).
- Migration guard accepts zero-weight PQ keys and ignores special-authority changes (`account_evaluator.cpp:284-308,367-376`).

**Acceptance:** evaluator test with threshold carried by key+address auths; final authority `!is_impossible()` re-checked after rewrite; zero-weight rejected.
**Re-audit:** `pqc-key-backup-recovery-audit`, `consensus-determinism-audit`.

## P6 - confidential-supply

**Eliminates:** the supply-integrity prerequisite for retrievability and economics.

- `unblind_to_pq_account` has no value-conservation equation: no `verify_sum`, no asset binding, no `confidential_supply` debit (`confidential.cpp:142-160`, `confidential_evaluator.cpp:224-300`). Arbitrary mint during the exit window.
- Exit-window gate is inverted against BSIP-141: new blind deposits stay open, unblinding is refused after the window, and the hardfork fallback is dead when `disabled_time==0`.

**Acceptance:** mismatched input/amount rejected; `confidential_supply` reconciled exactly; window policy matches BSIP-141.
**Re-audit:** `stealth-composition-audit`, `supply-invariant-audit`, `pilot-coverage-audit`.

## P7 - wallet-custody

**Eliminates:** the wallet/memo prerequisite for SDK wallet parity.

- KEK mismatch: `encrypt_keys` seals with Argon2id("wallet-encryption-key") while `unlock` uses the password (`wallet_sign.cpp:138` vs `wallet.cpp:1426`); no HKDF-SHA-384 in C++ while JS/Python expand; no high-tier selection; stale shared vectors.
- PQ signing and memo keys are stored cleartext outside the sealed blob; `pq_memo_keys`/`pq_private_keys` are not reflected (`wallet_structs.hpp:226-231,382-396`).
- C++ memo envelope appends a 64-byte key-id trailer absent in JS/Python, so cross-SDK memos fail; key ids are outside the AEAD and never checked.

**Acceptance:** seal and open share one passphrase-derived KEK; all PQ key material reflected and encrypted; C++->Python/JS and reverse decrypt vectors pass.
**Re-audit:** `pqc-wallet-v2-audit`, `pqc-memo-registry-audit`, `pqc-brainkey-derivation`.

## P8 - p2p-transport

**Eliminates:** the network prerequisite for memo delivery and registry sync.

- Legacy v1 stcp framing changed (8-byte header + padding), so pre-PQ peers cannot connect even with `pq_required=false` (`stcp_socket.cpp:176-352`).
- Handshake transcript asymmetric; responder signs with ECDH, initiator verifies without it (`node.cpp:2140-2490`).
- Key confirmation is sent before `address_request`; responder closes.
- GCM record layer reads 16-byte-rounded lengths while writing unpadded records (desync).
- With `pq_required=true` the initiator accepts a responder with no PQ fields; `pq_required` is not configurable.

**Acceptance:** v1 peer connects; both peers derive identical session and confirmation keys; downgrade refused; record round-trip test.
**Re-audit:** `pqc-p2p-transport-audit`, `side-channel-timing-audit`.

## P9 - consensus-hardening

**Eliminates:** the liveness/governance/fee prerequisites for a safe activation.

- Witness descheduling at the deadline can empty `active_witnesses` and divide by zero (`db_maint.cpp:235-254`, `db_witness_schedule.cpp:110`).
- Omission guards are dead `else if` branches, so a proposal omitting `pq_serialization_active`/`pq_emergency_sunset` clears the latches; `do_apply` writes proposed parameters verbatim, re-enabling disabled PQ schemes (`committee_member_evaluator.cpp:83-117,250-283`).
- Last-family floor counts reserved tag 1; PQ byte budget defaults to unlimited and is per-tx only; PQ data fee never charged; historical fee schedule lacks tags 78-80 (`evaluator.hpp:155`).

**Acceptance:** maintenance keeps `min_witness_count`; latch-cannot-clear tests; block-level budget enforced; PQ fee charged; full fee table.
**Re-audit:** `crypto-agility-audit`, `pqc-fee-economics`, `pqc-blocksize-tps-audit`.

## P10 - crypto-assurance

**Eliminates:** the crypto-trust prerequisite for Gate G1.

- Vendored `secp256k1_ecdh` uses secret-indexed wNAF table reads (`ecdh_impl.h:87-96`, `ecmult_impl.h:117-124`); the constant-time comment is false.
- HMAC confirmation compare is non-constant-time (`peer_connection.cpp:421`).
- No executed dudect evidence for ML-DSA sign, ML-KEM encaps or the hybrid combiner; timing tests silently pass when skipped.
- Dual verifier is not independent in the default build (`FC_PQ_REQUIRE_DUAL_VERIFIER=OFF`; secondary is the same OpenSSL call).
- `from_seed` ignores the seed on liboqs (`mldsa.cpp:615-627`, `mlkem.cpp:709-716`).
- Argon2id entropy estimator overestimates (class-count heuristic).

**Acceptance:** fixed-vs-random dudect logs published for the three PQ primitives; constant-time scalar multiply; `CRYPTO_memcmp`; independent second backend enforced; seed keygen deterministic or explicitly unsupported on every backend.
**Re-audit:** `pqc-crypto-primitive-audit`, `side-channel-timing-audit`, `wallet-prover-crypto-audit`.

## P11 - js-sdk

**Eliminates:** the JS half of Gate G1(b).

- `signature_variant.fromByteBuffer` rejects trailing bytes, so 2+ PQ signatures and all current-format block headers fail to decode (`types.js:1593-1595`).
- `chain_parameters` extension list is 8 fields in the wrong order vs core's 18 (`operations.js:1402-1435` vs `chain_parameters.hpp:84-107`).
- PQ-native ops and PQ signatures serialize under the legacy default; `_broadcast` drops `pq_signatures` (`types.js:1717,1747-1777`, `TransactionBuilder.js:1160`).
- SLH-DSA representation split and base58 missing the pset byte; KEM sentinel `0xFF` vs core `0x00`.

**Acceptance:** byte-for-byte agreement with core fixtures for every PQ op; JS signs and verifies against a core-produced digest.
**Re-audit:** `pqc-js-sdk-audit`, `pqc-interop-matrix`.

## P12 - python-sdk

**Eliminates:** the Python half of Gate G1(b).

- `Signed_Transaction.__init__` raises NameError (`signedtransactions.py:29`); `pq_signatures` never enters `self.data` (`:36-46`).
- `PQGatedVector` omits the vector count prefix (`objects.py:211-215`).
- SLH-DSA pset drift; `proposal_create` lacks the gated field before extensions (`operations.py:261-289`); `sign_transaction_pq` digest differs from core (`transactionbuilder.py:47-60,320-327`); `account_migrate_pq` address_keys use the classical key type (`operations.py:1326-1336`).

**Acceptance:** byte-for-byte agreement with core fixtures; Python signs and verifies against a core-produced digest; wallet v2 tests pass.
**Re-audit:** `pqc-python-sdk-audit`, `pqc-wallet-v2-audit`, `pqc-interop-matrix`.

## P13 - formal-model

**Eliminates:** the AX-R18 prerequisite for authority-model assurance.

- `model.py --all` exits 1; all 13 configs `states_ok=false` (Forge twin doubles states). Director reproduced.
- TLA+ `Classify` diverges from A3 4.12 and the Python model for mixed-classical-suffices (`PQAuthority.tla:93`).
- The Forge hook is a vacuous falsifier (changes no weight; `QuantumSafe` cannot fail).

**Acceptance:** `run.sh` exits 0 and prints matching Python/TLC counts for every config; Forge either falsifies a real invariant or is removed.
**Re-audit:** `formal-verification-audit`.

## P14 - replay-evidence

**Eliminates:** the Gate G1(a)/AX-R23 prerequisite.

- Only a synthetic log exists (zero chain id, placeholder signatures); the head check compares the `--expect-head` argument to the same file's last id, with no chain replay (`replay_mainnet_log.py:262-281`); state hashes are never compared to `compute_state_hash()` or the Python reference (`:304-326`).
- Coverage document describes the synthetic log, cites a stale node commit and claims dual-verifier checks the tool does not perform.
- Replay workflow uses a missing fixture, omits `--expect-head`, and runs `make -j$(nproc)`.

**Acceptance:** recorded mainnet segment replayed through witness_node; independently published head id matched; C++ and Python state hashes equal; regenerated coverage.
**Re-audit:** `replay-soak-audit`, `acceptance-criteria-audit`.

## P15 - release-supply

**Eliminates:** the AX-R19/AX-R20 supply-chain prerequisite.

- No workflow produces dual LMS + ML-DSA-87 signatures; publish jobs reference a nonexistent `../build/release-signatures/dual-manifest.json`, a missing `tooling/verify_release.py`, and an unsupported `--manifest` flag.
- LMS key state is a sealed file, not HSM-held; ML-DSA keys sit in SoftHSM.
- SBOM hashes are placeholders; CBOMs omit AWS-LC/liboqs versions, KAT rows, and several used algorithms (secp256k1/ECDH, SHA-family, AES-256-CBC, LMS).

**Acceptance:** a signed artifact with both signatures verifies with a committed verifier; CBOM completeness scan clean.
**Re-audit:** `pqc-release-supply-chain`, `pqc-cbom-inventory`.

## P16 - governance-docs

**Eliminates:** the BSIP-readiness and claim-truthfulness prerequisite.

- Three divergent `bsip-index.json` copies; checker validates gates against its own registry; index cites undefined AX-C gates and omits cited AX-R gates; BSIP-137..144 cite no gate.
- AGENTS.md/TODO.md/BSIP claims contradicted by code (test counts, missing files that exist, enforced budgets that are not enforced).

**Acceptance:** one index with `owning_package` + `acceptance_gates`, validated against Spec Section 6; every status claim matches an executable check.
**Re-audit:** `bsip-readiness-review`, `protocol-claim-truthfulness-audit`, `deliverable-alignment-audit`.

## P17 - external-gate

**Eliminates:** nothing upstream; it is the final GO prerequisite.

- Mainnet replay, JS/Python release plus 30-day testnet, 80% witness PQ commitment, two explorers, exchange conformance, rollback rehearsal, 7-day green nightly, and the independent AX-J5 audit are all unproven; the rollback log is an unexecuted template and no workflow history exists.

**Acceptance:** each condition has published, independently checkable evidence; `production-readiness-gate` returns GO.
**Re-audit:** `production-readiness-gate`, `acceptance-criteria-audit`, `external-audit-engagement`, `audit-director`.
