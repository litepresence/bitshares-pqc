# Cryptographic Privacy & Implementation Review — PQC TrueStealth merge (`post-quantum-bitshares` @ 0558cde5)

Reviewer scope: S1 Rev 6 spec conformance, cryptographic composition, dark-pool capability retention, UX, 3-second-block / DPoS fit, and commit-level review of the merged implementation. Every claim below was verified against the repos at the listed SHAs unless marked "pending" (two source-level deep-dives still in flight at writing: crypto-core transcript/nullifier detail, BSIP-158 op internals).

## 1. Verdict

The design is **legit and honestly specified**; the merge was **executed faithfully** against the agreed plan, with **three real deviations** — swap excision, the missing S1 §5 containment layer, and a time-floor doc/code mismatch — and the PQ *payload* of TrueStealth (V4 seal, key commitments, ML-KEM recognition) is still ahead of the merged tree. What is live today is the vehicle: the version ladder, committee-gated activation, replay-safe wire gating, nullifier discipline, and budget enforcement over a classical (V1–V3) stealth core.

## 2. Cryptographic legitimacy

The merged stack: Pedersen commitments (secp256k1-zkp vendored lineage, pin b247e1ec), CLSAG-lineage linkable ring signatures over 16–32-member rings (Monero RingCT vendor lineage, pin e4fbca88), Bulletproofs+ range proofs (m=1, 592 B), two-generator key images, ECIES-under-ECDH recognition (to be replaced by ML-KEM-1024 in WP S6), ViewKey dual-key addresses with spend_auth binding (REPAIR-10/11/12/20), and — not yet in consensus — the ML-DSA-87 seal on explicit legs only (WP S2/S3).

Three properties make it legitimate:

1. **Standard, pinned, twice-audited primitives; nothing invented.** The workspace's own stop rule ("never invent a cryptographic value") was obeyed; the vendored trees stay reference-only with pins in the CBOM.
2. **The honest non-guarantee ledger.** K1 (a dishonest holder bounds only against the pool — bounded by governance, not cryptography), K2 (no ring operation carries a seal, ever — structural, guarded by AX-K2), K3 (every spent output's amount and blinding factor are recoverable by a CRQC) are declared, tested — AX-K1 as a permanent expected-fail, AX-K3 with a reference solver — and stated in the binding wallet copy. Very few "quantum-resistant" products publish what they do not promise.
3. **The load-bearing rule is correct**: the seal is sound exactly where the opening is revealed (explicit legs), and the design refuses to pretend otherwise on ring legs. Rung 1's real product thesis — the escape hatch (exits, turnstile) stays trustworthy after the discrete-log canary fires — is sound and is what shipped as governance + gating.

Caveat: the branch's key image I = bJ1 + vJ2 is **linear in (v, b)**, and the published commitment Q = vH + bG gives a CRQC two linear equations — spent-output recovery is immediate algebra (this is the declared K3). Monero's image (I = x·Hp(xG), keyed on the one-time address key) is not linear in (mask, amount); there the CRQC reads amounts through the ECDH memo break instead. This branch's construction therefore has one exposure route Monero lacks. It is declared, tested, and retroactively unfixable — but any future proof version should adopt a non-linear image (Seraphis/Trio-lineage). This is the single place the primitives could have been composed better.

## 3. Should another scheme have been implemented?

No. Under the constraints (upgrade-not-rewrite of a live value-bearing chain, CNSA 2.0 per-primitive conformance, 3-second blocks, a 750 ms blind work envelope), every alternative is worse:

| Alternative | Verdict | Why |
|---|---|---|
| Lattice ring/range (BDLOP + one-out-of-many + MatRiCT+) | Correctly deferred to V5 behind gate G-L0 | No standardized construction in any suite the release obeys; requires two independent verifiers and external audit; folding schemes excluded as insufficiently established |
| zk-SNARKs (Groth16/PLONK) | Rightly rejected | Pairings are quantum-broken — a worse QR posture than secp256k1 for the claim being made; trusted setup; not CNSA-listed |
| zk-STARKs | Wrong fit | Quantum-safe but 45–200 KB proofs and hash-heavy verification blow both the block-size and the 750 ms work envelope by orders of magnitude |
| Mimblewimble | Wrong shape | Interactive transaction construction, no ring anonymity set, cut-through conflicts with the account/audit model, still DLP-based |
| Delete blind transfers (original BSIP-141) | Rightly retracted (S1 retraction 2) | Destroys the crowd; containment + version ladder is strictly better |

The one genuine architectural critique is timing, not choice: the PQ surfaces that justify the name — V4 sealed explicit custody (S2/S3) and ML-KEM recognition (S6) — are separate work packages that do not exist in the merged tree. Until they land, "TrueStealth" is the correctly-governed classical stealth with a funded quantum exit path. Do not let marketing get ahead of S2/S3.

## 4. Primitive composition

Verified constructive:

- **Wire gating done right**: `fc::raw::pq_gated<T>` with one layout for all builds, zero bytes pre-latch, per-block format keyed on the immutable chain-recorded activation height — no preprocessor gating, no conditional reflect lists, no length changes for pre-gate values. `per_output_openings` on ops 39 and 40 (`transfer_to_blind`, `blind_transfer`) is gated this way; the replay-vector suite (4/4) proves the pre-activation gate and the wire fixtures prove legacy byte-identity. (Correction: this review originally repeated the merge-plan's mislabeling of `blind_transfer` as tag 41 — it is tag 40; `transfer_from_blind` is 41 and is untouched. S1's own "39 and 40" was right.)
- **Activation done right**: `is_stealth_active()` = floor ∧ PQ-serialization-active ∧ one-way committee latch (db_block.cpp:133-145); the committee evaluator enforces one-way-ness, the PQ prerequisite, the time floor at vote time, the disable-bit mutual exclusion, and priceability (fee entries for all five live stealth ops), with `carry_field_if_omitted` and re-set-on-apply. The 11 activation tests exercise real proposals through `push_proposal`, including every negative.
- **Append-only discipline preserved**: `chain_parameters::ext` keeps PQ members at indices 4–18 and appends `stealth_active` at 19; Track-B's two candidate fields were dropped before ever occupying an index; deployed tags 0–85 untouched.
- **Fail-closed by removal**: Track-B sanitized out of the variant entirely (cleaner than keeping dead tags behind a `false` predicate), swap evaluator unregistered with a dedicated `stealth_swap_disabled_tests` suite (6/6).
- **Nullifier discipline**: per-proof-version entries, insert-after-representation-proof, ordered containers only.

Pending confirmation from the in-flight deep-dive: Fiat–Shamir transcript completeness (ring list, image, commitment, message all bound), pseudo-out exclusion from range proofs (F-03), and the exact verification order in the merged evaluators.

## 5. Dark-pool capability: swaps and transfers

**Transfers: retained.** All five live stealth operations merged — stealth_transfer (86), freeze_blind (87), turnstile_reproof (88), parity_review (89), stealth_explicit_spend (90) — and the blind on-ramps (39/40/41) reopen when the latch is set (BSIP-141 rejection now conditional on `is_pq_serialization_active() && !is_stealth_active()`).

**Swaps: not retained — the largest deviation from S1 Rev 6.** `stealth_pool_exchange` has no tag and no evaluator registration (`db_init.cpp:187` "NOT registered — tag 117 reserved fail-closed (D-10)"), and deviation D-S1-02 deletes the V4/V5 swap work packages. The recorded rationale — "stealth_explicit_spend replaces swap logic" — does not hold: an explicit spend is an exit, not a swap. S1 §7 deliberately kept the swap in lane C (exposure-capped, canary-halted, never marketed as quantum-safe) because deleting it "would have destroyed the crowd the whitepaper's whole thesis depends on."

Consequences:

- Dark-pool users who want to trade must exit to transparent balances and use the transparent DEX — a privacy regression (a deliberate UTXO-graph linkage event) and a convenience regression.
- The parity-pool machinery is still live (`db_market.cpp` still routes market fees; 12 references in `stealth_evaluator.cpp`) but now subsidizes a pool that cannot swap — an economic mismatch.
- S1's argument was "swap + compensators > no swap." The implementation removed the swap **and** skipped the compensators (see §6). That is a defensible risk-reduction decision, but it should be recorded as a product-scope retraction against S1 §7 — not as a technical equivalence — and V5 swap restoration (S14) should stay funded.

## 6. The missing containment layer (strongest governance finding)

S1 §5 (WP S5) is **not implemented**: no exposure cap (`classical_ceiling` / `exposure_cap`: 0 hits), no exit rate limit (`exit_rate`: 0 hits), no halt-safe delay (0 hits), no discrete-log canary (the 8 `canary` hits are the BSIP-149 ECDSA canary). What exists: the tripwire (per-asset blinded-supply reconciliation, auto-halt on divergence), the 3-vote committee freeze with 24 h freshness, `mass_exit_warn` / `burn_warn` / `burn_critical` **signal flags**, deposit windows, and the work/count caps.

So after the committee votes `stealth_active`, lane C runs bounded only by halt-style levers, not by bounded-rate levers. The dishonest-holder loss (K1) remains inherently pool-bounded, but the *aggregate unsealed pool growth* is uncapped and large exits are instant rather than delayed.

**Recommendation (binding in spirit):** do not vote `stealth_active` until at least the exposure cap and exit rate limit land, or record an explicit governance decision that tripwire + freeze + signal flags are the accepted compensating set. The vote is the last cheap lever; after it, the only brakes halt everything.

## 7. UX

Strengths: blind-by-default with a written normative contract (`BLIND_DEFAULTS_CONTRACT.md`); one brainkey backing authorities, memo keys, and per-output stealth keys (single recovery path); bts1 bech32m receive codes; **PQ keys are now full senders and receivers** via ops 91–94 (the loop the user asked about is closed at the protocol level — final confirmation pending the BSIP-158 deep-dive); dual-key ViewKey addresses where the view key is tally-only and cannot spend; honest wallet copy (who-spent readable by a quantum adversary in V1–V4; spent amounts recoverable; unsealed balances forgeable until turnstiled); separated build/prove/broadcast for offline proving.

Frictions (mostly deliberate, documented costs):

- **Fees**: blind base ~11.7× transparent (measured anchors 1,013,479 vs 86,869 fee units; ~15.6× one-output), partially rebated by the parity pool. With the swap gone, verify the subsidy still lands on the common path (ring transfers) or users pay full freight.
- **Throughput** (see §8): heavy multi-input spends queue behind the work budget.
- **Timing hygiene**: 3 s min broadcast delay, decoy batching behind one choke point; no dandelion/stem-fluff relay — a network observer correlating first-seen propagation with inclusion remains. Documented residual; keep it documented, do not claim unlinkability against network-level observers.
- **Hex fallback removed** from the wallet (bts1 only, BSIP-156). Existing balances are keyed by the 20-byte hash and unaffected, but users holding old hex strings need a converter — ship a decode utility in tooling rather than reintroducing a wallet path.
- **`mass_exit_warn` is a flag, not the S1 48-hour halt-safe delay** — smoother UX, weaker safety. Make the trade explicit in the branch README.
- The `activate_stealth()` fixture comment "Do NOT generate a block here to avoid supply check issues" flags an untested activation-boundary behavior in supply accounting — chase it (tests/common/database_fixture.cpp:2389).

## 8. Fit for 3-second blocks and delegated proof of locked-stake

Pinned bench (single-threaded, per S1 §8; recalibrate behind the committee gate before quoting): ring-16 verify 19,337 µs; ring-32 38,665 µs; BP+ m=1 6,322 µs; ML-DSA-87 256 µs (provisional); budget 750,000 µs/block; count cap 100 blind ops/block.

| Workload | Enforced model cost | Per 3 s block | Network tps |
|---|---|---|---|
| Deposit (op 39, one output) | 6,834 µs | 100 (count cap binds first) | ~33 |
| 1-in ring-16 transfer | 47,090 µs | 15 | ~5 |
| 1-in ring-32 transfer | 85,810 µs | 8 | ~2.7 |
| Worst 8-in ring-32 ring op | 672,144 µs | 1 | 0.33 |
| Explicit spend w/ seals | (S2/S3, not merged) | — | — |

(Correction: the original table quoted raw bench times. Consensus gates on the integer MODEL — 2 × ring.size() × 1,210 µs per input (main + alt leg) + 6,322 per Bulletproofs+ + 2,048 kernel + 512 window scan — which is stricter than the bench, so real capacity is 15 ring-16 or 8 ring-32 transfers per block, not 28/16. The chain's genesis pins `block_interval: 3`, confirming the 3-second figure.)

- 750 ms is 25% of a 3 s interval: **fits**, with headroom against Monero-scale real usage (<10 tps) — but note capacity is model-bound, and the pinned costs are a one-machine lower bound, so slower verifiers can overshoot the model (finding A-10). Mixed heavy+deposit blocks exceed the budget by design — the work budget, not the count cap, binds, and deposits queue.
- Every validating node pays the cost; it dominates replay/catch-up. **Document a witness/full-node hardware floor.**
- The budget must never be raised to fit PQ costs (the prohibition list already says tighten-only); the 256 µs seal rate is provisional and 8 seals ≈ 2 ms — no pressure to raise it.
- DPoS shape is right: the 3-vote freeze with freshness and the automatic tripwire match committee-scale human response; what's missing is the bounded-rate middle (§6).

## 9. Commit-level findings (ranked)

Verified directly unless noted:

1. **[Important] S1 §5 containment not implemented** — no exposure cap, exit rate limit, halt-safe delay, or DL canary (§6). Gate the `stealth_active` vote on it or record the accepted-risk decision.
2. **[Important] Swap excision (D-10) deviates from S1 §7** with an unsound recorded rationale; parity pool still routes to a swap-less pool (§5). Either restore the swap behind the existing latch or formally re-scope S1 §7 and re-point the subsidy.
3. **[Important] Time-floor doc/code mismatch** — README D-S1-01 claims `HARDFORK_STEALTH_TIME = 1940630400` (2031-07-01) but `STEALTH.hf:15` still has `1893456000` (2030-01-01), which predates the PQ fork floor. Harmless today only because the latch chain (stealth requires PQ active) enforces ordering; fix one of the two and keep the two-reviewer gate (EXT-1).
4. **[Important] Inherited open criticals now sit under the new sidepath ops**: BLOCKER-5 (`recovery_commitment` tag 80 fee-taking no-op) and BLOCKER-6 (`account_migrate_pq` checks the new authority, not current state) matter more now that ops 91–94 make PQ keys full senders/receivers. Close both before activation.
5. **[Minor] Wire byte-identity claimed for a subset** — README lists cases 1, 7, 8, 11, 12; the checker requires 1–13; D-S1-04 documents a JS/C++ objectId serialization divergence with interop cases 15–16 *skipped*. A skipped interop case is a hole, not a difference — fix the JS codec or record why the divergence is acceptable on both sides.
6. **[Minor] Test-helper realism** — `activate_stealth()` bypasses the committee path via direct `db.modify` (fine for fixture speed) and the "supply check issues" comment marks an untested promotion-boundary behavior; add one integration test that promotes the latch via real proposal, runs maintenance, and re-checks supplies.
7. **[Minor] Stale references** — README says fc pinned @ 4d8bf24 (moved to 19b68a7); fee comment says "ops 112-116" (now 86–90); `db_init.cpp:187` references "tag 117" (no longer exists in a 95-member variant). The workspace's own TODO-verification discipline applies to the README too.
8. **[Minor] Pushed-branch tag movement** — the intermediate push assigned the sidepath ops tags 126–129, then the sanitize commit moved them to 91–94. Nothing deployed, so append-only discipline vs the two shipped lineages is intact; any third party who generated a serializer against the intermediate push is stale. Make the sanitize the last renumber, and re-verify JS/Python/fixture pins (JS 804c6c5 and Python dc93c5b did re-sanitize — good).
9. **[Note] The README's open-findings table needs a truthfulness pass** — BLOCKER-3 is listed open while ops 78–80 demonstrably gate on the runtime latch; per the workspace's own rules, every open/closed claim needs a citation.
10. **[Note] KDF bookkeeping for S2/S3** — D-STD-02 records the hybrid *combiner* as concatenation-KDF (SHA-384), while S1 retraction 12 fixes HKDF-SHA-384 for the *per-output seed*. Different KDFs, no direct conflict — but the V4 implementation must keep them straight (one primary KDF per A3 adjudication).

## 10. Recommendations (ordered)

1. Gate the `stealth_active` committee vote on: exposure cap + exit rate limit implemented (or an explicit accepted-risk record), BLOCKER-5/6 closed, seal rate recalibrated, and the time-floor mismatch fixed.
2. Restore the pool swap behind the existing latch, or retract S1 §7 formally and re-point the parity pool at the common transfer path.
3. Land S2/S3/S6 (seal, key commitments, ML-KEM recognition) before any "quantum-safe stealth" marketing; until then the honest claim is "classical stealth with a post-quantum escape hatch and a funded lattice successor."
4. Fix the JS objectId serialization divergence instead of skipping interop cases.
5. For any future proof version, adopt a non-linear key image (Seraphis/Trio-lineage) to remove the extra K3 exposure route.
6. Ship a hex→bts1 converter in tooling; keep hex out of the wallet.
7. Document the witness/full-node hardware floor implied by the 750 ms blind budget.
8. Add one activation-boundary integration test (real proposal → maintenance → supply checks) to replace the fixture's "do not generate a block" workaround.

*The two source-level deep-dives referenced above have since completed; their verified findings are in the Addendum, which supersedes the severity rankings of §9 where they overlap.*


---

# Addendum (same day) — source-level deep-dive findings, verified

Both deep-dives completed after the body was written. I re-verified the highest-severity claims directly in the sources before including them; everything below carries citations against `post-quantum-bitshares` @ `0558cde5` (core), `804c6c5` (JS), `dc93c5b` (Python). **This addendum changes the verdict: the design findings of the body stand, but the merged implementation is not safe to activate in its current state.**

## A. Newly confirmed Critical findings

**A-1. op93 `blind_to_key_transfer` is an unrestricted mint/theft.** The evaluator's only input checks are index membership, a `spent` flag no other code reads, asset match, and nullifier absence for the *claimed* images — which the attacker chooses, so they are always fresh. The recovery proof is never verified; the code says so itself, verbatim (`libraries/chain/blind_to_key_transfer_evaluator.cpp:98-103`): *"TODO: Verify stealth_recovery_proof … Without this proof verification, the input authorization is not cryptographically enforced. Full verification must be added before mainnet activation."* — followed by the conservation admission (*"Without it, we cannot verify that the input values sum to the expected amount"*). No owner check, no `verify_sum`, and no `confidential_supply` debit (op78's own comment at `confidential_evaluator.cpp:455-458` calls that omission "mints"). Anyone can name any live blinded commitment and credit their own key an arbitrary amount. Not exploitable today only because `pq_key_addressing_active` is unset; it must not be set until this closes.

**A-2. op93's `spent`-marking enables cross-path double spends.** `spent = true` is written by op93 and read by *nothing else* in the tree (sole reader `blind_to_key_transfer_evaluator.cpp:85`; `confidential_object.hpp:54-65` documents the flag RETIRED). An op93-"consumed" balance remains spendable via ops 40/41/78 and op90 — op90 checks nullifiers, which op93's fabricated images don't cover. The branch's own cross-path respend tests (`g1_stealth_tests.cpp:2529-2644`) cover withdrawal/blind-transfer/turnstile — but not op93, the one path that is actually open. Op93 also tags both nullifiers `V2` (`:167/:172`) where op90 tags V1/V2, and ignores `created_block`, so it consumes post-fork outputs reserved to op90.

**A-3. ops 92/93 bypass BSIP-141 and every stealth gate.** They gate only on `HARDFORK_BTS_KA_1_TIME` + `pq_key_addressing_active` (`key_to_blind_transfer_evaluator.cpp:37-41`) — no `is_pq_serialization_active() && !is_stealth_active()` exception, no blind gate, no asset gate, no V1 sunset, no pool-depth counting, no parity subsidy, no work budget. Since the two latches are independent, voting Fork 3 live while stealth is unset reopens the deprecated blind pool through the sidepath exactly when BSIP-141 says it is closed.

**A-4. `turnstile_reproof` consumes an opening without burning its nullifiers.** Nullifier creation sites in the merged tree are exactly six (`stealth_evaluator.cpp:947/952/2241/2246`, `blind_to_key_transfer_evaluator.cpp:165/170`). The turnstile's `do_apply` (`stealth_evaluator.cpp:1241-1288`) removes the old balance and creates the migrated one but writes **no nullifier** — it only checks absence at evaluate (`:1146-1149`). The consumed opening's images stay fresh forever, and the code concedes the tripwire "provably CANNOT see value-level forgery that preserves the counters" (`:299-308`). Every spend path must burn; this one does not.

**A-5. The reference wallet's V3 stealth transfer is triple-broken — it has evidently never run end-to-end.** (a) It never sets `per_output_openings`, which the V3 evaluator requires non-empty (`stealth_evaluator.cpp:652-655`; wallet sets it only on the op39 path, `wallet.cpp:2973-2975`); (b) it computes `excess = blind_sum({real_blind, −out_sum})` (`wallet.cpp:2683-2687`) — identically zero whenever a change output exists — instead of `b'_pseudo − Σb_out` (the correct form is pinned by the branch's own test, `g1_stealth_tests.cpp:1661-1662`); (c) the output owner is derived `owner_pub.child(sha256(nonce))` (`wallet.cpp:2652/2666-2667`) instead of the receive path's `child(child)` (`stealth_receive.hpp:108-113`) — the receiver could never derive the spend authority. Three independent failures on the flagship user flow is the strongest possible signal that the wallet path was never exercised against the evaluator; the tests drive consensus with hand-built operations.

**A-6. Client wire drift makes ops 91-94 unusable from JS and Python.** JS: all four serializers append `extensions: set(future_extensions)` (`bitsharesjs lib/serializer/src/operations.js:2345/2357/2367/2378`) which the C++ reflect list does not contain (`key_sidechain.hpp:107-114`) — every JS-built op 91-94 carries a trailing byte core rejects, and JS cannot parse core's bytes. These definitions were hand-added, violating the workspace's own cardinal rule (never hand-edit `operations.js`; regenerate from the reflector). `ChainTypes.js` still carries stale Track-B ids occupying slots 86-94 (`oracle_create: 86` … `oracle_bond_release: 94`) with shadow-duplicating stealth ids 86-90 — the sidepath ops have no ids at all. Python: the four classes (`bitsharesbase/operations.py:2061-2138`) serialize only `fee/from/to/amount/extensions` with wrong types (`from` as an account ObjectId instead of a 20-byte hash) — copy-paste stubs. No wire-corpus case exists for ops 86-94 in any repo, so nothing would catch this.

## B. Important findings

**B-1. op92 `key_to_blind_transfer` deposit side is unverified.** Outputs are excluded from the signed digest (malleable by any relayer), never checked against `blind(bf, amount)` (no `verify_sum`), range proofs never verified, no `allow_confidential()`/transfer-restricted/whitelist checks, no `fee.asset_id == amount.asset_id` assert (unit-mixing in the kbo debit), and no size caps on `range_proof`/`encrypted_memo`/`recovery_proof`/`signature` — the exact REPAIR-50 griefing class, regressed.

**B-2. `fee.asset_id` is not signed in ops 91/92/94.** The digests pack only `fee.amount`; a signature can be retargeted to another asset (cross-asset replay when nonces align; fee-pool drain via the mutated asset).

**B-3. The version ladder jams after V2 sunset.** op108 accepts only `proof_version == V1 || V2` (`stealth_evaluator.cpp:2070-2072`) yet requires `== V3` after V2 sunset (`:2094-2096`) — unsatisfiable; meanwhile the turnstile hard-pins `new_proof_version = V2` (`:1089-1090`, comment predating V3) and ops 40/41 refuse post-fork outputs. Net: after V2 sunset there is no explicit exit for post-fork balances, and turnstile-migrated V2 outputs are frozen. The error messages even say "use turnstile re-proof to V3" — which the turnstile cannot do.

**B-4. No BSIP-158 spec, and the number is taken.** The workspace's recorded BSIP-158 is *deferred future scope with different content* (name re-sale/HTLC — `BTS-KA-1_..._Spec.md:304/655`, `TODO.md:1064`, `PLAN.md:587`). The four ops' semantics live in a commit message. There are no AX gates, no `proposal_evaluator` overloads for 91-94 (an undecodable-block hazard by the code's own R2-CB-01 rationale at `proposal_evaluator.cpp:371-373`), no `operation_printer` cases, and no `database_api` recognition/nullifier collection for op92/93 activity.

**B-5. A known-failing supply assertion was waved through.** Commit 38592ffe landed with `"check total_balances == current_supply has failed [999999995000000 != 1000000000000000]"` — off by exactly one 5×PRECISION fee — dismissed as "pre-existing on HEAD via git stash". This is the same accounting family ops 92/93 break, and it matches the fixture comment "Do NOT generate a block here to avoid supply check issues". The program's own rules say a waved-through failure is not a pass.

## C. Minor / hygiene (verified)

- The spend_auth verifier accepts zero responses via dead code (`stealth_proof.cpp:1433` — `if( BN_is_zero( r[i] ) == 0 && false ) {}`), breaking the `0 < s < n` discipline used everywhere else.
- op39's gate charges 512 µs more than its apply counts (`confidential_evaluator.cpp:67` vs `:145`) — up to ~51 ms/block of un-modeled work.
- The README claims `stealth_swap_disabled_tests: 6/6` but f681c553 deleted that file; stale tag strings survive everywhere ("tag 112-116" in latch messages, "ops 126-129" in fee_schedule.hpp); core's wire corpus still carries fixtures for deleted ops.
- Recognition is AES-CBC (`fc::aes_encrypt`) with a 64-bit check field, not AEAD — one more reason S6's ML-KEM-1024 + AES-256-GCM replacement should not slip.

## D. What the deep-dive verified as sound

Worth stating plainly, because it is the bulk of the subsystem: the CLSAG-adaptation ring (three responses per member, pseudo-output binding leg), the Fiat–Shamir transcripts ("G1RM" ring message binding version, counts, asset, image, ring list, pseudo-outputs, outputs, fee; "G1BPr/G1BPf" chained BP+ transcript; strict scalar parsing; duplicate-member rejection; zero-challenge fail-closed), the F-03 pseudo-output exclusion from range proofs, the dual-version nullifier burn with the V3→V1 pivot (every ring spend intersects on the V1-domain image, which is what makes cross-version double-spends impossible on the *ring* paths), REPAIR-10's member_owner_keys binding closing the index-splitting attack, the ViewKey tally-only property, and secrets hygiene (`OPENSSL_cleanse` + fence, RAII guard, entropy gate, wallet log-hygiene test). The ring core is well built. The failures concentrate where the workspace's "commits ≠ correctness" rule predicted: integration paths never exercised end-to-end (turnstile, op108 ladder, wallet) and the brand-new ops.

The K3 assessment is also sharpened, not changed: all base points are fixed globals (the Elements H constant, per-version J1/J2 from fixed seeds, 64 fixed BP generators — `stealth_proof.cpp:273-324`), so a CRQC's recovery of ~7 discrete logs is a **one-time precomputation that then solves every spent output ever**, rather than per-output work.

## E. Revised bottom line and ordered fix list

**Do not cast either committee vote — `stealth_active` or `pq_key_addressing_active` — until A-1 through A-6 close.** The activation gates are this program's own design working as intended; use them. Inherited branch defects (A-4, A-5, B-3) and new sidepath defects (A-1..A-3, A-6, B-1, B-2) both sit behind unset latches today, which is the only reason this is not an emergency.

1. **op93**: wire `stealth_verify_recovery_proof` (the function the TODO names), add the owner check and `verify_sum`, debit `confidential_supply`, tag nullifiers V1/V2 correctly, make `spent` semantics uniform across all spend paths (or remove the balance), and add op93 to the cross-path respend tests. Until then, make the evaluator throw unconditionally — fail-closed, exactly as Track-B was handled.
2. **op92**: bind `outputs` into the signed digest, verify commitments against the amount, verify range proofs, enforce asset policy and fee/amount asset equality, cap payload sizes.
3. **Gate policy**: require `is_stealth_active()` for ops 92/93 (no new blind value enters lane C except through the ladder), and add the BSIP-141 conditional to them regardless.
4. **Sign `fee.asset_id`** in all three digests.
5. **Turnstile**: burn the consumed opening's images in `do_apply`; regression-test turnstile-then-respend.
6. **Ladder**: allow V3 in op108's version assert; make the turnstile migrate to the surviving version instead of pinning V2.
7. **Wallet**: fix the three V3 bugs and add an end-to-end wallet→evaluator→receive round-trip test; resolve the 5×PRECISION supply anomaly instead of waving it.
8. **Clients**: regenerate `operations.js` from the reflector (removing the hand-added `extensions`), purge stale Track-B ids from `ChainTypes.js` and add 91-94, replace the Python stubs with real serializers for ops 90-94, and add wire-corpus cases for 86-94 in all three languages — then run the byte-identity gate over them.
9. **Spec**: write the real BSIP-158 (or renumber — 158 is recorded as deferred name-re-sale/HTLC scope), with AX gates, proposal-evaluator overloads, printer and API cases.
10. **Hygiene**: fix the spend_auth dead code, the op39 work-accounting asymmetry, the stale tag strings, and the README (deleted swap suite, floor value, fc pin); re-run `check_js_operations_sync.py` and the corpus checks as gates, not suggestions.

The design conclusions of the body are unchanged: the scheme choices are right, the composition on the ring/proof core is sound and honestly labeled, swaps need a decision (restore behind the latch or formally retract S1 §7), the containment layer still needs to exist before any vote, and the 3-second/DPoS envelope holds — 15 ring-16 transfers per block is the honest capacity number, and it is enough for this chain's real traffic.
