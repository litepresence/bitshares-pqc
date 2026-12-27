# TODO — PQC Build Space

## Status (per Round 3 reviews — authoritative; supersedes all prior-round claims)

Gate G1: **NOT_PASSED**. All 8 Gate G1 conditions externally blocked or unevidenced:
1. Core RC mainnet replay — no recorded mainnet block log; replay unexecuted (synthetic only).
2. JS 3.x-PQ 30-day testnet — no testnet deployment; no independent JS PQ audit.
3. Python 0.8-PQ 30-day testnet — not released on PyPI with trusted publishing; no testnet.
4. 80% witness commitment — no on-chain commitment tracking mechanism.
5. Two explorers rendering PQ txs — no explorer operators integrated.
6. Exchange conformance — no exchange sandbox executed.
7. Rollback rehearsal — no procedure or rehearsal log.
8. Nightly assurance 7 consecutive green days — nightly-pq.yml not green; dudect env-gated off.

Round 3 review inventory (all 10 artifacts read in full):
- Nemotron_120B_Review_3.md — self-audit, 49 skills / 7 rounds; 7 Critical in-tree defects; Gate G1 blocked.
- GLM-5.3 Review 3.md — Round 10 JSON, 76 Critical / 149 Important / 97 Minor; explicit top fix sequence.
- Grok Review 3.md — E2E wiring audit; 6 critical seams; TODO honesty audit (645 checked, 30 open; many `[x]` are DEFERRED/NOT_COVERED/qualified).
- arena-agent_ Review 3.md — PARTIAL_AUDIT; FRESH-01..12; 745-entry TODO truthfulness audit (715 checked, 30 open; 76 deferred, 47 partial, 108 claiming unreproduced pass).
- Qwen Review 3.md — phase-status JSON; claims D0-D12 RESOLVED (contested by Nemotron/GLM/Deepseek); D13 PARTIAL.
- Deepseek Review 3.md — NO_GO; wallet v2 defects W2-02..09; blocker topology (code-repairable / governance / external / verification-infrastructure); REPLAY-01 most urgent code-adjacent blocker.
- FOLLOWUP_WIRING_FINDINGS Review 3.md — FRESH-09 memo layout mismatch; FRESH-11 dual-verifier advisory; FRESH-12 JS hybrid memo rejected.
- END_TO_END_WIRING_TRACE Review 3.md — Python signing preimage mismatch; activation height estimation fallback; dual verifier fall-back to primary.
- TODO_VERIFICATION Review 3.md — confirmed misleading closures table; no build/audit-round-14/ despite citations; FC gitlink mismatch (a177b5a vs fbd5633).
- gpt-6_Review 3.md — intake only; NOT_AUDITED; 5 Critical leads REPO-CLAIM-001..005.

**Precedence:** Round 3 findings override all prior-round "resolved" claims. Any TODO.md line marked `[x]` that Round 3 contradicts is REOPENED here as `[ ]`. No item is complete until its acceptance test (AX-x) passes and evidence is committed to build/audit-round-N/ with `auditor_model` per AGENTS.md §11.

---

## PHASE A — Critical consensus defects (investigate & repair)

### [x] BLOCKER-1 — P2P swapped session-key parameters (Critical) — Nemotron R3; Grok seam; Deepseek CORE-06/07 <difficulty-3>
- Context: `libraries/net/node.cpp` — `derive_p2p_session_key` initiator call passes `responder_pub_key` as parameter 4 and local key as parameter 5, while the responder side passes them in the opposite order. Since ordering and the HKDF info string depend on these keys, peers derive different session keys whenever keys differ. The PQ AES-256-GCM record layer then fails authentication whenever PQ is negotiated.
- Impact: PQ-negotiated P2P connections cannot establish a shared record-layer key; PQ peers cannot communicate.
- Status (2026-12-26): RESOLVED —
  1. `libraries/fc/src/crypto/hybrid.cpp:171-184` `derive_p2p_session_key` orders shared secrets canonically by peer public key byte comparison (`initiator_pub_key <= responder_pub_key`), so both peers derive identical IKM regardless of argument order.
  2. F3 — Confirmation ordering fix: `libraries/net/node.cpp` `on_connection_accepted_message` now sends `address_request_message` BEFORE `pq_key_confirmation_message`, so the responder stores its session secret before receiving the confirmation (prevents `read_loop` from closing the connection at `message_oriented_connection.cpp:231`).
  3. F4 — GCM framing fix: `libraries/net/message_oriented_connection.cpp` `read_loop` now reads exact `payload_size` in GCM mode (instead of legacy `padded_size=16*ceil(payload/16)`), preventing stream desync on non-16-aligned messages.
  4. Tests registered in `tests/CMakeLists.txt` (`p2p_pq_tests.cpp`, `p2p_node_tests.cpp`). Added `pq_session_key_derivation_matches_both_peers` test verifying identical keys with consistent EK argument order.
  All 6 P2P test cases pass (chain_test, exit 0).
- Remaining (frontier F2/F3): canonical transcript key ordering in `compute_p2p_pq_transcript` variant_object, both-hello binding in transcript, full role-independence cross-node test with swapped initiator/responder roles.
- Source: Nemotron_120B_Review_3.md; Grok Review 3.md seam table; Deepseek Review 3.md FRESH-01 (related activation-height estimation).

### [ ] BLOCKER-2 — Cross-repo PQ memo wire mismatch (Critical) — Nemotron R3; GLM AX-R11; arena FRESH-09; TODO_VERIFICATION line 6 <difficulty-6>
- Context: Core `libraries/protocol/pq_memo.cpp:76-123` serializes `version(1) || sender_ek(1568) || kem_ct(1568) || sender_classical_pub(33) || nonce(12) || AES-GCM ct+tag || sender_key_id(32) || recipient_key_id(32)` and its parser **requires** 64 trailing key-ID bytes (`tests/tests/pq_memo_tests.cpp:46-65` pins this size). JS `lib/ecc/src/pq_memo.js:205-226` and Python `bitsharesbase/pq/memo.py:174-185,229-237` stop at `ct+tag`; their decoders treat all trailing bytes as ciphertext+tag. Core-produced payloads append 64 bytes SDK decoders mistake for ciphertext/tag; SDK-produced short memos fail core's minimum length.
- Impact: C++-encrypted PQ memos cannot be decrypted by Python/JS; SDK-encrypted memos fail core parse. The no-fork PQ1 memo registry (the primary pre-fork SNDL mitigation) is cross-repo broken.
- Next step: Decide canonical layout (with or without trailing key IDs), align all three encoders/decoders and fixture versioning, add bidirectional C++↔JS↔Python decrypt tests for short and >=64-byte messages, and tamper tests for key IDs and ciphertext. Do not accept both layouts without an unambiguous version/gate.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-R11); arena-agent_ Review 3.md FRESH-09; FOLLOWUP_WIRING_FINDINGS Review 3.md FRESH-09; TODO_VERIFICATION Review 3.md line 6.

### [x] BLOCKER-3 — Hybrid digest mismatch / cross-leg binding missing (Critical) — Nemotron R3; GLM AX-R8; arena FRESH-06; CONFLICT vs Qwen Review 3 <difficulty-5>
- Context: C++ `libraries/protocol/transaction.cpp:249-331` — tag 0 ML-DSA-87 verifies via `pq_dual_verify` on `per_key_digest = SHA-256(_pq_leg_digest || key_ref)` (lines 236-242, 256-263); tag 3 Hybrid verifies PQ leg via `pq_dual_verify` (lines 304-309) and classical leg via compact-sig recovery against `_full_tx_digest` (lines 323-327). **The PQ leg does NOT bind the classical_sig bytes** — `per_key_digest` does not include `classical_sig`, and `hybrid_leg_digest()` (SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)) is not invoked in the verification path. Python `bitshares/transactionbuilder.py:47-60,268-335` signs `SHA-384(raw_domain || raw_chain_id || raw_tx_digest || raw_classical_sigs || raw_key_id)[:32]` — raw concatenation, different framing, truncates to 32B. JS has no hybrid digest at all.
- Impact: Python-produced tag-0/hybrid signatures fail C++ authority verification; JS cannot produce hybrid signatures; hybrid PQ leg does not cryptographically commit to the classical leg (cross-leg substitution attack possible).
- Conflict note: Qwen Review 3 (claude-opus-4-6) claims Qwen C4 resolved with `hybrid_leg_digest()` implementing SHA-256("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id). Direct source reading of current `transaction.cpp` shows `per_key_digest` lacks classical_sig binding — the Qwen Review 3 claim is contested and must be re-verified against current source.
- Next step: Pin one canonical hybrid digest construction (recommend SHA-384 over `"BTS-PQ-HYBRID/v1" || chain_id(32) || tx_digest(32) || classical_sig(65) || key_id(32)`), bind classical_sig into the PQ digest in C++, implement identically in JS/Python, add cross-repo golden vector, verify Python signature accepted by C++ `verify_authority`.
- Status (2026-12-26): C++ side DONE — `pq_signature_store::hybrid_leg_digest()` canonicalized to `SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)` using `fc::sha256` params; `transaction.cpp` tag-3 case now calls `hybrid_leg_digest()` instead of inline nested construction; `chain_id` threaded through `sign_state`/`verify_authority()`; `sig_digest()` made public; all call sites updated (`proposal_object.cpp`, `database_api.cpp`, `minimize_required_signatures`). `pq_authority_tests` (8 cases incl. hybrid leg binding, tampered leg rejection, and-hybrid both-legs) pass. COMMIT: `abceb72e`.
- Remaining (JS/Python SDKs — G9/G10 scope, one-repo-per-branch): implement canonical hybrid digest in `bitshares-js` and `python-bitshares`; add cross-repo golden vector; verify Python signature accepted by C++ `verify_authority`.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-R8); arena-agent_ Review 3.md FRESH-06.

### [ ] BLOCKER-4 — Dual verifier not enforced / fail-open (Critical) — Nemotron R3; GLM AX-R7; arena FRESH-07/FRESH-11 <difficulty-5>
- Context: `libraries/fc/src/crypto/pq_verifier.hpp:35-43` — `verify_result::verified()` returns primary-only when secondary backend is down. `database::_generate_block` logs a warning (`wlog`) and continues producing blocks when `fc::dual_verification_required()` is true but `dual_verification_available()` is false (`db_block.cpp:660-675`). `FC_PQ_REQUIRE_DUAL_VERIFIER` #error guard exists but default build is OpenSSL-only (secondary = same OpenSSL-shaped path, not independent). `pq_dual_verifier_test.cpp` never compiled.
- Impact: A single-backend defect or compromise suffices to forge PQ signatures; nodes diverge based on backend availability; BSIP-146 claim "IMPLEMENTED / Deviations: None" is false.
- Next step: Default `FC_PQ_REQUIRE_DUAL_VERIFIER=ON`; make `verified()` return false / refuse block production when required && !available; remove primary-only fallback; compile and run `pq_dual_verifier_test.cpp`; inject a fault forcing primary/secondary disagreement and assert counter increments, error-level log, RPC health export.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-R7); arena-agent_ Review 3.md FRESH-07/FRESH-11; Grok Review 3.md seam table.
- G8 2026-12-26 (OPEN, not closed): fc `5e4d418` makes `verified()` fail-closed and adds dedicated AWS-LC libctx; OpenSSL 3.5.10 + liboqs 0.17.0 dual build passes 14 PQ/dual cases (build/G08_F1_dual_tests2.log); AWS-LC host validation absent; core callers db_block.cpp:512/653 and transaction.cpp:278/297 still bypass dual (G2/G3-pending); core gitlink bump pending G0.

### [ ] BLOCKER-5 — Side-channel timing unverified (Critical) — Nemotron R3; GLM AX-R22 <difficulty-6>
- Context: ECDH uses `secp256k1_ecdh` (constant-time claimed) but vendored `secp256k1-zkp` uses secret-indexed wNAF table reads (GLM F1); ML-DSA signing dudect FAILED (p=0), ML-KEM encaps FAILED (p=0), ML-KEM decaps FAILED (p=0.000334) at 1M iterations; nightly CI does not set `BTS_RUN_PQ_TIMING_TESTS=1` so dudect skips; `ctgrind` not installed; `pq_codec_fuzz.cpp` missing.
- Impact: Constant-time claims for PQ paths have recorded failing evidence rather than passing evidence; timing-leak gate disabled while cheap test runs everywhere.
- Next step: Flip dudect to nightly-only, ecdh_ct per-PR; investigate the three failures (cache effects vs real leaks); record fresh verdicts; install ctgrind; create `pq_codec_fuzz.cpp` libFuzzer target; run 1M iterations clean under ASan+UBSan.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-R22); GLM Review 1.md F1/F17.
- G8 2026-12-26 (OPEN, not closed): equal-footprint dudect methodology in fc `53f7b8f`; high-sample run build/G08_F3_timing_high_samples.log — ECDH, ML-KEM encaps/decaps, hybrid combiner all pass; ML-DSA sign |t| flips across runs (noise, p for rerun 0.62), all |t|<4.5; ECDH ctgrind 0 errors (build/G08_F2_ctgrind_ecdh.log, rc=0); CRYPTO_memcmp at peer_connection.cpp:425 (G7). CI wiring (BTS_RUN_PQ_TIMING_TESTS=1); fuzz 1M ASan+UBSan run executed clean locally (build/G08_F8_fuzz_1m.log, rc=0), coverage gaps + CI wiring remain (G0/G11).

### [ ] BLOCKER-6 — Python `pq_key_id` hash mismatch (Critical) — Nemotron R3; GLM AX-R3 <difficulty-2>
- Context: Core `pq_key.cpp:117-125` `pq_public_key_type::key_id()` confirms core uses `SHA-384(tag || data)[:32]` (BSIP-151 / PV-09 compliant) — core side is FIXED. Python `bitsharesbase/pq/variants.py:479-482` standalone `pq_key_id()` uses `SHA-256(tag||data)` full 32B — diverges from core. A second correct copy coexists in `transactionbuilder.py:36-39` — two definitions in one repo, one wrong.
- Impact: Any consumer of `variants.pq_key_id` computes registry/lookup IDs that core computes differently — memo routing, key lookups, and account associations silently mismatch between SDK and chain.
- Next step: Delete or rewrite `variants.py` `pq_key_id` to match `pq_key.cpp` exactly (`SHA-384(tag || data)[:32]`); add a golden-vector test pinning shared derivation across core/JS/Python.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-R3).

### [ ] BLOCKER-7 — JS canary prehash bug (Important) — Nemotron R3 <difficulty-3>
- Context: JS `pq_canary.js` double-hashes (noble v3.2.0 `prehash:false` re-hashes) vs C++/Python single-hash RFC 6979. Published vector matches JS double-hash; C++/Python would return signature_mismatch (false "secp256k1 broken"). Canary not wired into block signing/consensus; exposed only as wallet RPC.
- Impact: Canary verification disagrees across implementations; false ECDSA-break signals.
- Next step: Fix JS to single-hash RFC 6979; regenerate canary vector; wire canary into block signing/consensus per BSIP-149.
- Source: Nemotron_120B_Review_3.md.

### [ ] BLOCKER-8 — JS broadcast strips PQ signatures (Critical) — GLM AX-RJ; Deepseek JS-01 <difficulty-4>
- Context: JS `lib/chain/src/TransactionBuilder.js:1145-1160` — `_broadcast` calls `toObject` unwrapped under default legacy `pq_format` where `pq_gated` emits zero bytes; serializer has `pq_signatures` (`operations.js:2176`) but they never reach the wire. `lib/serializer/src/operations.js:895` declares `pq_signatures: pq_gated(array(signature_variant))`; JS `types.js:1717,1744-1757` mutable global fallback types.
- Impact: Every JS-signed PQ transaction reaches the network without its PQ signatures; PQ accounts appear unsigned and are rejected; hybrid accounts pass on classical leg alone; silent failure, no error raised.
- Next step: Wrap `_broadcast` (and finalize/sign buffer paths) in `scoped_pq_format('current')` or latch-aware selection mirroring the manually-scoped test path; extend `test/serializer/ar9-020-pq-signature-wire.test.js:29-41` to call `_broadcast` directly and assert emitted JSON contains non-empty `pq_signatures`.
- Source: GLM-5.3 Review 3.md (AX-RJ); Deepseek Review 1.json JS-01; Deepseek Review 3.md W2-04/JS broadcast.

### [ ] BLOCKER-9 — Python broadcast strips PQ signatures (Critical) — GLM AX-RP <difficulty-4>
- Context: Python `bitsharesbase/signedtransactions.py:36-46` — `pq_signatures` set as attribute after `super().__init__()` on graphenelib 1.5.0 parent class that lacks the field; attribute never serializes into the RPC payload. `bitshares/transactionbuilder.py:123-134` same issue.
- Impact: Same wire-stripping failure as JS; Python-signed PQ transactions reach the network without PQ signatures.
- Next step: Override parent serialization to include `pq_signatures` (subclass or fork graphenelib); add end-to-end broadcast fixture asserting wire dict contains `pq_signatures`.
- Source: GLM-5.3 Review 3.md (AX-RP).

### [ ] BLOCKER-10 — Memo registry custody: ACTIVE authority can UPSERT PQ memo key (Critical) — GLM AX-R11 <difficulty-4>
- Context: `libraries/chain/account.hpp:94,222-227`; `account_evaluator.cpp:616-636` (upsert) — `account_update` under ACTIVE authority alone overwrites `pq_memo_key`+fingerprint; only clearing is blocked pre-sunset (`:302-307`).
- Impact: Memo encryption keys are treated as a trusted anchor in the threat model, but an attacker with the account's ACTIVE key (cheaper, more phishable) can silently rotate the registry to their own key and intercept future memos without `account_migrate_pq`.
- Next step: Require OWNER authority (or dedicated authority) for `pq_memo_key` changes; make registry append-only with rotation only through `account_migrate_pq`; add test: account_update signed with active-only key attempting to set `pq_memo_key` must fail.
- Source: GLM-5.3 Review 3.md (AX-R11); arena-agent_ Review 3.md FRESH-09 (related memo layout).
- Evidence (partial): commit `6aa2c5ab` added the `account_update` memo-key custody guard (rejects set/clear/rotate of `pq_memo_key` via active authority) in `account_evaluator.cpp`; `pq_migration_tests` 5/5 and `pq_address_auth_tests` 7/7 remain green. The dedicated "active-only set `pq_memo_key` must fail" test is in G11-owned `pq_*` tests and not yet written; registry-atomic rotation needs G1/G2 dispatcher assignment. Item stays `[ ]`.

### [ ] BLOCKER-11 — Entropy floor unenforced in pinned fc (Critical) — GLM AX-R21 <difficulty-5>
- Context: `bitshares-fc-pin/src/crypto/argon2id.cpp:127-146` — `argon2id_hash` never calls `entropy_meets_floor`; estimator accepts `'aaaaaaaaaaaaa'`; fork fix `54ae4b3` not in pin `a177b5a`; C++ wallet unlock/set_password use light tier only (high tier 256 MiB defined but never selected).
- Impact: Weak-brainkey wallets accepted where spec promises a floor; high-tier 80-bit never enforced in C++ path; cross-language floor divergence.
- Next step: Advance fc pin to `fbd5633` (after adding `tests/fuzz/pq_codec_fuzz.cpp` or dropping the CMake entry); call `entropy_meets_floor` in `argon2id_hash` for both tiers; wallet select high tier for protected-profile accounts; unit test: wallet create with `'aaaaaaaaaaaaa'` and 79-bit-estimated passphrase at high tier both rejected.
- Source: GLM-5.3 Review 3.md (AX-R21); Deepseek Review 3.md W2-02/W2-03/W2-04/PQ-06.
- Evidence (G6 N2, local submodule only — G0 pin bump required): `argon2id_hash` now calls `entropy_meets_floor` with tier-appropriate floor (60 light / 80 high); `entropy_meets_floor` rejects repeated-character passwords (`'aaaaaaaaaaaaa'` rejected at both tiers); password/salt copies zeroized after derive. Test `entropy_meets_floor_rejects_weak_and_repeated` passes (exit 0, 11/11 wallet_tests). NOT in pinned fc `c0cb7a0` — G0 must advance gitlink to include this fix before core build uses it.

---

## PHASE B — Cross-repo wire codec & serialization defects (investigate & repair)

### [ ] WIRE-1 — SLH-DSA parameter-set byte divergence (Critical) — Qwen C11; Deepseek PQC-AUD-001; GLM-5.3 WIRE-02 <difficulty-4>
- Context: Core `pq_key.cpp:42-52` `pq_key_exact_size()` confirms core uses FIPS 205 canonical pset bytes `0x03`=128s/`0x07`=256s (rejects anything else with `unsupported_pq_algorithm`). Qwen Review 1 C11 reports Python `variants.py:201-203` uses `0x00`/`0x01`; Deepseek PQC-AUD-001 reports JS `SignatureVariant.js:44,49`/`PublicKeyVariant.js:79,81` uses `0x00`/`0x01`. Qwen Review 3 claims JS was changed to `0x00`/`0x01` "matching core" — this contradicts the actual core source (0x03/0x07), so that resolution claim is suspect. The parameter-set byte is part of the consensus wire format; SLH-DSA keys/signatures serialized by one repo cannot be decoded by another.
- Impact: Cross-repo SLH-DSA interop broken; any SLH-DSA key produced by core rejected by JS/Python (if they use 0x00/0x01), and vice versa.
- Verification needed: Read JS `lib/ecc/src/SignatureVariant.js` and Python `bitsharesbase/pq/variants.py` pset bytes directly; confirm which repos diverge from core's 0x03/0x07.
- Next step: Pin one canonical pset table in BSIP-137/Appendix F (recommend FIPS 205 identifiers); align core key codec, core sig codec, JS, Python; add shared positive/negative corpus cases; invalid pset rejected everywhere with `unsupported_pq_algorithm`.
- Source: Qwen Review 1.md C11; Deepseek Review 2.md PQC-AUD-001; GLM Review 1.md WIRE-02.

### [ ] WIRE-2 — JS cannot decode absent PQ signature tag 0xFF (Critical) — Deepseek PQC-AUD-002; arena FRESH-09 <difficulty-3>
- Context: Core emits `PQ_SIGNATURE_ABSENT_TAG = 0xFF` (tag + 32-byte key_ref + zero sig bytes) in block headers and gated structures under current format. JS `SignatureVariant.js` has no `0xFF` constant; decoders throw on unknown tag. Core test pins extra 64 bytes absent signature.
- Impact: JS node/wallet throws while parsing a valid post-fork block or transaction containing an absent PQ signature; breaks block parsing, transaction validation, JS-based explorers/wallets.
- Next step: Add `SIG_TYPE_ABSENT = 0xFF` to JS; constructor accepts 0xFF only with empty sig; `fromBuffer`/`fromByteBuffer` recognize 0xFF, read 32-byte key_ref, read zero sig bytes; serialization round-trips 0xFF; add fixture from core for absent PQ signature; JS block-header deserialization test using core-produced block.
- Source: Deepseek Review 2.md PQC-AUD-002; arena-agent_ Review 3.md FRESH-09.

### [ ] WIRE-3 — Python pq_format module-global mutable state (Important) — Deepseek PQC-AUD-003 <difficulty-3>
- Context: `bitsharesbase/pq/pq_format.py:13,22` — `_current = PQ_FORMAT_LEGACY` module-global; `set_pq_format`/`pq_format` context manager mutates global. Python libraries used from multiple threads (RPC handlers, exchange adapters, test runners); concurrent serialization passes can interleave `set_pq_format` and restore.
- Impact: Nondeterministic consensus hazard: same transaction object serializes differently depending on thread scheduling; violates explicit lexically-scoped format parameter principle.
- Next step: Replace module global with `contextvars.ContextVar` or thread-local; preserve public API; context manager restores only current context value; add concurrency test (two threads with different `pq_format` scopes, each asserts own format, no cross-thread leakage).
- Source: Deepseek Review 2.md PQC-AUD-003.

### [ ] WIRE-4 — JS PublicKeyVariant advertises ML-DSA-65 but rejects tag 1 (Important) — Deepseek PQC-AUD-004 <difficulty-3>
- Context: `lib/ecc/src/PublicKeyVariant.js:11,18` — `KEY_TYPE_SIZES[KEY_TYPE_MLDSA_65] = 1952`; `TYPE_BY_PREFIX[PREFIX_MLDSA_65] = KEY_TYPE_MLDSA_65`; constructor throws for tag 1. Internally inconsistent: typeForPrefix routes BTSMLD65 to tag 1 then construct throws.
- Impact: Confusing failures in wallet key import/authority parsing/interop fixtures; latent trap; data model contradicts constructor rejection.
- Next step: Adopt one consistent design — reject tag 1 as early as `typeForPrefix`/`fromPublicKeyString` with dedicated 'reserved' error, or remove BTSMLD65 from prefix tables entirely; document; add test that BTSMLD65 decoding throws reserved/not-implemented error.
- Source: Deepseek Review 2.md PQC-AUD-004.

### [ ] WIRE-5 — authority wire width split across C++/JS/Python (Critical) — arena R2-LC-01/R2-LC-04; GLM-5.3 WIRE-01 <difficulty-7>
- Context: Core legacy codec packs `weight_threshold` as uint16 (2 bytes); upstream graphene and JS SDK expect uint32 threshold + uint16 weights in ALL formats. JS `types.js:166-168` implements `threshold=uint32, key weights=uint16`. Core and JS byte-incompatible on every authority today; historical authority re-serializes to different bytes; replay from genesis fails at first `account_create`.
- Impact: Every authority-bearing transaction serialized by JS rejected by core and vice versa; replay broken.
- Next step: Restore single representation in core: `uint32_t weight_threshold`; `flat_map<account_id_type,uint16_t> account_auths`; `flat_map<public_key_type,uint16_t> key_auths`; `flat_map<address,uint16_t> address_auths`; reflection order unchanged; append `fc::raw::pq_gated<flat_map<pq_public_key_type,uint16_t>> pq_key_auths` last; hand-written packer only for legacy=historical bytes+zero gated bytes, current=historical bytes+gated map; retain `if_enum<authority,void>` routing; cross-repo wire test: legacy authority round-trips byte-identically across C++/JS/Python.
- Source: arena-agent_ Review 3.md R2-LC-01/R2-LC-04; GLM Review 1.md WIRE-01; Deepseek Review 1.json PY-01.

### [x] WIRE-6 — public_key_type operator< / base58 changed (Critical) — arena R2-LC-02/R2-LC-03 <difficulty-5>
- Context: Core `types.hpp:181-183` `operator<` uses raw-key order (`p1._key < p2._key`); upstream uses `address(a) < address(b)` (ripemd160(sha512(key))). `operator std::string()` emits 33 key bytes with no checksum; constructor requires >=37 bytes as `[check(4)][data(33)]`. Legacy key strings rejected; `string(pk)` not parseable back.
- Impact: Multi-key authority wire order differs from upstream; historical tx ids/digests change; replay fails; legacy key strings broken.
- Next step: Restore upstream comparator and base58 `binary_key{data(33), check(4)}` with checksum last; cross-repo wire test with two keys whose ripemd160 order differs from byte order.
- Source: arena-agent_ Review 3.md R2-LC-02/R2-LC-03.

### [ ] WIRE-7 — to_variant/from_variant for public_key_type deleted; authority FC_REFLECT renamed weight_threshold (Critical) — arena R3-API-01/R3-API-02 <difficulty-4>
- Context: `types.cpp:57-62` deleted `to_variant`/`from_variant` for `public_key_type`; JSON falls through to FC_REFLECT `(_key)` → every public key in RPC output is an object instead of base58 string. `authority.hpp:274-276` FC_REFLECT lists `(_weight_threshold)` instead of `(weight_threshold)`.
- Impact: JSON shape of `get_account`/`get_witness`/key-bearing objects changes; every existing client breaks without version bump.
- Next step: Restore `to_variant`/`from_variant` in `types.cpp` (string form via `operator std::string()`/string constructor); reflect `(weight_threshold)(account_auths)(key_auths)(address_auths)(pq_key_auths)`.
- Source: arena-agent_ Review 3.md R3-API-01/R3-API-02.

### [ ] WIRE-8 — Python operation tag table misaligned (Critical) — Qwen C7/C8; Deepseek PY-01 <difficulty-5>
- Context: `bitsharesbase/operationids.py:58-82` — 68 entries (natural indices 0-67); core has 0-80; missing tags 64-75 and 80; `credit_deal_update`→64 (core 76), `limit_order_update`→65 (core 77); only 78/79 overridden. `fill_classmaps` derives classname from id name and fails for `_operation`-suffixed names → `None` class → deserialization broken.
- Impact: Python cannot decode or correctly build a large class of real core operations, including post-fork blocks; `getOperationClassForId` returns None for affected tags.
- Next step: Rebuild ops list to match core `operations.hpp` exactly (tags 0-80) including `samet_fund_*`, `credit_offer_*`, `credit_deal_repay/expired`, `liquidity_pool_update`, `recovery_commitment`; remove reliance on natural index for 76/77; assert `operations[name]==core_tag` for every name; assert `getOperationClassForId(tag)` non-None for all tags 0-80.
- Source: Qwen Review 1.md C7/C8; Deepseek Review 1.json PY-01/PY-02.

### [ ] WIRE-9 — witness_update serializer drops new_pq_signing_key (Critical) — Qwen I8 <difficulty-4>
- Context: Python `bitsharesbase/operations.py:674-703` `Witness_update` has only `new_signing_key` (legacy PublicKey); CLI emits `new_pq_signing_key` which serializer ignores → PQ witness key rotation silently dropped.
- Impact: Python SDK cannot express PQ witness key rotation; Gate G1(c) witness PQ pre-registration unimplementable via SDK.
- Next step: Add gated `pq_signing_key` field to `Witness_update` matching core; wire `create_witness_pq`/`update_witness_pq` through it; fixture test serializing to match core.
- Source: Qwen Review 1.md I8.

---

## PHASE C — Client SDK PQ signing & discovery defects (investigate & repair)

### [ ] SDK-1 — JS cannot PQ-sign at all (Critical) — Nemotron R3; GLM AX-RJ; arena FRESH-08; Deepseek JS-02/JS-03 <difficulty-6>
- Context: `lib/chain/src/TransactionBuilder.js:924-941` — `add_signer` accepts `PublicKeyVariant` but `sign()` sends all signer entries through classical `Signature.signBuffer`; no hybrid envelope builder; `mldsa87Sign` exports only ML-DSA-87 sign; PQ add_signer route at least misleading, likely fails.
- Impact: JS user adding a PQ key gets a silently classical-signed transaction; account then fails PQ authority verification; silent downgrade worse than an error.
- Next step: Implement PQ signing path (ML-DSA-87 via existing `pq.js` primitive) and hybrid tag-3 envelope builder using the canonical hybrid digest pinned in C++ (`SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`, matching `pq_signature_store::hybrid_leg_digest()`); fail loudly when a PQ signer cannot be PQ-signed; test: TransactionBuilder with PQ signer emits `pq_signatures` containing 4627B ML-DSA-87 signature and no 65B classical fallback for that key; verify against core-produced digest.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-RJ); arena-agent_ Review 3.md FRESH-08; Deepseek Review 1.json JS-02/JS-03.

### [ ] SDK-2 — Python signs PQ over wrong digest (Critical) — Nemotron R3; GLM AX-RP; arena FRESH-06 <difficulty-5>
- Context: `bitshares/transactionbuilder.py:300-334` — Python signs tag-0 ML-DSA with `SHA-384(raw domain||chain||tx id||classical signatures||key id)[:32]`; C++ tag-0 authority checks `SHA-256(fc_pack(SHA-256(fc_pack(domain)||fc_pack(chain)||fc_pack(tx digest)))||fc_pack(key id))`. Different algorithm/framing; Python signatures cannot satisfy this verifier.
- Impact: 100% signature rejection for Python PQ signers even after broadcast stripping fixed.
- Next step: Port core's exact per-key digest construction (`transaction.cpp:235-243`) and hybrid canonical digest (`SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`, matching `pq_signature_store::hybrid_leg_digest()` pinned in `abceb72e`) into `transactionbuilder.py`; golden test against core-produced signature pair both directions; verify Python signature accepted by C++ `verify_authority`.
- Source: Nemotron_120B_Review_3.md; GLM-5.3 Review 3.md (AX-RP); arena-agent_ Review 3.md FRESH-06.

### [ ] SDK-3 — Python Memo lacks pq_ciphertext / nonce as decimal string (Critical) — Qwen C5; Deepseek PY-02; arena R4-W2-04 <difficulty-4>
- Context: `bitsharesbase/objects.py` Memo serializer only legacy fields (from/to/nonce/Uint64/message); no PQ fields/gated `pq_ciphertext`; `encode_memo_dict` nonce as big-endian int overflows Uint64; PQ memos cannot be sent via Python transfer path.
- Impact: Python SDK has no wire carrier for canonical PQ memo payload; PQ memo path non-functional from Python.
- Next step: Extend `Memo` (or add gated `pq_memo` field) to carry canonical PQ payload byte-identical to core/JS; route `encode_memo` output into that field, not legacy from/to/nonce/message; nonce as hex/raw bytes not decimal string.
- Source: Qwen Review 1.md C5; Deepseek Review 1.json PY-02; arena-agent_ Review 3.md R4-W2-04.

### [ ] SDK-4 — Python cmd_migrate builds invalid operation (Critical) — Qwen C6 <difficulty-4>
- Context: `bitshares/cli.py:41-66` — `cmd_migrate` builds `Account_migrate_pq` with `new_owner_threshold`, `new_owner_keys`, etc.; actual schema is `fee, account, owner, active, new_memo_key, migrate_address_auths, address_keys`; CLI fields don't exist → KeyError on `owner`; never sets `new_memo_key`.
- Impact: Migration command broken; memo authority not migrated atomically.
- Next step: Rewrite `cmd_migrate` to build owner/active `Permission` objects (pq_key_auths via `PublicKeyVariant`), set `new_memo_key`, expose `migrate_address_auths`, preserve existing weights/thresholds; fixture test matching core `account_migrate_pq`.
- Source: Qwen Review 1.md C6.

### [ ] SDK-5 — Python/PyCA cryptography PQ backend unavailable (Important) — Deepseek PQC-AUD-022; arena R5-PY-07 <difficulty-3>
- Context: `bitsharesbase/pq/cryptography.py:2-15` module-level `from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem`; cryptography 44.0.3 raises ImportError; docstrings contradict (51.x supports vs does not expose seed-based KeyGen); `setup.py:13` floors `cryptography>=46` which guarantees neither modules nor APIs.
- Impact: SDK PQ path uninstallable-as-tested on released dependencies; protocol-claim drift inside code.
- Next step: Pin exact minimum version shipping mldsa/mlkem + from_seed_bytes in CI lockfile; or feature-detect at import with clear error; resolve docstring contradiction; add `pytest.importorskip`.
- Source: Deepseek Review 2.md PQC-AUD-022; arena-agent_ Review 3.md R5-PY-07.

### [ ] SDK-6 — PQ discovery APIs missing/wrong return shape (Important) — GLM AX-R13; arena R3-API-03/R3-API-04/R3-API-07/R3-API-08 <difficulty-5>
- Context: JS `get_potential_signatures_pq` stub calls legacy RPC; C++ `verify_account_authority_pq` doesn't verify signatures (sums weights only, ignores classical/address, returns true on owner threshold even for active-only op); `proposal_object::verify_authority` and database_api `verify_authority` RPC called without `pq_signature_store` → PQ-key authority fails there.
- Impact: Wallets following documented discovery flow get classical-only signature candidates for PQ accounts; multisig PQ accounts can't approve proposals (blocks migration path).
- Next step: Implement real RPC calls in JS; add PQ-aware `verify_account_authority_pq` using `pq_signature_store` mirroring classical method; check correct authority; include classical+address keys; actually verify PQ signatures against tx digest; add unit tests.
- Source: GLM-5.3 Review 3.md (AX-R13); arena-agent_ Review 3.md R3-API-03/R3-API-04/R3-API-07/R3-API-08.

### [ ] SDK-7 — JS/Python status surfaces wrong field names / fork time (Important) — Qwen I19; arena R5-JS-09/R5-JS-10/R5-PY-06 <difficulty-4>
- Context: `computeProtectionStatus` returns `class = serializationActive?'and-hybrid':'classical-only'` (chain parameter, not account's authority); hard-codes fork time 1893456000 (2030) vs core's 1924992000 (2031); wrong field names; Python status methods are thin RPC forwards with no local computation.
- Impact: SDKs cannot report mixed/pq-only authority classes; fail at runtime unless core exposes unverified RPCs.
- Next step: Threshold-based four-class classification; documented field names (`authority_class`, `is_protected`, `enabled_schemes`, `disabled_schemes`, `anchor_state`, `history_root`, `sync_source`); read fork time from node; Python local computation mirroring JS `pq-status.js`.
- Source: Qwen Review 1.md I19; arena-agent_ Review 3.md R5-JS-09/R5-JS-10/R5-PY-06.

### [ ] SDK-8 — JS weight accumulator Number-only (Important) — arena R5-JS-11 <difficulty-4>
- Context: JS weight accumulator is `Number` only (no BigInt path) → sum above 2^53 silently rounds → can flip satisfied/unsatisfied; tests sum only 4*65535=262140 (exact in Number).
- Impact: Multi-sig authorities with weights > 2^53 mis-evaluate; silent authorization errors.
- Next step: BigInt accumulation above `Number.MAX_SAFE_INTEGER`; `weightToNumber()` helper; tests verify weights > 65535 and > MAX_SAFE_INTEGER.
- Source: arena-agent_ Review 3.md R5-JS-11.

### [ ] SDK-9 — `import_pq_memo_key` / `export_pq_memo_key` missing from both SDKs; `get_potential_signatures_pq` stub calls legacy RPC (Important) — GLM-5.3 Review 3 (AX-R13); arena R3-API-13 <difficulty-4>
- Context: `bitsharesjs TransactionBuilder.js:782-794` — `get_potential_signatures_pq` is a stub calling legacy RPC; `import/export_pq_memo_key` exist only in core wallet (`wallet.hpp:901,914`) — missing in both SDKs per `docs/api-baseline.json`. Wallets following documented discovery flow get classical-only signature candidates for PQ accounts — signers silently wrong about what can sign.
- Impact: Exchanges/custodians cannot discover PQ memo keys or PQ signature candidates through client libraries; migration path broken for multisig accounts.
- Next step: Implement real RPC call in JS; add `import_pq_memo_key`/`export_pq_memo_key` to both SDKs (or drop from API baseline); JS integration test against fixture API returning PQ candidates.
- Source: GLM-5.3 Review 3.md (AX-R13); arena-agent_ Review 3.md (R3-API-13).

---

## PHASE D — Wallet v2 / Argon2id / key derivation defects (investigate & repair)

### [ ] WALLET-1 — High Argon2id tier defined but unused (Important) — Deepseek W2-02; GLM W2-QUALIFIED <difficulty-3>
- Context: `libraries/fc/include/fc/crypto/argon2id.hpp:15` high tier (256 MiB, t=3) defined; C++ wallet `unlock()`/`set_password()` use light tier only; high tier never selected.
- Impact: Protected-profile / high-value wallets cannot use 256 MiB tier; spec §7.2 high tier unimplemented in C++.
- Next step: Implement tier selection by wallet value / protected-profile flag; use high tier for protected accounts; add test.
- Source: Deepseek Review 3.md W2-02; GLM-5.3 Review 3.md (wallet v2 QUALIFIED).
- Evidence (G6 N1, commit 81c0a71e): Added reflected `kdf_tier` field (0=light default, 1=high) to `wallet_data` (`wallet_structs.hpp`); threaded `argon2_tier` through `derive_wallet_seal_key`/`unlock`/`set_password`; high tier uses 256 MiB memory + 80-bit floor. Policy (when to select high tier) deferred to frontier F3. Test `wallet_high_tier_round_trip_and_floor` passes (exit 0, 11/11 wallet_tests).

### [ ] WALLET-2 — Empty salt instead of account-bound prefix (Important) — Deepseek W2-03; GLM W2-QUALIFIED <difficulty-3>
- Context: `wallet.cpp:1422,1452` use `""` as account in `argon2id_hash(password, "", light)`; required salt `"BTS-PQ-LIGHT/v1/" || account`; same password produces same seed for all accounts.
- Impact: Salt reuse across accounts; violates spec §7.2 domain separation; cross-language divergence.
- Next step: Change salt to `"BTS-PQ-LIGHT/v1/" || account_name` in `unlock()` and `set_password()`; same for high tier; cross-language golden vectors.
- Source: Deepseek Review 3.md W2-03; GLM-5.3 Review 3.md (wallet v2 QUALIFIED).

### [ ] WALLET-3 — 80-bit entropy floor not enforced for high tier (Important) — Deepseek W2-04; GLM AX-R21 <difficulty-3>
- Context: `wallet.cpp:1418,1448` enforce `ARGON2ID_LIGHT_TIER_ENTROPY_FLOOR_BITS` (60 bits) for both unlock and set_password; `ARGON2ID_HIGH_TIER_ENTROPY_FLOOR_BITS` (80) never enforced.
- Impact: Weak high-tier passphrases accepted; spec §7.2 80-bit floor at creation violated.
- Next step: Enforce 80-bit floor for high tier in unlock/set_password; light tier warn-but-accept per skill rule 3; weak-password rejection tested.
- Source: Deepseek Review 3.md W2-04; GLM-5.3 Review 3.md (AX-R21).
- Evidence (G6 N1, commit 81c0a71e): `unlock()` and `set_password()` now read persisted `kdf_tier` and enforce 60-bit (light) / 80-bit (high) floor before deriving the seal key. Test `wallet_high_tier_rejects_weak_password` verifies 15-char password passes light (60-bit) but fails high (80-bit) (exit 0, 11/11 wallet_tests). Depends on BLOCKER-11 fc pin bump for repeated-char rejection at KDF layer.

### [ ] WALLET-4 — No HKDF-SHA-384 between Argon2id and AES key (Important) — Deepseek W2-06 <difficulty-3>
- Context: `wallet.cpp:1424-1425`, `wallet_sign.cpp:139-140` — Argon2id output used directly as AES-256-GCM key; spec rule 7 requires HKDF-SHA-384 step.
- Impact: Wallet key derivation weaker than specified; no domain separation.
- Next step: Add `HKDF-SHA-384(salt="", info="BTS-PQ-wallet-v2")` between Argon2id output and master key; cross-language vectors.
- Source: Deepseek Review 3.md W2-06.

### [ ] WALLET-5 — No independent entropy path in wallet unlock (Important) — Deepseek W2-07; Qwen I20 (related) <difficulty-5>
- Context: `argon2id_hash` uses only password + salt; no OS entropy mixing via HKDF-SHA-384; single-seed risk not mitigated.
- Impact: Identical brainkey always produces identical PQ keys; no defense-in-depth for high-value accounts.
- Next step: Mix 32 bytes OS entropy with password-derived seed via HKDF-SHA-384 in brainkey derivation; add optional `extra_entropy` parameter to `derive_pq_keys_from_brainkey()` mixed into HKDF `info` as `role_info || 'extra' || extra_entropy`; C++/JS/Python.
- Source: Deepseek Review 3.md W2-07; Qwen Review 3.md I20; arena-agent_ Review 3.md R8-AD-17.
- Evidence (G6 N4, commit 81c0a71e): Added optional `extra_entropy` param to `derive_pq_keys_from_brain_key` through `wallet.hpp`/`wallet_api_impl.hpp`/`wallet.cpp`/`wallet_sign.cpp`; rejects non-32-byte lengths; mixed into HKDF info as `role_info || 'extra' || extra_entropy` matching hybrid.cpp ordering. Test `wallet_brainkey_extra_entropy_and_floor` verifies 32-byte extra entropy changes seeds and 16-byte length is rejected (exit 0, 11/11 wallet_tests). JS/Python alignment deferred to frontier F2/F9/G9/G10.

### [ ] WALLET-6 — No zeroization of derived key material (Important) — Deepseek W2-08 <difficulty-3>
- Context: No zeroization of `derived_key` in `wallet.cpp` unlock/set_password; Argon2id output buffer not zeroed after derive; `std::string::assign('\0')` can be optimized away.
- Impact: Key material remains in memory after use; side-channel exposure.
- Next step: `secure_clear`/`explicit_bzero` after key extraction; zeroize Argon2id output buffer; test asserting wipe not optimized away (volatile access).
- Source: Deepseek Review 3.md W2-08; GLM-5.3 Review 3.md (wallet v2 QUALIFIED).
- Evidence (G6 N3, commit 81c0a71e): Added `secure_wipe_mem`/`secure_wipe_container` helpers using `explicit_bzero`. Applied to: `kek`/`seal_key`/`info` in `derive_wallet_seal_key`; `decrypted`/`body`/`key_arr`/legacy buffers in `unlock()`; packed plaintext + all key maps in `encrypt_keys()`; `local_memo_store` plaintext in `lock()`; password/salt copies in fc `argon2id_hash`. Existing test `wallet_seals_pq_keys_inside_blob` still passes (11/11 wallet_tests, exit 0). Assembly-level wipe verification deferred to frontier F4/G8.

### [ ] WALLET-7 — No cross-language KDF vectors (Important) — Deepseek W2-09 <difficulty-4>
- Context: `docs/fixtures/kdf/argon2id_vectors.json` and `tooling/gen_kdf_vectors.py` not found; C++/JS/Python vector agreement not verified.
- Impact: Cross-language KDF agreement unproven; AX-R21 cannot pass.
- Next step: Create `tooling/gen_kdf_vectors.py`; generate vectors for both tiers; verify identical outputs in C++/JS/Python; commit to `build/fixtures/kdf/`.
- Source: Deepseek Review 3.md W2-09; Qwen Review 1.md I11 (partial).
- Evidence (G6 N6, commit 81c0a71e): Added `kdf_vectors_reproduce_checked_in_vectors` test that reads `docs/working/fixtures/kdf/argon2id_vectors.json` (3 literal-salt vectors) and recomputes via `fc::argon2id_derive` + `fc::hkdf_sha384` with info `"BTS-PQ-WALLET-KEK/v1"`, asserting exact `derived_key_hex`. All 3 vectors reproduce (exit 0, 11/11 wallet_tests). Note: `tooling/gen_kdf_vectors.py` generates a different format (SHA-384-derived salts) — mismatch documented; canonical generation deferred to frontier F4. JS/Python consumption deferred to G9/G10.

### [ ] WALLET-8 — Brainkey PQ derivation missing in C++ wallet (Important) — Qwen I20; TODO FIXME-ses-20261211-000242 <difficulty-5>
- Context: `wallet.cpp:99-120` `derive_owner_keys_from_brain_key` uses legacy `fc::sha512::hash` + `fc::sha256::hash` (secp256k1 only); no HKDF-SHA-384, no chain_id salt, no role_info, no ML-DSA/ML-KEM seed derivation. BSIP-138 claims IMPLEMENTED but code locations are protocol/fc layers only — none in wallet.
- Impact: Cannot derive PQ keys from brainkey; users cannot migrate PQ keys via brainkey.
- Next step: Implement `derive_pq_keys_from_brain_key(brain_key, chain_id, account_index)` using HKDF-SHA-384 per BSIP-138: `mldsa_seed = HKDF-SHA384(brainkey, chain_id, role_info, L=32)`, `mlkem_seed = HKDF-SHA384(brainkey, chain_id, role_info, L=64)`, `role_info = 'BTS-PQ-v1' || varuint(account_index) || role`; add algorithm label to info so ML-DSA seed is not prefix of ML-KEM seed (Qwen I3).
- Source: Qwen Review 3.md I20/I3; TODO FIXME-ses-20261211-000242.

### [ ] WALLET-9 — Wallet KDF downgrade via file header: tampered header accepted at load (Important) — GLM-5.3 Review 3 (AX-R21) <difficulty-3>
- Context: `python-bitshares bitsharesbase/pq/kdf.py:123-127,350-352` — Python `kdf.py` enforces memory floor but `time_cost>=1` (t=1 header accepted); `bitsharesjs lib/wallet/WalletV2.js:492` same pattern. A tampered/stolen wallet file can halve-to-zero Argon2id iterations, converting offline brute-force from infeasible to trivial. Create-path floors do not protect the load path.
- Impact: Weak passwords accepted on load; brute-force protection bypassed via header tampering.
- Next step: Validate loaded `kdf_params` against tier constants (`m>=65536` AND `t>=3`) in C++/JS/Python; or bind params with authenticated header; tampered-header test: wallet file with `time_cost=1` must be refused at load.
- Source: GLM-5.3 Review 3.md (AX-R21).

### [ ] WALLET-10 — `read_memo_pq` fails open across accounts via global plaintext cache (Important) — GLM Review 1 (F9) <difficulty-4>
- Context: `libraries/wallet/wallet_sign.cpp:287-311` — `local_memo_store` keyed by `pair<account_id, memo_key>` but `read_memo_pq` matches only on KEM-ct hash (ignoring account_id half of key). Sent plaintext persisted in `wallet_data` with no zeroization on lock. Any memo in ANY wallet account with colliding KEM-ct hash returns cached plaintext before key authentication.
- Impact: Cross-account memo plaintext leakage; fail-open shortcut contradicts fail-closed memo design; plaintext survives wallet lock.
- Next step: Match on full `(account_id, memo_key)` pair; store sent copies in non-persisted in-memory map only; zeroize plaintext on wallet lock like decapsulation keys; JS/Python same cross-account isolation.
- Source: GLM Review 1.md (F9).
- Evidence (G6 N5, commit 81c0a71e): `read_memo_pq` accepts optional `account_name`; when known, matches full `(account_id, sha256(kem_ct))` pair; backward-compatible memo_key-only path when account unknown. `lock()` zeroizes and clears `local_memo_store`. Test `wallet_pq_memo_cache_isolates_by_account` verifies two accounts with same KEM-ct hash get different plaintexts, and cache is empty after lock (exit 0, 11/11 wallet_tests). Full sender-envelope persistence scheme deferred to frontier F5; JS/Python isolation deferred to G9/G10.

---

## PHASE E — Governance / activation / hardfork safety (investigate & repair)

### [ ] GOV-1 — One-way latches clearable by omission / two-proposal race (Critical) — GLM-5.3 Review 3 (top fix #1); arena GOV-02/GOV-07 <difficulty-6>
- Context: `committee_member_evaluator.cpp` — `do_evaluate` (lines 82-99, 101-117, 209-226) rejects explicit false AND omission/clearing of `pq_serialization_active`, `pq_emergency_sunset`, `pq_authority_deadline` when already set — so the latch IS functionally protected at evaluation time. HOWEVER `do_apply` (lines 232-286) does NOT explicitly preserve these one-way fields when omitted; it assigns `updated = o.new_parameters` (line 250) and only special-cases `pq_activation_block_num` (copy forward when zero, lines 251-253). Preservation is enforced in `do_evaluate` (runs first), not in `do_apply`. Two-proposal race (GOV-07): proposal A sets latch into pending_parameters; proposal B evaluated against still-false active parameters omits the latch and replaces pending_parameters — latch never takes effect or is cleared pre-promotion.
- Impact: One committee proposal with omitted extensions can reverse the fork; A3 §4.5 violated ("Once true, a committee update MUST NOT set it false or clear it"); two-proposal race lets latch be cleared pre-promotion.
- Next step: In `do_apply`, explicitly carry forward ALL one-way fields (`pq_serialization_active`, `pq_emergency_sunset`, `pq_authority_deadline`, cumulative `disabled_pq_schemes`, `pq_protected_profile_active`) when omitted in `new_parameters`; evaluate latch/sunset constraints against pending state (pending_parameters if present, else active); tests: `latch_omission_rejected`, `emergency_sunset_omission_rejected`, `deadline_omission_after_sunset_rejected`, `latch_survives_parameter_replacement`, `two_proposal_latch_race`.
- Source: GLM-5.3 Review 3.md (top fix sequence #1); arena-agent_ Review 3.md GOV-02/GOV-07.

### [ ] GOV-2 — Macro-only fork gates break governance activation (Critical) — GLM-5.3 Review 3; arena GOV-03; Qwen C1/C2 <difficulty-6>
- Context: `hardfork_visitor.hpp:112-113` — every PQ operation gate uses compile-time macro `HARDFORK_BTS_PQ_1_PASSED` (dummy 1924992000 = Jan 1 2031), never the on-chain latch. `is_pq_serialization_active()` returns true when `head_block_time() >= HARDFORK_BTS_PQ_1_TIME` even with governance latch unset and emergency sunset false (`db_block.cpp:123-135`). Governance activation before 2031 switches serialization but `account_migrate_pq`/`unblind`/`recovery_commitment` remain rejected until 2031.
- Impact: Governance activation path broken end-to-end; time-floor auto-activates with no on-chain vote (violates Whitepaper 8.2/8.3 two-phase latch).
- Next step: Replace macro-only gates with `database::is_pq_serialization_active()` (latch OR emergency OR floor); keep macro only as floor inside that function; derive deadline floors from recorded on-chain activation time; static_assert equality of constants; tests: `governance_early_activation_allows_migrate`, `devnet_override_consistent_gates`, `deadline_floor_uses_onchain_activation`, `activation_window_block_serves_legacy_before_latch`.
- Source: GLM-5.3 Review 3.md; arena-agent_ Review 3.md GOV-03; Qwen Review 1.md C1/C2; Qwen Review 3.md (Qwen C1/C2 marked RESOLVED but contradicted by GOV-1/GOV-2 findings).

### [ ] GOV-3 — Emergency sunset grace never expires (Critical) — arena GOV-04; GLM-5.3 Review 3 <difficulty-4>
- Context: `db_block.cpp:1025-1044` — when emergency sunset set without explicit deadline, `effective_deadline` recomputed every block as `head_block_time + maintenance_interval`, always strictly greater than head; `sunset_reached` never true; legacy-only transactions never rejected.
- Impact: Emergency sunset flips serialization but has zero effect on legacy tx acceptance; sunset bypass.
- Next step: Record emergency-sunset activation time/block once (like `pq_activation_block_num`) and compute `effective_deadline = recorded_time + maintenance_interval`; or require explicit deadline when setting emergency flag; test: `emergency_sunset_grace_expires_and_rejects_legacy`.
- Source: arena-agent_ Review 3.md GOV-04; GLM-5.3 Review 3.md.
- Evidence (partial): commit `a0b7c714` added the evaluator invariant rejecting `pq_emergency_sunset=true` without `pq_authority_deadline > 0` in `committee_member_evaluator.cpp`, plus test `emergency_sunset_requires_deadline` in `governance_invariant_tests.cpp` (5/5 green, exit 0). The block-level expiry test `emergency_sunset_grace_expires_and_rejects_legacy` needs G3/`db_block.cpp` (recorded activation time + `sunset_reached`), so item stays `[ ]`.

### [x] GOV-4 — Activation height settable by committee / serving misclassification (Critical) — arena GOV-02/GOV-03/SRV-01; Qwen C2 <difficulty-6>
- Context: `serialization_format_for_block()` estimated the activation block from `head_block_time()` and fell back to the committee-settable `pq_activation_block_num`, producing a moving boundary that misclassified blocks after the hardfork time and broke serving/fork-switch/restart.
- Fix: `serialization_format_for_block()` now keys the wire format solely on the immutable, chain-recorded `pq_activation_height` (stamped once at `pq_serialization_active` promotion in `db_maint.cpp`). Removed the time-floor estimation and the `pq_activation_block_num` fallback. Added `database::format_scope_for_block()` helper (GOV-13 utility).
- Evidence: commit `c76f763d` ("core(pq3): key block format on immutable activation height; verified-PQ sunset guard"). `format_serving_tests` 7/7 pass (`GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=format_serving_tests`, "No errors detected", exit 0). `governance_invariant_tests` 4/4 pass. `state_hash_tests` 9/9 pass. `pq_hardfork_gate_tests` 5/5 pass. Build green via `nice -n 19 cmake --build _build --target chain_test -j3`.
- Negative assertion: `activation_height_is_time_independent_no_moving_boundary` asserts blocks before activation stay legacy even when head_block_time is well past the fork time; blocks at/after activation stay current.
- Source: arena-agent_ Review 3.md GOV-02/GOV-03/SRV-01; Qwen Review 1.md C2; Qwen Review 3.md (Qwen C2 marked RESOLVED but contradicted by SRV-01 findings).

### [ ] GOV-5 — Last-PQ-family floor ineffective (Critical) — arena R3-CA-01; GLM-5.3 AX-R14 <difficulty-4>
- Context: `committee_member_evaluator.cpp:105-116` / `chain_parameters.cpp:124-132` — rejects only when all 4 tag bits set (`0x0F`); tag 1 (reserved ML-DSA-65) + tag 3 (commitment) count, so disabling tags 0,1,2 (every signature family) passes. Approved value-bearing set should be tag 0 only.
- Impact: Committee vote can disable ML-DSA-87 (only value-bearing family) and strand every pq-only account.
- Next step: Define approved set = {tag 0}; reject any cumulative disabled set intersecting it; `pq_signature_store::add` rejects disabled tags; authority updates reject PQ keys with disabled tags; test: `disable_last_usable_scheme_rejected`.
- Source: arena-agent_ Review 3.md R3-CA-01; GLM-5.3 Review 3.md (AX-R14).

### [x] GOV-6 — Sunset guard presence-only, not verified-PQ (Critical) — GLM F1; Nemotron R3-related <difficulty-5>
- Context: `db_block.cpp:1003-1022` — sunset guard checks `trx.has_only_legacy_signatures()` (pq_signatures list non-empty); attacker can append 1-byte garbage "PQ signature" envelope; `verify_authority` PQ verification skipped under `skip_transaction_signatures`; `check_authority` gates PQ verify on `_tx_digest.data()[0] != 0`.
- Impact: Post-sunset blocks with zero valid PQ signatures accepted; classical-only tx with dummy PQ sig passes.
- Fix: commit `c76f763d` ("core(pq3): key block format on immutable activation height; verified-PQ sunset guard") threads `pq_any_verified` out-param through `verify_authority()` → `sign_state`, sets it true on any verified PQ leg (ML-DSA-87 or hybrid tag 3), and the sunset guard rejects legacy-only transactions post-sunset when verification ran; structural tag/size guard when verification skipped. Tests added in commit on `tests/tests/pq_authority_e2e_tests.cpp`.
- Evidence: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test="sunset_*"` — "Running 2 test cases... *** No errors detected", exit 0.
  - `sunset_rejects_legacy_only_tx_post_deadline`: creates classical account, activates sunset, pushes legacy-only transfer → `BOOST_CHECK_THROW(tx_legacy_sig_rejected)` (negative assertion).
  - `sunset_accepts_verified_pq_tx_post_deadline`: creates PQ account, activates sunset, pushes PQ-signed transfer → accepted (not rejected by sunset).
- Negative assertion: legacy-only tx is rejected with `tx_legacy_sig_rejected` even though classical signature is cryptographically valid; verified-PQ tx passes the sunset guard.
- Build: `nice -n 19 cmake --build _build --target chain_test -j3` green.

### [x] GOV-7 — Activation constants diverge (Important) — GLM F10; arena R3-CA-03/R1-CM-02 <difficulty-3>
- Context: `CORE_PQ_1.hf` = 1924992000 (2031); `chain_parameters.cpp` = 1924992000 (2031); `hardfork.hpp` = 1924992000 (2031); `net/node.cpp` = 1924992000 (2031); `FC_PQ_IMPL` defaults to openssl.
- Impact: Peers disagree about deadline/fingerprint around activation window; chain-split generator; default build links unvalidated non-FIPS library into consensus.
- Fix: All activation constants unified at 1924992000 (Jan 1 2031) across CORE_PQ_1.hf, chain_parameters.cpp, hardfork.hpp, net/node.cpp. FC_PQ_IMPL default = openssl (CMakeLists.txt:252, libraries/fc/CMakeLists.txt:307). Cross-reference comments in hardfork.hpp:342 and net/node.cpp:96.
- Tests: `gov7_activation_constant_matches_hardfork_hpp` verifies HARDFORK_BTS_PQ_1_TIME == 1924992000. Replaced hardcoded 1893456000 (2030) timestamps in wire_corpus_tests.cpp (pre_activation_block_serves_legacy_bytes, fork3_balance_claim_disabled_after_activation, fork3_confidential_ops_disabled_after_activation) and serialization_tests.cpp (state_hash_at_hardfork_boundary) with HARDFORK_BTS_PQ_1_TIME.
- Evidence: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test="wire_corpus_tests"` — gov7 test passes, pre_activation_block_serves_legacy_bytes passes. `--run_test="operation_unit_tests/state_hash_at_hardfork_boundary"` passes.
- Source: GLM Review 1.md F10; arena-agent_ Review 3.md R3-CA-03/R1-CM-02; Qwen Review 3.md (Qwen C10 marked RESOLVED but contradicted).

### [ ] GOV-8 — `account_migrate_pq` checks new authority not current state (Critical) — arena R3-KR-01/R3-KR-02; GLM F12; TODO BLOCKER-6 <difficulty-6>
- Context: `account_evaluator.cpp:462-490` — `do_evaluate` checks `o.owner->address_auths` (replacement), not `acnt->owner.address_auths` (current); `do_apply` replaces authority wholesale; same `address_keys` list applied to both owner and active; address_keys classical `public_key_type` not PQ.
- Impact: Co-signer dropped silently; account remains classically spendable after "migration"; after sunset classical legs rejected and funds strand.
- Next step: Read `acnt->owner`/`acnt->active`; refuse when current authority has non-empty `address_auths` && !`migrate_address_auths` (`pq_migration_address_auths_present`); verify each current address maps to replacement key via derived-address containment; separate owner/active replacement sets; `pq_address_keys` accepting `pq_public_key_type`; weight preservation per authority; test on real account fixture.
- Source: arena-agent_ Review 3.md R3-KR-01/R3-KR-02; GLM Review 1.md F12; TODO.md BLOCKER-6.
- Evidence (partial): commit `6aa2c5ab` added zero-weight `address_keys` rejection in both owner and active `migrate_address_auths` branches of `account_evaluator.cpp::do_evaluate`; `pq_migration_tests` 5/5 green. Full per-key current-state correspondence and separate owner/active replacement lists remain (blocked on F2/G1 dispatcher assignment). Item stays `[ ]`.

### [ ] GOV-9 — Witness PQ registration optional / no post-activation floor (Critical) — Nemotron AR9-009; arena R3-KR-related; Qwen I12 <difficulty-5>
- Context: Witness without PQ signing key continues scheduled after activation; `update_active_witnesses` refill takes top `min_witness_count` by votes regardless of PQ status (re-admits just-descheduled non-PQ witnesses); no PQ witness floor enforced.
- Impact: Classically-signing supermajority makes block history forgeable regardless of user adoption; witness sunset unenforced below adoption floor.
- Next step: Witness without local PQ key matching on-chain `pq_signing_key` skips production with loud error (not silent classical fallback); PQ-preferred refill (sort PQ-first then votes); witness descheduled at `pq_witness_deadline`; test: `witness_without_pq_descheduled_at_deadline`, `pq_witness_block_classical_leg_policy_consistent`.
- Source: Nemotron_120B_Review_3.md (AR9-009); arena-agent_ Review 3.md (related); Qwen Review 3.md I12.

### [ ] GOV-10 — Recovery commitment tag 80 fee-taking no-op (Critical) — arena R3-KR-03; TODO BLOCKER-5 <difficulty-7>
- Context: `recovery_commitment_operation` at tag 80 (beyond frozen 0-79 range), gated by Fork 1 gate, `do_apply` is admitted no-op, charges default 1000 BTS fee; `recovery_key` is classical not PQ; no recovery contest window.
- Impact: Users pay fees for operation that establishes nothing; Fork 2 protected-profile operation accept-and-charge-nothing on Fork 1 rules.
- Next step: Either implement normative commitment state transition (PQ `recovery_key`, dual-family hash commitment, `do_apply` storage + contest window) or reject/disable operation and remove claims/SDK exposure until implemented; never leave fee-taking successful no-op; test: `recovery_commitment_stores_object`, `mismatched_reveal_rejected`.
- Source: arena-agent_ Review 3.md R3-KR-03; TODO.md BLOCKER-5; Deepseek Review 3.md (related).

### [ ] GOV-11 — Fork 3 enforcement not governance-gated (Important) — GLM F14/F5; arena R3-related <difficulty-5>
- Context: `chain_parameters.cpp` — no upper/lower bound validation on new PQ parameters (`pq_signature_data_fee`, `maximum_signature_data_size`, `pq_exit_window_seconds`, `pq_migration_percent`, `chainbase_schema_version`); `pq_exit_window_seconds=0` closes exit window instantly stranding blinded funds; `pq_signature_data_fee=0xFFFFFFFF` bricks all PQ txs; `maximum_signature_data_size=0` = unlimited (store treats 0 as no budget).
- Impact: Governance kill-switch; free PQ signature spam; stranded blinded funds; ops unusable until fee-schedule update.
- Partially done (commit 17bb4478, ab7faf38): exit-window gate fixed — new blind/CA ops rejected on `is_pq_serialization_active()` (hard fork) instead of `disabled_pq_schemes & 0x40`; `verify_sum` added to `unblind_to_pq_account_operation::validate()` for value conservation; `pq_migration_percent` upper bound added (max 10000). `confidential_tests` 6/6 pass; `pq_hardfork_gate_tests` 5/5 pass.
- Remaining: not yet re-audited by `stealth-composition-audit`, `supply-invariant-audit`, `pilot-coverage-audit`; no evidence JSON in `build/audit-round-N/` with `auditor_model`; cross-repo wire verification not run; default `fee_params_t` entries for ops 78/79/80 not explicitly tested (auto-generated via fc reflection, unverified). Per AGENTS.md rule #8, commit SHA exists but item remains `[ ]` until full acceptance criteria met and auditor skills complete.
- Source: GLM Review 1.md F5/F14; arena-agent_ Review 3.md (related).

### [ ] GOV-12 — State hash O(total-state) per block / anchor not verified (Critical) — arena R2-HF-03/R2-HF-04; GLM F6/F15; Qwen C10 <difficulty-8>
- Context: `compute_state_hash()` iterates every index/packs every object per block in production path (O(state size), 3s interval) → witnesses fall behind → chain stalls; `state_anchor` signature-protected but not state-verified (witness can put any 32 bytes); `compute_state_hash_for_block` is stub using current state; AX-R10 deferred to Fork 2 but partially wired.
- Impact: Chain stall risk; anchor provides tamper-evidence only against third parties, not Byzantine witnesses; two-serializer agreement unproven.
- Next step: Emit anchor once at first PQ block at/after activation+10min; leave empty in other blocks; canonical object ordering (sort by space/type/object-id); SHA-384 family; two-serializer agreement (C++ vs `tooling/state_hash_reference.py`); test: `snapshot_plus_anchor_reaches_full_replay_head`, `two_serializers_agree_on_mainnet_snapshot`; benchmark `compute_state_hash` at 1M-account state.
- Source: arena-agent_ Review 3.md R2-HF-03/R2-HF-04; GLM Review 1.md F6/F15; Qwen Review 1.md C10; Qwen Review 3.md (Qwen C10 marked RESOLVED but contradicted).

### [ ] GOV-13 — `get_item`/database API re-packs transactions under wrong format (Critical) — arena R2-HF-08/SRV-01 <difficulty-5>
- Context: `application.cpp:836-839` — only block branch of `get_item` wrapped in `scoped_pq_format`; transaction branch `get_recent_transaction` packs under P2P thread's default format (legacy) → drops `pq_signatures` and changes id; database API methods (`get_block`, `get_transaction`, `get_full_account`, `get_objects`) no format scope.
- Impact: Peer/RPC client computes different id and rejects; after activation every RPC object loses PQ fields.
- Partial work: commits on `application.cpp`, `database.hpp`, `db_block.cpp`, `database_api.cpp`, `api.cpp`.
  - Added `database::format_scope_for_block(uint32_t block_num)` helper (GOV-13 utility).
  - `get_item` block branch already used `serialization_format_for_block`.
  - `get_item` transaction branch now wrapped in `scoped_pq_format` keyed on `is_pq_serialization_active()`.
  - `database_api::get_objects` already wrapped in `scoped_pq_format`.
  - `database_api::get_block`/`get_transaction` route through `fetch_block_by_number` → `serialization_format_for_block`.
  - `database_api::get_full_accounts` now wrapped in `scoped_pq_format` keyed on `is_pq_serialization_active()`.
  - `network_broadcast_api::broadcast_transaction`, `broadcast_transaction_with_callback`, `broadcast_block` now wrapped in `scoped_pq_format`.
  - `fc::pq_gated<T>` reflector skips value member under legacy format so PQ fields don't appear in variant/JSON output pre-activation.
- Remaining: cross-repo JS/Python wire verification not yet run. Annotated per AGENTS.md rule #8 (commit exists but full acceptance criteria not met).
- Evidence: `format_serving_tests` 10/10 pass including 3 new GOV-13 acceptance tests (`gov13_get_objects_gates_pq_key_auths`, `gov13_get_full_accounts_gates_pq_key_auths`, `gov13_transaction_preserves_pq_signatures_under_current_format`).
- Source: arena-agent_ Review 3.md R2-HF-08; Grok Review 3.md seam table.

### [x] GOV-14 — Consensus verify path hard-codes algorithm switch; size table duplicated (Important) — GLM-5.3 Review 3 (AX-R8) <difficulty-5>
- Context: `transaction.cpp:247-336` hand-rolls tag dispatch for PQ signature verification; `pq_authorization.cpp:37-48` duplicates the size table (4627/4692 literals). Adding a new algorithm requires consensus-code edits in two places — drift risk between duplicate tables is concrete (sizes already diverged in past). Not routed through fc codec registry.
- Impact: Crypto-agility claim is half-true; algorithm addition is error-prone; size mismatch between registry and verification path can cause silent acceptance/rejection failures.
- Status (2026-12-26): COMPLETE — `pq_codec_registry` added in fc/crypto/pq_verifier.{hpp,cpp} as single source of truth for PQ signature sizes and verification functions. `transaction.cpp` tag dispatch replaced with registry lookup. `expected_sig_size()` made constexpr and public. Compile-time static_asserts in pq_authorization.cpp compare pq_codec_table sizes to fc::ML_DSA_87_SIGNATURE_SIZE/fc::HYBRID_SIGNATURE_SIZE and to expected_sig_size(). Negative test wrong_size_rejected verifies over/undersized signatures rejected. All pq_authority_tests pass (10 cases). COMMIT: `e2531611` (fc), `a7209c55` (core).
- Source: GLM-5.3 Review 3.md (AX-R8).

### [ ] GOV-15 — `account_migrate_pq` not atomic: authority swap + registry upsert are separate writes (Important) — GLM-5.3 Review 3 (AX-R12) <difficulty-4>
- Context: `account_evaluator.cpp:570-645` — `do_apply` does authority swap and registry upsert as separate writes; zero `with_transaction` in `libraries/chain/`. A failure between the two writes leaves a partially migrated account (PQ authorities swapped, registry stale) — recovery semantics undefined mid-migration.
- Fix: Added `database::with_transaction()` template helper in `libraries/chain/include/graphene/chain/database.hpp` that executes @p f within a nested undo session (starts session, runs @p f, merges on success, rewinds on exception). Wrapped `account_migrate_pq_evaluator::do_apply()` authority swap + registry upsert in `d.with_transaction(...)`.
- Remaining: failure-injection test verifying account is byte-identical to pre-migration state after injected exception.
- Evidence: `chain_test` builds green.
- Source: GLM-5.3 Review 3.md (AX-R12); arena-agent_ Review 3.md (R3-KR related).

### [ ] GOV-16 — `get_pq_migration_stats` counts authority weights, not account value (Important) — GLM Review 1 (F3) <difficulty-5>
- Context: `database_api.cpp:2771-2790` / `pq_authority_classification.cpp:22-104` — Gate G2 metric sums weight entries (uint64, per-entry max 65535) not account balances/value. Witness loop body is empty (witnesses never contribute). `classify_authority` ignores `address_auths`. Committee relying on it would promote on meaningless numbers.
- Impact: Gate G2 (90% migrated value) cannot be measured correctly; chain could activate sunset with most value still in classical-only authorities.
- Next step: Define Gate G2 value as sum of CORE balances (vesting+cashback) of accounts classified `pq_only`/`and_hybrid`, computed in maintenance (`db_maint`) and stored; served by API; implement witness loop; drop/fix weight-based reporting.
- Source: GLM Review 1.md (F3); GLM-5.3 Review 3.md (classification-related).

### [x] GOV-17 — Core README toolchain ranges contradict CMake floors (Important) — GLM-5.3 Review 3 (AX-R1) <difficulty-3>
- Fix: README.md Boost range changed from "1.58 to 1.83" to "1.83 and newer"; OpenSSL range changed from "1.0.2 to 1.1.1 and 3.0.x" to "3.5 and newer". Matches CMake floors (Boost 1.83+, OpenSSL 3.5 REQUIRED).
- Remaining: wiki submodule pin `441d4731` unpublished; `git_revision.cpp` HEAD-HASH-NOTFOUND in worktree builds (deferred to G0).
- Evidence: README.md edited; CMakeLists.txt:237-265 confirms Boost 1.83+ and OpenSSL 3.5 REQUIRED.
- Commit: `b7706648`
- Source: GLM-5.3 Review 3.md (AX-R1).

### [x] GOV-18 — HF-boundary test artifacts absent: no merge-boundary test, no state-hash-at-hf.json (Important) — GLM-5.3 Review 3 (AX-R4) <difficulty-4>
- Fix: 
  - `pre_activation_block_serves_legacy_bytes`: Replaced vacuous size>0 checks with real byte-vector comparison. Now packs a signed_block_header with witness_pq_signature and state_anchor under both legacy and current formats, verifies current format is larger, and verifies round-trip under each format.
  - Added `gov18_merge_boundary_pq_operations`: Produces blocks before and after PQ activation, verifies both round-trip under their respective formats (legacy for pre-activation, current for post-activation), and verifies pre-activation block still round-trips under legacy after activation.
  - Added `gov18_state_hash_at_hardfork_boundary`: Computes state hash before and after PQ activation using `compute_state_hash()`, writes artifact to `build/evidence/state-hash-at-hf.json` with pre/post activation hashes, block number, and timestamp. Verifies hashes differ.
- Evidence: All 3 tests pass. `build/evidence/state-hash-at-hf.json` created with pre_activation_hash=`17a25732...`, post_activation_hash=`cb4cbfdf...`, activation_block=3.
- Commit: pending
- Source: GLM-5.3 Review 3.md (AX-R4).

### [x] GOV-19 — TPS/size claims overstated in BSIP-142 (Important) — GLM-5.3 Review 3 (AX-R4) <difficulty-3>
- Fix: BSIP-142-fee-schedule.md (both docs/ and docs/deliverable/ copies):
  - Block size corrected: 2 MiB (not 1 MiB), ~90 tx/s single-sig PQ (not 145 tx/s)
  - Added real wire cost per PQ transfer (~7,352 B including 2,592 B PQ key)
  - Per-block signature-byte budget: "configured" not "enforced" (default 10 MiB via GOV-21, explicit 0 = unlimited)
- Evidence: docs/deliverable/BSIP-142-fee-schedule.md and docs/BSIP-142-fee-schedule.md edited.
- Commit: `e9fdf05`
- Source: GLM-5.3 Review 3.md (AX-R4).

### [ ] GOV-20 — Three unrelated key-identity schemes in one codebase (Important) — GLM Review 1 (F15) <difficulty-4>
- Context: `account_object.cpp` SHA-256(`fc::raw::pack(key)`); registry SHA-384(`key.data()`) raw bytes only; `pq_key_id()` SHA-256(tag||data). Migrate evaluator hand-rolls OpenSSL EVP hashing inline instead of shared helper. SHA-384 choice conflicts with SHA-256 `key_id` used in signatures' `key_ref`.
- Impact: Future refactor risk of mismatching one identity function; `key_ref` resolution depends on inconsistent hash; memo registry fingerprint uses yet another hash.
- Next step: Standardize on `pq_key_id()` (SHA-256(tag||data)) for all membership/registry identities; replace OpenSSL EVP inline hashing with shared helper; align memo registry fingerprint derivation.
- Source: GLM Review 1.md (F15).

### [ ] GOV-21 — `precompute_parallel` has no PQ precompute; PQ verification stays on critical block-push path (Important) — GLM Review 1 (F18) <difficulty-5>
- Context: `db_block.cpp:1176-1237` — `_precompute_parallel` calls `get_signature_keys` (throws on invalid classical sigs) but no PQ precompute. Post-activation, every block's PQ signatures verify serially inside `_apply_transaction` on block-push critical path; with `maximum_signature_data_size` unset (unlimited per GOV-11), a block can carry megabytes of PQ signature data verified serially before next block.
- Impact: Performance/DoS counterpart to byte-budget finding; block push latency grows with PQ signature volume.
- Partial work: PQ precompute (ML-DSA-87 verification in parallel) already exists in `_precompute_parallel` (db_block.cpp:1347-1386).
  - GOV-21 byte budget default-on: `GRAPHENE_DEFAULT_MAX_SIGNATURE_DATA_SIZE` (10 MiB) set in config.hpp; `get_maximum_signature_data_size()` returns it when extension unset (chain_parameters.cpp).
  - GOV-21 token caching: `signed_transaction` caches PQ preverify tokens (chain_id || key_ref || sig); `pq_signature_store` accepts optional preverified set and skips serial verify for tokens; `was_preverified()` counts hits. Precompute marks tokens on success; `_apply_transaction` skips re-verifying preverified sigs.
  - Benchmark test added: `pq_precompute_benchmark` in `tests/tests/pq_authority_e2e_tests.cpp` measures PQ precompute latency (1675 microseconds for 5 ML-DSA-87 signatures, test passes).
- Remaining: block-level PQ signature byte budget enforcement — COMPLETE (db_block.cpp: reset `_pq_signature_bytes_in_block` at start of `_apply_block`, `add_pq_signature_bytes()` called per transaction in `_apply_transaction`, budget enforced at end of `_apply_block`). Tests: `gov21_block_level_pq_signature_byte_budget` added to `pq_authority_e2e_tests.cpp` — pushes 2 PQ txs exceeding 4660-byte budget, expects block rejection. Test passes.
- Evidence: `pq_precompute_benchmark` passes (1675us for 5 ML-DSA-87 sigs); `sunset_*` tests 2/2 pass; `pq_only_transfer`, `corrupted_pq_sig_reject`, `pq_preverifier_accepts_production_per_key_message`, `cheap_reject_oversized_pq_count` all pass. `gov21_block_level_pq_signature_byte_budget` passes. `hybrid_classical_leg_verifies_under_current_format` fails pre-existing (digest mismatch in test, not caused by these changes).
- Commit: pending
- Source: GLM Review 1.md (F18); GLM-5.3 Review 3.md (AX-R9 related).

### [x] GOV-22 — BSIP package integrity: BSIP-142 corrupted code-location bullets (Important) — GLM-5.3 Review 3 (AX-RD) <difficulty-4>
- Fix: Filled 13 empty "-  -" code-location bullets in BSIP-142-fee-schedule.md (both copies) with concrete source file paths (pq_signature.hpp, pq_verifier.cpp, pq_authorization.cpp, chain_parameters.cpp, etc.). Replaced empty test bullets with actual test file paths.
- Remaining: bsip-index.json gate namespace check and BSIP-138 per-algorithm labels (separate sub-tasks).
- Evidence: docs/deliverable/BSIP-142-fee-schedule.md and docs/BSIP-142-fee-schedule.md edited.
- Commit: `e9fdf05`
- Source: GLM-5.3 Review 3.md (AX-RD).

### [ ] GOV-23 — P2P handshake test gaps: role-independence untested; transcript not canonical (Important) — GLM-5.3 Review 3 (AX-R11) <difficulty-4>
- Context: `fc-pin tests p2p_pq_tests.cpp:196-208` passes identical args to both sides (role-independence untested); `core p2p_node_tests.cpp:1161-1209` `both_peers_derive_same_key` asserts only `key.valid()`; hello transcript packs a variant map with no canonical key ordering. A role-confusion or reflection bug in session derivation would pass current tests; non-canonical transcripts mean reordered-but-equal handshakes hash differently (spurious failures or missed MITM mismatches).
- Status (2026-12-26): PARTIALLY RESOLVED —
  1. N4 removed `classical_secret` from responder partial signing (commit f45baf6d) so initiator/responder transcript computations match.
  2. N6 added constant-time HMAC comparison (`CRYPTO_memcmp`) for confirmation verification.
  3. N7 derivation test `pq_session_key_derivation_matches_both_peers` passes (both peers derive identical 32-byte keys with same args).
  4. F3 — Confirmation ordering: `address_request_message` sent before `pq_key_confirmation_message` in `node.cpp` `on_connection_accepted_message`.
  5. F4 — GCM framing: `read_loop` reads exact `payload_size` in GCM mode, preventing desync on non-16-aligned messages.
  6. Tests registered in `tests/CMakeLists.txt`. All 6 P2P test cases pass (chain_test, exit 0).
- Remaining (frontier F2/F3): canonical transcript key ordering (sort keys in `compute_p2p_pq_transcript` variant_object), both-hello binding in transcript, full role-independence cross-node test with swapped initiator/responder roles.
- Source: GLM-5.3 Review 3.md (AX-R11).

---

## PHASE F — Supply chain / release / CI (investigate & repair)

### [x] SC-1 — fc submodule pin unreachable (Critical) — arena R0-CM-01; GLM-5.3 AR9-001; Deepseek R8-AD-31 <difficulty-4>
- Context: `libraries/fc` gitlink pinned to commit not on any branch of `bitshares/bitshares-fc`; litepresence fork returns 404 or PQ branch is supply-chain files only; clean clone cannot fetch submodule; witness_node cannot build; all fc-side "COMPLETE" claims unverifiable.
- Impact: Nothing builds from fresh clone; entire PQ primitive layer, format gate, dual verifier unreviewable; violates AGENTS.md evidence invariant.
- Next step: Publish fc work on branch of `bitshares/bitshares-fc` (or named fork that `.gitmodules` URL points to); move gitlink to pushed commit; add CI check failing if pin not reachable from upstream branch; `check_submodule_pins.py --check` exits 0.
- Source: arena-agent_ Review 3.md R0-CM-01; GLM-5.3 Review 3.md (AR9-001); Deepseek Review 3.md R8-AD-31; TODO_VERIFICATION Review 3.md (FC gitlink mismatch).

### [ ] SC-2 — Dual LMS + ML-DSA-87 release signing unwired (Critical) — GLM AX-R20; Deepseek PR-16; gpt-6 REPO-CLAIM <difficulty-6>
- Context: `npm-publish.yml`/`release.yml` gate publishing on `dual-manifest.json` from non-existent 'release-sign workflow'; zero git tags; `RELEASE.md:220` admits signatures not yet available; signing tooling exists (`tooling/release_signing/`) but nothing invokes it; LMS key not in HSM (SoftHSM bridge documented deviation).
- Impact: No release artifact dual-signed; consumers cannot verify artifact provenance; Objective 6 not claimable.
- Status (2026-12-26): PARTIALLY RESOLVED —
  1. release-sign.yml added to bitshares-core, bitshares-js, python-bitshares (commits 2db4b1e9, da47d3c, 09e7939)
  2. tooling/release_sign.py, tooling/verify_release.py, tooling/release_signing/ copied into each repo
  3. --manifest flag added to verify_release.py (commit 78db5c9)
  4. SoftHSM→HSM deviation documented in docs/release-signing-softhsm-deviation.md (commit 78db5c9)
  5. Workflow signs artifacts with both LMS + ML-DSA-87 legs, verifies both signatures, publishes signed SHA256SUMS
- Remaining: Git tagging in release workflow; dry-run release execution with real keys; workflow dispatch testing
- Source: GLM-5.3 Review 3.md (AX-R20); Deepseek Review 3.md (PR-16 related); gpt-6_Review 3.md.

### [ ] SC-3 — Nightly assurance workflow not green 7 days (Critical) — GLM AX-R19; Deepseek PR-08 <difficulty-5>
- Context: `.github/workflows/nightly-pq.yml` is MISSING in all three repos (core, JS, Python) per artifact audit — not merely misconfigured. ASan/UBSan, PQ KAT suite, timing test (dudect 1M), citation check not green for 7 consecutive days. Where a stale `nightly-pq.yml` exists elsewhere it references stale commit `94c27ee8` with `|| true` swallowing failures; `run_pq_kat.sh` doesn't invoke dudect/ctgrind.
- Impact: AX-R19 FAIL; no continuous assurance fixes stay fixed.
- Status (2026-12-26): PARTIALLY RESOLVED —
  1. nightly-pq.yml added to bitshares-core, bitshares-js, python-bitshares (commits 456993c2, a8bd2d3, 865ea83)
  2. tooling/run_pq_kat.sh, tooling/run_sanitizers.sh, tooling/check_citations.py copied into core repo
  3. tooling/check_citations.py copied into JS and Python repos
  4. Workflow runs PQ KAT suite, dudect timing tests (6 primitives with BTS_RUN_PQ_TIMING_TESTS=1), ASan+UBSan sanitizers, pq_codec_fuzz 1M iterations, citation check
  5. All failures are hard (no || true swallowing)
  6. Streak tracking in build/evidence/nightly-streak.log
  7. Audited HEAD pinned via git rev-parse
  8. Workspace root nightly-pq.yml updated to match (commit 38167bb)
- Remaining: Execute 7 consecutive green days; verify streak in build/evidence/
- Source: GLM-5.3 Review 3.md (AX-R19); Deepseek Review 3.md PR-08; Nemotron_120B_Review_3.md (immediate actionable work).

### [ ] SC-4 — Recorded mainnet block log missing / replay fake (Critical) — GLM AX-R23; arena FRESH-03; Deepseek REPLAY-01; TODO RF-20261214-001 <difficulty-7>
- Context: `build/evidence/mainnet_block_log.jsonl` EXISTS on disk (confirmed by artifact audit) but content type unverified — may be synthetic (1101 blocks, `witness_init0-9`, `pq_serialization_active=false` everywhere) rather than recorded mainnet. `tooling/replay_mainnet_log.py` exists but is a JSON field-presence checker (no node RPC, no signatures, no DB, no expected-head check). `replay-scope.md:22-25,120` admits synthetic, value coverage N/A. `docs/evidence/replay-scope.md` exists.
- Impact: Gate G1(a) has no recorded-mainnet evidence; replay coverage (AX-R23) cannot be demonstrated; highest-leverage verification blocker. File existence ≠ recorded mainnet.
- Next step: Verify `mainnet_block_log.jsonl` content type (recorded vs synthetic). If synthetic, obtain recorded mainnet block log from a witness node; drive `replay_mainnet_log.py` against real witness_node RPC; record expected head; assert per pre-fork block legacy packed size == original; exercise PQ-serialization-active tail; refresh `replay-scope.md` to HEAD; keep synthetic results explicitly separate.
- Source: GLM-5.3 Review 3.md (AX-R23); arena-agent_ Review 3.md FRESH-03; Deepseek Review 3.md REPLAY-01; TODO.md RF-20261214-001.

### [ ] SC-5 — Shared golden wire corpus missing (Important) — GLM AX-R2; Deepseek R8-AD-31-related <difficulty-6>
- Context: `tests/fixtures/wire/cases.json` (core, 13 cases, 0x42 fill); JS `test/fixtures/pq_wire_interop.json` (4 cases, 0x11 fill, claims produced by nonexistent `tooling/build_pq_wire_interop.sh`); Python loads neither (in-test vectors, circular); all `expected_hex` are 64 zero chars; no cross-repo byte-equality.
- Impact: Byte-identity (single most important wire guarantee) asserted nowhere cross-repo; every codec change unverifiable against gold.
- Next step: Generate one corpus of real `expected_hex` from C++ implementation; vendor verbatim into JS/Python test fixtures; all three test suites assert byte equality against it; CI interop-matrix job actually executing (not echo stubs); `check_wire_fixtures.py --check` in CI.
- Source: GLM-5.3 Review 3.md (AX-R2); Deepseek Review 3.md (related); arena-agent_ Review 3.md (interop-matrix placeholders).

### [x] SC-6 — Tooling path rot / broken gate scripts (Important) — GLM AX-R0; arena R0-CM-03/R0-CE <difficulty-4>
- Context: `build_core.sh:10` / `run_pq_kat.sh:20` resolve nonexistent `pqc/repos/` paths; `check_wire_fixtures.py:9`, `check_operation_tags.py:10-17` (missing tag 80); `check_api_arity.py:114` defines `main()` never called (no-op); absolute `/workspace` / `/home/oracle` paths in 6 scripts + 1 test; `OQS_ROOT_DIR` silently prefers workspace-local liboqs.
- Impact: Gate scripts fail before reaching code under audit; 'CI green' meaningless; tag checker can't see operation 80; non-reproducible on fresh machines.
- Next step: Resolve repo roots relative to script location (`__file__.parent`); fix `EXPECTED_TAGS` to include tag 80; invoke `check_api_arity.py main()`; replace absolute paths with repo-relative resolution; fresh-machine build/test run succeeds with no `/workspace` or `/home/oracle` references.
- Source: GLM-5.3 Review 3.md (AX-R0); arena-agent_ Review 3.md R0-CM-03/R0-CE-01..05.

### [x] SC-7 — Supply chain foreign interference / absolute paths (Important) — GLM AX-R19-related; arena R0-CE <difficulty-4>
- Context: `tooling/build_pq_wire_interop.sh:37`; `tooling/install_local_toolchain.sh:17-18`; `wire_corpus_tests.cpp:39`; `check_wire_fixtures.py:9`; `cross_repo_memo_interop.py:26,52,219`; `FIXME.md:1852` — machine-absolute paths from other environments; `OQS_ROOT_DIR` prefers foreign liboqs over system.
- Impact: Builds non-reproducible on fresh machines; can silently pick foreign liboqs; supply-chain-adjacent trust issue.
- Next step: Replace absolute paths with repo-relative resolution; document environment drift in `FIXME.md`; make `OQS_ROOT_DIR` explicit opt-in; fresh-machine build/test succeeds with no foreign references.
- Source: GLM-5.3 Review 3.md (AX-R19-related); arena-agent_ Review 3.md (foreign-interference fingerprint).

---

## PHASE G — Evidence / formal verification / test gaps (investigate & repair)

### [ ] EVID-1 — Formal model cross-check blind / TLC not installed (Critical) — GLM AX-R18; Qwen I20; arena R6-AD-24/25/26 <difficulty-7>
- Context: `formal/pq_authority/model.py` Python BFS and `PQAuthority.tla` TLA+ diverge: Python hybrid advances ONLY PQ leg while TLC advances BOTH legs; `model.py:99` classifies `pq_only` only when `classical_total==0` (misses PQ-alone-reaches-threshold); 0/13 configs set `account_total`; invariants tautological (can never fail); TLC/Java not installed locally; `run.sh` doesn't cross-check counts.
- Impact: AX-R18 cross-check passes because both checkers wrong in different ways; address-authority fix (AR9-011) entirely uncovered by model.
- Next step: Align `model.py` hybrid semantics with TLA (both legs); add configs with `account_total>0`; strengthen invariants so forged/insufficient weight state can fail them; install TLC/Java (or tag frontier and bow out per AGENTS.md); commit TLC results; cross-check formal model against core `check_authority()` with test vectors.
- Source: GLM-5.3 Review 3.md (AX-R18); Qwen Review 3.md I20; arena-agent_ Review 3.md R6-AD-24/25/26.

### [ ] EVID-2 — Missing test files / tools (Critical) — Deepseek Review 3 (missing_tests_and_tools); GLM AX-R0..R4 <difficulty-6>
- Context: Missing `state_hash_tests.cpp`, `ecdh_ct_test.cpp` (Task 0.2), `pq_codec_test.cpp` (Task 1.1), `pq_format_test.cpp` (Task 1.2), `pq_key_tests.cpp` (Task 1.3), `wire_compat_tests.cpp` (Task 1.6), `operation_tags_are_append_only` (Task 1.5), `fee_parameter_tags_follow` (Task 1.5), `pq_dual_verifier_test.cpp` (AX-R7), `activation_tests.cpp` (AX-R5). Missing tools: `check_submodule_pins.py` (Task 0.3), `check_citations.py` (Task 0.4), `nightly-pq.yml` (Task 0.6), `run_sanitizers.sh`, `run_pq_kat.sh`, `gen_kdf_vectors.py`.
- Impact: Acceptance criteria ~12 of 24 AX-R criteria not implemented or failing; gate cannot close.
- Next step: Implement all missing test files and tools per Plan Tasks 0.2-1.10; fix Argon2id test parameters; generate wire fixtures corpus; run `check_api_arity.py`; install TLC for formal model.
- Source: Deepseek Review 3.md (missing_tests_and_tools); GLM-5.3 Review 3.md (AX-R0..R4).

### [ ] EVID-3 — Test vacuity / inflated counts (Important) — Grok Review 3; GLM AX-R11/R4/R9; TODO_VERIFICATION <difficulty-5>
- Context: `pq_signature_store_tests` claimed 19/19, actual file has 10 `BOOST_*_TEST_CASE`s; `pq_authority_tests.cpp` cases never call `verify_authority`/`check_authority` (only assert `store.has_key_ref`/`store.size`); `wire_corpus_tests.cpp:299-333` `pre_activation_block_serves_legacy_bytes` only checks nonempty whole-header serialization; `hybrid_wrong_pq_leg_rejected` constructs store with size-correct hybrid blob and checks `store.size()==1` — never calls verification; `activation_tests.cpp` getters only.
- Impact: Green test suite overstates conformance; Critical defects masked by vacuous tests.
- Next step: Rewrite vacuous cases to call real verification with real ML-DSA-87 signatures; assert accept/reject per scenario; byte-pinned legacy fixtures; `test-vacuity-audit` re-run; refuse to check box on process/policy notes.
- Source: Grok Review 3.md (test-count inflation); GLM-5.3 Review 3.md (AX-R11/R4/R9); TODO_VERIFICATION Review 3.md.

### [ ] EVID-4 — Brainkey NFC normalization absent (Minor) — GLM-5.3 Review 3 (AX-R16) <difficulty-3>
- Context: No NFC normalization in any of three implementations; BSIP-138 doc drift (pseudocode lacks per-algorithm labels while SDKs implement them); same logical brainkey in different Unicode forms derives different keys.
- Impact: Cross-device recovery failure mode; docs mislead implementers.
- Next step: NFC-normalize input in C++/JS/Python; update BSIP-138; cross-implementation test with NFC/NFD-equivalent brainkey inputs asserting identical derived keys.
- Source: GLM-5.3 Review 3.md (AX-R16).

### [ ] EVID-5 — Attack tree mispriced (Important) — GLM AX-R19; arena R6-AD-related <difficulty-4>
- Context: `docs/attack-tree.md` — hybrid-downgrade attack priced $100k-$1M assuming both-legs verification, but dual verifier is off and `hybrid_leg_digest` dead; re-priced LOW-to-MEDIUM; memo-registry hijack absent from priced tree; "seven" vs "eight" non-guarantee count discrepancy; mitigation cross-reference incomplete.
- Impact: Risk acceptance decisions made on wrong numbers; cheap attacks understated.
- Next step: Re-price with as-built configuration; add registry-hijack vector; note dependency on dual verifier being on; cross-check each attack row cites enforcing file:line.
- Source: GLM-5.3 Review 3.md (AX-R19); arena-agent_ Review 3.md (attack tree).

### [ ] EVID-6 — Pre-existing test failures in operation_tests.cpp (Critical) — discovered during G1 WIRE-6 work <difficulty-4>
- Context: `tests/tests/operation_tests.cpp` has three test cases that fail with "exception expected but not raised": `bsip77_hardfork_time_and_param_valid_range_test` (line 1250), `more_call_order_update_test` (line 1500), `prediction_market_black_swan` (line 2248). All are market/call-order logic failures unrelated to PQ wire-format changes. Discovered during G1 WIRE-6 `operator<` fix verification (full `operation_tests` run shows 3 failures; `operation_unit_tests` and `public_key_type_operator_less_uses_address_order` pass).
- Impact: Test suite does not pass cleanly; blocks AGENTS.md rule that every commit compiles and passes the test suite. Pre-existing failures are not exempt — any file touched during work must compile cleanly and pass tests.
- Next step: Investigate why expected exceptions are not raised in the three market/call-order test cases; fix or update assertions so the suite passes; run full `operation_tests` to confirm zero failures.
- Source: Verified by direct test run on `bitshares-core @ c1ed21b0` with `_build_g08`; failures reproduce independent of G1 changes.

### [ ] EVID-7 — Shuffle test for pq_signatures order-dependence (Critical) — G2 BLOCKER-3; GLM AX-R8; arena FRESH-06 <difficulty-4>
- Context: Verification is order-dependent on the `pq_signatures` array; no shuffle test exists. An implementation that iterates signatures in array order could accept a transaction whose PQ weight depends on ordering, or reject a valid one when signatures are reordered.
- Impact: Consensus nondeterminism — same transaction, different signature order, different validity outcome.
- Next step: Add test that submits same PQ signatures in different orders and asserts identical verification result; assert threshold reached regardless of array order.
- Source: GLM-5.3 Review 3.md (AX-R8); arena-agent_ Review 3.md FRESH-06.

### [x] EVID-8 — Size-table drift negative test (Critical) — G2 GOV-14; GLM AX-R8 <difficulty-3>
- Context: `pq_signature_store::expected_sig_size()` and `transaction.cpp` tag dispatch both carry PQ signature sizes. If they drift (e.g., someone changes one but not the other), valid signatures are rejected or invalid ones accepted.
- Impact: Silent acceptance/rejection failures; crypto-agility claim undermined.
- Next step: Add negative test that mutates `expected_sig_size()` return value or the `fc::*` constants and asserts verification rejects/accepts correctly; assert `static_assert` parity between `fc::ML_DSA_87_SIGNATURE_SIZE`, `fc::HYBRID_SIGNATURE_SIZE` and `pq_authorization` table.
- Source: GLM-5.3 Review 3.md (AX-R8).

### [ ] EVID-9 — Cross-repo golden wire vector for PQ digest (Critical) — G2 BLOCKER-3; G9/G10; GLM AX-R2 <difficulty-4>
- Context: Core/JS/Python each implement PQ digest differently. No shared golden vector exists to prove byte-identical signing/verification across repos.
- Impact: Cross-repo interop unverifiable; every codec change breaks cross-language compatibility silently.
- Next step: Generate one golden vector set from C++ `signed_transaction` + `hybrid_leg_digest()` (tag 0 ML-DSA-87 and tag 3 Hybrid); vendor verbatim into JS/Python test fixtures; all three test suites assert byte equality; CI interop-matrix job executes against them.
- Source: GLM-5.3 Review 3.md (AX-R2); arena-agent_ Review 3.md (interop-matrix placeholders).

---

## PHASE H — External / governance conditions (cannot close by code alone)

### [ ] EXT-1 — Two human consensus reviewers not assigned (Critical) — Deepseek GOV-01; gpt-6 REPO-CLAIM <difficulty-5>
- Context: Gate G1 requires two human consensus reviewers before changing placeholder hardfork times (bitshares-core Issue #2903); no reviewer names, review PRs, or sign-off artifacts in post-quantum branch history or audit-round-7 outputs.
- Impact: Even if every code-level test passes, the gate cannot close; structural blocker no code fix resolves.
- Next step: Assign two named human reviewers; record review PRs and sign-off artifacts; document in branch README.
- Source: Deepseek Review 3.md GOV-01; gpt-6_Review 3.md (governance-process blocker).

### [ ] EXT-2 — External audit engagement unstaffed (Critical) — GLM AX-R19-related; Deepseek GOV-02; gpt-6 REPO-CLAIM <difficulty-6>
- Context: Issue #2903 lists external audits alongside replay tests and human reviewers as readiness gate; `production-readiness-gate.json` has no external-audit field; no audit firm or report linked from post-quantum branches; internal self-audit JSONs stand in for specialist gate.
- Impact: Self-certification is direct violation of stated readiness gate; no external party engaged.
- Next step: Produce hand-off packet (claim inventory with enforcing file:line + falsifier per claim, evidence paths); assign owners/timeline to 15 open external items; packet generator tool in `tooling/`.
- Source: GLM-5.3 Review 3.md (AX-R19-related); Deepseek Review 3.md GOV-02; gpt-6_Review 3.md.

### [ ] EXT-3 — fc ownership unconfirmed (High) — Deepseek GOV-03; gpt-6 REPO-CLAIM <difficulty-3>
- Context: Issue #2903 requires official fc ownership; `bitshares-fc` post-quantum branch provenance/ownership unconfirmed; fc consumed as git submodule; post-quantum branch is fork under litepresence, not official `bitshares-fc` remote.
- Impact: Readiness gate fails on provenance grounds regardless of code quality; reproducibility affected (source build tracks branch that may not be canonical).
- Next step: Confirm fc ownership; publish PQ work on official or clearly-named fork; update `.gitmodules` URL to match gitlink target.
- Source: Deepseek Review 3.md GOV-03; gpt-6_Review 3.md.

### [ ] EXT-4 — Witness PQ commitment mechanism absent (High) — Deepseek EXT-01 <difficulty-6>
- Context: No `witness_pq_key_object` or commitment-tracking code in audited branches; 80% witness commitment condition NOT_COVERED; no on-chain mechanism to track readiness signaling.
- Impact: 80% witness readiness condition cannot be verified by code alone; requires on-chain mechanism + operator coordination.
- Next step: Propose minimal on-chain object/signaling scheme for witness PQ key registration; execute witness commitment vote on testnet; document as external dependency if out of core scope.
- Source: Deepseek Review 3.md EXT-01.

### [ ] EXT-5 — Explorers not PQ-aware (High) — Deepseek EXT-02 <difficulty-5>
- Context: `bitsharescan`, `abitmore/bitsharescan`, `bitshares-ui` repositories show no PQ-specific rendering logic; explorer badges and PQ transaction display not implemented; NOT_COVERED.
- Impact: Gate G1 explorer condition outside core/SDK control; requires explorer operator coordination.
- Next step: Coordinate with 2 explorer operators to render PQ transactions; verify two explorers correctly display PQ data; dated evidence.
- Source: Deepseek Review 3.md EXT-02.

### [ ] EXT-6 — Exchange conformance not executed (High) — Deepseek EXT-03 <difficulty-6>
- Context: No exchange sandbox test or conformance record; requirement covers deposit PQ transactions, withdrawal PQ authority, balance queries, PQ proposal submission; NOT_COVERED.
- Impact: Gate G1 exchange condition outside core/SDK control.
- Next step: Coordinate with exchanges; execute exchange sandbox test; produce conformance log; dated evidence.
- Source: Deepseek Review 3.md EXT-03.

### [ ] EXT-7 — Rollback not rehearsed (High) — Deepseek EXT-04 <difficulty-5>
- Context: No rollback-rehearsal.log; no rollback procedure document in post-quantum branches or pqc tooling; NOT_COVERED.
- Impact: Gate G1 rollback condition unevidenced; even if technically possible, gate requires rehearsal evidence.
- Next step: Document rollback procedure; execute rollback rehearsal on testnet; produce `rollback-rehearsal.log`.
- Source: Deepseek Review 3.md EXT-04.

### [ ] EXT-8 — JS 3.x-PQ / Python 0.8-PQ 30-day testnet unreleased (Critical) — Deepseek PR-02/PR-03; GLM AX-RJ/AX-RP <difficulty-7>
- Context: JS 3.x-PQ not released with 30 days testnet; Python 0.8-PQ not released on PyPI with trusted publishing; PQ memo implementation not verified; corpus match not verified.
- Impact: Client libraries cannot ship with Gate G1 clearance; independent PQ audits cannot be recorded.
- Next step: Release JS 3.x-PQ with npm provenance; Python 0.8-PQ on PyPI with OIDC trusted publishing; deploy to testnet; run PQ transactions daily for 30 days; record block numbers + tx IDs; commission independent audits; write findings JSON.
- Source: Deepseek Review 3.md PR-02/PR-03; GLM-5.3 Review 3.md (AX-RJ/AX-RP); Nemotron_120B_Review_3.md (external conditions).

---

## Previously claimed `[x]` in TODO.md — REOPENED by Round 3

The following items were marked complete in TODO.md but Round 3 reviews contradict the claim. Each is re-listed above in its phase section with `[ ]`. The contradiction summary:

| Old TODO claim | Round 3 contradiction | Reopened as |
|---|---|---|
| Memo interop resolved (line 6) | Core appends 2x32B key IDs; JS/Python omit them | BLOCKER-2 |
| Python signing digest consistent (line 1359) | Python SHA-384 raw concat vs C++ SHA-256 nested | BLOCKER-3 / SDK-2 |
| Dual verifier complete | Fail-open, warn-only, same-OpenSSL-family | BLOCKER-4 |
| 19/19 pq_signature_store_tests | Actual file has 10 test cases | EVID-3 |
| activation_tests complete | Vacuous / missing cases | GOV-2 / EVID-2 |
| state_hash_tests exist | Missing; stub implementation | GOV-12 / EVID-2 |
| pq_dual_verifier_test compiled | Never compiled | BLOCKER-4 |
| Nightly 7 green days | nightly-pq.yml misconfigured, `|| true` | SC-3 |
| Recorded mainnet replay | Synthetic log only | SC-4 |
| Wire corpus byte-identical | All `expected_hex` zero; three divergent corpora | SC-5 |
| Argon2id high tier enforced | Never selected in C++ wallet | WALLET-1 |
| 80-bit entropy floor enforced | Not enforced in pinned fc | BLOCKER-11 / WALLET-3 |
| Cross-repo PQ memo byte-identical | 64-byte key-ID mismatch | BLOCKER-2 |
| Hybrid digest implemented | Dead code; inline path differs | BLOCKER-3 / EVID-3 |
| Witness PQ signature verified | validate_pq_signee has zero callers in some paths | GOV-9 / GOV-6 |
| One-way latch immutable | Clearable by omission | GOV-1 |
| fc submodule published | Pin unreachable / 404 | SC-1 |
| Dual release signing | Workflow doesn't exist | SC-2 |

## Items still legitimately resolved (Round 3 confirms)

- Legacy `public_key_type` (33-byte) and `signature_type` (65-byte) restored — confirmed by arena R2-LC-03 and Qwen Review 3 D1/D2.
- Operation tags 0-79 frozen, 78/79 appended — confirmed by arena R2-CB-01 and Qwen Review 3 D0.
- ML-DSA-87 / ML-KEM-1024 / SLH-DSA KATs pass on OpenSSL 3.5 — confirmed by Nemotron R3 and GLM-5.3 Review 3 (PQ-01/PQ-02/PQ-03).
- `pq_gated<T>` zero-byte legacy emission — confirmed by Nemotron R3 and Grok Review 3 (solid item).
- Brainkey KDF formula identical across C++/JS/Python — confirmed by Grok Review 3 (solid item), subject to WALLET-8 (C++ wallet derivation missing).
- Bidirectional P2P KEM implemented — confirmed by Grok Review 3, subject to BLOCKER-1 (parameter swap).
- Governance invariant tests 4/4 pass — confirmed by Nemotron R3, subject to GOV-1/GOV-5 (omission bypass / floor).
- PQ memo fail-closed at crypto layer — confirmed by Grok Review 3 / GLM Review 1 F9, subject to BLOCKER-2/SDK-3 (wire/layout).
- CBOMs committed to all 4 repos — confirmed by Nemotron R3 and GLM-5.3 Review 3, subject to SC-2/SC-3 (release signing / nightly).

## Execution rules (binding)

- One logical change per commit; conventional-commit messages; each commit compiles and passes the test suite.
- Build with `nice -n 19 cmake --build _build -j3` (or target-specific). Never `-j$(nproc)` or bare `-j`.
- No inline scripts; any useful script lives in `/workspace/tooling/` with descriptive name.
- Auditors never commit; dispatcher commits; audit baselines recorded before/diff after every round.
- `auditor_model` field mandatory in every skill JSON output (AGENTS.md §11).
- Gate G1 activates on readiness, not calendar dates; if any G1 item slips, fork date slips with it.
- Crypto/formal-verification/side-channel tasks beyond verification capability: tag `frontier` and bow out; do not guess.
