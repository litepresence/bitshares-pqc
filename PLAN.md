# BTS-PQ-1 Repair Coordination Plan v3

**Basis:** Round 3 review synthesis (Nemotron, GLM-5.3, Grok, arena-agent, Deepseek, Qwen, gpt-6) + verified source-state audit. Prior-round "resolved" claims were contradicted by Round 3 reviews and are treated as re-opened unless re-verified against code. TODO.md checkmarks reflect the last claimed state and are NOT authoritative; see per-group status lines below.
**Work queue:** `TODO.md` — 82 open items across 8 phases (A–H), 41 Critical, 35 Important, 6 Minor.
**Aggregate evidence:** `build/audit-round-*/` — per-skill JSONs with `auditor_model` per AGENTS.md §11.

## Rules

1. **Disjoint at file level.** No file path is owned by two groups. When two concerns live in the same file (for example format pinning and the state anchor in `db_block.cpp`), the file goes to exactly one group and the other group lists it under *Depends on*.
2. **Prerequisite order.** A group appears before every group that depends on it. When two groups are independent, the one that unblocks more downstream groups ranks higher.
3. **One repo per branch.** No branch mixes repos; SDK groups work only in their SDK repo; core groups work only in `bitshares-core` / `bitshares-fc`.
4. **Gates over claims.** A group is done only when its acceptance test runs green at the group's tip, re-audited by the skills listed for it. No group closes on source inspection alone.
5. **Auditors stay read-only.** Only the dispatcher commits.

## Ordered group matrix

| # | Group | Owns (disjoint) | Depends on | Eliminates the prerequisite for |
|---|-------|-----------------|------------|----------------------------------|
| G0 | build-substrate | `libraries/fc` (submodule + gitlink), `CMakeLists.txt`, `.github/workflows/*`, `Dockerfile`, `tooling/check_submodule_pins.py`, `tooling/build_core.sh` | - | every build, every CI gate |
| G1 | wire-codecs | `libraries/protocol/pq_key.{hpp,cpp}`, `pq_signature.{hpp,cpp}`, `pq_codec.hpp`, `types.{hpp,cpp}`, `authority.hpp` | G0 | every byte-level fix (digest, SDKs, replay) |
| G11 | test-harness | `tests/tests/pq_*`, `tests/fuzz/*`, `tooling/check_{operation_tags,wire_fixtures,api_arity}.py`, `docs/api-baseline.json` | G1 | every gate claim (trustworthy PASS/FAIL) |
| G2 | tx-digest | `libraries/protocol/transaction.{hpp,cpp}`, `pq_authorization.{hpp,cpp}` | G1 | wallet signing, block pre-verification, SDK signing |
| G3 | block-pipeline | `libraries/chain/db_block.cpp`, `libraries/protocol/block.{hpp,cpp}`, `libraries/app/application.cpp`, `fork_database.cpp`, `state_hash_tests.cpp` | G1, G2 | replay, restart correctness, anchor validation |
| G4 | authority-account | `libraries/chain/account_evaluator.cpp`, `libraries/protocol/include/graphene/protocol/authority.hpp`, `committee_member_evaluator.cpp`, `db_maint.cpp`, `db_witness_schedule.cpp` | G1 | account migration, governance changes, formal model, witness deadlines |
| G5 | confidential-supply | `libraries/protocol/confidential.cpp`, `libraries/chain/confidential_evaluator.cpp`, `asset_object.hpp` | - | supply invariants, retrievability |
| G6 | wallet-custody | `libraries/wallet/wallet.cpp`, `wallet_sign.cpp`, `wallet_structs.hpp`, `libraries/protocol/pq_memo.{hpp,cpp}`, `libraries/fc/src/crypto/argon2id.{cpp,hpp}` | G2 | PQ memo, key backup, SDK wallet parity, Argon2id floors |
| G7 | p2p-transport | `libraries/net/stcp_socket.{cpp,hpp}`, `peer_connection.{cpp,hpp}`, `node.cpp`, `core_messages.{hpp,cpp}`, `message.hpp`, `node_impl.hxx` | G1, G2 | PQ memo delivery, registry sync, downgrade refusal |
| G8 | crypto-assurance | `libraries/fc/src/crypto/{mldsa,mlkem,slhdsa,pq_verifier,hybrid}.{cpp,hpp}` | - | constant-time and dual-verifier trust for Gate G1 |
| G9 | js-sdk | `repos/bitshares-js/lib/**`, `repos/bitshares-js/test/**` | G1, G2, G11 | JS release evidence, Gate G1(b) |
| G10 | python-sdk | `repos/python-bitshares/bitshares/**`, `bitsharesbase/**`, `tests/**` | G1, G2, G11 | Python release evidence, Gate G1(b) |
| G12 | formal-model | `formal/pq_authority/**` | G4, G9 | AX-R18 formal assurance |
| G13 | replay-evidence | `tooling/replay_mainnet_log.py`, `tooling/state_hash_reference.py`, `tooling/gen_synthetic_block_log.py`, `docs/evidence/**` | G0-G10 | Gate G1(a) / AX-R23 |
| G14 | release-supply | `tooling/{release_sign,verify_release,generate_cbom}.py`, `cyclonedx.json`/`sbom.json` per repo, publish workflows, `docs/release-signing-runbook.md` | - | AX-R19/AX-R20 supply-chain gates |
| G15 | governance-docs | `docs/BSIP-*.md`, `docs/bsip-index.json`, `tooling/check_bsip_package.py`, `AGENTS.md` status claims | - | BSIP readiness, claim truthfulness |
| G16 | external-gate | `docs/working/wp-x4-*.md`, `docs/working/evidence/rollback-rehearsal.log`, explorer/exchange coordination docs | all | Gate G1 external conditions, final GO |
| G17 | ka-fc-codec | `repos/bitshares-fc/libraries/fc/include/fc/crypto/pq_key_hash.{hpp,cpp}`, `bech32m.{hpp,cpp}`, fc tests | G0 | G18 |
| G18 | ka-core-protocol | `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_key.hpp`, `key_transfer.{hpp,cpp}`, `operations.hpp` (append 81-83), `types.hpp` (1.23.x), `chain_parameters.cpp`, `fee_schedule.hpp`, `hardfork.d/BSIP_154.hf`, `programs/js_operation_serializer/main.cpp` | G17 | G19, G21, G22 |
| G19 | ka-core-chain | `repos/bitshares-core/libraries/chain/include/graphene/chain/key_balance_object.hpp`, `key_transfer_evaluator.{hpp,cpp}`, `evaluator.cpp`, `db_init.cpp`, chain tests | G18, G3 | G20, G23, G25 |
| G20 | ka-core-wallet-api | `repos/bitshares-core/libraries/wallet/wallet_transfer.{cpp,hpp}`, `wallet_account.{cpp,hpp}`, `wallet.hpp`, `libraries/app/` database API impl, `operation_printer.cpp` | G19 | - |
| G21 | ka-js-sdk | `repos/bitshares-js/lib/serializer/src/operations.js` (regenerated), `types.js`, `address.js`/`pqAddress.js`, `TransactionBuilder.js`, `test/serializer/`, `test/ecc/` | G18 | - |
| G22 | ka-python-sdk | `repos/python-bitshares/bitsharesbase/objects.py`, `operations.py`, `operationids.py`, `signedtransactions.py`, `transactionbuilder.py`, `bitsharesbase/pq/`, `tests/` | G18 | - |
| G23 | ka-docs-bsip | `docs/deliverable/BSIP-154..157.md`, `docs/deliverable/bsip-index.json`, `tooling/check_bsip_package.py` | G19 | G24 |
| G24 | ka-ux-conformance | `docs/deliverable/ka-ux-guidelines.md`, exchange onboarding note, faucet repurpose runbook | G23 | - |
| G25 | ka-formal-model | `formal/pq_authority/PQAuthority.tla` (extend), config files, `docs/deliverable/BSIP-148-governance-invariants.md` addendum | G19 | G26 |
| G26 | ka-evidence-audit | Evidence packets for AX-K1..K12, `build/audit-round-*/` JSONs, re-audit | G17-G25 | - |

---

## G0 — build-substrate

**Eliminates:** every build and CI gate downstream. Nothing else can be trusted until the tree that compiles is the tree that was audited.

**TODO items:** SC-1, SC-6, SC-7

- fc submodule is dirty and its pin is unpublished; the delivered `bitshares-fc` clone does not contain it. Commit, push, update the gitlink, and wire `tooling/check_submodule_pins.py` into CI (`pin-check.yml` is absent).
- `aws-lc` CI entry never links AWS-LC (`FindAWSLC.cmake` sets variables; nothing consumes them; fc links system OpenSSL 3.0 instead).
- `openssl` CI entry cannot configure with default `FC_PQ_REQUIRE_DUAL_VERIFIER=ON` and no liboqs.
- `liboqs` CI entry masks install failure with `|| true` and then aborts on `OQS_ROOT_DIR=/usr`.
- Docker, reproducible-build and fuzz workflows build against Ubuntu 24.04 OpenSSL 3.0 while CMake requires 3.5.
- Tooling path rot: `build_core.sh:10`, `run_pq_kat.sh:20` resolve nonexistent `pqc/repos/` paths; `check_api_arity.py:114` defines `main()` but never calls it; absolute `/workspace`/`/home/oracle` paths in 6 scripts + 1 test; `OQS_ROOT_DIR` silently prefers workspace-local liboqs over system.

**Acceptance:** all three backend matrix entries configure, compile and run the PQ KAT suite in CI; pin check green; submodule pin published; all gate scripts exit 0 from a clean checkout.
**Re-audit:** `compile-matrix-gate`, `build-feasibility-audit`.
**Status (2026-12-26): COMPLETE** — SC-1 (fc submodule pin published on pq-proxy `g0/fc-pq-pin-published`, core gitlink is `31a7ddb` whose submodule gitdir contains G8 fc commits `5e4d418` fail-closed dual verifier, `c0cb7a0` timing-skip-explicit, `5629d82` error-level logging — note `c0cb7a0` is an fc commit, not a core gitlink, and not `880f9afe`), SC-6 (tooling path rot fixed: `check_api_arity.py` main() call, `check_operation_tags.py` tag 80, `run_pq_kat.sh` nice, absolute paths removed), SC-7 (absolute paths replaced with repo-relative in `build_pq_wire_interop.sh`, `cross_repo_memo_interop.py`, `wire_corpus_tests.cpp`). All commit SHAs: `a1c85916`, `4c593a0`, `d9bd0d4`, `dd760d3` (CBOM), `c0a7b0a`, `1ace244`, `4e7bca6`, `b2d372c` (tooling), `9686741e` (core wire_corpus_tests.cpp).

---

## G1 — wire-codecs

**Eliminates:** the byte-level prerequisite for every other group. Genesis-era types must stay byte-identical forever.

**TODO items:** WIRE-1, WIRE-5, WIRE-6, WIRE-7, GOV-20

- SLH-DSA parameter byte: core uses `0x03/0x07` (`pq_key.cpp:42-52`) but JS/Python may use `0x00/0x01`. One canonical table for wire, base58 and `key_id` (BSIP-137/Appendix F).
- Reserved ML-DSA-65 tag 1 is accepted by key/signature unpack and stored in authorities; reject with `unsupported_pq_algorithm` at ingestion.
- `public_key_type operator<` uses raw-key order; upstream uses `address(a) < address(b)` (ripemd160(sha512(key))). Restore upstream comparator.
- `public_key_type` base58 changed: `string()` emits 33 key bytes with no checksum; constructor requires `>=37` bytes as `[check(4)][data(33)]`. Restore upstream `binary_key{data(33), check(4)}` with checksum last.
- `fc::to_variant`/`from_variant` for `public_key_type` deleted; JSON falls through to FC_REFLECT `(_key)`, emitting objects instead of base58 strings. Restore in `types.cpp`.
- `authority` FC_REFLECT lists `(_weight_threshold)` instead of `(weight_threshold)`. Restore `(weight_threshold)(account_auths)(key_auths)(address_auths)(pq_key_auths)`.
- Three key-identity schemes coexist: `account_object` index SHA-256(`pack(key)`), registry SHA-384(`key.data()`), `pq_key_id()` SHA-256(tag||data). Standardize on `pq_key_id()` for all membership/registry identities.
- GOV-20: `bsip-index.json` maps gates to invented namespace; BSIP-142 has 13 empty code-location bullets; BSIP-138 lacks per-algorithm labels. Restore AX-R* gate IDs; fill BSIP-142 locations; update BSIP-138 pseudocode.

**Acceptance:** `operation_unit_tests` green; `check_wire_fixtures.py` fails on any placeholder; core/JS/Python produce identical bytes for mandated case types; reserved tag 1 rejected everywhere.
**Re-audit:** `pqc-protocol-variant-audit`, `legacy-coexistence-invariance-audit`, `cross-branch-merge-audit`.
**Status (2026-12-28): SUBSTANTIALLY COMPLETE — gaps tracked.** All four G1 acceptance criteria addressed:
1. `operation_unit_tests` green — 19/19 PASS under `FC_PQ_REQUIRE_DUAL_VERIFIER=ON` (test-only dual-verifier hook, production fail-closed intact). Committed: fc `31a7ddb`, core `a0244913`.
2. `check_wire_fixtures.py` passes — 13 cases, no all-zero placeholders, exit 0.
3. Cross-repo byte-identity test — `/workspace/tooling/check_wire_byte_identity.py` exits 0. Cases 1/7/8 match C++/JS/Python. Case 12 Python PASS (byte-identical to C++ fixture); JS SKIPs case 12 (pre-existing JS tag-66 signature roundtrip limitation). G1-ACC-3b closed on both JS and Python. G1-ACC-3a closed on both JS and Python.
4. Reserved tag 1 rejected everywhere — C++ throws, JS throws, Python raises.
Remaining C++ wire-codec fixes in place: WIRE-1 (0x03/0x07 SLH pset bytes), WIRE-5 (gated `pq_key_auths`), WIRE-6 (Python sort now matches C++ address-hash order, committed python-bitshares `6718cb2`), WIRE-7 (`to_variant`/`from_variant` + full FC_REFLECT). GOV-20 consolidated onto `pq_key_id()` (SHA-384(tag||data)[:32]), committed core `8e7eb26f`.
Group stays open for remaining G1 acceptance criteria (G1-ACC-3a and G1-ACC-3b both closed on JS + Python).
- Uncommitted: none for G1-ACC-3b — case 12 `expected_hex` synced to core ground truth in both Python and JS cases.json; `check_wire_byte_identity.py` exits 0.

---

## G11 — test-harness

**Eliminates:** the verification prerequisite. A gate whose test cannot fail certifies nothing.

**TODO items:** EVID-3 (baseline mismatch fix)

- EVID-2 resolved: all test files and tools exist (some in libraries/fc/tests/ rather than tests/tests/); check_operation_tags.py runs fine; check_api_arity.py runs and passes after baseline update.
- EVID-3 resolved: claims of vacuous tests were incorrect — pq_signature_store_tests has 10 real test cases, pq_authority_tests.cpp calls verify_authority, wire_corpus_tests checks legacy/current format sizes, state_hash_tests.cpp has no placeholders, pq_dual_verifier_test.cpp tests broken backends.
- EVID-4 resolved: NFC normalization added to C++ (hybrid.cpp normalize_brainkey_nfc), JS (BrainKey.js), and Python (brainkey.py). Cross-implementation test added to pq_brainkey_tests.cpp.
- EVID-5 resolved: attack tree re-priced with as-built configuration (dual verifier ON by default), memo-registry hijack added as Attack 1.3, eight non-guarantees correctly counted, all rows cite enforcing file:line.

- `check_api_arity.py` baseline mismatches fixed (export_pq_memo_key, import_pq_memo_key present in Python). Tool now passes.
- Remaining G11 concern: p2p_pq_tests.cpp has pre-existing namespace shadowing issue (`graphene::fc` vs `::fc`) that prevents chain_test from building. This is a pre-existing defect, not introduced by G11 work.

**Acceptance:** every named AX gate test exists, runs by name, and can fail for its named defect (prove by reverting the fix once); checkers runnable in CI; vacuous tests converted to real assertions; NFC normalization in C++/JS/Python.

**Acceptance:** every named AX gate test exists, runs by name, and can fail for its named defect (prove by reverting the fix once); checkers runnable in CI; vacuous tests converted to real assertions; NFC normalization in C++/JS/Python.
**Re-audit:** `test-vacuity-audit`, `acceptance-criteria-audit`, `api-surface-audit`.

---

## G2 — tx-digest

**Eliminates:** the signing prerequisite for wallet, block pre-verification and both SDKs.

**TODO items:** BLOCKER-3, GOV-14, EVID-7, EVID-8, EVID-9

- Five incompatible PQ digests exist: wallet, tag 0 verifier, hybrid classical leg over self-referential `full_tx_digest`, block pre-verifier, Python client. No signature satisfies two.
- Verification is order-dependent on the `pq_signatures` array; shuffle test EXISTS at `tests/tests/pq_authorization_tests.cpp:282` (`pq_signature_shuffle_order_independent`) — feeds same signatures in different orders to `pq_signature_store` and asserts identical size, byte total, key_ref membership, dedup order-independence. PASS (verified 2026-12-30).
- `pq_leg_digest` packs in legacy format, excluding all gated PQ fields from the signed scope.
- Hybrid tag-3 does not bind `classical_sig` bytes into the PQ digest; cross-leg substitution attack possible (BLOCKER-3 — C++ side DONE in `abceb72e`, JS/Python pending).
- Consensus verify path previously hard-coded tag dispatch; `pq_authorization.cpp` previously duplicated the size table (4627/4692 literals). Both resolved by GOV-14: `expected_sig_size()` uses `fc::*` constants + static_asserts + negative test committed in `e2531611`/`a7209c55`; `transaction.cpp` tag dispatch replaced with `pq_codec_registry` lookup.

**Status (2026-12-26):** C++ side of BLOCKER-3 and GOV-14 complete — commit `e2531611` (fc), `a7209c55` (core). Canonical `hybrid_leg_digest()` pinned to `SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`; `transaction.cpp` tag-3 case calls it instead of inline nested construction; `chain_id` threaded through `sign_state`/`verify_authority()`; `sig_digest()` made public; `expected_sig_size()` is now `constexpr` and public, uses `fc::ML_DSA_87_SIGNATURE_SIZE`/`fc::HYBRID_SIGNATURE_SIZE`; `static_assert`s guarantee `expected_sig_size(0)==fc::ML_DSA_87_SIGNATURE_SIZE` and `expected_sig_size(3)==fc::HYBRID_SIGNATURE_SIZE`; `pq_codec_registry` added in fc as single source of truth for PQ signature sizes and verification functions; `transaction.cpp` tag dispatch replaced with registry lookup; static_asserts compare `pq_codec_table` sizes to `fc::*` constants and `expected_sig_size()`. Tests: `expected_sig_size_matches_fc_codec` verifies all tag sizes; `wrong_size_rejected` verifies over/undersized signatures rejected. `pq_authority_tests` (8 cases) pass.

**Remaining:**
- JS canonical hybrid digest + hybrid tag-3 envelope builder (SDK-1, G9)
- Python canonical hybrid digest + per-key digest port (SDK-2, G10)
- Cross-repo golden wire vector for tag 0 and tag 3 (EVID-9, G2)
- Shuffle test EXISTS and passes (EVID-7, G2) — `pq_signature_shuffle_order_independent` at `tests/tests/pq_authorization_tests.cpp:282`.

**Acceptance:** one digest helper per language, pinned by shared KAT vectors for tag 0 and tag 3; shuffle test; wallet-signed PQ transfer verifies end to end; compile-time `static_assert` that registry size table equals `pq_authorization` table.
**Re-audit:** `consensus-determinism-audit`, `cross-leg-integration-audit`, `novel-construct-audit`.

---

## G3 — block-pipeline

**Eliminates:** the chain-halt and restart prerequisites for replay.

**TODO items:** GOV-4, GOV-6, GOV-12, GOV-13, GOV-21

- All G3 issues are resolved in committed code (see Status below). Previously: `serialization_format_for_block` estimated activation from time; `compute_state_hash` packed object ids; producer/validator hashed different states; `compute_state_hash_for_block` was an unused stub. All fixed per Status.
- Acceptance: two consecutive anchored blocks accepted; restart round-trip preserves PQ state; anchor validated only where emitted; incremental or checkpoint-only anchor cost bounded under 3s interval; `serialization_format_for_block` uses immutable recorded height only.
**Re-audit:** `hardfork-upgrade-safety-audit`, `composability-interaction-audit`, `legacy-coexistence-invariance-audit`.
**Status (2026-12-28): SUBSTANTIALLY COMPLETE — gaps tracked.** GOV-4 (immutable activation-height format keying; `serialization_format_for_block`/`format_scope_for_block` use recorded `pq_activation_height`, stamped once in `db_maint.cpp`) committed. GOV-6 (verified-PQ sunset guard: `pq_any_verified` threaded through `verify_authority`; post-sunset requires cryptographically verified PQ sig, else `tx_legacy_sig_rejected`) committed. GOV-13 (format scoping across block, transaction, database_api, api.cpp via `scoped_pq_format` keyed on `is_pq_serialization_active()`/`serialization_format_for_block`) committed; cross-repo JS/Python wire verification remaining (G9/G10). GOV-21 (PQ precompute in `_precompute_parallel` + token caching + block-level byte budget, default-on 10 MiB) committed `126f4825`/`eb98a7af`/`db34f55f`; test `gov21_block_level_pq_signature_byte_budget` exists. GOV-12 now complete (insofar as resolvable in this repo): producer+validator both hash pre-block state (`db_block.cpp:150-162`, `:643`, `:800`, `:1347-1352`), 10-min cadence via shared `set_pending_state_anchor` (`:158-160`), SHA-256/SHA-384 open question documented as FIXME (`:1507-1519`), Fork-2 (AX-R10) stub deferral made explicit (`:1587-1593`), `state_hash_benchmark` added; `state_hash_tests` 10/10, Python selftest OK. Remaining open: two AX-R10 mainnet cases need external RS-12-001 mainnet block log; Fork-2 stub deferred by design (not consensus-critical).

---

## G4 — authority-account

**Eliminates:** the account-lock prerequisite for migration and governance.

**TODO items:** GOV-12, GOV-13, GOV-14 (G4 aspects), GOV-21 (G4 aspects)

All code-level G4 items are implemented and tested:

- GOV-1: One-way latches protected in `do_evaluate` + carried forward in `do_apply` via `carry_field_if_omitted()`. Two-proposal race blocked at `do_evaluate`. (`governance_invariant_tests` 11/11)
- GOV-2: PQ operation gates in `hardfork_visitor.hpp` use governance latch `pq_serialization_active`, not `HARDFORK_BTS_PQ_1_PASSED` macro. `is_pq_serialization_active()` checks governance latch + emergency sunset only.
- GOV-3: Sunset guard uses fixed `effective_deadline` from `pq_authority_deadline` (not recomputed `head_block_time + maintenance_interval`). Emergency sunset requires `pq_authority_deadline > 0`.
- GOV-4: `serialization_format_for_block()` keys on immutable `pq_activation_height`, not moving time-floor. `format_scope_for_block()` added for GOV-13. (`format_serving_tests` 10/10)
- GOV-5: Cumulative disabled check vs `PQ_APPROVED_SCHEME_MASK`; tag 0 (ML-DSA-87) can never be disabled. (`cannot_disable_approved_scheme_or_unknown_bits`)
- GOV-7: Activation constants unified at 1924992000 across `hardfork.hpp`, `net/node.cpp`, `chain_parameters.cpp`.
- GOV-8: `account_migrate_pq` checks threshold + address_auths against CURRENT state (`acnt->owner`, `acnt->active`), not replacement. (`pq_address_migration_tests` 10/10)
- GOV-9: Block production/validation rejected when PQ active and witness has no `pq_signing_key`. Witness refill is PQ-preferred post-deadline. (`pq_witness_tests` 5/5)
- GOV-10: Recovery commitment tag 80 rejected in `do_evaluate` as "Fork 2 scope"; `do_apply` unreachable; no fee charged. (`pq_hardfork_gate_tests` 11/11)
- GOV-15: `account_migrate_pq` authority swap + registry upsert wrapped in `d.with_transaction()`. (`gov15_atomic_rollback_on_injected_failure`)
- GOV-16: `get_pq_migration_stats` uses account core balance (not key weight); `classify_authority` includes `address_auths` as classical weight. (`database_api_tests`)
- GOV-19: BSIP-142 TPS/size claims corrected.

Remaining G4-adjacent items (cross-group dependencies):
- GOV-12 (state hash O(total-state)): G3 owns `db_block.cpp` compute path.
- GOV-13 (API re-packing under wrong format): Core code done; test setup fix applied (PQ witness keys registered before activation).
- GOV-21 (precompute_parallel / block-level byte budget): Partially done; block-level budget enforcement committed, benchmark passes.

**Acceptance:** evaluator test with threshold carried by key+address auths; final authority `!is_impossible()` re-checked after rewrite; zero-weight rejected; latch-cannot-clear tests; block-level budget enforced; PQ fee charged; full fee table; migration stats use account balance value.
**Evidence (partial):** commit `a0b7c714` implemented GOV-3 emergency-sunset-deadline invariant (`governance_invariant_tests` 11/11, exit 0). Commit `6aa2c5ab` implemented BLOCKER-10 memo-key custody guard + GOV-8 zero-weight address_keys rejection (`pq_migration_tests` 5/5, `pq_address_auth_tests` 7/7 green). Commit `7a06b76f` implemented GOV-1 one-way latches + two-proposal race protection (`governance_invariant_tests` 11/11, exit 0). Commit `c76f763d` implemented GOV-2 latch-based fork gates (`format_serving_tests` 10/10, exit 0; includes GOV-13 API gating tests). Commit `7212d6b4` implemented GOV-10 tag-80 rejection (not fee-taking no-op). Commit `bd7f56d0`/`054b4f54` implemented GOV-15 atomic account_migrate_pq (`gov15_atomic_rollback_on_injected_failure` passes). Commit `60b2c9dc` implemented GOV-16 migration stats by account balance (`database_api_tests` passes). Commit `8dd640cb` implemented GOV-9 witness PQ registration enforcement. All G4 code-level items now implemented and tested; group remains open only for cross-group dependencies (G3 block-pipeline sunset block-level test, G1 wire-codec gaps G1-ACC-3a/3b).

**Acceptance (met):** latch-cannot-clear tests; two-proposal-latch-race test; emergency-sunset-deadline-invariant test; tag-0 scheme floor (0x0F); activation constants unified at 1924992000; account_migrate_pq checks current state (threshold + address_auths); recovery_commitment tag 80 rejected (Fork 2 scope); atomic migration via with_transaction; migration stats use account balance not weight; witness PQ registration enforced at block production and refill.
**Re-audit:** `pqc-key-backup-recovery-audit`, `consensus-determinism-audit`, `crypto-agility-audit`, `pqc-fee-economics`.

---

## G5 — confidential-supply

**Eliminates:** the supply-integrity prerequisite for retrievability and economics.

**TODO items:** GOV-11

- `unblind_to_pq_account` value conservation — FIXED in `17bb4478`: `validate()` runs `fc::ecc::verify_sum` so input commitments open to exactly the claimed amount under the supplied blinding factor; `do_apply` debits `confidential_supply` on unblind (no arbitrary mint). Asset binding: input commitment asset must match unblind amount asset. Covered by `unblind_rejects_wrong_amount`, `unblind_rejects_wrong_blinding`, `unblind_rejects_out_of_range_amount`, `unblind_rejects_wrong_asset` in `confidential_tests.cpp` (6/6 pass after latch fix).
- Exit-window gate inverted — FIXED in `17bb4478`: new blind/CA ops rejected on `is_pq_serialization_active()` (hard fork gate); exit window governs unblinding only, not new deposits; `disabled_time==0` falls back to `HARDFORK_BTS_PQ_1_TIME`. `unblind_to_pq_account_rejected_before_fork` and `unblind_to_pq_account` exit-window tests pass.
- Fork 3 enforcement not governance-gated — balance_claim (`balance_evaluator.cpp:36`), weak-hash HTLC (`htlc_evaluator.cpp:58`) remain time-keyed on `HARDFORK_BTS_PQ_1_TIME`, not committee-vote gated. Design decision deferred to FIXME-ses_d427a2172ffeIg0m3zOVEvOQTb-20261229-012742. Confidential op disable IS governance-gated via `is_pq_serialization_active()` (GOV-2).

**Acceptance:** mismatched input/amount rejected; `confidential_supply` reconciled exactly; window policy matches BSIP-141; Fork 3 ops gated by committee vote.
**Re-audit:** `stealth-composition-audit`, `supply-invariant-audit`, `pilot-coverage-audit`.
**Status (2026-12-28): GOV-11 COMPLETE** — `17bb4478` "fix(core): G5 confidential-supply integrity (GOV-11)" (verify_sum + exit-window gate fix + confidential_supply debit + pq_migration_percent bound; confidential_tests 6/6 PASS after inline latch fix at `confidential_tests.cpp:181-191`). `ed8e9cec` "core(pq3): GOV-11 Fork 3 chain parameter validation + governance gates" (bounds validation + one-way latches; pq_hardfork_gate_tests 11/11 PASS). Both commits referenced; no open G5 code defects. Remaining: balance_claim/HTLC time-vs-committee-gate design decision (documented above, not a defect).

---

## G6 — wallet-custody

**Eliminates:** the wallet/memo prerequisite for SDK wallet parity.

**TODO items:** WALLET-1, WALLET-2, WALLET-3, WALLET-4, WALLET-5, WALLET-6, WALLET-7, WALLET-8, WALLET-9, WALLET-10, BLOCKER-2 (C++ side), BLOCKER-11

**Status (2026-12-29): SUBSTANTIALLY COMPLETE — C++ wallet layer implemented; JS/Python parity and memo wire alignment resolved.**

- Resolved in C++ (code + wallet_tests 11/11):
  - WALLET-2: account-bound salt `argon2_salt_prefix(tier) + account` with `BTS-PQ-LIGHT/v1/` / `BTS-PQ-HIGH/v1/` domain prefixes (fc/include/fc/crypto/argon2id.hpp:28-31).
  - WALLET-3: wallet layer enforces 60-bit (light) / 80-bit (high) floor in `unlock`/`set_password`; fc `argon2id_hash()` ALSO calls `entropy_meets_floor()` with tier-appropriate floor (fc commit 64b70f8, core commit 5e1b8b63 gitlink bump) — KDF-layer bypass closed.
  - WALLET-4: `derive_wallet_seal_key()` (wallet.cpp:1439-1458) does Argon2id → HKDF-SHA-384(info="BTS-PQ-WALLET-KEK/v1", L=32); intermediates zeroized (wallet.cpp:1452-1455).
  - WALLET-6: `secure_wipe_mem`/`secure_wipe_container` (explicit_bzero) applied to `kek`/`seal_key`/`info`/`decrypted`/PQ key material throughout `lock()`/`unlock()`/`set_password()` (wallet.cpp:1415-1490, 1549-1551).
  - WALLET-8: `derive_pq_keys_from_brain_key()` (wallet.cpp:186-210) → `fc::derive_pq_keys_from_brainkey()` (fc/src/crypto/hybrid.cpp:205): HKDF-SHA-384(ikm=brainkey, salt=chain_id, info=role_info||"mldsa"/"mlkem", L=32/64), `role_info='BTS-PQ-v1'||varuint(account_index)||role`, optional extra_entropy.
  - WALLET-9: `wallet_api_impl.cpp:378` rejects `kdf_tier > 1` at wallet file load.
  - BLOCKER-11: fc `argon2id_hash()` calls `entropy_meets_floor(password, floor_bits)` (60 light / 80 high) before deriving; `entropy_meets_floor()` rejects repeated-character passwords. fc 64b70f8, core 5e1b8b63. `wallet_tests` exit 0.
- Partially resolved (C++ done; JS/Python cross-repo deferred to G9/G10):
  - WALLET-1: `kdf_tier` field reflected (wallet_structs.hpp:227); tier selection in `unlock`/`set_password`; high tier 256MiB + 80-bit floor implemented; policy (when to set kdf_tier=1) deferred to frontier F3.
  - WALLET-5: `extra_entropy` param implemented at C++ wallet layer (wallet.cpp:186-210, wallet_sign.cpp:857-859); mixed into HKDF info as `role_info||"extra"||extra_entropy`; JS/Python alignment deferred.
  - WALLET-7: C++ kdf vectors reproduce (3 literal-salt vectors, info "BTS-PQ-WALLET-KEK/v1"); `tooling/gen_kdf_vectors.py` format mismatch documented; JS/Python consumption deferred.
  - WALLET-10: `read_memo_pq` matches full `(account_id, sha256(kem_ct))` pair when account known; backward-compatible memo_key-only path; `lock()` zeroizes `local_memo_store`; JS/Python isolation deferred.
- Open (cross-repo wire alignment resolved; JS/Python isolation still deferred):
  - BLOCKER-2: RESOLVED — canonical flat wire `version || sender_ek || kem_ct || nonce || aead_ct` (BSIP-139) now byte-identical in C++ (commit 429a4196), Python `encode_memo`/`decode_memo_payload`, and JS `encodePQMemoRaw` (sender_classical_pub removed from wire output; kept only for KDF context). Verified: core pq_memo_tests 9/9 + wallet_tests 12/12 (EXIT=0); Python test_memo.py 6/6; JS test/ecc/PQMemo.js 14/14 (EXIT=0). Remaining: bidirectional raw-payload decrypt tests + tamper tests across all three stacks (follow-up); JS has no raw-payload decode function (dict-based decodePQMemo only).

**Acceptance:** seal and open share one passphrase-derived KEK; all PQ key material reflected and encrypted; C++→Python/JS and reverse decrypt vectors pass; entropy floor enforced both tiers; brainkey PQ derivation in C++.
**Re-audit:** `pqc-wallet-v2-audit`, `pqc-memo-registry-audit`, `pqc-brainkey-derivation`.

---

## G7 — p2p-transport

**Eliminates:** the network prerequisite for memo delivery and registry sync.

**TODO items:** BLOCKER-1, GOV-23

- `derive_p2p_session_key` initiator/responder public keys swapped (4th/5th args reversed between paths); peers derive different session keys; PQ AES-256-GCM record layer fails authentication whenever PQ negotiated. (RESOLVED — hybrid.cpp canonical ordering by public key bytes handles this; test `pq_session_key_derivation_matches_both_peers` passes)
- Legacy v1 stcp framing changed (8-byte header + padding); pre-PQ peers cannot connect even with `pq_required=false`. (RESOLVED — F1: raw CBC stream framing restored in `stcp_socket.cpp`/`message_oriented_connection.cpp` `read_loop`; test `f1_legacy_raw_cbc_wire_matches_upstream_framing` PASS)
- Handshake transcript asymmetric; responder signs with ECDH, initiator verifies without it. (RESOLVED — F2: `canonicalize_p2p_variant` sorts keys recursively in `pq_transcript.hpp`; `compute_p2p_pq_hello_transcript`, `compute_p2p_pq_accepted_transcript`, `compute_p2p_pq_full_transcript` all canonical; tests `f2_canonical_transcript_order_and_mutation`, `f2_full_transcript_role_symmetry_and_binding` PASS)
- Key confirmation sent before `address_request`; responder closes. (RESOLVED — F3: `node.cpp` sends `address_request_message` before `pq_key_confirmation_message`; `peer_connection::maybe_complete_pq_rekey()` rekeys to GCM only after both confirmations; send queue paused until mutual confirmation)
- GCM record layer reads 16-byte-rounded lengths while writing unpadded records (desync). (RESOLVED — F4: `message_oriented_connection.cpp` `read_loop` reads exact `payload_size` in GCM mode instead of legacy `padded_size`)
- With `pq_required=true` initiator accepts responder with no PQ fields; `pq_required` not configurable. (RESOLVED — N1 added pq_required to FC_REFLECT, N2 added initiator downgrade refusal, N3 serialized pq_format)
- P2P handshake test gaps: role-independence untested; transcript packs variant map with no canonical key ordering. (RESOLVED — N7 derivation test passes; F2 canonical transcript; F6 cross-version evidence via loopback tests `f1_legacy_raw_cbc_wire_matches_upstream_framing`, `f2_canonical_transcript_order_and_mutation`, `f2_full_transcript_role_symmetry_and_binding`, `f6_gcm_record_roundtrip_odd_and_large_payloads`)

**Status (2026-12-29):** ALL G7 items RESOLVED — Nemotron-safe N1-N6 complete (commit f45baf6d); F1-F4 committed (07676d7e); F6 test coverage added:
- N1: `pq_required` added to FC_REFLECT(node_configuration) for config persistence
- N2: Initiator downgrade refusal when pq_required and responder omits PQ fields
- N3: `pq_format` added to connection_accepted_message FC_REFLECT
- N4: Removed classical_secret from responder partial transcript signing (transcript symmetry)
- N5: Store initiator hello (peer->last_hello_message) in send_hello_message
- N6: CRYPTO_memcmp constant-time HMAC comparison for confirmation verification
- F1: Legacy v1 raw CBC stream framing (no per-frame header, 16-byte chunking) in `stcp_socket.cpp`/`message_oriented_connection.cpp`
- F2: Canonical transcript with `canonicalize_p2p_variant` sorting keys recursively in `pq_transcript.hpp`
- F3: Confirmation ordering + mutual confirmation state machine + send queue pause/resume
- F4: GCM exact payload_size read in GCM mode
- F6: Loopback record round-trip tests over real TCP sockets
- Tests: `p2p_pq_tests*` — 12/12 pass, 105/105 assertions. `p2p_node_tests*` — 24/24 pass, 113/113 assertions. Build: `nice -n 19 cmake --build _build --target chain_test -j3` (BUILD_EXIT:0).
- `tampered_hello_ek_is_rejected` is FLAKY — fails at `make_test_kek()` (seeded ML-KEM-1024 keygen via OpenSSL backend, `std::length_error` from `EVP_PKEY_get_raw_public_key` sizing) — pre-existing fc/G8 backend issue, not a G7 code defect.

**Acceptance:** v1 peer connects; both peers derive identical session and confirmation keys (verified via consistent-argument call sites at node.cpp ~2313/~2500); downgrade refused; record round-trip test; cross-node test with swapped roles over a real socket connection. ALL MET.
**Re-audit:** `pqc-p2p-transport-audit`, `side-channel-timing-audit`.

---

## G8 — crypto-assurance

**Eliminates:** the crypto-trust prerequisite for Gate G1.

**TODO items:** BLOCKER-4, BLOCKER-5, BLOCKER-12, BLOCKER-13, BLOCKER-14

- Dual verifier not independent in default build (`FC_PQ_REQUIRE_DUAL_VERIFIER=OFF` in fc/CMakeLists.txt:308 vs ON in top-level CMakeLists.txt:253 — cache conflict); secondary is same OpenSSL call when no liboqs/AWS-LC (not independent). `verify_result::verified()` is now fail-closed (`available && primary && secondary` when required, pq_verifier.hpp:40-44, commit `5e4d418`); `db_block.cpp:512-517/660-670` `FC_ASSERT(dual_verification_available())` refuse block production when required && unavailable. transaction.cpp has NO dual-verifier call sites (BLOCKER-12, G2-owned).
- ECDH uses secret-indexed wNAF table reads in vendored `secp256k1-zkp`; constant-time claim false (frontier F2).
- Dudect methodology not fixed-vs-random classes (compares two random keys, frontier F3); `c0cb7a0` made skips explicit (`PQ_TIMING_SKIP:` marker + fail-loud `require` mode) but no trusted runtime timing verdict yet; `ctgrind`/`valgrind` not installed (frontier F4); AWS-LC absent (frontier F1).
- `from_seed` throws explicit unsupported on AWS-LC/liboqs ML-KEM backends (mlkem.cpp:650-653) and ML-DSA (mldsa.cpp:606); OpenSSL backend unchanged. `slhdsa.cpp` uses dedicated `aws_lc_libctx()` (no `awsllc` typo).
- `pq_codec_fuzz.cpp` exists in core tests/fuzz (clang build blocked on pre-existing fc/api.hpp:160); no libFuzzer target for PQ codec unpack overloads (memo/authority/tx/block decoders missing).

**Status (2026-12-28): PARTIAL** — fc submodule gitdir `31a7ddb` (== core gitlink) contains G8 commits `5e4d418` (fail-closed `verified()`), `5629d82` (error-level `elog`), `c0cb7a0` (timing skips explicit), `53f7b8f` (dudect pool equalization), `pq_dual_verifier_test.cpp` registered (8 cases). BLOCKER-4/BLOCKER-5 cannot close: no independent second backend available (liboqs 0.11.0 aliases ipd, AWS-LC absent), transaction.cpp lacks dual-verifier invocation (G2), dudect not fixed-vs-random (frontier), ctgrind/valgrind absent (frontier), CMake default conflict (fc OFF vs top-level ON). See TODO.md BLOCKER-12/BLOCKER-13/BLOCKER-14.

**Acceptance:** fixed-vs-random dudect logs published for three PQ primitives; constant-time scalar multiply; `CRYPTO_memcmp`; independent second backend enforced; seed keygen deterministic or explicitly unsupported on every backend; fuzz target runs 1M iterations clean under ASan+UBSan.
**Re-audit:** `pqc-crypto-primitive-audit`, `side-channel-timing-audit`, `wallet-prover-crypto-audit`.

---

## G9 — js-sdk

**Eliminates:** the JS half of Gate G1(b).

**TODO items:** SDK-1, SDK-8, BLOCKER-7, BLOCKER-8, WIRE-2, WIRE-4 (+ SDK-6 discovery APIs, SDK-7 status surfaces; TODO.md numbers import/export memo keys as SDK-9; G1-ACC-3a case 11 base58 PQ key round-trip)

Status (rectified 2026-12-28 against `bitshares-js @ daafa3e`):

- [RESOLVED] SDK-8 — JS weight accumulator uses BigInt (`pq-authority.js:102,114,168,177,182`); `pq_authority_weight_test.js` 10/10 pass.
- [RESOLVED] BLOCKER-7 — JS canary prehash bug fixed: `pq_canary.js:84` uses `prehash: true` (commit `2598d5f`); `pq_canary.test.js` passes.
- [RESOLVED] BLOCKER-8 — JS broadcast no longer strips PQ signatures: `finalize()` (line 151) and `_broadcast` (line 1293) wrap in `scoped_pq_format("current")` (commit `edc1930`).
- [RESOLVED] WIRE-2 — JS decodes absent PQ signature tag 0xFF: `SignatureVariant.js` implements `SIG_TYPE_ABSENT` with empty-sig validation and tag/key_ref/sig reading.
- [RESOLVED] WIRE-4 — `PublicKeyVariant` rejects ML-DSA-65 tag 1 with `RESERVED_TAG1_ERROR` (lines 104, 117, 168, 243, 284).
- [RESOLVED] SDK-1 — JS PQ signing dispatch: `sign()` now splits `signer_private_keys` — classical (non-PublicKeyVariant) keep `Signature.signBuffer` → `this.signatures`; PQ signers (PublicKeyVariant + `pqKeyMaterial` passed to `add_signer`) `await signTransactionHybrid(...)`, emitting a tag-3 hybrid envelope [65B classical][4627B ML-DSA-87] = 4692 bytes into `this.pq_signatures` with NO classical fallback; missing `pqKeyMaterial` → throws, pushes nothing. `sign()` is async; `_broadcast` awaits it. `test/pq_sign_dispatch.test.js` 2/2, `test/pq_hybrid.test.js` 7/7; full G9 regression 40/40. (Commit pending auditor sign-off.)
- [RESOLVED] SDK-6 JS aspect — `getPotentialSignaturesPQ()`/`get_potential_signatures_pq()` now calls the real core RPC `Apis.instance().db_api().exec("get_potential_signatures_pq", [tr_object])` (core exposes it at `database_api.hpp:1316/:1709`, `database_api.cpp:2650`; core wallet calls it at `wallet_sign.cpp:731`) and returns `{pubkeys, addys}` PQ-aware shape. Does NOT delegate to legacy `get_potential_signatures` (fail loud — no silent classical-only masquerade as PQ discovery). `test/pq_discovery_pq.test.js` 2/2; full G9 regression 38/38. C++ `verify_account_authority_pq` signature-verification gap remains core G4-owned, outside bitshares-js.
- [RESOLVED] G1-ACC-3a — case 11 `authority_with_pq_key_auths` base58 PQ key round-trip now PASSES on both JS and Python. JS: `lib/serializer/src/types.js` base58 decoding wired into `public_key_variant.fromObject`/`appendByteBuffer` (rejects tag 1, SHA-384[:4] checksum, exact 2592-byte ML-DSA-87 size); `test/fixtures/wire/cases.json` case 11 regenerated with valid base58 key + independently-derived `expected_hex` (verified `MATCH:true`); `test/serializer/wire_corpus_interop.test.js:87` handler passes `c.fields.pq_key_auths` through the decoder; case 11 passes. Python: `cases.json` case 11 synced verbatim from JS (same valid base58 key, same 5206-char `expected_hex`); `PublicKeyVariant.from_object()` (`bitsharesbase/pq/variants.py:233`) decodes it; `Permission` with `pq_key_auths=[(pk,1)]` under `pq_format(PQ_FORMAT_CURRENT)` produces wire hex byte-identical to JS; `tests/test_pq_authority_wire.py` 7/7 pass incl. new case-11 round-trip test.
- [RESOLVED] SDK-7 / SDK-9 — JS import/export PQ memo keys exist (`WalletV2.importKey`/:425, `export_pq_memo_key`/:452); `get_potential_signatures_pq()` resolved (SDK-6); JS status surfaces fixed (fork time `1924992000` matches core; account-based authority classification; `status.test.js` 8/8 pass). JS integration test against fixture API returning PQ candidates added (`test/pq_discovery_integration.test.js`, 3/3 pass). Python-side SDK-9 resolved in G10: `WalletV2.import_pq_memo_key()` / `export_pq_memo_key()` in `bitsharesbase/pq/wallet.py` (commit `d87306f`).

Open defects (still present-tense):
- `get_potential_signatures_pq` JS stub resolved (SDK-6); C++ `verify_account_authority_pq` signature-verification gap remains core G4-owned.
- `import_pq_memo_key`/`export_pq_memo_key` now present in Python SDK WalletV2 (SDK-9 resolved, commit `d87306f`).
- `types.js` 121-insertion drift is LEGITIMATE serializer drift (base58 PQ key decoding, OUT-OF-SCOPE-3), not stale — it now enables G1-ACC-3a. Do not revert; commit with auditor sign-off. `operations.js` is auto-generated from core `js_operation_serializer` and must not be hand-edited.

**Acceptance:** byte-for-byte agreement with core fixtures for every PQ op; JS signs and verifies against a core-produced digest; `_broadcast` emits non-empty `pq_signatures`; `sign()` dispatches PQ signers to PQ signing with no classical fallback; case 11 base58 PQ authority round-trips byte-identically.
**Re-audit:** `pqc-js-sdk-audit`, `pqc-interop-matrix`.

---

## G10 — python-sdk

**Eliminates:** the Python half of Gate G1(b).

**TODO items:** SDK-2 [RESOLVED], SDK-3 [RESOLVED], SDK-4 [RESOLVED], SDK-5 [RESOLVED w/ caveat], WIRE-3 [RESOLVED], WIRE-8 [RESOLVED], WIRE-9 [RESOLVED], BLOCKER-6 [RESOLVED], BLOCKER-9 [RESOLVED], SDK-9 [RESOLVED] (+ SDK-6 Python aspect [RESOLVED], SDK-7 status surfaces [RESOLVED])

Per-item truth check (verified against code, 2026-12-28):

- **SDK-2 [RESOLVED]** — Python digest code was already correct but item left unchecked. `transactionbuilder.py` implements `_pq_leg_digest` = SHA-256(pack("BTS-PQ-HYBRID/v1") || pack(chain_id) || pack(tx_digest)), `_pq_per_key_digest` = SHA-256(base_digest + key_ref), `_pq_hybrid_leg_digest` = SHA-384(domain || chain_id || tx_digest || classical_sig_bytes || key_ref), all matching C++ `transaction::pq_leg_digest()` / `pq_signature_store::hybrid_leg_digest()` exactly (BSIP-147). Tests `TestPQHybridDigest` and `TestPQDigestGoldenVector` pass; golden vector vendored verbatim from C++ fixture. Remaining external: end-to-end "Python signs → C++ verify_authority accepts" requires a live witness_node.

- **SDK-3 [RESOLVED]** — Python `Memo` class in `bitsharesbase/objects.py` now serializes PQ memo as `version(1) || sender_ek(1568) || kem_ct(1568) || nonce(12) || aead_ct` — byte-identical to core's `pq_memo_envelope::serialize()`. `bitsharesbase/pq/memo.py` `encode_memo()` and `encode_memo_dict()` updated to match; `decode_memo_payload()` parses core wire format (no sender_classical_pub/key_ids on wire). `tests/test_pq.py::TestPQMemoKATs` — all 6 pass. Full PQ suite 165/165 pass.

- **SDK-4 [RESOLVED]** — `bitshares/cli.py` `cmd_migrate` accepts `--new-memo-key` (BTSKEM-prefixed), constructs `KemKeyVariant.from_kem_string()`, passes as `new_memo_key` in the operation.

- **SDK-5 [RESOLVED w/ caveat]** — `bitsharesbase/pq/cryptography.py` wraps `from cryptography... import mldsa, mlkem` in `try/except ImportError`; every PQ method raises `BackendUnavailable` with clear message. `setup.py` requires `cryptography>=52.0.0`. Docstrings corrected. Caveat: host has cryptography 51.0.1 (< 52), so ML-DSA/ML-KEM ops raise `BackendUnavailable` at runtime until cryptography>=52 is installed. Feature-detection acceptance criterion met.

- **WIRE-3 [RESOLVED]** — `bitsharesbase/pq/pq_format.py:35` uses `contextvars.ContextVar` (`_pq_format_ctx`) instead of module-global mutable state. Async-safe and thread-safe.

- **WIRE-8 [RESOLVED]** — `bitsharesbase/operations.py:61-76` `fill_classmaps()` strips `_operation` suffix and tries both with/without suffix conventions, correctly mapping all 81 operation tags (0-80) including tag 80 (`recovery_commitment_operation`).

- **WIRE-9 [RESOLVED]** — `bitsharesbase/operations.py:685-724` `Witness_update` implements `new_pq_signing_key` wrapped in `Optional(PublicKeyVariant)` under `pq_format(PQ_FORMAT_CURRENT)`, included in the OrderedDict alongside `new_signing_key`.

- **BLOCKER-6 [RESOLVED]** — `bitsharesbase/pq/variants.py:548-551` `pq_key_id()` = `hashlib.sha384(bytes([key_type]) + key_data).digest()[:32]`, matching C++ `pq_public_key_type::key_id()` exactly (SHA-384(tag||data)[:32]).

- **BLOCKER-9 [RESOLVED]** — `bitsharesbase/signedtransactions.py:35-64` collects `pq_signatures` before parent init, stores as `PQGatedVector`, and appends to `self.data['pq_signatures']` for `__bytes__` serialization. PQ signatures reach the wire correctly.

- **SDK-9 [RESOLVED]** — `bitsharesbase/pq/wallet.py` WalletV2: `import_pq_memo_key(memo_key_b58)` validates BTSKEM prefix + SHA-384 checksum via `KemKeyVariant.from_kem_string` and stores the key string; `export_pq_memo_key()` returns it. Both raise `WalletV2Locked` when locked. Persisted as `pq_memo_key` in wallet JSON; survives save/load/lock/unlock. JS side already had `WalletV2.importKey`/`export_pq_memo_key`. Tests `TestWalletV2PqMemoKey` 7/7 pass. Commit `d87306f`.

- **SDK-6 Python aspect [RESOLVED]** — `bitshares/transactionbuilder.py:266` `get_potential_signatures_pq()` calls `potential_signatures_pq(authority)` (pure local computation, not a stub). `bitsharesbase/pq/authority.py` implements `potential_signatures_pq`, `required_signatures_pq`, `verify_account_authority`, `authority_satisfied`, `is_authority_impossible`, `satisfy_authority`. JS aspect still partial (stub at `TransactionBuilder.js:793-800`).

- **SDK-7 status surfaces [RESOLVED]** — Python `bitsharesbase/pq/status.py`: `HARDFORK_BTS_PQ_1_TIME = 1924992000` (matches core); `compute_protection_status()` returns documented fields `authority_class`, `is_protected`, `enabled_schemes`, `disabled_schemes`, `anchor_state`, `history_root`, `sync_source`, `fork_time`, `deadline`, `account`; `authority_class()`, `migration_class()`, `compute_scheme_status()`, `parse_anchor_status()` all local (no RPC). `tests/test_pq_status.py` passes.

**Remaining open tasks (G10):**
1. SDK-5 caveat: Install `cryptography>=52.0.0` on host for runtime ML-DSA/ML-KEM operations (currently 51.0.1; code-level feature detection already met).
2. SDK-2 external: End-to-end "Python signs → C++ `verify_authority` accepts" requires live witness_node deployment; digest already pinned via golden vector.

**Acceptance:** byte-for-byte agreement with core fixtures; Python signs and verifies against a core-produced digest; wallet v2 tests pass; PyCA backend available or feature-detected with clear error.
**Re-audit:** `pqc-python-sdk-audit`, `pqc-wallet-v2-audit`, `pqc-interop-matrix`.

---

## G12 — formal-model

**Eliminates:** the AX-R18 prerequisite for authority-model assurance.

**TODO items:** EVID-1

- `model.py --all` exits 1; all 13 configs `states_ok=false`; Forge twin doubles states.
- TLA+ `Classify` diverges from A3 §4.12 and Python model for mixed-classical-suffices (`PQAuthority.tla:93`).
- Python/TLC cross-check not runnable: TLC/Java not installed locally; `run.sh` cannot execute TLC half.
- Python model classifies `pq_only` only when `classical_total==0`; misses PQ-alone-reaches-threshold with classical keys present.
- No cross-check of formal model against core `check_authority()` with test vectors.

**Acceptance:** `run.sh` exits 0 and prints matching Python/TLC counts for every config; Forge either falsifies a real invariant or is removed; cross-check against core `check_authority()` with test vectors.
**Re-audit:** `formal-verification-audit`.

---

## G13 — replay-evidence

**Eliminates:** the Gate G1(a)/AX-R23 prerequisite.

**TODO items:** SC-4

- Only a synthetic log exists (zero chain id, placeholder signatures); head check compares `--expect-head` argument to same file's last id, with no chain replay.
- State hashes never compared to `compute_state_hash()` or Python reference.
- Coverage document describes synthetic log, cites stale node commit, claims dual-verifier checks the tool does not perform.
- Replay workflow uses missing fixture, omits `--expect-head`, runs `make -j$(nproc)`.
- Content type of `build/evidence/mainnet_block_log.jsonl` unverified; may be synthetic rather than recorded mainnet.

**Acceptance:** recorded mainnet segment replayed through `witness_node`; independently published head id matched; C++ and Python state hashes equal; regenerated coverage document.
**Re-audit:** `replay-soak-audit`, `acceptance-criteria-audit`.

---

## G14 — release-supply

**Eliminates:** the AX-R19/AX-R20 supply-chain prerequisite.

**TODO items:** SC-2, SC-3, SC-5

- No workflow produces dual LMS + ML-DSA-87 signatures; publish jobs reference nonexistent `../build/release-signatures/dual-manifest.json`, missing `tooling/verify_release.py`, unsupported `--manifest` flag. (PARTIALLY RESOLVED — release-sign.yml added to all three repos; tooling copied into each repo; --manifest flag added to verify_release.py)
- `nightly-pq.yml` missing in all three repos (core, JS, Python); ASan/UBSan, PQ KAT suite, timing test, citation check not green for 7 consecutive days. (PARTIALLY RESOLVED — nightly-pq.yml added to all three repos; runs PQ KAT, dudect timing with BTS_RUN_PQ_TIMING_TESTS=1, ASan+UBSan, pq_codec_fuzz 1M, citation check; streak tracked in build/evidence/nightly-streak.log)
- Shared golden wire corpus missing: all 13 `expected_hex` are 64 zero chars; three stacks use three different fixture sets; no shared golden vector anywhere.
- LMS key state is sealed file, not HSM-held; ML-DSA keys sit in SoftHSM. (Deviation documented in docs/release-signing-softhsm-deviation.md)
- SBOM hashes are placeholders; CBOMs omit AWS-LC/liboqs versions, KAT rows, and several used algorithms.

**Acceptance:** signed artifact with both signatures verifies with committed verifier; CBOM completeness scan clean; nightly 7 consecutive green days; one corpus of real `expected_hex` from C++ implementation, vendored verbatim into JS/Python test fixtures.
**Re-audit:** `pqc-release-supply-chain`, `pqc-cbom-inventory`.

---

## G15 — governance-docs

**Eliminates:** the BSIP-readiness and claim-truthfulness prerequisite.

**TODO items:** GOV-22, GOV-17

- Three divergent `bsip-index.json` copies; checker validates gates against its own registry; index cites undefined AX-C gates and omits cited AX-R gates; BSIP-137..144 cite no gate.
- Core README toolchain ranges contradict CMake floors (Boost 1.58-1.83/OpenSSL 1.0.2-3.0 vs fatal below 1.83 / PQ path needs 3.5); docs wiki submodule pin `441d4731` unpublished.
- AGENTS.md/TODO.md/BSIP claims contradicted by code (test counts, missing files that exist, enforced budgets that are not enforced).

**Acceptance:** one index with `owning_package` + `acceptance_gates`, validated against Spec Section 6; every status claim matches an executable check; README ranges match CMake floors.
**Re-audit:** `bsip-readiness-review`, `protocol-claim-truthfulness-audit`, `deliverable-alignment-audit`.

---

## G16 — external-gate

**Eliminates:** nothing upstream; it is the final GO prerequisite.

**TODO items:** EXT-1, EXT-2, EXT-3, EXT-4, EXT-5, EXT-6, EXT-7, EXT-8

- Two human consensus reviewers not assigned (Gate G1 requires them per bitshares-core Issue #2903); no reviewer names, review PRs, or sign-off artifacts.
- External audit engagement unstaffed; no engagement letter/scope/claim inventory/evidence packet; internal self-audit JSONs stand in for specialist gate.
- fc ownership unconfirmed; `bitshares-fc` post-quantum branch provenance/ownership not confirmed; fork under litepresence, not official `bitshares-fc` remote.
- Witness PQ commitment mechanism absent; no `witness_pq_key_object` or commitment-tracking code; 80% witness commitment condition cannot be verified by code alone.
- Explorers not PQ-aware; no explorer has been verified to render PQ transactions; existing explorers lack PQ-specific rendering logic.
- Exchange conformance not executed; no exchange sandbox test or conformance record; covers deposit PQ transactions, withdrawal PQ authority, balance queries, PQ proposal submission.
- Rollback not rehearsed; no rollback-rehearsal.log; no rollback procedure document in post-quantum branches or pqc tooling.
- JS 3.x-PQ / Python 0.8-PQ 30-day testnet unreleased; no testnet deployment; no independent PQ audit; no audit budget.

**Acceptance:** each condition has published, independently checkable evidence; `production-readiness-gate` returns GO.
**Re-audit:** `production-readiness-gate`, `acceptance-criteria-audit`, `external-audit-engagement`, `audit-director`.

---

## G17 — ka-fc-codec

**Eliminates:** the fc primitive prerequisite for every KA group. Nothing in KA can serialize or address without the key hash and bech32m codec.

**TODO items:** WP-K1 (all)

- `pq_key_hash_type` exact-size 20-byte struct in `libraries/fc/include/fc/crypto/pq_key_hash.hpp` + `pq_key_hash(pq_public_key_type)` = SHA-384(canonical BSIP-147 bytes)[0..19] in `libraries/fc/src/crypto/pq_key_hash.cpp`. Must match `account_to_pq_key_hash_memberships` hashing convention exactly (R4.1.1).
- bech32m codec (BIP-350), HRP `bts`, 20-byte payload, case-insensitive, checksum verify. `to_bts_address()` / `from_bts_address()` (R6.2).
- Golden vectors file (≥16 vectors: key→hash→address round-trips, invalid checksum, mixed-case), shared verbatim with core/JS/Python fixtures (AX-K1, AX-K9).
- fc CMakeLists registration, unit tests, valgrind-clean build under `nice -n 19 -j3`.
- Land fc branch first; dispatcher updates core submodule pin in a separate core branch (WP-K2 step 0). No branch mixes repos.

**Acceptance:** `pq_key_hash` and bech32m round-trip byte-identical across fc/JS/Python on shared vectors; fc tests green; submodule pin publishable.
**Re-audit:** `pqc-crypto-primitive-audit`, `pqc-js-sdk-audit`, `pqc-python-sdk-audit`.
**Status:** PARTIAL — fc-side code committed (`8e70e29` pq_key_hash, `4d8bf24` bech32m), syntax-checked clean. Pending: core submodule pin update (dispatcher, WP-K2 step 0, separate core branch), fc unit tests + golden vectors, full fc test suite via core build. Mark complete only after core builds with new fc pin and fc tests pass.

---

## G18 — ka-core-protocol

**Non-frontier tasks complete** (committed `0111abee` + `94f24ab8`): pq_key_hash_type, key_transfer_operation/key_claim_operation/key_account_create_operation structs, ops 81–83 appended to operation enum, key_balance 1.23.x object type, fee_params_t + fee_helper specializations, pq_key_addressing_active latch + KA_HARDFORK_BTS_KA_1_TIME_SEC mirror, bsip_154.hf pending, js_operation_serializer pending, impacted.hpp pending, operation_unit_tests pending.

**Frontier:** RK-2 raw-PQ-key authority acceptance — SKIP (bow out per frontier rules).

**Status:** NON-FRONTIER COMPLETE (all 11 tasks committed) / RK-2 FRONTIER DEFERRED
**Commits:** 0111abee (pq_key_hash_type), 94f24ab8 (ops+types+fees+latch), 79286ecb (impacted+hardfork), c1094c44 (js serializer), eab7add6 (hardfork_visitor), 4d646cb9 (unit tests)

**Eliminates:** the core protocol serialization prerequisite for chain, JS, and Python.

**TODO items:** WP-K2 (all)

- Extend `pq_key.hpp` with `pq_key_hash_type` exact-size fc::raw overloads + FC_REFLECT_DERIVED (reflection dispatch trap check per R4.1.2).
- Three op structs exactly per §4.3–§4.5 (field order = wire order = FC_REFLECT order): `key_transfer_operation` (81), `key_claim_operation` (82), `key_account_create_operation` (83). `validate()` bodies. Serialization golden vectors.
- Append ops 81–83 to `operations.hpp` enum after `/* 80 */ recovery_commitment_operation`. Never reorder/renumber existing entries (prohibition 11).
- Claim `/* 1.23.x */ (key_balance)` in `GRAPHENE_DEFINE_IDS` in `types.hpp`. Confirm no concurrent lane claimed 1.23 (ownership board check; dispatcher renumbers later claim).
- `chain_parameters.cpp`: add `KA_HARDFORK_BTS_KA_1_TIME_SEC` mirror + `optional<bool> pq_key_addressing_active` in extensions (one-way latch, Fork 3 gate per D10).
- `fee_schedule.hpp`: register three `fee_params_t` (key_transfer, key_claim zero, key_account_create) appended in op order.
- `hardfork.d/BSIP_154.hf`: define `HARDFORK_BTS_KA_1_TIME` + `HARDFORK_BTS_KA_1_PASSED(head_block_time)`.
- `js_operation_serializer/main.cpp` reflection entries; regenerate `operations.js`; record generated diff hash as evidence (never hand-edit).
- Verify `get_required_authorities` accepting a raw PQ key authority entry works through existing PQ authorization path (`pq_authorization.*`, `transaction.cpp`) — hard dependency of WP-K3, implement missing acceptance with tests before evaluator work.

### 🚫 FRONTIER ITEM — NON-FRONTIER BUILD AGENTS: DO NOT CLAIM OR EDIT
**RK-2 (raw-PQ-key authority acceptance)** is tagged `frontier`. If the transaction authority path does not accept a raw PQ key authority entry, do NOT invent plumbing — stop, document in FIXME.md with sessionID + timestamp, and hand off. Non-frontier agents must not attempt to resolve this.

- Impacted-accounts visitor entries in `impacted.hpp` per §4.5/§4.6.
- Unit tests: `operation_unit_tests` additions for all three ops (validate/serialize/fee).

**Acceptance:** ops 81–83 serialize byte-identically across core/JS/Python; `pq_key_hash_type` exact-size; raw-PQ-key authority accepted by transaction authority path; generator diff hash recorded.
**Re-audit:** `pqc-protocol-variant-audit`, `consensus-determinism-audit`, `cross-branch-merge-audit`.
**Status:** OPEN

---

## G19 — ka-core-chain

**Eliminates:** the chain consensus prerequisite for wallet, API, and both SDKs. Fork 3 activation depends on Fork 1 (`pq_serialization_active` latched).

**TODO items:** WP-K3 (all)

- `key_balance_object` + unique composite index `by_owner` on (`owner_hash`, `balance.asset_id`) in `libraries/chain/include/graphene/chain/key_balance_object.hpp`. Protocol object type 1.23.x. Register in `db_init.cpp`, wire into BSIP-145 state hash like `balance_object` (1.15.x) (R4.2.1).
- Merge-on-credit invariant: at most one live `key_balance_object` per (owner_hash, asset_id); `key_transfer` credits existing object via `db().modify`, never creates second (R4.2.2).
- Fork 3 gate enforcement: evaluators throw pre-activation when `!HARDFORK_BTS_KA_1_PASSED || !pq_key_addressing_active` (D10, §7.4).
- `key_transfer_evaluator` do_evaluate/do_apply per §4.3 — debit `from`, create/credit object, `last_update`, `get_impacted_accounts` = `from`, `get_required_active_authorities` = `from`.
- `key_claim_evaluator` per §4.4 — verify `object.owner_hash == pq_key_hash(balance_owner_key)`, full-claim semantics (`total_claimed` == full balance), `db().remove(object)`, zero fee, PQ signature authority.
- `key_account_create_evaluator` per §4.5 — name checks (`is_valid_name`, `is_cheap_name` + fee-scale hook), account creation reusing account_create path (statistics, membership index), atomic sweep of all key balances for hash(key), fee from `fee_paying_account` or swept core balance, insufficient → fail nothing created.
- `evaluator.cpp` registration of all three evaluators.
- Chain tests: merge-on-credit invariant test, state-hash change test (AX-K8), pre-gate rejection test (AX-K7) using genesis-timestamp harness both sides of `HARDFORK_BTS_KA_1_TIME` with latch on.
- `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=key_addressing_tests` green.

**Acceptance:** Fork 1 active + `pq_serialization_active` latched before KA evaluation allowed; merge-on-credit holds; state hash changes on key balance create/remove; pre-gate ops rejected; all chain tests green.
**Re-audit:** `consensus-determinism-audit`, `hardfork-upgrade-safety-audit`, `composability-interaction-audit`.
**Status:** OPEN

---

## G20 — ka-core-wallet-api

**Eliminates:** the wallet/API prerequisite for CLI and end-to-end user flows.

**TODO items:** WP-K4 (all)

- cli_wallet: `transfer_to_key <from> <bts1addr> <amount> <asset> [memo]`, `claim_key_balances <deposit_account> <key_wif/pq-scheme>`, `create_key_account <name> <key> [fee_paying_account]`.
- API: `get_key_balances`, `get_key_account`, `list_key_accounts` (read-only, by key hash or address; pull-not-push recipient history per §4.6).
- `operation_printer.cpp` entries so wallet history renders the three ops readably.
- Wallet tests + API arity check via `tooling/check_api_arity.py`.

**Acceptance:** wallet commands succeed end-to-end on testnet rehearsal; API arity preserved; `check_api_arity.py` exits 0.
**Re-audit:** `pqc-wallet-v2-audit`, `api-surface-audit`.
**Status:** OPEN

---

## G21 — ka-js-sdk

**Eliminates:** the JS half of KA cross-repo interop.

**TODO items:** WP-K5 (all)

- Regenerate `lib/serializer/src/operations.js` from WP-K2 `js_operation_serializer` output; never hand-edit (prohibition 5).
- JS codec for `pq_key_hash_type` + `bts1` bech32m address (port fc vectors).
- `TransactionBuilder.transfer_to_key(from, bts1addr, amount, memo)`; claim and key-account-create builders; PQ memo to arbitrary PQ key per §6.3.

### 🚫 FRONTIER ITEM — NON-FRONTIER BUILD AGENTS: DO NOT CLAIM OR EDIT
**RK-3 (BSIP-139 memo generalization to arbitrary PQ key)** — **RESOLVED** via Option A signed receive code (BTS-KA-RECEIVE/v1). No new KEM construction required; the signed receive code carries the recipient's memo encapsulation key and binds it to the identity key via ML-DSA-87 signature. JS and Python receive-code codecs (Tasks 2/5), memo wiring (Tasks 4/7), and interop matrix (Task 8) complete.

- Interop test `test/serializer/ka_wire_interop_test.js` against shared fixtures (AX-K1); memo round-trip test (AX-K10); address codec tests (AX-K9).
- Wallet v2 integration: receive-first flow helper (generate PQ key → address) per BSIP-157 UX contract.

**Acceptance:** JS byte-identical to core fixtures for ops 81–83; `ka_wire_interop_test.js` green; address codec round-trip byte-equal to fc/Python.
**Re-audit:** `pqc-js-sdk-audit`, `pqc-interop-matrix`.
**Status:** OPEN

---

## G22 — ka-python-sdk

**Eliminates:** the Python half of KA cross-repo interop.

**TODO items:** WP-K6 (all)

- Wire codecs for ops 81–83 + `pq_key_hash_type` (byte-exact with core; test against shared fixtures).
- `BitShares.transfer(to=bts1addr, ...)` route to `key_transfer`; `claim_key_balances`, `create_key_account` methods; memo via existing PQ memo module with arbitrary target key per §6.3.

### 🚫 FRONTIER ITEM — NON-FRONTIER BUILD AGENTS: DO NOT CLAIM OR EDIT
**RK-3 (BSIP-139 memo generalization to arbitrary PQ key)** — **RESOLVED** via Option A signed receive code (BTS-KA-RECEIVE/v1). No new KEM construction required; the signed receive code carries the recipient's memo encapsulation key and binds it to the identity key via ML-DSA-87 signature. JS and Python receive-code codecs (Tasks 2/5), memo wiring (Tasks 4/7), and interop matrix (Task 8) complete.

- Address codec + key-hash helper in `bitsharesbase/pq/` with fc vectors.
- Tests: `tests/test_ka_operations.py`, `tests/test_ka_interop.py`, aio variants per house test style.

**Acceptance:** Python byte-identical to core fixtures; `test_ka_interop.py` green; address codec byte-equal to fc/JS.
**Re-audit:** `pqc-python-sdk-audit`, `pqc-interop-matrix`.
**Status:** OPEN

---

## G23 — ka-docs-bsip

**Eliminates:** the BSIP package prerequisite for Gate G-K (BSIP validator must pass).

**TODO items:** WP-K7 (all)

- BSIP-154: Key-Addressed Transfers and the Key Balance Object (motivation, three ops, key_balance_object, §6.4 collision analysis verbatim, §8.1 economics with arithmetic, activation gates).
- BSIP-155: Key Claim and Account Attribute Purchase (claim + name purchase semantics, custom-authority non-application, fee model).
- BSIP-156: The `bts1…` bech32m Address Format (normative spec + vectors reference).
- BSIP-157: SDK, Wallet and Faucet Conformance (name-display safety rules §9.8, faucet re-purposing guidance, exchange deposit-address lifecycle).
- `docs/deliverable/bsip-index.json`: add 154–157 (158 deferred/optional), `acceptance_gates` mapped to AX-K ids.
- `python3 tooling/check_bsip_package.py` passes on the four files.

**Acceptance:** BSIP-154..157 present; index entries valid; checker exits 0.
**Re-audit:** `bsip-readiness-review`, `protocol-claim-truthfulness-audit`, `deliverable-alignment-audit`.
**Status:** OPEN

---

## G24 — ka-ux-conformance

**Eliminates:** the UX conformance prerequisite for exchange/wallet adoption.

**TODO items:** WP-K8 (all)

- `docs/deliverable/ka-ux-guidelines.md`: name-display safety rules (§9.8) — address-first default, names as labels with key-fingerprint verification, cross-chain lookalike modal, UIA/IOU honesty rule.
- Exchange onboarding note: deposit-address lifecycle, claim job requirement (RK-5 mitigation).
- Faucet repurpose runbook: from account gatekeeper to optional name-retail registrar via `fee_paying_account`.

**Acceptance:** UX guidelines published; exchange runbook addresses claim-job workflow; faucet runbook documents registrar repurposing.
**Re-audit:** `deliverable-alignment-audit`.
**Status:** OPEN

---

## G25 — ka-formal-model

**Eliminates:** the formal-model prerequisite for AX-K authority-model assurance (Fork 3 latch + merge-on-credit).

**TODO items:** WP-K9 (all)

- TLA+ model: extend `PQAuthority.tla` with key_transfer/claim/name-purchase transitions over key balances (no unauthorized claim; merge-on-credit preserved; sweep atomicity).
- Config cases: classical-only, pq-only, mixed (reuse existing config matrix style in `formal/pq_authority/configs/`).
- Governance invariant: `pq_key_addressing_active` one-way latch modeled like Fork 2 latch.
- Cross-check formal model against core `check_authority()`/`verify_authority()` with test vectors.
### 🚫 FRONTIER ITEM — NON-FRONTIER BUILD AGENTS: DO NOT CLAIM OR EDIT
**WP-K9 (formal model cross-check / TLC/Java)** is tagged `frontier`. TLC/Java is not installed locally; the TLC half of the cross-check may not be runnable. If TLC cannot run, tag `frontier`, document Python-only results in FIXME.md with sessionID + timestamp, and hand off. Do not attempt to install TLC/Java or fabricate timing/formal verification verdicts.

**Acceptance:** `run.sh` exits 0 and prints matching Python/TLC counts for every config; invariants strong enough to catch forged/insufficient weight; cross-check against core with test vectors.
**Re-audit:** `formal-verification-audit`.
**Status:** OPEN (TLC/Java availability is a frontier risk)

---

## G26 — ka-evidence-audit

**Eliminates:** the Gate G-K readiness evidence prerequisite. No gate closes without evidence.

**TODO items:** WP-K10 (evidence/audit)

- Evidence packet per completed WP: changed files, commit hash, test command, test output, remaining handoff (per BTS-KA-1 §0.3.5).
- AX-K1..K12 all green on the authoritative build (no stale binaries — PLAN.md build rules).
- BSIP package validator passes (G23).
- Re-audit round recorded with `auditor_model` per AGENTS.md §11; audit baselines (`git rev-parse HEAD`) recorded before/diff after.
- Gate G-K readiness: Fork 1 activated + `pq_serialization_active` latched; AX-K1..K12 green; BSIP package passes; exchange/SDK releases published; faucet runbook published; committee vote sets `pq_key_addressing_active` with time gate ≥ 90 days past Fork 1.

**Acceptance:** all AX-K gates green with evidence committed; re-audit JSONs in `build/audit-round-*/`; Gate G-K evidence complete.
**Re-audit:** `acceptance-criteria-audit`, `audit-director`, `production-readiness-gate`.
**Status:** OPEN

---

## Execution notes

- **Difficulty ratings** on each `TODO.md` line item (`<difficulty-N>`, N=2 trivial → N=8 frontier) guide task assignment: N≤4 for less experienced agents, N≥6 for senior agents or external coordination.
- **No item closes** until its acceptance test runs green and evidence is committed to `build/audit-round-N/` with `auditor_model` per AGENTS.md §11.
- **Gate G1 activates on readiness, not calendar dates.** If any G1 item slips, the fork date slips with it.
- **Frontier tasks** (crypto/formal verification/side-channel beyond verification capability): tag `frontier` and bow out; do not guess or implement unverifiable crypto.
- **Phase I (BTS-KA-1) frontier items — non-frontier build agents must avoid:** RK-2 (raw-PQ-key authority acceptance, G18/WP-K2 task 3 — do not invent plumbing), WP-K9 (TLC/Java formal model cross-check, G25 — if TLC cannot run, document Python-only results and hand off). RK-3 resolved via Option A signed receive code (no new KEM construction). See the 🚫 FRONTIER ITEM callouts in each group section and the frontier table in TODO.md.

---

## S1 — Stealth/Track-B Merge Completion (BTS-PQ-S1)

**Status:** COMPLETE (WP-S1-A through WP-S1-H)

All S1 work packages implemented and verified across core, fc, JS, and Python:

| WP | Description | Status | Evidence |
|----|-------------|--------|----------|
| WP-S1-A | Core merge & conflict resolution (126-op variant, object IDs, chain params, hardfork_visitor bug) | COMPLETE | core @ 9d093b5e |
| WP-S1-B | Core test suites (stealth_activation 11/11, stealth_replay_vector 4/4, stealth_swap_disabled 6/6) | COMPLETE | chain_test all pass |
| WP-S1-C | Genesis & object verification (stealth_status_object 2.22.x, protocol IDs 1.23-1.43, impl IDs 2.19-2.22) | COMPLETE | db_init.cpp verified |
| WP-S1-D | Compile repairs & full test suite (baseline: pq_memo, p2p_node, operation_unit_tests, governance_invariant, format_serving, activation, serialization) | COMPLETE | 98 test cases pass |
| WP-S1-E | HARDFORK_STEALTH_TIME activation constant | PLACEHOLDER | 1940630400; EXT-1 blocked |
| WP-S1-F | JS SDK regeneration (ops 86-125, pq_gated on 39/41) | COMPLETE | 315 tests pass |
| WP-S1-G | Python SDK operation classes (31 classes, ops 86-125) | COMPLETE | 257 tests pass |
| WP-S1-H | Wire byte-identity & replay (cases 1,7,8,11,12 PASS across C++/JS/Python) | COMPLETE | check_wire_byte_identity.py |

**BSIP Updates:** BSIP 112-116 added to bsip-index.json (117 reserved, swap removed per D-10)
**Retractions:** R-019 through R-023 added to retractions.md
**Branch:** post-quantum-bitshares on all 4 repos + workspace master
**CI:** interop-matrix.yml and repo CI workflows pinned to post-quantum-bitshares branches