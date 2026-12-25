{
 "audit_round": 10,
 "auditor_model": "zgo/glm-5.3",
 "date": "2026-12-25T00:27:15Z",
 "repos": {
  "bitshares-core": "c1ed21b03d28485450c7dac1d8f4f76ff2e691fc",
  "bitshares-fc-pin (fc fork + core pin a177b5a; fork tip fbd5633)": "c1ed21b03d28485450c7dac1d8f4f76ff2e691fc",
  "bitsharesjs": "88c092a111e1f1d3aed68ef2019394bacadb19c9",
  "python-bitshares": "316a10b9b7f72e08118e8fdc53436c8935388aaf",
  "bitshares-pqc (audit repo)": "HEAD (process repo; skills/tooling/docs)"
 },
 "gate_verdict": "NO_GO",
 "validator_result": "47/47 files valid in build/audit-round-10 (tooling/validate_audit_json.py), including audit-director aggregation",
 "stats": {
  "skills_audited": 47,
  "findings": {
   "Critical": 76,
   "Important": 149,
   "Minor": 97
  },
  "checklist_items": {
   "PASS": 215,
   "FAIL": 185,
   "SKIP": 57
  },
  "ax_r_tally_acceptance_criteria": "14 PASS / 9 FAIL / 3 SKIP (26 rows; R15/R16 out of scope)"
 },
 "top_fix_sequence_for_fix_agent": [
  "1. Flip dual-verifier default ON + fail-closed disagreement + compile its test (unblocks AX-R7, attack re-pricing)",
  "2. Fix SDK broadcast emission (JS scoped_pq_format in _broadcast; python serialization override) \u2014 else no PQ tx ever leaves either SDK",
  "3. Fix python digest recipe + key_id derivation + JS PQ signing path (sign-then-verify fidelity)",
  "4. Align memo envelopes cross-repo (key IDs in both SDKs) + registry owner-authority custody",
  "5. Advance fc pin (entropy floor 54ae4b3 + fuzz cpp present) + wallet load-path KDF floors",
  "6. Generate shared golden wire corpus consumed by all three stacks",
  "7. Replace fake replay/interop/tooling harnesses with real ones (validator-exit-0 runs)",
  "8. Then re-run gates: acceptance-criteria, production-readiness (expect flips as fixes land)"
 ],
 "regression_verdicts_round9_to_round10": {
  "AR9-004 (max sig size 0)": "FIXED \u2014 pq_authorization.cpp:112-118; docs chain_parameters.cpp:169-177",
  "AR9-005 (proposal PQ)": "PARTIALLY_FIXED \u2014 proposal_object.cpp:37-60 substantive, runtime UNVERIFIED",
  "AR9-007 (P2P record layer)": "FIXED \u2014 stcp_socket.cpp:95-174,242-318 directional PQ GCM keys, counter nonces; residuals: tests weak, transcript non-canonical",
  "AR9-008 (digest[0] guard)": "FIXED \u2014 no first-byte guard anywhere (core or fc-pin)",
  "AR9-009 (witness PQ floor)": "FIXED \u2014 witness_evaluator.cpp:40-48,80-88; chain_parameters.cpp:149-155; db_maint.cpp:240-262",
  "AR9-010 (strand-funds scan)": "FIXED \u2014 committee_member_evaluator.cpp:161 100k cap",
  "AR9-011 (classify ignores address)": "FIXED \u2014 pq_authority_classification.cpp:40-44",
  "AR9-012 (entropy floor)": "STILL_OPEN in pinned fc \u2014 argon2id.cpp:127-146 never calls floor; 54ae4b3 not in pin",
  "AR9-013 (authority widths)": "FIXED both SDKs \u2014 js operations.js:997-1003; python objects.py:321-334",
  "AR9-014 (python CLI migrate)": "FIXED \u2014 cli.py:52",
  "AR9-015 (memo parse classical)": "FIXED in core \u2014 pq_memo.cpp:96-125 (masked by SDK key-id break)",
  "AR9-016 (brainkey fork)": "FIXED \u2014 identical HKDF info all three; NFC residual",
  "AR9-017 (registry custody)": "STILL_OPEN \u2014 active-authority UPSERT account_evaluator.cpp:616-636",
  "AR9-019 (phantom schema_version)": "FIXED \u2014 zero matches js",
  "AR9-020 (process-global format)": "PARTIALLY_FIXED \u2014 AsyncLocalStorage + mutable global fallback types.js:1717",
  "AR9-036 (scoped fee format)": "FIXED \u2014 database_api.cpp:3099-3104; application.cpp:836-837",
  "AR8-003 (memo key IDs)": "STILL_OPEN cross-repo \u2014 core-only; SDKs emit none",
  "AR8-005 (hybrid leg verify)": "FIXED \u2014 transaction.cpp:322-327; tamper tests pq_authority_tests.cpp:436,481",
  "AR8-006 (key_id divergence)": "STILL_OPEN \u2014 python variants.py:479-482 SHA-256 vs core SHA-384",
  "AR8-014 (state hash stub)": "FIXED \u2014 real walk db_block.cpp:1439-1473; residual empty-anchor bypass",
  "AR8-015 (migration authorities)": "largely FIXED \u2014 residue: per-address correspondence + non-atomic do_apply",
  "AR8-016 (P2P receiver)": "FIXED \u2014 message_oriented_connection.cpp:225-240 -> peer_connection.cpp:362,437",
  "AR8-020 (broadcast PQ sigs)": "STILL_OPEN both SDKs \u2014 js TransactionBuilder.js:1145-1160; python signedtransactions.py:36-46",
  "AR8-022/023 (python imports/sizes)": "FIXED \u2014 liboqs.py:13-16; variants.py:487-505",
  "AR8-026 (sender-read asymmetry)": "PARTIALLY_FIXED \u2014 wallet local_memo_store mitigation; ephemeral dk still discarded",
  "AR8-027 (zeroization)": "PARTIALLY_FIXED \u2014 core clean wallet.cpp:1423-1447; python master-key only; fc-pin none",
  "AR8-028 (wallet KDF downgrade)": "PARTIALLY_FIXED \u2014 memory floor only; t=1 header accepted kdf.py:126-127",
  "AR8-030 (unblind pq_format)": "FIXED \u2014 operations.py:1363-1366",
  "AR8-035 (JS pure-ML-DSA policy)": "RESOLVED \u2014 pq.js:56-84 tier policy",
  "AR8-036/037/038 (JS weight/status/badge)": "FIXED/PASS \u2014 pq-authority.js:85-182; pq-status.js:235; keyTypeBadge.js:42"
 },
 "dense_findings": [
  {
   "severity": "Critical",
   "checklist_item": "AX-R7",
   "finding": "Dual verifier decorative: FC_PQ_REQUIRE_DUAL_VERIFIER defaults OFF; enforcement warn-only (wlog+continue); pq_dual_verifier_test.cpp never compiled",
   "file:line": "bitshares-fc-pin/CMakeLists.txt:308; bitshares-fc-pin/tests/CMakeLists.txt:33-70; core db_block.cpp:529-533,670-674",
   "why_it_matters": "AX-R7's core anti-forgery guarantee (two independent ML-DSA backends must agree) does not exist on a default mainnet build; a single-backend defect/compromise suffices to forge PQ signatures. BSIP-146:109 claims IMPLEMENTED \u2014 a false claim.",
   "how_to_fix": "Default the CMake option ON; make db_block.cpp reject blocks/transactions on backend disagreement instead of wlog; add pq_dual_verifier_test.cpp to the all_tests list; fix slhdsa.cpp:107,132,191 provider name 'awsllc'->'aws-lc'.",
   "verify_fix_with": "Build core with -DFC_PQ_REQUIRE_DUAL_VERIFIER=ON, run pq_dual_verifier_test (must now compile+pass), and confirm a fault-injected disagreeing signature rejects the block (test at pq_dual_verifier_test.cpp:87,99-103).",
   "round9_regression_verdict": "AR8/AR9 dual-verifier items STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-RJ",
   "finding": "JS broadcast strips PQ signatures: serializer has pq_signatures (operations.js:2176) but _broadcast calls toObject unwrapped under default legacy format where pq_gated emits zero bytes",
   "file:line": "bitsharesjs/lib/chain/src/TransactionBuilder.js:1145-1160; lib/serializer/src/types.js:1717,1744-1757",
   "why_it_matters": "Every JS-signed PQ transaction reaches the network without its PQ signatures \u2014 PQ accounts appear unsigned and are rejected, or worse, hybrid accounts pass on the classical leg alone. Silent: no error is raised.",
   "how_to_fix": "Wrap _broadcast (and finalize/sign buffer paths) in scoped_pq_format('current') or latch-aware selection, mirroring the manually-scoped test path.",
   "verify_fix_with": "test/serializer/ar9-020-pq-signature-wire.test.js:29-41 extended to call _broadcast directly and assert the emitted JSON contains non-empty pq_signatures.",
   "round9_regression_verdict": "AR8-020/AR9-021 STILL_OPEN (was PARTIALLY_FIXED)"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-RP",
   "finding": "Python broadcast strips PQ signatures: pq_signatures set as attribute after super().__init__() on graphenelib 1.5.0 parent class that lacks the field",
   "file:line": "python-bitshares/bitsharesbase/signedtransactions.py:36-46; bitshares/transactionbuilder.py:123-134; setup.py:11",
   "why_it_matters": "Same wire-stripping failure as JS; the upstream graphenelib pin has no PQ codecs, so the attribute never serializes into the RPC payload.",
   "how_to_fix": "Override the parent's serialization to include pq_signatures (subclass or fork graphenelib), and add an end-to-end broadcast fixture asserting the wire dict contains pq_signatures.",
   "verify_fix_with": "A python test that builds+signs a PQ tx, calls broadcast (mock API), and asserts json payload['pq_signatures'] non-empty.",
   "round9_regression_verdict": "AR8-020 STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R3",
   "finding": "Python pq_key_id derivation wrong: SHA-256(tag||data) full 32B vs core SHA-384(tag||data)[:32]; a second correct copy coexists in transactionbuilder.py \u2014 two definitions in one repo",
   "file:line": "python-bitshares/bitsharesbase/pq/variants.py:479-482 vs core libraries/protocol/pq_key.cpp:117-126; correct local copy bitshares/transactionbuilder.py:36-39",
   "why_it_matters": "Any consumer of variants.pq_key_id computes registry/lookup IDs that core computes differently \u2014 memo routing, key lookups and account associations silently mismatch between SDK and chain.",
   "how_to_fix": "Delete or rewrite variants.py pq_key_id to match pq_key.cpp exactly; add a golden-vector test pinning the shared derivation across core/python/js.",
   "verify_fix_with": "Cross-repo test computing key_id for a fixed test key in all three stacks and asserting identical bytes (extend tests/test_pq_fidelity.py).",
   "round9_regression_verdict": "AR8-006 STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R11",
   "finding": "Memo envelope cross-repo byte-identity broken: core appends 2x32B key IDs (pq_memo.cpp:78-91); JS and Python emit none \u2014 SDK memos fail core parse()",
   "file:line": "core pq_memo.cpp:78-91,213-225; python memo.py:178-185; js pq_memo.js:157-159; interop harness cross_repo_memo_interop.py:119-121 slices a third stale layout",
   "why_it_matters": "PQ memos sent from either SDK cannot be read by the chain's own parse path \u2014 the feature is dead-on-arrival cross-repo; the interop harness reports PASS because it slices the wrong layout.",
   "how_to_fix": "Append sender_key_id/recipient_key_id in core's field order in both SDK payloads; regenerate the interop corpus; fix cross_repo_memo_interop.py slicing to the real layout and its /workspace paths.",
   "verify_fix_with": "cross_repo_memo_interop.py round-trip: JS/Python-encrypted memo parsed and decrypted by core C++ fixture and vice versa (byte-length equality first, then plaintext equality).",
   "round9_regression_verdict": "AR8-003 STILL_OPEN (core-only fix)"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R11",
   "finding": "Memo registry custody: account_update under ACTIVE authority alone UPSERTs (overwrites) pq_memo_key+fingerprint; only clearing is blocked pre-sunset",
   "file:line": "core account.hpp:94,222-227; account_evaluator.cpp:616-636 (upsert), :302-307 (clear blocked)",
   "why_it_matters": "Memo encryption keys are treated as a trusted anchor in the threat model, but an attacker with the account's ACTIVE key (the cheaper, more phishable authority) can silently rotate the registry to their own key and intercept future memos without account_migrate_pq.",
   "how_to_fix": "Require OWNER authority (or a dedicated authority) for pq_memo_key changes; make the registry append-only with rotation only through account_migrate_pq.",
   "verify_fix_with": "Test: account_update signed with active-only key attempting to set pq_memo_key must fail (add to pq_memo_tests.cpp).",
   "round9_regression_verdict": "AR9-017 STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R21",
   "finding": "Entropy floor unenforced in pinned fc: argon2id_hash never calls entropy_meets_floor; estimator accepts 'aaaaaaaaaaaaa'; fork fix 54ae4b3 not in pin a177b5a",
   "file:line": "bitshares-fc-pin/src/crypto/argon2id.cpp:127-146 (no floor call), :148-180 (accepts repeated chars); pin vs fork tip fbd5633",
   "why_it_matters": "Wallet passphrases with ~61 bits of entropy pass the 60-bit light floor by heuristic accident; the 80-bit high tier is never enforced at all in the C++ path \u2014 weak-brainkey wallets are accepted where the spec promises a floor. (Also: fork commit 9564a6e adds a fuzz target referencing a nonexistent pq_codec_fuzz.cpp \u2014 advancing the pin breaks configure.)",
   "how_to_fix": "Advance the fc pin to fbd5633 after adding tests/fuzz/pq_codec_fuzz.cpp (or dropping the CMake entry at bitshares-fc/tests/CMakeLists.txt:75); call entropy_meets_floor in argon2id_hash for both tiers.",
   "verify_fix_with": "Unit test: wallet create with 'aaaaaaaaaaaaa' and with an 79-bit-estimated passphrase at high tier must both be rejected (mirror python wallet.py:62-67 behavior).",
   "round9_regression_verdict": "AR9-012 STILL_OPEN in pin"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R8",
   "finding": "Hybrid digest recipe divergence: documented hybrid_leg_digest helper (SHA-384 chain_id||tx_digest||classical_sig||key_ref) is dead code; consensus path re-derives a different inline digest (SHA-384 over packed sha256 leg digest, truncated 32B)",
   "file:line": "core pq_authorization.cpp:126-144 (dead helper) vs transaction.cpp:289-301 (real consensus recipe); helper only called from tests pq_authorization_tests.cpp:130-157",
   "why_it_matters": "A signer implementing the documented BSIP recipe produces signatures the chain rejects (DoS / wallet-consensus disagreement); conversely nobody reviews the real recipe because the reviewed one is dead.",
   "how_to_fix": "Delete the dead helper or replace the inline derivation with it (prefer: make transaction.cpp call hybrid_leg_digest); update BSIP text to the actual recipe.",
   "verify_fix_with": "Test: sign a hybrid transaction using the public helper API and verify_pq_signatures must accept it end-to-end (currently chain-rejected).",
   "round9_regression_verdict": "NEW round-10 finding (no AR9 ID)"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-RP",
   "finding": "Python signs PQ over a different digest than core verifies: SHA-384(domain||chain_id||tx.id()||classical_sigs||key_id)[:32] \u2014 matches neither core's per-key recipe nor the hybrid recipe",
   "file:line": "python-bitshares/bitshares/transactionbuilder.py:300-334 vs core transaction.cpp:235-243 (per-key SHA-256 recipe), :289-301 (hybrid)",
   "why_it_matters": "Even after fixing broadcast stripping, every python PQ signature verifies against the wrong bytes \u2014 100% signature rejection for python signers.",
   "how_to_fix": "Port core's exact per-key digest construction (transaction.cpp:235-243 / 289-301) into transactionbuilder.py; golden test against a core-produced signature pair.",
   "verify_fix_with": "Fidelity test: core fixture (sig, tx) pair verified by python re-implementation of the digest, and vice versa.",
   "round9_regression_verdict": "NEW round-10 finding"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-RJ",
   "finding": "JS cannot PQ-sign at all: add_signer pushes PQ keys into the classical path ('deferred to WP-C1'), sign() emits a 65B secp256k1 signature for a PQ key; no hybrid envelope builder exists in lib",
   "file:line": "bitsharesjs/lib/chain/src/TransactionBuilder.js:924-941; grep BTS-PQ-HYBRID zero hits; lib/ecc/src/pq.js:196 exports only mldsa87Sign",
   "why_it_matters": "A JS user adding a PQ key gets a silently classical-signed transaction \u2014 the account then fails PQ authority verification. Silent downgrade is worse than an error.",
   "how_to_fix": "Implement the PQ signing path (ML-DSA-87 via the existing pq.js primitive) and the hybrid tag-3 envelope; fail loudly when a PQ signer cannot be PQ-signed.",
   "verify_fix_with": "Test: TransactionBuilder with a PQ signer must emit pq_signatures containing a 4627B ML-DSA-87 signature and no 65B classical fallback for that key.",
   "round9_regression_verdict": "NEW round-10 finding"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R23",
   "finding": "Replay gate fake: replay_mainnet_log.py is a JSON field-presence checker (no node RPC, no signatures, no DB, no expected-head check); block log is synthetic 1101 blocks (witness_init0-9, pq_serialization_active=false everywhere); state-hash check only flags consecutive duplicate strings",
   "file:line": "tooling/replay_mainnet_log.py:191-242,316-323; tooling/gen_synthetic_block_log.py:19; .github/workflows/replay.yml:3-38 (no push trigger, missing log path); docs/evidence/replay-scope.md:36 cites stale commit 65371743",
   "why_it_matters": "Gate G1(a) 'core RC replays mainnet to expected head' has no evidence \u2014 AX-R23 is unproven and PQ serialization is never exercised by any replay.",
   "how_to_fix": "Drive replay_mainnet_log.py against a real witness_node RPC (or use the C++ replay test), record expected head, exercise a PQ-serialization-active tail; refresh replay-scope.md to HEAD.",
   "verify_fix_with": "Run the workflow end-to-end: it must contact a node, replay N blocks, and assert head block id matches an expected value.",
   "round9_regression_verdict": "AR9/R23 STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R18",
   "finding": "Formal model cross-check blind: Python BFS model hybrid advances ONLY the PQ leg while TLC TLA advances BOTH legs (code does both); 0/13 configs set account_total (address leg never fires); invariants tautological (can never fail)",
   "file:line": "bitshares-pqc/formal/pq_authority/model.py:79-89,143-152; PQAuthority.tla:64-70,98-109; 13 configs omit account_total",
   "why_it_matters": "AX-R18's cross-check passes because both checkers are wrong in different ways \u2014 the address-authority fix (AR9-011) is entirely uncovered by the model.",
   "how_to_fix": "Align model.py hybrid semantics with TLA (both legs); add configs with account_total>0; strengthen invariants so a forged/insufficient weight state can actually fail them; commit TLC results.",
   "verify_fix_with": "Re-run BFS+TLC after fixes; divergences must be zero and the new address configs must exercise the address leg.",
   "round9_regression_verdict": "NEW round-10 finding"
  },
  {
   "severity": "Critical",
   "checklist_item": "AX-R20",
   "finding": "Release signing unwired: npm-publish.yml and release.yml gate publishing on dual-manifest.json from a 'release-sign workflow' that does not exist; zero git tags; RELEASE.md:220 admits signatures not yet available",
   "file:line": "bitsharesjs/.github/workflows/npm-publish.yml:27-31; python-bitshares/.github/workflows/release.yml:51-55; RELEASE.md:220; core zero git tags",
   "why_it_matters": "No release artifact is LMS+ML-DSA signed despite Section 8.2; the signing tooling itself is genuine (tooling/release_signing/) but nothing invokes it \u2014 consumers cannot verify artifact provenance.",
   "how_to_fix": "Create the release-sign workflow producing build/release-signatures/dual-manifest.json; tag releases; publish signed SHA256SUMS.",
   "verify_fix_with": "A dry-run release that produces dual-manifest.json and verify_release.py validates it end-to-end.",
   "round9_regression_verdict": "AD-9-150 domain STILL_OPEN"
  },
  {
   "severity": "Critical",
   "checklist_item": "G1",
   "finding": "Gate G1 NO_GO: all sub-gates unevidenced \u2014 synthetic replay, unreleased SDKs (0 testnet days), witness coverage unmeasurable (no pilot metrics tooling), no explorer tests, exchange conformance stub-runner, rollback docs-only",
   "file:line": "production-readiness-gate.json rows (a)-(h); FIXME.md:49-71; nightly-pq.yml:24 stale ref 94c27ee8 with || true",
   "why_it_matters": "The fork cannot ship: every G1 criterion is either synthetic, missing, or references a stale commit with failures swallowed.",
   "how_to_fix": "Sequence after the Critical fix cluster: real replay, SDK releases with interop corpus, pilot metrics tooling, witness drill execution, explorer/exchange conformance, rollback rehearsal log.",
   "verify_fix_with": "Re-run production-readiness-gate skill; each sub-gate row must cite an executed artifact (log path), not a plan.",
   "round9_regression_verdict": "G1 open (carried from round 9)"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R10",
   "finding": "State-hash verification bypassable: receive-side recomputes compute_state_hash only when state_anchor != sha256(); a producer omitting the anchor skips state-hash verification entirely",
   "file:line": "core db_block.cpp:1281-1290 (guard), :1439-1473 (walk)",
   "why_it_matters": "The history-anchor guarantee (AR9-006/AR8-014, otherwise FIXED with the full-object-DB walk) is optional for the producer to trigger \u2014 a lazy or malicious witness emits a zero anchor and state divergence is undetected.",
   "how_to_fix": "Make a non-empty state_anchor mandatory once PQ serialization is active (treat zero anchor as an invalid block post-latch).",
   "verify_fix_with": "Test: post-activation block with empty state_anchor must be rejected (add to activation or state_hash tests).",
   "round9_regression_verdict": "AR9-006/AR8-014 FIXED, residual bypass NEW"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R14",
   "finding": "Governance disabled-mask hard-coded 0x0F: future agility tags 4/5 (HQC/FN-DSA reserved in pq_key.hpp:37-58) escape the last-family floor; no named validate_pq_governance_change function",
   "file:line": "core committee_member_evaluator.cpp:138-146; pq_key.hpp:37-58",
   "why_it_matters": "The 'cannot disable the last PQ family' invariant silently breaks the day a tag-4/5 algorithm is registered \u2014 governance would be able to disable everything.",
   "how_to_fix": "Derive the all-schemes mask from the codec registry at validation time.",
   "verify_fix_with": "Test: with a tag-4 key registered, attempting to disable families 0+2+3+4 must still fail (floor holds).",
   "round9_regression_verdict": "NEW round-10 finding"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R8",
   "finding": "Consensus verify path hard-codes the algorithm switch: transaction.cpp hand-rolls tag dispatch; pq_authorization.cpp duplicates the size table (4627/4692 literals)",
   "file:line": "core transaction.cpp:247-336; pq_authorization.cpp:37-48,41-44; pq_signature.hpp:87",
   "why_it_matters": "Crypto-agility claim (registry-driven) is half-true: adding an algorithm still needs consensus-code edits in two places \u2014 drift risk between the duplicate tables is concrete (sizes already duplicated).",
   "how_to_fix": "Route verify through the fc codec registry; single source for size constants (fc::ML_DSA_87_SIGNATURE_SIZE etc.).",
   "verify_fix_with": "Compile-time static_assert that registry size table equals pq_authorization table.",
   "round9_regression_verdict": "AR8-012 domain PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R12",
   "finding": "account_migrate_pq not atomic: do_apply does authority swap and registry upsert as separate writes; zero with_transaction in libraries/chain/",
   "file:line": "core account_evaluator.cpp:570-645",
   "why_it_matters": "A failure between the two writes leaves a partially migrated account (PQ authorities swapped, registry stale) \u2014 recovery semantics undefined mid-migration.",
   "how_to_fix": "Wrap do_apply in database::with_transaction and add a failure-injection test.",
   "verify_fix_with": "Injected-exception test: after failure the account must be byte-identical to pre-migration state.",
   "round9_regression_verdict": "AR8-015 residue (main fix done)"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R13",
   "finding": "JS get_potential_signatures_pq is a stub calling the legacy RPC; import/export_pq_memo_key exist only in core wallet \u2014 missing in both SDKs per docs/api-baseline.json",
   "file:line": "bitsharesjs TransactionBuilder.js:782-794 vs core database_api.hpp:1316,1709; core wallet.hpp:901,914; docs/api-baseline.json",
   "why_it_matters": "Wallets following the documented discovery flow get classical-only signature candidates for PQ accounts \u2014 signers are silently wrong about what can sign.",
   "how_to_fix": "Implement the real RPC call in JS; add import/export_pq_memo_key to both SDKs (or drop from the API baseline).",
   "verify_fix_with": "JS integration test against a fixture API returning pq candidates.",
   "round9_regression_verdict": "AD-9-062 PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R19",
   "finding": "Attack mispricing: hybrid-downgrade attack priced $100k-$1M assuming both-legs verification, but dual verifier is off and helper dead \u2014 re-priced LOW-to-MEDIUM (witness capture $3M-$30M, agility abuse $300k-$3M); memo-registry hijack absent from the priced tree",
   "file:line": "docs/attack-tree.md:169,218; mitigations gap per code citations above",
   "why_it_matters": "The priced threat model understates two cheap attacks because it prices mitigations that are not actually enabled \u2014 risk acceptance decisions are being made on wrong numbers.",
   "how_to_fix": "Re-price with the as-built configuration; add the registry-hijack vector; note dependency on turning the dual verifier on.",
   "verify_fix_with": "Doc cross-check: each attack row cites the enforcing file:line that exists in code.",
   "round9_regression_verdict": "AR9 threat-model item STILL_OPEN"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R22",
   "finding": "dudect timing failures recorded, runs env-gated off: ML-DSA sign p=0, ML-KEM encaps p=0, decaps p=0.000334 at 1M iterations (recorded FAILED in FIXME.md:1965-1979); ecdh_ct_test.cpp:88-170 runs ungated every PR instead (inverts the nightly-only rule)",
   "file:line": "bitshares-fc-pin/tests/crypto/dudect_pq_timing_test.cpp:88-157; ecdh_ct_test.cpp:88-170; FIXME.md:1965-1979",
   "why_it_matters": "Constant-time claims for the PQ paths have recorded failing evidence rather than passing evidence; the gate that would catch a timing leak is disabled while the cheap test runs everywhere.",
   "how_to_fix": "Investigate the three failures (cache effects vs real leaks); flip the gating: dudect nightly-only, ecdh_ct per-PR; record fresh verdicts.",
   "verify_fix_with": "Nightly dudect run with p>0.05 recorded in build evidence; ecdh_ct moved out of PR gate.",
   "round9_regression_verdict": "D11 domain PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R21",
   "finding": "Wallet KDF downgrade via file header still open: python kdf.py enforces memory floor but time_cost>=1 (t=1 header accepted); js WalletV2.js:492 same pattern",
   "file:line": "python-bitshares bitsharesbase/pq/kdf.py:123-127,350-352; wallet.py:342-352; bitsharesjs lib/wallet/WalletV2.js:492",
   "why_it_matters": "A tampered/stolen wallet file can halve-to-zero the Argon2id iterations, converting an offline brute-force from infeasible to trivial; create-path floors do not protect the load path.",
   "how_to_fix": "Validate loaded kdf_params against tier constants (m>=65536 AND t>=3), or bind them with an authenticated header.",
   "verify_fix_with": "Tampered-header test: wallet file with time_cost=1 must be refused at load.",
   "round9_regression_verdict": "AR8-028 PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-RD",
   "finding": "BSIP package integrity: live bsip-index.json maps gates to invented namespace (AX-C*/AX-J*/AX-P*/R4-PM-06) nonexistent in Spec acceptance index; BSIP-142 merged-position corrupted (13 empty code-location bullets); BSIP-138 pseudocode lacks per-algorithm labels while claiming 'Deviations: None'",
   "file:line": "docs/bsip-index.json:11-13,21,31,81,101,171 vs Spec:558-584; BSIP-142-fee-schedule.md:97-109; BSIP-138:56,59,150-152",
   "why_it_matters": "check_bsip_package.py passes because it never validates gates against the Spec \u2014 the readiness gate validates nothing about the thing it gates; deliverable-to-code drift is silently accepted.",
   "how_to_fix": "Restore AX-R* gate IDs in bsip-index.json; fill the BSIP-142 locations; update BSIP-138 pseudocode to the implemented recipe.",
   "verify_fix_with": "check_bsip_package.py extended to cross-check gate IDs against the Spec index and fail on unknown namespaces.",
   "round9_regression_verdict": "AR9 BSIP items PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R2",
   "finding": "Wire corpus gold missing: all 13 expected_hex are 64 zero chars, never read by wire_corpus_tests; three stacks use three different fixture sets; no shared golden vector anywhere",
   "file:line": "core tests/fixtures/wire/cases.json:24; wire_corpus_tests.cpp (never reads expected_hex); js test/fixtures/pq_wire_interop.json; python tests/fixtures/wire/cases.json",
   "why_it_matters": "Byte-identity \u2014 the single most important wire guarantee (AX-R3/R2, defect class D0-D2) \u2014 is asserted nowhere cross-repo; every codec change is currently unverifiable against gold.",
   "how_to_fix": "Generate one corpus of real expected_hex from the C++ implementation, copy it into all three repos, and make all three test suites assert byte equality against it.",
   "verify_fix_with": "A corpus regeneration + a cross-stack equality run in CI (interop-matrix job actually executing, not echo stubs).",
   "round9_regression_verdict": "AR8-004 domain STILL_OPEN"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R0",
   "finding": "Tooling path rot blocks every gate it gates: build_core.sh:10 and run_pq_kat.sh:20 resolve nonexistent pqc/repos/ paths (full_ci dies at step 1); check_wire_fixtures.py:9, check_operation_tags.py:10-17 (also missing tag 80), check_api_arity.py:114 (defines main, never called \u2014 no-op) broken",
   "file:line": "tooling/build_core.sh:10; tooling/run_pq_kat.sh:20; tooling/check_wire_fixtures.py:9; tooling/check_operation_tags.py:10-17; tooling/check_api_arity.py:114",
   "why_it_matters": "The gate scripts fail before reaching the code under audit, so 'CI green' is meaningless; the tag checker cannot even see operation 80.",
   "how_to_fix": "Resolve repo roots relative to the script location (__file__.parent), fix EXPECTED_TAGS to include tag 80, and actually invoke check_api_arity main.",
   "verify_fix_with": "Execute each script from a clean checkout; all must exit 0 against real repos.",
   "round9_regression_verdict": "AR9 tooling items STILL_OPEN"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R1",
   "finding": "Core README toolchain ranges contradict CMake floors (Boost 1.58-1.83/OpenSSL 1.0.2-3.0 vs fatal below 1.83 / PQ path needs 3.5); docs wiki submodule pin 441d4731 unpublished; git_revision.cpp HEAD-HASH-NOTFOUND in worktree builds",
   "file:line": "bitshares-core/README.md:81,90 vs CMakeLists.txt:237-240; FIXME.md:38-46; TODO.md:512,807",
   "why_it_matters": "Fresh clones cannot materialize the docs submodule and cannot build in linked worktrees without hand-patching; README misleads integrators about supported toolchains.",
   "how_to_fix": "Fix README ranges; publish the wiki commit or unpin; generate git_revision.cpp robustly in worktrees.",
   "verify_fix_with": "Fresh clone + worktree build produces a compiling chain_test without manual patches.",
   "round9_regression_verdict": "AR9 build items PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R4",
   "finding": "HF-boundary test artifacts absent: no merge-boundary test (pq0+pq1+pq2+pq3 ops in one block), no state-hash-at-hf.json equivalence artifact; pre_activation_block_serves_legacy_bytes test vacuous (size>0 only)",
   "file:line": "core tests/tests/wire_corpus_tests.cpp:299-333; build/evidence/ (artifacts absent)",
   "why_it_matters": "The hardfork's riskiest moment \u2014 mixed-era operations and serializer transition \u2014 has zero direct evidence; AX-R4/R5 lean on adjacent tests.",
   "how_to_fix": "Write the merge-boundary test; dump state hash before/after latch into build/evidence/state-hash-at-hf.json; make the legacy-bytes test pack a real pre-activation block and compare bytes.",
   "verify_fix_with": "CI run of the new tests with artifacts committed.",
   "round9_regression_verdict": "AR9 HF items PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R9",
   "finding": "PQ signature fee floor fail-open by default: pq_signature_data_fee=0 and maximum_signature_data_size=0 (unlimited); the 65-byte free allowance is per-transaction not per-signature; fee is an assert on fees paid, not a burn; op80 has no core fee-schedule entry",
   "file:line": "core chain_parameters.cpp:159-206; db_block.cpp:1060-1082; confidential.hpp:271; account.hpp:239-244",
   "why_it_matters": "When PQ goes live: spamming blocks with 453 free 4627B signatures/block costs only flat op fees (0.0216 fee units/byte) \u2014 block-space exhaustion is free; a committee-set per-byte fee then hard-rejects all op80 transactions for lack of schedule entries.",
   "how_to_fix": "Set nonzero default pq_signature_data_fee and a max_bytes cap; make the allowance per-signature; burn the fee; add op80 fee_params to the core schedule.",
   "verify_fix_with": "Spam test: filling a block with PQ sigs must cost per-byte fees and hit the cap; op80 tx carries fee schedule entry.",
   "round9_regression_verdict": "AR9 fee domain PARTIALLY_FIXED"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R9",
   "finding": "Per-block O(total-state) state-hash walk unpriced: compute_state_hash walks every object index on every produced and received block, with PQ state ~7.78 GB per 1M accounts (+2596B per pq_key_auths entry)",
   "file:line": "core db_block.cpp:1439-1473 (walk), invoked at :649,:794; recompute at :1281-1290",
   "why_it_matters": "With the 3s interval and a realistic state, this is the TPS/latency killer that the 145 tx/s figures never include \u2014 the anchor feature costs a full-DB scan per block.",
   "how_to_fix": "Incrementalize (cache per-object hashes, re-hash only touched objects per block) or run the walk every N blocks with an intermediate commitment.",
   "verify_fix_with": "Benchmark: time compute_state_hash at 1M-account state on target hardware; bound it under a budget of the 3s interval.",
   "round9_regression_verdict": "NEW round-10 finding"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R4",
   "finding": "TPS/size claims overstated: BSIP-142 table mixes binary MiB with decimal maximum_block_size=2,000,000 and omits the 2592B pq key in per-tx cost \u2014 published PQ capacity ~1.6x too high (real single-sig wire 7,219B -> 92 tx/s, 2-of-3 17,030B; chain growth 1.522 TB/yr)",
   "file:line": "docs/BSIP-142-fee-schedule.md:16; core config.hpp:70",
   "why_it_matters": "Capacity planning (witness hardware, exchange quotas) is being done on numbers that are wrong by more than half.",
   "how_to_fix": "Recompute the table with decimal block size and full wire cost including keys; add witness-impact release notes.",
   "verify_fix_with": "A python calc in tooling that regenerates the table from chain_parameters + codec size constants.",
   "round9_regression_verdict": "AR9 TPS domain STILL_OPEN"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R11",
   "finding": "P2P handshake test gaps: derive test passes identical args to both sides (role-independence untested); both_peers_derive_same_key asserts only key.valid(); hello transcript packs a variant map with no canonical key ordering",
   "file:line": "fc-pin tests p2p_pq_tests.cpp:196-208; core p2p_node_tests.cpp:1161-1209; node.cpp:115-131",
   "why_it_matters": "A role-confusion or reflection bug in the session derivation would pass the current tests; non-canonical transcripts mean reordered-but-equal handshakes hash differently (spurious failures or missed MITM mismatches).",
   "how_to_fix": "Pass different role args; assert key equality (both directions) across peers; canonicalize transcript key order before hashing.",
   "verify_fix_with": "Cross-node test: initiator and responder derive identical session keys with swapped roles; transcript hash stable under map reordering.",
   "round9_regression_verdict": "AR9-007 FIXED, residuals NEW"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R19",
   "finding": "Foreign-interference fingerprints in tooling: machine-absolute paths from other environments (/workspace, /home/oracle/local, /tmp/opencode/debs) across 6 scripts and one test; FIXME.md documents /workspace but never the /home/oracle fingerprint; CMake OQS_ROOT_DIR silently prefers workspace-local liboqs over system",
   "file:line": "tooling/build_pq_wire_interop.sh:37; tooling/install_local_toolchain.sh:17-18; wire_corpus_tests.cpp:39; check_wire_fixtures.py:9; cross_repo_memo_interop.py:26,52,219; FIXME.md:1852",
   "why_it_matters": "These are repair-agent fingerprints that make builds non-reproducible on fresh machines and can silently pick a foreign liboqs over the system one \u2014 supply-chain-adjacent trust issue.",
   "how_to_fix": "Replace absolute paths with repo-relative resolution; document environment drift in FIXME.md; make OQS_ROOT_DIR an explicit opt-in.",
   "verify_fix_with": "Fresh-machine build/test run succeeds with no /workspace or /home/oracle references in any executed path.",
   "round9_regression_verdict": "AR9 environment items STILL_OPEN"
  },
  {
   "severity": "Important",
   "checklist_item": "AX-R18",
   "finding": "External audit engagement unstaffed: no engagement letter/scope/claim inventory/evidence packet exists; external gates recorded 'OPEN: External dependency' with no owner or timeline; internal self-audit JSONs stand in for the specialist gate",
   "file:line": "wp-c1-implementation-plan.md:359; wp-js-pq5-ship-gate-design.md:12; TODO.md:361-362; FIXME.md:47-89 (15 external/needs-human items)",
   "why_it_matters": "The ship gate the docs rely on (external specialist review) has no artifact at all \u2014 it is a plan to maybe hire someone.",
   "how_to_fix": "Produce the hand-off packet (claim inventory with enforcing file:line + falsifier per claim, evidence paths) and assign owners/timeline to the 15 open external items.",
   "verify_fix_with": "Packet generator tool in tooling/ producing the claim-map from this round's JSONs.",
   "round9_regression_verdict": "AR9 external items STILL_OPEN"
  },
  {
   "severity": "Minor",
   "checklist_item": "AX-R16",
   "finding": "Brainkey NFC normalization absent in all three implementations; BSIP-138 doc drift (pseudocode lacks per-algorithm labels while all three SDKs implement them)",
   "file:line": "fc-pin hybrid.cpp:205-258; python brainkey.py:36-177; js brainkey_pq.js:28-129; docs/BSIP-138:56,59",
   "why_it_matters": "Same logical brainkey in different Unicode forms derives different keys \u2014 cross-device recovery failure mode; docs mislead implementers.",
   "how_to_fix": "NFC-normalize input in all three; update BSIP-138.",
   "verify_fix_with": "Cross-implementation test with NFC/NFD-equivalent brainkey inputs asserting identical derived keys.",
   "round9_regression_verdict": "AR9-016 FIXED (labels), NFC residual NEW"
  }
 ],
 "handoff": {
  "consumer": "nemotron fix agent",
  "round_jsons": "/home/z/my-project/repos/bitshares-pqc/build/audit-round-10/<skill>.json (47 skills + audit-director.json)",
  "prior_summary": "/home/z/my-project/repos/bitshares-pqc/reviews/GLM-5.3_Max_SUMMARY.json (round 9, 65 findings)",
  "note": "Every file:line above was re-verified in round 10 against the stated HEADs. Runtime claims (builds, KATs, timing tests, replay runs) are marked UNVERIFIED where no execution happened; all static evidence is direct."
 }
}