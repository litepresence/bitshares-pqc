# BTS-PQ-1 Round-14 Repair Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `subagent-driven-development` or `executing-plans` to implement this plan group by group. Steps use checkbox (`- [ ]`) syntax for tracking. Each group is claimed by exactly one agent.

**Goal:** Close every open Critical and Important finding recorded in `TODO.md` after audit round 14, in file-disjoint groups that can run in parallel without stepping on each other.

**Architecture:** One group owns one disjoint file set. Groups never edit a file owned by another group. Where two groups must agree on a wire value or a message definition, the agreement is pinned in this document as an interface (`I1`-`I5`) before any group starts. Verification evidence is per group: command, exit code, case counts.

**Tech Stack:** C++20 (bitshares-core, fc, graphene protocol/chain/net/db/wallet), Boost 1.83, OpenSSL 3.5 + liboqs, Node 20 (bitshares-js), Python 3.12 (python-bitshares, cryptography 51).

**Spec:** `docs/working/BTS-PQ-1-A3-Repair-Specification.md` (Rank 3), with `docs/working/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md` (Rank 4) for ordering and external standards (FIPS 203/204/205, SP 800-56C, CNSA 2.0) for anything they govern.

---

## 1. How this plan was built

On 2026-12-23 I read every cited site for the open findings in `TODO.md` and re-ran the suites. Verdicts:

- **CONFIRMED LIVE**: the cited defect is still in the code, verified by reading the exact site.
- **PARTIAL**: part of the finding was fixed, part remains.
- **SOURCE-FIXED, ARTIFACT-UNVERIFIED**: the source has the fix but the binary I tested does not exercise it.
- **EXTERNAL**: cannot be closed by code; needs outside evidence.
- **RECORDED, NOT RE-VERIFIED**: recorded by the round-14 audit; I did not re-read every site this pass. The owner group must re-audit before repairing.

The short version of my previous session summary ("all Criticals resolved") is **not supported by evidence** and is superseded by this document.

---

## 2. Finding inventory (densified)

### 2.1 Summary

| ID | Severity | Status 2026-12-23 | Group |
|----|----------|-------------------|-------|
| R14-01 | Critical | CONFIRMED LIVE | G03 |
| R14-02 | Critical | CONFIRMED LIVE | G01 + G02 |
| R14-03 | Critical | CONFIRMED LIVE | G01 + G05 |
| R14-04 | Critical | CONFIRMED LIVE | G02 |
| R14-05 | Critical | CONFIRMED LIVE | G04 |
| R14-06 | Critical | RECORDED, NOT RE-VERIFIED | G06 |
| R14-07 | Critical | PARTIAL | G05 |
| R14-08 | Critical | RECORDED, NOT RE-VERIFIED (frontier caution) | G07 |
| R14-09 | Critical | SOURCE-FIXED, ARTIFACT-UNVERIFIED | G11 |
| R14-10 | Critical | CONFIRMED LIVE | G03 + G12 + G13 |
| R14-11 | Critical | CONFIRMED LIVE (authority + state hash tests) | G01 + G05 + G11 |
| R14-12 | Critical | PARTIAL | G08 |
| R14-13 | Critical | RECORDED, NOT RE-VERIFIED | G12 + G13 |
| R14-14 | Critical | CONFIRMED LIVE | G09 |
| R14-15 | Critical | EXTERNAL | no code group |
| R14-16 | Critical | PARTIAL | G10 |
| R14-17 | Critical | EXTERNAL | no code group |
| RS-12-001 | Critical | EXTERNAL (tooling half in G09) | G09 + external |
| KR-08 | Important | Deferred to Fork 2 | none (see §8) |
| KR-09 | Important | Deferred to Fork 2 | none (see §8) |

### 2.2 Detail blocks

Each block is the densified context an agent needs: mechanism, evidence sites, why the existing tests miss it, the repair direction, and the acceptance test.

#### R14-01 - operation_unit_tests fails public_key_type legacy wire test (Critical) - G03

- Mechanism: `serialization_tests.cpp:124` builds an SLH-DSA `pq_public_key_type` with parameter-set byte `0x00` (128s) and `0x01` (256s). The wire codec in `pq_key.hpp` accepts only `0x03` and `0x07`, throws `unsupported_pq_algorithm`, and the test's outer `catch` rethrows, so Boost reports a fatal error.
- Evidence: fresh run 2026-12-23, `chain_test --run_test=operation_unit_tests`: `fatal error ... error unpacking graphene::protocol::pq_public_key_type`.
- Why it was believed green: the earlier "15/15 pass" claim was made against a stale binary or before the pset change. Do not trust it.
- Repair: make the test use the normative pset bytes (see I4), confirm the wire codec, and add a negative case proving invalid pset bytes throw.
- Acceptance: `operation_unit_tests` passes with `public_key_type_legacy_wire_serialization_test` included, and the negative case exercises the throw path.

#### R14-02 - PQ signature digest inconsistent across sites (Critical) - G01 (verify) + G02 (sign)

- Mechanism: three different byte strings.
  1. Wallet signs `pq_leg_digest` (`wallet_sign.cpp:540-547`).
  2. `check_authority` verifies `SHA-256(pq_leg_digest || key_id)` (`transaction.cpp:236-243`).
  3. Block pre-verifier verifies `SHA-256(chain_id || pack(full signed_transaction))` (`db_block.cpp:1362-1379`).
  A signature over (1) cannot verify against (2), and (3) contains the signatures being verified, so it is self-referential.
- Definition of `pq_leg_digest` (`transaction.cpp:62-72`): `SHA-256("BTS-PQ-HYBRID/v1" || chain_id || tx.digest())`, with `tx.digest()` computed under `pq_format::legacy` so `pq_signatures` is excluded.
- Why tests pass: `pq_authority_tests.cpp:44-53` sign the verifier's per-key message with a test helper. The test feeds the verifier its own input.
- Repair: pin I1. Wallet signs the per-key message for each key; pre-verifier recomputes the per-key message; `_full_tx_digest` becomes the standard `sig_digest` over the base transaction (excludes both signatures), so the classical and hybrid classical legs are verifiable.
- Acceptance: a new e2e test that goes through the production signing helper (wallet code path) and then through `verify_authority`; it must fail before the fix and pass after. Existing authority suites still pass.

#### R14-03 - state anchor hashes ids, not contents (Critical) - G01 (producer) + G05 (object packing + reference)

- Mechanism: `compute_state_hash` packs `const object&` (`db_block.cpp:1440-1478`). `FC_REFLECT(graphene::db::object, (id))` means only the object id is packed. The Python reference packs contents, so the two can never agree. The in-tree comment defers full canonical hashing to Fork 2.
- Additional recorded issues: producer hashes post-tx state while validator hashes pre-tx state; the PQ path skips the 10-minute acceptance delay.
- Repair: pin I2. Contents-only packing via a virtual method, one ordering, producer and validator hash the same state, same delay as classical.
- Acceptance: `state_hash_tests` compare C++ and Python reference outputs over a fixed object dump; producer/validator round trip agrees; the vacuous `BOOST_CHECK(true)` style assertions are replaced with real ones.

#### R14-04 - wallet seals with a constant password and leaves PQ keys in clear (Critical) - G02

- Mechanism: `encrypt_keys()` derives AES key from the literal `"wallet-encryption-key"` (`wallet_sign.cpp:127-139`); `unlock()` derives from the user password (`wallet.cpp:1418-1430`). After a lock, the wallet cannot decrypt its own blob. `plain_keys` holds only classical keys (`wallet_structs.hpp:39-43`); `pq_private_keys` and `pq_memo_keys` are separate wallet_data fields (`:227`, `:231`) written outside the sealed blob.
- Repair: pin I3. Seal a `plain_keys_v2` that includes the PQ maps, keyed from the password. Remove PQ maps from the reflected wallet_data. Zero them on lock.
- Acceptance: lock/unlock round trip with PQ keys present; on-disk file contains no PQ private key bytes; wrong password rejected.

#### R14-05 - unblind_to_pq_account mints (Critical) - G04

- Mechanism: `do_evaluate` checks only that the commitment exists and the owner matches. No Pedersen verification, no range proof, no asset binding, no `confidential_supply` debit. `do_apply` removes the inputs and credits `o.amount` (`confidential_evaluator.cpp:224-300`). Reachable during the exit window.
- Repair: verify the Pedersen commitment opens to `o.amount` with the supplied blinding factor per input, enforce range proof, bind asset id, debit supply on unblind, and reject sum mismatch. If a primitive is missing, tag the remaining sub-item `frontier` rather than shipping a partial check.
- Acceptance: `confidential_tests` cases: valid unblind passes and supply is conserved; wrong amount fails; wrong blinding fails; out-of-range fails; wrong asset fails.

#### R14-06 - P2P transport defects (Critical) - G06

- Recorded (round 14, not re-verified): v1 framing changed; handshake transcript asymmetric; key confirmation before address_request; GCM record length desync; silent downgrade with `pq_required` (`stcp_socket.cpp:176-352`, `node.cpp:2140-2490`).
- Group duty: re-audit each sub-claim first against the cited sites, record which are live, then repair. Do not repair a claim you could not reproduce.
- Acceptance: `p2p_node_tests` and `p2p_pq_tests` pass, plus a downgrade-attack test where a PQ-required peer meets a legacy peer and the connection is rejected.

#### R14-07 - serialization format is ambient for cached/persisted ids (Critical) - G05

- Mechanism: block id (`block.hpp:78`) and tx id (`transaction.cpp`) caches are now format-keyed, so PARTIAL. Object DB `save/load` keys only on `get_object_version()`, not on `pq_format` (`index.hpp:355-381`). Persist under one format, reload under another, and PQ-gated object fields silently misparse.
- Repair: key the object DB file on the serialization format (header field), or persist only in one canonical format and assert it on load. Also audit fork db ids, precompute and signee caches.
- Acceptance: a test that saves under `current`, loads under `legacy` (and vice versa), and gets a loud error instead of silent corruption; round trip under one format preserves PQ fields.

#### R14-08 - constant-time guarantees false (Critical; frontier caution) - G07

- Recorded: vendored secp256k1-zkp ECDH uses secret-indexed wNAF reads (`ecdh_impl.h:87-96`); HMAC confirmation compare is not constant time (`peer_connection.cpp:421`); stealth prover secret BIGNUMs unhardened; no executed dudect evidence for PQ paths.
- Group duty: fix what is mechanically fixable (constant-time compare, hardened BN flags), then produce dudect evidence with `BTS_RUN_PQ_TIMING_TESTS=1`. Per AGENTS.md, anything you cannot verify (true side-channel analysis) is tagged `frontier` and bowed out, not guessed.
- Acceptance: `ecdh_ct_test`, a constant-time compare unit test, and a dudect report committed as evidence. Unverifiable remainders go to FIXME with session id.

#### R14-09 - dual verifier not exercised in the current build (Critical) - G11

- Mechanism: `CMakeLists.txt:253` defaults ON, `pq_verifier.cpp:98-131` requires an independent backend with `#error` otherwise, but `_build/CMakeCache.txt` has `FC_PQ_REQUIRE_DUAL_VERIFIER:BOOL=OFF` and the compiled flags lack `FC_PQ_BACKEND_LIBOQS`. liboqs is installed at `/tmp/oqs-install/usr/local`.
- Repair: configure a separate `_build_dual` with `-DFC_PQ_REQUIRE_DUAL_VERIFIER=ON -DOQS_ROOT_DIR=/tmp/oqs-install/usr/local -DFC_PQ_IMPL=openssl`. Strengthen `pq_dual_verifier_test` so a deliberately broken secondary is detected (disagreement path), not just that both agree. Never touch the shared `_build`.
- Acceptance: `_build_dual` configures and builds; `pq_dual_verifier_test` passes including the disagreement case; the test fails if the secondary backend is stubbed to always return true.

#### R14-10 - SLH-DSA parameter-set byte disagrees across codecs (Critical) - G03 (core) + G12 (JS) + G13 (Python)

- Mechanism: wire codec `pq_key.hpp:60-70` accepts `0x03/0x07`; string codec `pq_key.cpp:44-48` accepts `0x00/0x01`; SDK codecs follow one or the other.
- Repair: pin I4. All codecs use `0x03` (128s) and `0x07` (256s), matching BSIP-137. Update core string codec, JS, Python, and fixtures.
- Acceptance: round trip of both parameter sets in all three repos, cross-repo fixture equality, and rejection of `0x00/0x01`.

#### R14-11 - test vacuity (Critical) - G01 + G05 + G11 (+ each group's own tests)

- Mechanism: confirmed for `pq_authority_tests` (signs the verifier's message) and `state_hash_tests` (unconditional passes per round-14 record). Dual-verifier tests cannot detect a broken verifier; 5 of 6 P2P PQ tests are tautologies (recorded).
- Rule for every group: a test is acceptable only if it can fail when the behavior is wrong. Prove it by temporarily breaking the implementation (red), restoring it (green), and noting that cycle in the commit body. `test-vacuity-audit` skill is the checklist.
- Acceptance: per group, the red-green note exists for each new or rewritten test.

#### R14-12 - formal model diverges at tip (Critical) - G08

- Mechanism: `formal/pq_authority/model.py --all` runs 13 configs. As of 2026-12-23 class/invariant/quantum-safe checks pass, but `states_ok=false` for all 13 because actual state counts are exactly double the expected ones (Forge twin doubles states). Recorded separately: TLA+ `Classify` diverges from A3 §4.12 for mixed-classical-suffices.
- Repair: fix the twin/state counting so expected counts match, align `Classify` with A3 §4.12, and re-run `run.sh`.
- Acceptance: `model.py --all` reports `matches_expected: true` for all 13 configs.

#### R14-13 - SDK Criticals (Critical) - G12 (JS) + G13 (Python)

- Recorded Python: `Signed_Transaction` NameError (`signedtransactions.py:29`); `pq_signatures` never serialized; `PQGatedVector` count prefix missing; SLH-DSA pset drift; `account_migrate_pq` address_keys wrong type.
- Recorded JS: `signature_variant` rejects trailing bytes; `chain_parameters` extension order wrong (8 vs 18 fields); PQ-native ops serialize legacy.
- Group duty: re-audit each claim first, then repair, then prove each with a test that fails before and passes after. Cross-repo wire fixtures must match core.
- Acceptance: all listed cases have tests; `npm test` PQ suites and `pytest tests/test_pq*.py` pass; interop fixtures match core output.

#### R14-14 - replay evidence synthetic and circular (Critical) - G09

- Mechanism: `build/evidence/mainnet_block_log.jsonl` is generated by `tooling/gen_synthetic_block_log.py` with an all-zero chain id; `docs/evidence/replay-scope.md:22` says so. `verify_head_block` compares the log's last block id to an expected value that came from the same log. No state-hash reference comparison.
- Repair: make head verification non-circular (expected head passed independently, and first/last ids, tx count, operation tags asserted), add state-hash comparison against `tooling/state_hash_reference.py`, and fail loudly on any filtered block. Real mainnet log remains external (RS-12-001).
- Acceptance: replay of the synthetic log passes with the strengthened checks; a deliberately corrupted block in a copy of the log makes the replay fail with the block number and offset reported.

#### R14-15 - Gate G1 external conditions unproven (Critical) - EXTERNAL

- 30-day testnet with active PQ txs, 80% witness commitment by vote weight, two explorers, exchange conformance, executed rollback rehearsal, 7-day green nightly. None can be closed by code. Track in `TODO.md` with evidence links when they exist.

#### R14-16 - supply chain (Critical) - G10

- Status: PARTIAL. `release-sign.yml:84-92` now performs dual LMS + ML-DSA-87 signing and verifies both. Remaining recorded issues: verify jobs reference missing artifacts/tooling; CBOMs omit used algorithms and backend versions.
- Repair: make the workflow self-consistent (artifacts and tooling paths exist), extend `tooling/generate_cbom.py` to include ML-DSA-87, ML-KEM-1024, SLH-DSA, AES-256-GCM, SHA-384, Argon2id with backend versions, and prove with a dry-run manifest.
- Acceptance: workflow lint (actionlint or equivalent) passes; generated CBOM includes every algorithm with a version; dual-signature manifest verified by `release_sign.py verify`.

#### R14-17 - independent audit not actually independent (Critical) - EXTERNAL

- The AX-J5 "independent audit" was an internal subagent. External audit engagement cannot be produced here. Keep open in TODO as external.

#### RS-12-001 - no recorded mainnet block log (Critical) - G09 (tooling) + EXTERNAL

- The tooling half is R14-14. The real log must be obtained from a witness node. This plan cannot manufacture it.

#### KR-08 / KR-09 - post-sunset recovery and migration deadline (Important) - DEFERRED

- Both are Phase 5 (Fork 2) tasks per the spec. Do not implement in this round. Keep in TODO with the Fork 2 dependency noted.

---

## 3. Cross-group interfaces (pinned; do not renegotiate locally)

Every group implements against these definitions. If an implementer believes one is wrong, they stop and record it; they do not change it unilaterally, because another group is implementing the other side.

### I1 - PQ signature message (normative)

```
tx_digest_legacy   = transaction::digest() computed under scoped_pq_format(legacy)
pq_leg_digest      = SHA-256( "BTS-PQ-HYBRID/v1" || chain_id || tx_digest_legacy )
per_key_message    = SHA-256( pq_leg_digest || key_id )        // BSIP-147
full_tx_digest     = SHA-256( chain_id || pack_legacy(transaction base) )  // == sig_digest
```

- ML-DSA-87 signatures sign `per_key_message`.
- Hybrid PQ leg signs `SHA-384("BTS-PQ-HYBRID/v1" || pq_leg_digest || classical_sig || key_id)[0..32]`.
- Hybrid classical leg is verified by recovering the key from the compact signature over `full_tx_digest`.
- Signer (G02), authority check (G01), and block pre-verifier (G01) all use these exact messages.

### I2 - Canonical state hash (normative)

- `graphene::db::object` gains `virtual void pack_state( fc::sha256::encoder& enc )const = 0;`.
- `annotated_object<Derived>` implements it by packing `Derived` under `pq_format::current`.
- `compute_state_hash` iterates protocol space (1) then implementation space (2), by type id then object id, skipping the BSIP-145 exclusion table, writes each `pack_state` output, then packs `chain_id` as the domain separator.
- Producer and validator hash the same state (post-transaction state of block N) and PQ anchors wait the same acceptance delay as classical.
- `tooling/state_hash_reference.py` implements the identical algorithm from a JSON object dump.

### I3 - Wallet sealed blob (normative)

```
plain_keys_v2 { map<public_key_type,string> keys;
                map<public_key_type,string> pq_private_keys;
                map<string,string>          pq_memo_keys;
                fc::sha256                  checksum; }

seal_key = HKDF-SHA384( Argon2id(password, salt="BTS-PQ-<TIER>/v1/<account>", t=3, p=1, m=64MiB|256MiB),
                        info="BTS-PQ-WALLET-KEK/v1", L=32 )
blob     = AES-256-GCM( seal_key, plaintext = pack(plain_keys_v2) )
```

- PQ key maps are never serialized outside the blob.
- `unlock()` derives the same `seal_key` from the password.
- `lock()` zeroes all three maps in memory.

### I4 - SLH-DSA parameter-set byte (normative)

- `0x03` = SLH-DSA-128s (32-byte public key), `0x07` = SLH-DSA-256s (64-byte public key). Per BSIP-137.
- Applies to core wire, core base58, JS, Python, and all fixtures.

### I5 - Dual verifier build (normative)

- Separate build directory `_build_dual`, configured:
  `cmake -DFC_PQ_IMPL=openssl -DFC_PQ_REQUIRE_DUAL_VERIFIER=ON -DOQS_ROOT_DIR=/tmp/oqs-install/usr/local ..`
- Primary = OpenSSL EVP, secondary = liboqs. Disagreement is a hard error (or recorded counter plus error log) and must be testable.

---

## 4. File ownership matrix (disjoint)

No path appears twice. A group may read anything; it may edit only its own paths.

| Group | Owned paths (bitshares-core unless noted) |
|-------|-------------------------------------------|
| **G01 digest-verify** | `libraries/protocol/transaction.cpp`, `libraries/protocol/include/graphene/protocol/transaction.hpp`, `libraries/chain/db_block.cpp`, `tests/tests/pq_authority_tests.cpp`, `tests/tests/pq_authority_e2e_tests.cpp` |
| **G02 wallet-sign-seal** | `libraries/wallet/wallet_sign.cpp`, `libraries/wallet/wallet.cpp`, `libraries/wallet/include/graphene/wallet/wallet_structs.hpp`, `tests/tests/wallet_tests.cpp` |
| **G03 pq-codecs** | `libraries/protocol/pq_key.hpp`, `libraries/protocol/pq_key.cpp`, `libraries/protocol/pq_signature.hpp`, `libraries/protocol/pq_signature.cpp`, `tests/tests/serialization_tests.cpp`, `tests/tests/pq_key_string_tests.cpp` |
| **G04 confidential-unblind** | `libraries/chain/confidential_evaluator.cpp`, `tests/tests/confidential_tests.cpp` |
| **G05 state-anchor** | `libraries/db/include/graphene/db/index.hpp`, `libraries/db/include/graphene/db/object.hpp`, `tests/tests/state_hash_tests.cpp`, `tooling/state_hash_reference.py` |
| **G06 p2p-transport** | `libraries/net/stcp_socket.cpp`, `libraries/net/include/graphene/net/stcp_socket.hpp`, `libraries/net/node.cpp`, `tests/tests/p2p_pq_tests.cpp`, `tests/tests/p2p_node_tests.cpp` |
| **G07 constant-time** | `libraries/fc/vendor/secp256k1-zkp/src/ecdh_impl.h`, `libraries/net/peer_connection.cpp`, `libraries/fc/tests/crypto/ecdh_ct_test.cpp`, `libraries/fc/tests/crypto/dudect_pq_timing_test.cpp` |
| **G08 formal-model** | `formal/pq_authority/model.py`, `formal/pq_authority/PQAuthority.tla`, `formal/pq_authority/configs/*`, `formal/pq_authority/run.sh`, `formal/pq_authority/README.md` |
| **G09 replay** | `tooling/replay_mainnet_log.py`, `docs/evidence/replay-scope.md`, `.github/workflows/replay.yml` |
| **G10 supply-chain** | `.github/workflows/release-sign.yml`, `.github/workflows/nightly-pq.yml`, `tooling/release_sign.py`, `tooling/generate_cbom.py`, `docs/release-signing-runbook.md` |
| **G11 dual-verifier-build** | `libraries/fc/src/crypto/pq_verifier.cpp`, `libraries/fc/tests/crypto/pq_dual_verifier_test.cpp`, `libraries/fc/tests/crypto/pq_verifier_test.cpp`, `CMakeLists.txt`, `libraries/fc/CMakeLists.txt` |
| **G12 js-sdk** | `repos/bitshares-js/lib/serializer/src/types.js`, `repos/bitshares-js/lib/serializer/src/operations.js`, `repos/bitshares-js/lib/ecc/src/*.js`, `repos/bitshares-js/lib/chain/*.js`, `repos/bitshares-js/lib/wallet/*.js`, `repos/bitshares-js/test/*` |
| **G13 py-sdk** | `repos/python-bitshares/bitsharesbase/pq/*.py`, `repos/python-bitshares/bitsharesbase/signedtransactions.py`, `repos/python-bitshares/bitshares/*.py`, `repos/python-bitshares/tests/*` |

Shared read-only references (nobody edits): `docs/deliverable/*`, `build/fixtures/*`, `docs/working/*`.

---

## 5. Parallel schedule

Wave 1 (all simultaneously; disjoint files, separate build dirs):

```
G01  G02  G03  G04  G05  G06  G07  G08  G09  G10  G11
```

Wave 2 (SDK repos; can also start immediately because I1/I4 are pinned, but interop acceptance requires G03's core codec fix to be merged first):

```
G12 (bitshares-js)      G13 (python-bitshares)
```

Merge order: Wave 1 groups may merge independently once their own acceptance passes. G12/G13 merge after G03 for interop fixtures. External items (§8) never block code merges.

---

## 6. Group task cards

Standard steps for every group (TDD, one commit per task):

- [ ] Step 0: baseline. `git rev-parse HEAD` recorded in the group evidence JSON. `git status --short` clean except known artifacts.
- [ ] Step 1: re-audit. Read every cited site; mark each sub-claim LIVE / FIXED / UNREPRODUCIBLE in the evidence JSON. Repair only LIVE claims.
- [ ] Step 2: write the failing test first (or strengthen the vacuous one). Run it; capture the failure.
- [ ] Step 3: implement the minimal fix.
- [ ] Step 4: run the acceptance command; capture exit code and case counts.
- [ ] Step 5: red-green proof. Temporarily revert the fix, watch the test fail, restore, watch it pass. Note it in the commit body.
- [ ] Step 6: commit. One logical change per commit, conventional message, author `opencode-agent[bot] <opencode-agent[bot]@users.noreply.github.com>` with `Co-authored-by: litepresence <litepresence@users.noreply.github.com>`.
- [ ] Step 7: evidence JSON at `build/audit-round-15/<group>.json` including `auditor_model`, `tip`, `baseline`, per-finding verdicts, commands and outputs.

### 6.1 G01 digest-verify (R14-02 verify, R14-03 producer, R14-11 authority tests)

- [ ] Rewrite `pq_authority_tests` signing helpers to go through the production per-key message path, or better, add `pq_authority_e2e_tests` cases that build a signed_transaction via the wallet helper, then call `verify_authority`. The test must fail today.
- [ ] Change `db_block.cpp` pre-verification to compute `pq_leg_digest` and the per-key message (I1) per signature instead of `SHA-256(chain_id || pack(*trx))`.
- [ ] Fix `_full_tx_digest` to be `sig_digest` over the base transaction (excludes both signatures).
- [ ] Implement the I2 producer side in `compute_state_hash` (call `pack_state`), hash the same state as the validator, and apply the classical acceptance delay to PQ anchors.
- [ ] Acceptance: `chain_test --run_test=pq_authority_tests --run_test=pq_authority_e2e_tests --run_test=state_hash_tests` and the new red-green e2e case.

### 6.2 G02 wallet-sign-seal (R14-02 sign, R14-04)

- [ ] Wallet signs `per_key_message` (I1) for each owned PQ key.
- [ ] Implement `plain_keys_v2` sealing (I3): password-derived `seal_key`, PQ maps inside the blob, PQ maps removed from reflected wallet_data, zeroed on lock.
- [ ] Acceptance: wallet lock/unlock round trip with PQ keys; wrong password rejected; `grep` of the wallet file finds no PQ private key material; a signature produced by the wallet verifies under G01's `verify_authority` (this test may be enabled after both groups merge, but write it now).

### 6.3 G03 pq-codecs (R14-01, R14-10 core)

- [ ] Align `pq_key.cpp` string codec to I4 (`0x03/0x07`); keep the wire codec as is.
- [ ] Rewrite the SLH-DSA cases in `serialization_tests.cpp` to I4; keep the invalid-pset negative case.
- [ ] Update `pq_key_string_tests` for the new pset bytes.
- [ ] Acceptance: `operation_unit_tests` fully green; `pq_key_string_tests` green.

### 6.4 G04 confidential-unblind (R14-05)

- [ ] Re-read `confidential_evaluator.cpp:224-300`; enumerate every missing check.
- [ ] Add: per-input Pedersen open verification against `o.amount` and blinding, range proof, asset binding, sum equality, confidential supply debit.
- [ ] Acceptance: `confidential_tests` with the five cases listed in §2.2. Any sub-item needing an unverifiable primitive is tagged `frontier` in FIXME, not silently skipped.

### 6.5 G05 state-anchor (R14-03 reference, R14-07, R14-11 state hash tests)

- [ ] Add `pack_state` to `object.hpp` and implement in `annotated_object<Derived>` (I2).
- [ ] Key object DB persistence on the serialization format (header field and load assertion) (`index.hpp`).
- [ ] Replace vacuous `state_hash_tests` assertions with real C++ vs Python reference comparisons.
- [ ] Update `tooling/state_hash_reference.py` to the identical algorithm.
- [ ] Acceptance: `state_hash_tests` green with red-green notes; save/load format mismatch test errors loudly.

### 6.6 G06 p2p-transport (R14-06)

- [ ] Re-audit each sub-claim at `stcp_socket.cpp:176-352` and `node.cpp:2140-2490`; record live ones.
- [ ] Repair live defects: framing symmetry, transcript symmetry, confirmation ordering, GCM length handling, and reject on downgrade when `pq_required`.
- [ ] Add the downgrade-attack test.
- [ ] Acceptance: `p2p_node_tests`, `p2p_pq_tests`, plus the new test.

### 6.7 G07 constant-time (R14-08) - frontier caution

- [ ] Fix the non-constant-time HMAC compare in `peer_connection.cpp`.
- [ ] Harden secret BIGNUM flags in the stealth prover if present in the tree.
- [ ] Assess the wNAF reads in `ecdh_impl.h`; if a safe fix is not verifiable here, record it as `frontier` in FIXME with session id.
- [ ] Run `BTS_RUN_PQ_TIMING_TESTS=1` dudect evidence; commit the report.
- [ ] Acceptance: `ecdh_ct_test` green; dudect report exists; no unverified claim of constant-time is made.

### 6.8 G08 formal-model (R14-12)

- [ ] Fix the twin/state counting so `states_ok` matches expected for all 13 configs.
- [ ] Align TLA+ `Classify` with A3 §4.12 (`mixed-classical-suffices`).
- [ ] Acceptance: `python3 model.py --all` shows `matches_expected: true` for all 13.

### 6.9 G09 replay (R14-14, RS-12-001 tooling half)

- [ ] Make head verification non-circular; assert first/last ids, tx count, operation tags.
- [ ] Add state-hash comparison against `tooling/state_hash_reference.py`.
- [ ] Corruption test: flip one block in a copy of the log; replay must report the block number and offset and exit nonzero.
- [ ] Update `docs/evidence/replay-scope.md` with the strengthened coverage statement and the synthetic-log caveat.
- [ ] Acceptance: replay of the synthetic log passes; corrupted copy fails with block number and offset. Real-log item remains external.

### 6.10 G10 supply-chain (R14-16)

- [ ] Make `release-sign.yml` self-consistent: every referenced artifact and tool path exists or is produced earlier in the job.
- [ ] Extend `tooling/generate_cbom.py` with all used algorithms and backend versions.
- [ ] Acceptance: actionlint clean; CBOM includes ML-DSA-87, ML-KEM-1024, SLH-DSA, AES-256-GCM, SHA-384, Argon2id with versions; `release_sign.py verify` on a dry-run manifest passes.

### 6.11 G11 dual-verifier-build (R14-09, R14-11 dual tests)

- [ ] Configure `_build_dual` per I5.
- [ ] Strengthen `pq_dual_verifier_test`: a stubbed secondary that always returns true must be detected via the disagreement path.
- [ ] Acceptance: `_build_dual` builds; `pq_dual_verifier_test` passes; the stub case fails as expected.

### 6.12 G12 js-sdk (R14-10 JS, R14-13 JS)

- [ ] Re-audit the recorded JS claims; repair live ones (`signature_variant` trailing bytes, chain_parameters extension order, PQ-native op serialization, pset convention per I4).
- [ ] Acceptance: targeted mocha suites green; interop fixtures match core (after G03); no live-node timeouts counted as failures or successes.

### 6.13 G13 py-sdk (R14-10 Python, R14-13 Python)

- [ ] Re-audit the recorded Python claims; repair live ones (`Signed_Transaction` NameError, pq_signatures serialization, PQGatedVector count prefix, pset convention per I4, account_migrate_pq address_keys type).
- [ ] Acceptance: `pytest tests/test_pq*.py` green; interop fixtures match core (after G03).

---

## 7. Build isolation (mandatory)

Parallel agents must never share a build tree. Each bitshares-core group configures its own directory (`/workspace/repos/bitshares-core/_build_gXX`) and builds with `nice -n 19 cmake --build . -j3`. Never use the shared `_build`, never `-j$(nproc)`. SDK groups use their repo's own test runner. Disk: if space is tight, delete a group's build dir after its evidence is captured.

---

## 8. External-evidence items (no code group)

| Item | What closes it |
|------|----------------|
| R14-15 / R7-PR-01..04 | Real mainnet replay log; 30-day testnet; 80% witness PQ commitment; executed rollback rehearsal |
| PO-02 | Exchange conformance report |
| R14-17 | Genuine independent external audit |
| RS-12-001 | Recorded mainnet block log from a witness node |
| KR-08, KR-09 | Fork 2 / Phase 5 implementation (deferred by spec) |

These stay in `TODO.md`. They are not repairable by this plan and must not be checked off by inference.

---

## 9. Review focus (inputs likely to bite, from reading the spec and code)

1. A PQ-signed transaction built by the wallet but rejected by `verify_authority` (R14-02). The e2e test is the point of the exercise.
2. An unblind operation claiming an arbitrary amount (R14-05). Test wrong amount, wrong blinding, wrong asset.
3. A wallet file on disk after lock containing PQ private keys in clear (R14-04). Test by grep, not by inspection.
4. An SLH-DSA key that round-trips in one codec and throws in another (R14-10). Test all four codecs.
5. A state hash that matches only because both sides hash ids (R14-03). Test against the Python reference over contents.

## 10. Self-check before merging any group

- [ ] The acceptance command was run fresh and its output pasted.
- [ ] Every new test was shown to fail without the fix (red-green).
- [ ] No file outside the group's ownership list was modified (`git diff --name-only` vs §4).
- [ ] Evidence JSON has `auditor_model` and the group id.
- [ ] No claim of "complete" for a finding marked EXTERNAL or UNREPRODUCIBLE.
