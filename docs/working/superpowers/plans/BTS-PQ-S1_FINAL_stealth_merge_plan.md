# BTS-PQ-1 Supplement S1 — FINAL merge plan: `bsip2-stealth` → `post-quantum-bitshares`

**Status:** Final, conversation-reconciled, source-verified. Supersedes the earlier `BTS-PQ-S1_merge_bsip2-stealth_implementation_plan.md` draft.
**Audience:** Nemotron 3.5 120B-A12B agentic build system in the `bitshares-pqc` opencode workspace. Implement without assistance given `AGENTS.md` (the constitution). Read `AGENTS.md` completely before Task 0.1.
**Verification discipline:** Every claim marked **[verified]** was checked by the plan author against the live clones at the SHAs in §1 on 2026-12-31. Every claim marked **[verify]** must be re-checked by you against the tree before relying on it, with the check pasted into the commit evidence block. Tips are identical to the prior draft's analysis SHAs, so the collision and conflict tables carry forward; still re-run the trial merge (Task 2.1).

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:executing-plans` (or `subagent-driven-development`). Steps use checkbox (`- [ ]`) syntax. One logical change per commit. Never merge to `post-quantum-bitshares` while EXT-1 (two human reviewers) is open.

---

## Goal

Merge `litepresence/bitshares-core` branch `bsip2-stealth` (tip `2defb693`) into the `post-quantum-bitshares` lineage (tip `caf79ec9`) as a true `git merge` (never a transplant, never a squash); carry consequences into bitshares-fc (no code change), bitsharesjs and python-bitshares; resolve every collision deterministically; gate stealth activation by a one-way committee latch; **remove the stealth swap entirely** (reserved fail-closed tag); and keep the parity subsidy funded through the transparent-market path.

## Architecture (three decisions binding from the design conversation)

1. **No stealth swaps.** `stealth_pool_exchange_operation` is carried at its merged tag **117 as a permanently reserved, fail-closed slot** (no registered evaluator). It is never renumbered and never reused (append-only law). Rung-2 swap work package S14 is deleted. Rationale: the swap was the only amount-transparent op in the stealth set (public `amount_to_sell`, public reserves), it polluted the confidential decoy set, and it was the largest discrete-log soundness surface. Removing it makes the output set uniformly confidential and simplifies V5 to ring + range proof + kernel.
2. **Parity subsidy survives.** The parity pool is funded by the **transparent DEX market-fee path** (`db_market.cpp::pay_market_fees → stealth_parity_route_fee`, opt-in gated), independent of the swap **[verified]**. Removing the swap reduces inflow but does not defund the crowd-building engine. Do not touch that path.
3. **KA-1 is the identity foundation; the key↔blind bridge is the next work package, not this merge.** KA-1 (ops 81–83, `key_balance_object` 1.23) is already shipped **[verified]**. "True blind accounts" requires bridging key balances into/out of the blind pool so ramps stop touching named accounts; that is WP-S16 (§12), explicitly out of S1 scope.

**Tech stack:** C++20 / CMake / Boost.Test (core); fc submodule (`pq_gated`, `pq_format`, pin `75879cee`); Node 20 (bitsharesjs); Python 3.12 (python-bitshares).

**Spec of record for the feature:** `docs/deliverable/BTS-PQ-1-S1_R6_PQC_TrueStealth_Audited_Final_Draft.pdf` (S1 Rev 6), **as amended by the deviation register §6 of this plan**. This plan governs the *merge*. Where S1 Rev 6 and this plan differ, §6 wins for execution and must be filed in the branch README and `docs/deliverable/retractions.md`.

**Precedence insertion (Task 11.2):** insert S1 into the `AGENTS.md` precedence table **directly below BTS-KA-1 (Rank 4)** → S1 becomes Rank 5; A3-plan→6, A2→7, A1→8, Audit Plan→9, Skills→10. This plan sits in the implementation-plan tier immediately below S1. (The prior draft said "below A3"; that is superseded because KA-1 now ships at Rank 4 and S1 must not disturb it. Deviation D-9.)

---

## 0. Scope boundary (binding)

**In scope:** everything for the merged tree to build, replay, test, serialize and be audit-gated, with activation owned by the committee, **plus swap removal**. This is S1 work package S1 realised as a merge, the client-library registration of the new operation types, and the swap excision.

**Out of scope (do not start; add to TODO.md as `WP-S2+` if absent):** ML-DSA-87 seal primitive (S2), V4 sealed custody (S3), turnstile ladder (S4), containment machinery (S5), PQ recognition memo (S6), fee recalibration (S7), metrics (S8), formal models (S9), lattice track (S11–S15), **key↔blind bridge (S16)**, BSIP-141 revision text beyond the Task 12.5 pointer. **No new cryptographic primitive is written under this plan.** Lattice/crypto the agent cannot verify is tagged `frontier` and bowed out (AGENTS.md).

**Invariants (restated user requirements):**

| ID | Invariant | Verified by |
|---|---|---|
| INV-1 | Tags 0–85 byte-for-byte frozen (0–77 classical, 78–85 PQ incl. KA-1 81–83 and PWND 84/85) | AX-MS-1 |
| INV-2 | No operation, object type or ext index moved or reused relative to any lineage that shipped it; tag 117 reserved, never reused | AX-MS-1 |
| INV-3 | Before the committee votes, merged chain behaves identically to PQ lineage: no stealth op accepted, no stealth field serialized, no Track-B op accepted, no swap accepted at any time, no maintenance sweep runs | AX-MS-3, AX-MS-4, AX-MS-9 |
| INV-4 | Stealth activates only by one-way committee vote, only after PQ serialization active and the compile-time floor passed, and only after S3+S5 readiness (G2) | AX-MS-2 |
| INV-5 | Historical blocks containing operations 39, 40, 41 repack byte-identically | AX-MS-5 |
| INV-6 | JS byte-identical to core for ops 0–125; Python byte-identical for every op it implements (PQ ops + 86–125). Python 39/40/41 serializers are deferred (FIXME, D-7) | AX-MS-7 |
| INV-7 | The stealth swap is rejected at `push_transaction` and `proposal_create` at every block time, before and after activation | AX-MS-9 |

---

## 1. Lineage facts (all **[verified]** against the clones on 2026-12-31 unless noted)

Workspace layout: `/workspace/repos/{bitshares-core,bitshares-fc,bitsharesjs,python-bitshares}`; workspace root carries `AGENTS.md`. The `bitshares-pqc` remote == this workspace (`docs/deliverable/` + `docs/working/`), NOT a separate checkout (AGENTS.md note).

| Fact | Value |
|---|---|
| core PQ tip | `caf79ec9` (2026-12-30) = merge of `prunable-witness-nodes` into `pqb-pwnd-merge`. **Already contains KA-1 (81–83) and PWND anchor (84/85)** [verified operations.hpp:136–143] |
| core stealth tip | `2defb693` (2026-11-05) "fix(g1): REPAIR-57 op108 pool floor parity with op104" |
| Merge base | `fe7000cab0` (upstream develop) **[verify]** — shallow clones lack it; the trial merge (Task 2.1) confirms |
| fc pin | PQ & merged: `75879cee` ("default FC_PQ_REQUIRE_DUAL_VERIFIER=ON + liboqs 0.17"). Stealth never moved fc (base `0d43f159`); merged keeps `75879cee` [verified] |
| js PQ tip | `23e633db` ("regenerate operations.js with PWND ops 84/85 and anchor_record_v1") [verified] |
| py PQ tip | `395b326f` ("PWND operation classes … attest_anchor (84) and dispute_anchor (85)") [verified] |
| workspace master | `005aec6` per AGENTS.md **[verify]** `git rev-parse HEAD` of the pqc clone |
| KA-1 status | COMPLETE & merged on every repo (AGENTS.md). core intermediate KA commit `f87944ef` is an ancestor of `caf79ec9`; the live tip is `caf79ec9` [verified] |
| PQ activation | compile floor `HARDFORK_BTS_PQ_1_TIME = 1924992000` (2031-01-01, CORE_PQ_1.hf) is a release floor, NOT an activation path; latch `pq_serialization_active` (ext index 6), one-way, promoted at maintenance, `pq_activation_block_num` stamped [verified] |
| KA-1 activation | floor `HARDFORK_BTS_KA_1_TIME = 1932768000` (2031-04-01, BSIP_154.hf); latch `pq_key_addressing_active` (ext index 18) [verified] |
| Stealth activation (to replace) | `HARDFORK_STEALTH_TIME = 1893456000` (2030-01-01, STEALTH.hf); header documents "18 direct HARDFORK_STEALTH_PASSED sites plus 22 stealth_passed() call sites"; wrapper `stealth_passed(const database&)` at `stealth_evaluator.cpp:85–87` returns `HARDFORK_STEALTH_PASSED(head_block_time())` [verified] |
| Track-B dates (hazard) | H2_BONDS `1888185600` (2029-11-01), H2_GATEWAY `1890777600` (2029-12-01), H2_PRICE `1893456000` (2030-01-01), ORACLE (2030-01-01) — all **before** PQ fork; naive merge auto-activates them. Fail-closed required [verified] |
| Blind-op policy conflict | PQ `confidential_evaluator.cpp` throws "New blind/CA operations disabled after BTS-PQ-1 hard fork activation" for ops 39/40/41 once `is_pq_serialization_active()`. Stealth deposits ride op 39. S1 retraction 2 supersedes the hard disable with the version ladder "travelling its own vote" |
| History-bearing plain fields | Stealth appended `vector<blind_factor_type> per_output_openings` as a **plain** field to `transfer_to_blind_operation` (39, confidential.hpp:164) and `blind_transfer_operation` (**41**, :251), and to their FC_REFLECT lists (:282, :286). **NOT on `transfer_from_blind` (40)** [verified]. fc raw pack writes a size varint even for an empty vector → every historical 39/41 would gain a byte |
| Gated-field mechanism | `fc::raw::pq_gated<T>` in `bitshares-fc/include/fc/io/pq_format.hpp` (pin 75879cee): zero bytes in `pq_format::legacy`, full bytes in `current`; thread-local format defaulting to legacy; `scoped_pq_format` RAII [verified] |
| `pq_public_key_type` tags | 0=ML-DSA-87, 1=ML-DSA-65 (reserved, throws), 2=SLH-DSA, 3=SHA-256 commitment (32B), **4=HQC (reserved, throws)**, **5=FN-DSA (reserved, throws)** [verified pq_key.hpp:39–56]. Stealth key commitment must take **tag 6** (G5, §6) |
| Parity funding | `stealth_parity_route_fee` called from `db_market.cpp:2696` (transparent `pay_market_fees`, opt-in `parity_fee_share_enabled` + `stealth_passed`); swap-only `g2_route_market_fee_to_parity` (100% routing) is additional. `interval_routed` denominator maintained by both (EE-3fix) [verified] |
| Swap evaluator | registered at `db_init.cpp:168` `register_evaluator<stealth_pool_exchange_evaluator>()`; builder `stealth_pool_builder.cpp`; fee routing `stealth_evaluator.cpp:2317–2370, 2707–2760` [verified] |
| Object model from stealth | `blinded_balance_object` gains `(created_block)(created_time)(spent)`; `stealth_status_object` singleton at genesis; new `stealth_nullifier_object` |
| Status reflect defect (G8) | `stealth_status_object::v2_sunset_time` declared (stealth_object.hpp:182) but **absent from FC_REFLECT** (small_objects.cpp:107–120) and unused in stealth_evaluator.cpp. `diverged_assets`/`pending_parity_votes` ARE reflected (:117). Only `v2_sunset_time` is omitted [verified] |
| Supply accounting (G1) | `stealth_status_object::blinded_supply_shadow` is **per-asset, not per-version**; no `classical_ceiling` field exists yet (that is S5). Cross-lane solvency is an open S5 requirement (§6, §12) [verified] |
| `GRAPHENE_CURRENT_DB_VERSION` | `"2"` on PQ; `"20230906"` on base/stealth. Merged → `"3"` |
| Open PQ BLOCKERs (context) | AGENTS.md lists BLOCKER-3 (macro-only PQ gates), BLOCKER-5 (recovery_commitment tag 80 fee-taking no-op), BLOCKER-6, AR9-009, AR9-019 (JS scoped_pq_format default). These are PQ-lineage issues; do not regress them; the stealth latch must be a real on-chain latch (not macro-only) to avoid inheriting BLOCKER-3's defect |

---

## 2. Collision register and reconciliation (binding, deterministic)

Resolution rule: **the lineage that has shipped keeps its numbers; the other shifts uniformly.** PQ tags 78–85 are shipped (incl. KA-1 81–83, PWND 84/85) and regenerated into JS/Python; stealth has never deployed. PQ keeps 78–85; every stealth-lineage identifier shifts.

### 2.1 Operation tags

Merged `graphene::protocol::operation` variant: **0–85 = PQ unchanged**, **86–125 = stealth-lineage 78–117 shifted +8** (relative order preserved, one uniform shift). Final size **126** members (0–125).

| Merged tag | Operation | Lineage tag | Class |
|---|---|---|---|
| 78–85 | `unblind_to_pq_account`(78) `account_migrate_pq`(79) `recovery_commitment`(80) `key_transfer`(81) `key_claim`(82) `key_account_create`(83) `attest_anchor`(84) `dispute_anchor`(85) | PQ | PQ, unchanged |
| 86–111 | `oracle_create` … `issuance_exit_request` (26 ops) | stealth 78–103 | Track-B, fail-closed |
| **112** | `stealth_transfer_operation` | stealth 104 | Stealth, active |
| **113** | `freeze_blind_operation` | stealth 105 | Stealth, active |
| **114** | `turnstile_reproof_operation` | stealth 106 | Stealth, active |
| **115** | `parity_review_operation` | stealth 107 | Stealth, active |
| **116** | `stealth_explicit_spend_operation` | stealth 108 | Stealth, active |
| **117** | `stealth_pool_exchange_operation` | stealth 109 | **RESERVED — fail-closed, NO evaluator (swap removed)** |
| 118–125 | `oracle_foreign_publish`(118) `accs_declare_gateway`(119) … `accs_claim_griefing`(125) (8 ops) | stealth 110–117 | Track-B, fail-closed |

**Five active stealth operations: 112–116.** Tag 117 stays in the variant (removing a middle member would renumber 118–125, violating INV-2) but has no registered evaluator → rejected by `apply_operation` ("No registered evaluator for operation"). S1 Rev 6 §6 named 118–123 for stealth; that reserved no slots for PQ 78–85 and is superseded (D-2). The swap removal is D-10.

### 2.2 Object types, space 1 (`1.x`, protocol)

`1.23 key_balance` stays (KA-1) [verified types.hpp:418]. The twenty Track-B object types shift **+1** (stealth 1.23–1.42 → merged 1.24–1.43): `oracle` 1.24, `reference_asset` 1.25, `vault` 1.26, `vault_bond` 1.27, `producer_bond` 1.28, `vault_challenge` 1.29, `oracle_dispute` 1.30, `winddown_vault` 1.31, `winddown_claim` 1.32, `reward_pool` 1.33, `guard_state` 1.34, `tripwire_state` 1.35, `recovery_state` 1.36, `seasoning` 1.37, `reserve` 1.38, `offset_pool` 1.39, `accs_gateway` 1.40, `accs_orderbook` 1.41, `accs_offer` 1.42, `accs_consumed_tx` 1.43.

### 2.3 Object types, space 2 (`2.x`, implementation)

`2.19 registry_object` and `2.20 anchor` stay (PQ/PWND) [verified chain/types.hpp:51–52]. `stealth_nullifier` → **2.21**, `stealth_status` → **2.22**.

### 2.4 `chain_parameters::ext` member indices (CORRECTED — PQ ends at 18, not 22)

PQ ext has **19 members, indices 0–18** [verified chain_parameters.hpp:94–116, 224–244]:

| Index | Member | Index | Member |
|---|---|---|---|
| 0 | `updatable_htlc_options` | 10 | `pq_witness_deadline` |
| 1 | `custom_authority_options` | 11 | `pq_protected_profile_active` |
| 2 | `market_fee_network_percent` | 12 | `pq_migration_percent` |
| 3 | `maker_fee_discount_percent` | 13 | `pq_exit_window_seconds` |
| 4 | `pq_signature_data_fee` | 14 | `pq_activation_block_num` |
| 5 | `maximum_signature_data_size` | 15 | `pq_confidential_disabled_time` |
| 6 | `pq_serialization_active` | 16 | `pq_canary_public_key` |
| 7 | `disabled_pq_schemes` | 17 | `pq_canary_signature` |
| 8 | `pq_emergency_sunset` | 18 | `pq_key_addressing_active` |
| 9 | `pq_authority_deadline` | | |

Merged appends (stealth's two new members were indices 4/5 in its own lineage; on merge they append after PQ's 18):

| Index | Member | Origin |
|---|---|---|
| 19 | `allow_public_reference_asset_creation` | stealth (was 4) |
| 20 | `oracle_guard_delay_sec` | stealth (was 5) |
| 21 | `stealth_active` | **new latch (Task 4.1)** |

`extension<T>` packs `unsigned_int(count)` then `(which, value)` only for set members; `which` = position in FC_REFLECT. Unset members cost zero bytes (replay-safe); **index is consensus-critical once set.** **[verify]** the full 0–18 list against the merged FC_REFLECT before editing.

### 2.5 Operation-count / registry consequences

`fee_parameters` derives from the operation list (`fee_schedule_type::transform_to_fee_parameters<operation>`); fee tags follow automatically. **Tag 117 still gets a fee_parameters entry** (priceable) even though never accepted. Update hard-coded counts: `tooling/check_operation_tags.py`, `docs/working/operation-tags.csv` (rows end at 85 today **[verify]**), `tests/fuzz/hf_visitor_fuzz.cpp` comment, and any `operation::count()` literals **[verify]** `git grep -n 'operation::count\|126\|== 86\|< 86'`. Error codes derive as `3040000 + 100 * operation::tag<op>::value` and shift automatically; confirm JS/Python carry no hard-coded copies **[verify]**.

---

## 3. Swap removal (binding — D-10)

**Decision:** no stealth swap engine. The swap is the only amount-transparent stealth op; it leaks trade size/reserves, pollutes the confidential decoy set with known-amount outputs, and carries the largest DL soundness surface. Remove it; keep the tag reserved.

Mechanics (all in the merge or dedicated post-merge commits):

1. **Variant:** keep `stealth_pool_exchange_operation` at tag **117** (do not delete the member; do not renumber 118–125).
2. **Evaluator:** in `db_init.cpp` do **not** register `stealth_pool_exchange_evaluator` (drop line 168). `apply_operation` then rejects op 117 with "No registered evaluator for operation" — fail-closed at every block time, exactly like the evaluator-less Track-B ops.
3. **Proposal visitor:** the `stealth_pool_exchange` overload in `proposal_evaluator.cpp` asserts the fail-closed predicate (Task 6.1) so `proposal_create` rejects it too.
4. **hardfork_visitor:** place tag 117 in the fail-closed set (returns false unconditionally), NOT in `stealth_ops`. It must belong to exactly one typelist (tag ≥ 55 dispatch law).
5. **Fee routing:** the swap-only `g2_route_market_fee_to_parity` and its calls (`stealth_evaluator.cpp:2317–2370, 2707–2760`) become dead. Remove them in a dedicated cleanup commit (Task 3.4). **Do not touch** `stealth_parity_route_fee` or `db_market.cpp:2696` — the transparent-market parity funding survives and is the crowd-building engine.
6. **Builder:** `stealth_pool_builder.cpp/.hpp` becomes reference-only dead code; keep it compiled (namespaced, no evaluator references it) or remove in the cleanup commit. Prefer removal to shrink consensus surface; if removal cascades, keep compiled-but-dead and file FIXME.
7. **Fee schedule:** retain a priceable fee entry for 117; the activation fee-precondition (§4.2 rule 4) checks the **five** active ops 112–116, not six.
8. **Tests:** convert every op-109/117 swap test in `g1_stealth_tests.cpp` and related suites into a fail-closed assertion (rejected at `push_transaction` and `proposal_create` before AND after activation, at any block time). Add `stealth_swap_disabled_tests`.
9. **Clients:** JS/Python still serialize tag 117 (reserved) but expose **no wallet method** to build it; ChainTypes/objectids mark 117 reserved.
10. **Docs/WP:** delete S14 (V5 swap) from the work-package index; update whitepaper/BSIP tag tables and remove swap claims; file D-10 in README + retractions.md.

**Economic note:** removing the swap removes its 100%-routing inflow. The transparent-market opt-in share remains. If the committee wants to restore inflow volume, raise the opt-in `parity_fee_share` (a committee parameter, not a consensus change) — never re-add the swap.

---

## 4. Activation design (binding)

### 4.1 Predicate

Add to `graphene::chain::database` (next to `is_pq_serialization_active`, impl in `db_block.cpp`):

```cpp
/// BTS-PQ-1 Supplement S1: stealth activation. Mirrors is_pq_serialization_active():
///  (1) compile-time release floor HARDFORK_STEALTH_TIME -- never an automatic path;
///  (2) one-way committee latch chain_parameters::ext::stealth_active;
///  (3) prerequisite: PQ serialization active (S1 §6).
bool is_stealth_active() const;
```

Definition: `HARDFORK_STEALTH_PASSED( head_block_time() ) && is_pq_serialization_active() && get_global_properties().parameters.get_stealth_active()`. **No serialization format may ever be selected from this predicate** (GOV-4: formats key only on recorded heights). It gates evaluators, maintenance sweeps, the fee schedule and hardfork visitors only. This is a real on-chain latch, not a macro-only gate (avoids inheriting BLOCKER-3).

### 4.2 Committee vote rules (`committee_member_update_global_parameters_evaluator`)

Style of existing latches (evaluate: throw; apply: `carry_field_if_omitted` + re-set):

1. **One-way.** If current `stealth_active` true and proposal omits it or sets false → throw new `stealth_activation_latch` (add to `exceptions.hpp`).
2. **Setting true requires all of**, else throw naming the failed precondition:
   - `current_params.get_pq_serialization_active()` already true;
   - `d.head_block_time() >= HARDFORK_STEALTH_TIME`;
   - `PQ_DISABLE_CONFIDENTIAL_BIT` (0x40) **not** set in `disabled_pq_schemes` (BSIP-141 exit-window and S1 ladder are mutually exclusive);
   - effective fee schedule contains a fee entry for each of the **five** active stealth ops (`current_fees->exists<stealth_transfer_operation>()` … `stealth_explicit_spend_operation`), so activation never produces an unpriceable op.
3. **Symmetric exclusion.** Reject any proposal newly setting `PQ_DISABLE_CONFIDENTIAL_BIT` while `stealth_active` true.
4. **Readiness gate (G2, binding governance).** `stealth_active` MUST NOT be voted until WP-S3 (sealed custody) and WP-S5 (containment) acceptance gates are green. Until those WPs land, the latch stays unset. This is enforced by (a) the stop-rule §10, (b) activation-readiness checklist AX-MS-2, and (c) S3/S5 adding further evaluator preconditions (seal-present, containment-present) to this same evaluator. Rationale: re-enabling ops 39/40/41 post-PQ without seals+containment is strictly worse than the BSIP-141 disable it replaces.
5. `chain_parameters::validate()`: nothing (booleans need no bound). JSON/RPC exposure follows from the reflect list.

### 4.3 Gate replacement sites

- Wrapper `stealth_passed(const database&)` (`stealth_evaluator.cpp:85–87`, 22 call sites) → call `d.is_stealth_active()`.
- The 18 direct `HARDFORK_STEALTH_PASSED(...)` sites **[verify]** `git grep -n 'HARDFORK_STEALTH_PASSED' libraries/` → convert to wrapper. After the task the macro appears only in `STEALTH.hf`, `database::is_stealth_active()`, the committee evaluator and tests.
- `hardfork_visitor`: add `bool stealth_active = false;` + `set_stealth_active(bool)` next to the PQ flag; `stealth_ops` returns it; tag 117 in the fail-closed set (§3.4). Single production caller (`custom_authority_evaluator.cpp:48–49`) sets both flags.
- `proposal_operation_hardfork_visitor` (`proposal_evaluator.cpp`): the five active stealth overloads assert `d.is_stealth_active()`; the swap overload asserts fail-closed; the "Unable to define fees for stealth … prior to the stealth hardfork" block keeps the time-floor test (fees priceable before the vote).
- Maintenance sweeps in `db_maint.cpp` (`stealth_maybe_record_activation`, `stealth_reconcile_supplies`, `stealth_parity_maintenance`): internal gate → `is_stealth_active()`. **Maintenance order is consensus-critical: PQ anchor phases first, stealth sweeps appended after** (new work appends).

### 4.4 Blind operations 39/40/41 after the merge

In `confidential_evaluator.cpp`, each of the three BSIP-141 Phase-1 blocks becomes:

```cpp
// BSIP-141 Phase 1 stands unless the committee voted the S1 version ladder live
// (S1 retraction 2: the ladder travels its own vote).
if( d.is_pq_serialization_active() && !d.is_stealth_active() )
   FC_THROW_EXCEPTION( fc::exception,
      "New blind/CA operations disabled after BTS-PQ-1 hard fork activation" );
```

Latch unset → byte-for-byte the PQ rule. Latch set → stealth evaluator logic applies. The stealth side's `stealth_check_blind_gate` blocks for 39/40/41 (`confidential_evaluator.cpp:52,174,260`) become `d.is_stealth_active()`. Keep stealth's SUP-03 assert (`o.amount.asset_id == o.fee.asset_id`).

### 4.5 Time floor

`HARDFORK_STEALTH_TIME` must move to `1940630400` (2031-07-01 = PQ fork + 181 days, satisfying S1 §6 "no earlier than Fork 1 + six months"; placeholder `1893456000` is 365 days **before** PQ). Changing a placeholder hardfork time requires two named human reviewers in the trailer (EXT-1). If reviewers unavailable: do **not** change the literal; file `FIXME-<sessionID>-<timestamp> HARDFORK_STEALTH_TIME placeholder predates HARDFORK_BTS_PQ_1_TIME` and proceed — the §4.2 prerequisite already prevents activation before PQ. (D-7 resolves S1's internal inconsistency: the ordering rule wins over "placeholder retained".)

---

## 5. Serialization gating of history-bearing fields

- **Task 5.1:** in `confidential.hpp` change both `per_output_openings` members (ops 39 and 41) to `fc::raw::pq_gated< std::vector<blind_factor_type> >` (field stays last in struct and FC_REFLECT). Update every use site in `confidential.cpp`, `confidential_evaluator.cpp`, `libraries/wallet/` to `.value`. `#include <fc/io/pq_format.hpp>`. Op 40 untouched (D-3).
- **Task 5.2:** in the three blind evaluators assert `per_output_openings.value.empty()` unless `d.is_stealth_active()` ("per_output_openings requires stealth activation"). Wallet `blind_transfer`/`transfer_to_blind` refuse to set per-output openings while the node reports stealth inactive.
- **Task 5.3:** add `tests/replay_vectors/` for historical 39/40/41 pinned from pristine upstream `develop` bytes. Test `stealth_replay_vector_tests.cpp`: unpack in `pq_format::legacy`, repack, byte-compare; repeat in `current` with gated field empty; non-empty gated field in `current` differs from legacy only by appended bytes. Expected before Task 5.1: FAIL.
- Only the two history-bearing fields are gated here (D-6). New ops cannot exist pre-activation (evaluators reject; pre-merge nodes cannot parse their tags), so extra gating has zero replay benefit; revisit when V4 fields land in S3.

---

## 6. Deviation register (file each in branch README + `docs/deliverable/retractions.md`)

| ID | S1 Rev 6 / prior draft says | This plan does | Why |
|---|---|---|---|
| D-1 | "Transplant exactly the stealth subsystem; Track B reference" | Full `git merge`; Track-B carried, compiled, fail-closed | Request is a merge; first stealth commit is an inseparable squash; S1 §6 describes Track-B in the merged tree |
| D-2 | Stealth ops at 118–123 | 112–116 active, 117 reserved (§2.1) | 118–123 reserved no slots for PQ 78–85; S1 §6 delegates final numbers to merge reconciliation |
| D-3 | `per_output_openings` on "39 and 40" | On 39 and **41**; both gated; 40 untouched | Read from stealth diff of confidential.hpp [verified] |
| D-4 | `pq_seal` on "op 41" explicit leg | N/A here (seal is S2/S3) | 41 = blind_transfer; revealed-opening explicit leg is 40 = transfer_from_blind |
| D-5 | Activation = floor + pq_serialization_active | Adds committee latch `stealth_active` as third conjunct | User requirement; GOV-2 (compile times are floors, never activation paths) |
| D-6 | "Recognition" + stealth fields also gated | Only the two history-bearing fields gated | Zero replay benefit for extra gating; revisit in S3 |
| D-7 | Placeholder 2030 "retained" vs floor "≥ Fork1+6mo" | 2031-07-01 behind two-reviewer gate (§4.5); Python 39/40/41 serializers deferred (FIXME) | S1 self-contradiction; ordering rule wins. INV-6 narrowed to ops Python implements |
| D-8 | Stealth commitment "registers as tag 4" | **Tag 6** (family-paired per M.9); recorded for S2/S3, not implemented here | PQ reserves tag 4=HQC, tag 5=FN-DSA [verified pq_key.hpp:55–56]; tag 3 has its own SHA-256 reveal semantics. Two modes on one tag would alias |
| D-9 | Prior draft: S1 precedence "directly below A3" | S1 below **KA-1 (Rank 4)** → Rank 5 | KA-1 now ships; S1 must be subordinate to it |
| **D-10** | S1 ships `stealth_pool_exchange` (rung1 lane C; rung2 S14) | **Swap removed**; tag 117 reserved fail-closed; S14 deleted; parity funded via transparent market | Conversation decision: amount-transparent swap leaks size/reserves, pollutes decoy set, largest DL surface; cleaner engine (§3) |
| **D-11** | S1 AX-L0 "two audit firms engaged"; lattice verifiers "funded human work package … external audit" | **Internal audits only** via `skills/`; second independent lattice verifier is a `frontier` human WP the agent does NOT write; agent builds interface/harness/differential tests/vectors | AGENTS.md: Funding=Zero, one developer, no external auditors. Constitution wins |
| **D-12** | S1 §9 "ring sizes, count cap, work envelope … all unchanged" for V5 | V5 gets a **dedicated budget/state work package**; lattice proofs/commitments are orders larger/slower than BP+/Pedersen; do not assume the classical 750,000 µs envelope or 32 MB/M-output state carries over | G3: MatRiCT-lineage proof sizes and BDLOP commitment sizes break the inherited envelope |
| **D-13** | S1 containment treats `confidential_supply` as the bound | Require **version-segregated supply buckets / per-lane exit solvency** in S5; `blinded_supply_shadow` is per-asset today | G1: a lane-C K1 forgery could otherwise drain V4 deposits sharing the per-asset counter |
| **D-14** | S1 "status reflect intact" | Fix `v2_sunset_time` reflect omission in a post-merge commit (Task 6.4) | G8 [verified]: declared, unreflected; merge now owns the object |

**Security-target carry-forward (G6, binding wallet copy):** the discrete-log canary is a *detector*, not a reliable trigger — a quiet CRQC holder drains at the rate limit without submitting the canary proof. Containment (cap, rate limit, halt-safe delay, tripwire, freeze) is a *detect-and-respond, committee-trust* mitigation, not cryptographic prevention. Lane-C exits stay classical until sunset forces the turnstile; pre-V4 balances are forgeable in the migration window. Wallets must say: amounts private for unspent outputs only; spent outputs recoverable by a CRQC; who-spent readable by a CRQC in V1–V4; ring transfers/swaps not quantum-safe until V5; exits/migrations PQ-authorized. **There is no stealth swap to market at all (D-10).**

---

## 7. Conflict resolution table (20 files, **[verified]** by trial merge of `2defb693` into `caf79ec9`; HEAD=PQ, theirs=stealth; re-confirm in Task 2.1)

| # | File | Hunks | Resolution rule |
|---|---|---|---|
| 1 | `libraries/app/database_api.cpp` | 1 | Union of includes (`pruning_policy.hpp`, `state_snapshot.hpp`, `stealth_evaluator.hpp`, `stealth_object.hpp`) |
| 2 | `libraries/app/include/graphene/app/database_api.hpp` | 1 | Union of includes (`key_balance_object.hpp`, `oracle_object.hpp`, `reference_asset_object.hpp`) |
| 3 | `libraries/chain/confidential_evaluator.cpp` | 3 | Keep every PQ BSIP-141 block wrapped per §4.4; keep stealth SUP-03 assert |
| 4 | `libraries/chain/db_init.cpp` | 2 | Union of includes; register PQ anchor pair + stealth evaluators **112–116 only**; **do NOT register `stealth_pool_exchange_evaluator`** (§3.2); register Track-B evaluators that exist (fail-closed) |
| 5 | `libraries/chain/db_maint.cpp` | 2 | Union of includes; PQ anchor phases first, stealth sweeps appended after (order consensus-critical) |
| 6 | `libraries/chain/db_notify.cpp` | 1 | Union of switch cases: `impl_registry_object_object_type`, `impl_anchor_object_type`, `impl_stealth_nullifier_object_type`, `impl_stealth_status_object_type` all `break` |
| 7 | `libraries/chain/include/graphene/chain/hardfork_visitor.hpp` | 2 | Union of typelists (`anchor_ops`, `pq_ops`, `oracle_ops`, `h2_*`, `stealth_ops`, `reserved_f_ops`); write `pq_ops` overload with a **single** `template<typename Op>` (removes PQ-tip duplicate, Task 0.3); `stealth_ops` returns new flag; **tag 117 in fail-closed set**; every tag ≥ 55 in exactly one list |
| 8 | `libraries/chain/include/graphene/chain/types.hpp` | 1 | Impl ids: registry 2.19, anchor 2.20, stealth_nullifier 2.21, stealth_status 2.22 |
| 9 | `libraries/net/message_oriented_connection.cpp` | 1 | Take HEAD (PQ GCM/legacy read path); stealth change is comment-whitespace only |
| 10 | `libraries/protocol/chain_parameters.cpp` | 2 | `validate()`: PQ block then `oracle_guard_delay_sec` bound; both getter bodies; exactly one closing namespace |
| 11 | `libraries/protocol/include/graphene/protocol/chain_parameters.hpp` | 3 | PQ 19 fields (0–18), then `allow_public_reference_asset_creation`(19), `oracle_guard_delay_sec`(20), `stealth_active`(21) appended last; same order in getters and FC_REFLECT |
| 12 | `libraries/protocol/include/graphene/protocol/operations.hpp` | 1 | PQ 78–85 first, then 40 stealth-lineage ops renumbered per §2.1 (final tags written in merge commit); 117 reserved |
| 13 | `libraries/protocol/include/graphene/protocol/types.hpp` | 1 | `1.23 key_balance`, then Track-B 1.24–1.43 per §2.2 |
| 14 | `libraries/protocol/transaction.cpp` | 1 | Take HEAD (PQ explicit `static_cast<fc::ecc::public_key>`); stealth change is comment text only |
| 15 | `libraries/wallet/operation_printer.hpp` | 1 | Union of overloads (PQ 78–85 + stealth 112/114/116 printers; **no swap printer**, 117 reserved) |
| 16 | `libraries/wallet/wallet.cpp` | 8 | Includes union. Keep stealth dual-key (ViewKey) memo derivation; write every `public_key_type → fc::ecc::public_key` as `static_cast<fc::ecc::public_key>(x)` exactly as PQ. **No swap wallet method.** Highest-risk textual merge; `g1_viewkey_wallet_tests` + `wallet_tests` must pass |
| 17 | `programs/js_operation_serializer/main.cpp` | 2 | Union: stealth two-parameter `js_name` template + enum→`"int64"` specialization + `init_impl(is_enum)`; PQ includes, `next_js_variant_id()`, every PQ specialization (`pq_gated`, `pq_public_key_type`, `pq_signature_type`, `sha384`, …) |
| 18 | `tests/CMakeLists.txt` | 1 | Union of both blocks |
| 19 | `tests/common/database_fixture.cpp` | 1 | Keep both balance-accounting loops (key balances, then stealth parity pool) |
| 20 | `tests/tests/wallet_tests.cpp` | 2 | Keep PQ anonymous-namespace helpers and stealth file-scope `wallet_method_name_collector` + its test case |

---

## 8. Tasks

Conventions for every task: build `nice -n 19 cmake --build _build --target <t> -j3`; test `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=<suite>`; one logical change per commit; commit body uses the A3 template exactly:

```
<type>(<scope>): <one-line summary>

Task: <task id>
Command: <exact command run>
Exit: 0
Cases: <number from test output>
Output (last 3 lines):
<last 3 lines pasted verbatim>
```

Consensus/crypto commits also carry `Reviewed-by: <name> (<role>)` for two named humans. If reviewers unassigned (EXT-1 open), commit on the working branch, do **not** merge to `post-quantum-bitshares`, leave the item `[ ]` in TODO.md annotated with the commit SHA (AGENTS.md: commit SHA ≠ completion).

### Phase A — Baseline and safety net (repo: bitshares-core)

- [ ] **0.1 Orient.** Read AGENTS.md, TODO.md, FIXME.md completely. Record `git rev-parse HEAD` for all four repos + workspace as audit baseline.
- [ ] **0.2 Baseline build of PQ tip.** `git checkout -b pqb-stealth-merge origin/post-quantum-bitshares && git submodule update --init libraries/fc` (pin must resolve `75879cee`). Build `chain_test`. Expected BUILD_EXIT=0, or compile error at `hardfork_visitor.hpp:120–121` naming a duplicated template parameter list. Run: `nice -n 19 cmake --build _build --target chain_test -j3`.
- [ ] **0.3 Fix PQ-tip artifact (only if 0.2 failed there).** Delete the duplicate `template<typename Op>` line; rebuild; commit `fix(core): remove duplicated template header in hardfork_visitor pq_ops overload`; file in FIXME.md with sessionID+timestamp.
- [ ] **0.4 Baseline tests.** Record BASELINE case counts: `pq_memo_tests p2p_node_tests operation_unit_tests governance_invariant_tests format_serving_tests activation_tests serialization_tests confidential_tests pq_hardfork_gate_tests` plus KA suites **[verify names]**.
- [ ] **0.5 Branch topology.** `git branch pqb-pre-stealth-merge` (rollback, never moved); keep working on `pqb-stealth-merge`. Add a "STEALTH→PQB MERGE — Baseline recorded <date>" block to TODO.md in the form of the PWND→PQB block (base SHAs, source SHA, merge base, rollback branch, working branch, baseline build/tests, guard checks).

### Phase B — Reconciliation registry before anything ships (repo: workspace)

- [ ] **1.1 Register tags.** `docs/working/operation-tags.csv`: rows 86–125 (`new` for 112–116; `reserved` for 86–111, **117**, 118–125). Update `tooling/check_operation_tags.py` expected set + success message; still assert 0–85 identical to CSV.
- [ ] **1.2 Reconciliation checker.** Create `tooling/check_merge_reconciliation.py` (no inline scripts). Parse `operations.hpp`, protocol `types.hpp`, chain `types.hpp`, `chain_parameters.hpp`; assert: 126 operations; 0–85 names equal pre-merge PQ; 112–116 the five active stealth ops in §2.1 order; **117 = stealth_pool_exchange reserved**; object ids and ext indices equal §2.2–2.4 (ext 0–18 PQ, 19/20/21 appended). Expected before merge: FAIL. Commit `build(tooling): merge reconciliation checker for bsip2-stealth (swap reserved)`.

### Phase C — The merge (repo: bitshares-core)

- [ ] **2.1 Merge and resolve.** `git merge --no-ff --no-commit origin/bsip2-stealth`; resolve the 20 files strictly per §7 (incl. swap excision in db_init/hardfork_visitor/printer/wallet); confirm `git diff --cached --diff-filter=D --name-status` empty (no deletions); confirm `git ls-tree HEAD libraries/fc` = `75879cee`. Commit as a merge commit whose body carries the evidence block and lists the 20 resolved paths. Must compile all libraries/programs; test-source fixes follow in Phase D.

### Phase D — Renumbering + swap excision (repo: bitshares-core)

- [ ] **3.1 Tag literals.** `git grep -n` every hard-coded tag 78–117 and strings `ops 104`, `104-109`, `tag 78`, `op 82`, `op108`, `op109` in `libraries/ tests/ programs/ tools/`; shift +8 per §2.1. Comments naming Track-B tags must name merged tags. Known pins **[verify]**: `tests/tests/merge_tag_order_tests.cpp:48–62`, `registry_wire_pin_tests.cpp:10–17`, `g1_stealth_tests.cpp:4217–4220, 6870–6873, 10273`. Error codes shift automatically; confirm JS/Python no hard-coded copies.
- [ ] **3.2 Object-id literals.** Shift Track-B `1.23`–`1.42` → `1.24`–`1.43` and stealth `2.19`/`2.20` → `2.21`/`2.22` in comments/tests/fixtures **[verify]** `git grep -n '1\.2[3-9]\.\|1\.[34][0-9]\.\|2\.19\.\|2\.20\.'`.
- [ ] **3.3 Tests.** Extend `merge_tag_order_tests.cpp` to assert §2.1 against both lineage tag tables (S1 collision audit); re-pin every stealth golden fixture to final tags; `check_merge_reconciliation.py` exits 0. Commit `test(core): re-pin stealth and Track-B tags to merged numbering (117 reserved)`.
- [ ] **3.4 Swap excision cleanup.** Remove `g2_route_market_fee_to_parity` + its calls and `stealth_pool_builder` dead code (§3.5–3.6); keep `stealth_parity_route_fee` and `db_market.cpp:2696` untouched. Convert op-109/117 tests to fail-closed assertions; add `stealth_swap_disabled_tests` (rejected at push_transaction + proposal_create, before/after activation, any block time). Commit `refactor(core): remove stealth swap engine; reserve tag 117 fail-closed; parity funded via transparent market`.

### Phase E — Committee-gated activation (repo: bitshares-core)

- [ ] **4.1 Latch field.** Add `optional< bool > stealth_active; ///< S1: stealth version ladder latched on (one-way)` **last** in ext (index 21), getter `get_stealth_active()`, name last in FC_REFLECT. Add exception `stealth_activation_latch`.
- [ ] **4.2 Predicate.** Implement `database::is_stealth_active()` per §4.1. Test first (`stealth_activation_tests.cpp`, new): false on fresh chain; true only after latch set + floor passed + PQ active.
- [ ] **4.3 Committee evaluator.** Implement §4.2 rules 1–3 (+ rule 4 readiness as documented gate); add `stealth_active` to `carry_field_if_omitted`. Tests: clearing throws `stealth_activation_latch`; setting true before PQ activation throws; with disable bit set throws; setting disable bit after stealth throws; without **five** stealth fee entries throws; valid proposal promotes at next maintenance.
- [ ] **4.4 Gate replacement.** Apply §4.3 to wrapper, direct macro sites, hardfork_visitor (117 fail-closed), proposal visitor, maintenance sweeps. Negative assertion: floor passed but latch unset → every stealth op rejected at push_transaction and proposal_create; swap rejected always. `stealth_maybe_record_activation` (`stealth_evaluator.cpp:242–277`) currently records constant `HARDFORK_STEALTH_TIME` and derives V1/V2 sunsets from it → must record `head_block_time()` at first maintenance after `is_stealth_active()` becomes true, so sunsets follow the vote, not the placeholder.
- [ ] **4.5 Blind operations.** Apply §4.4 to the three BSIP-141 blocks. Test: after PQ activation, before stealth vote, 39/40/41 still throw BSIP-141 exception (PQ behaviour preserved).
- [ ] **4.6 Test helper.** Add `activate_stealth(database_fixture&)`: sets `pq_serialization_active`, advances time past `HARDFORK_STEALTH_TIME` (same time-jump as `pq_hardfork_gate_tests.cpp:182`), sets the five stealth fee entries + `stealth_active`, generates blocks through next maintenance. Convert stealth suites (`g1_stealth_tests`, `g1_parity_legacy_tests`, `g1_receive_path_tests`, `g1_viewkey_wallet_tests`) to use it. Those suites reach the fork with `generate_blocks(HARDFORK_STEALTH_TIME)` at ~150 sites in `g1_stealth_tests.cpp` plus `g1_parity_legacy_tests.cpp:109`, `g1_viewkey_wallet_tests.cpp:958`; convert with one mechanical rewrite script in `tooling/` (never inline); cast the vote as a real proposal using `create_and_seat_committee_member()`, `seated_committee_members_`.
- [ ] **4.7 Time floor.** Apply §4.5 (change literal behind two-reviewer gate, or file FIXME).

### Phase F — Serialization gating (repo: bitshares-core)

- [ ] **5.1 Gated fields.** Per §5 Task 5.1 (ops 39 and 41 → `pq_gated<vector<blind_factor_type>>`, `.value` use sites).
- [ ] **5.2 Evaluator guard.** Per §5 Task 5.2.
- [ ] **5.3 Replay vectors.** Per §5 Task 5.3. Expected before 5.1: FAIL.

### Phase G — Fail-closed Track-B, swap, DB version, reflect fix (repo: bitshares-core)

- [ ] **6.1 Track-B fail-closed.** One predicate `bool track_b_enabled() { return false; }` (e.g. in `h2_activation.hpp`); assert at top of the five existing Track-B evaluators (`oracle_create/update/delete/publish`, `reference_asset_create` in `oracle_evaluator.cpp:91–339`) before their `HARDFORK_ORACLE_PASSED` checks; proposal-visitor overloads for every Track-B op (`proposal_evaluator.cpp:420–499`) assert the same; **swap overload asserts the same fail-closed predicate**. Lineage ops 86–111/118–125 without evaluators stay refused by `apply_operation`. Keep `.hf` files. Test: past every H2 date, each Track-B op AND the swap rejected.
- [ ] **6.2 Database version.** `GRAPHENE_CURRENT_DB_VERSION` → `"3"` with comment (new object types, blinded_balance fields). `git grep -n '"2"' tests/` confirm no test pins old value.
- [ ] **6.3 Genesis object.** Confirm `stealth_status_object` created at genesis with id `2.22.0`; genesis-enumeration tests pass.
- [ ] **6.4 Reflect fix (G8/D-14).** Append `(v2_sunset_time)` to the `stealth_status_object` FC_REFLECT in `small_objects.cpp` (append-last; object is new on merged chain, DB version bumps to "3", no history). **[verify]** the field is otherwise unused; if a sunset path needs it, wire it in S4. Add a state-hash regression test asserting the reflected field round-trips. Commit `fix(core): reflect stealth_status_object::v2_sunset_time (G8)`.

### Phase H — Compile repairs and core suite (repo: bitshares-core)

- [ ] **7.1 Compile.** Build `chain_test witness_node cli_wallet js_operation_serializer all_tests`. Fix merge-induced errors in touched files; never patch around a printer type error (A3 error table). Known fc difference: PQ fc changed `fc::sha256::hash<T>()`/`fc::sha384::hash<T>()` so trivially-copyable types are memcpy-hashed instead of raw-packed (`include/fc/crypto/sha256.hpp:27–36`); grep stealth sources for `fc::sha256::hash(` applied to a struct rather than bytes. `fc/crypto/elliptic.hpp` and `rand.hpp` are byte-identical to upstream; stealth's direct OpenSSL calls (`EC_POINT_*`, `BN_*`, `SHA256_*`, `RAND_bytes`) unaffected by PQ fc.
- [ ] **7.2 Core suite.** Run every BASELINE suite + `stealth_activation_tests stealth_replay_vector_tests stealth_swap_disabled_tests merge_tag_order_tests registry_wire_pin_tests g1_stealth_tests g1_parity_legacy_tests g1_receive_path_tests g1_viewkey_wallet_tests oracle_tests wallet_tests`. Record counts; any regression vs BASELINE blocks the phase.

### Phase I — bitsharesjs (repo: bitsharesjs, branch `js/pqs-client-stealth` from `post-quantum-bitshares`)

- [ ] **8.1 Regenerate.** Build `js_operation_serializer` in `_build`; run `python3 tooling/gen_js_operations.py` (real generator; splices C++ reflector output between generated-code markers; pass `_build` binary path explicitly — default points at `build/`). Gate with `python3 tooling/check_js_operations_sync.py` (`--check`). `tooling/build_js.sh` only builds the binary + writes `/tmp/operations_raw.js` for manual copy; `convert_operations.js`/`replace_operations.js` are legacy. **Never hand-edit `lib/serializer/src/operations.js`.** Confirm output contains ops 86–125, `pq_gated(array(bytes(32)))` on 39 and 41, the `stealth_active` ext member (index 21), `int64` for enum members, and tag 117 present-but-reserved.
- [ ] **8.2 Client checks.** Run `check_js_operations_sync.py` + JS suite; add ids 86–125 to hard-coded id maps in `lib/chain/src/ChainTypes.js` (lines 103–105, 142–149 on PQ tip) and inspect the second `st_operations` list at `lib/serializer/src/types.js:1552` **[verify]**; fix `types.js`/TS declarations only if generator output requires a new primitive wrapper. **No swap builder method.** Commit `feat(js): regenerate operations.js for merged stealth/Track-B ops (112-116 active, 117 reserved) and gated per_output_openings`.

### Phase J — python-bitshares (repo: python-bitshares, branch `py/pqs-client-stealth` from `post-quantum-bitshares`)

- [ ] **9.1 Operation classes and ids.** Add classes/ids for 86–125 following the 84/85 pattern (`bitsharesbase/operations.py` subclasses `GrapheneObject`; `bitsharesbase/operationids.py` positional list whose header still says 0–85 **[verify]**; `objecttypes.py` for 1.24–1.43 and 2.21–2.22 — confirm path **[verify]**). Mark 117 reserved; no swap wallet method. Python has no 39/40/41 serializers today → no gated-field change; file FIXME "Python cannot yet parse per_output_openings on 39/41" (D-7, INV-6 narrowed).
- [ ] **9.2 Tests.** Python serializer tests + PQ wallet tests (24 baseline **[verify]**) pass. Commit `feat(py): add merged stealth/Track-B operation classes and ids (117 reserved)`.

### Phase K — Wire byte-identity and replay

- [ ] **10.1 Cross-repo fixtures.** Generate from core (`tooling/gen_wire_fixtures.*`); verify byte identity with `tooling/check_wire_byte_identity.py` + `check_wire_fixtures.py` for 39/40/41 (legacy + current) and one instance each of 112–116 (and a reserved-117 serialization fixture).
- [ ] **10.2 Full suite and replay.** `tooling/full_ci.sh`; then nightly replay equivalent (`witness_node` replay of available block log) must stay green. Record replay scope in `build/evidence/replay-scope.md`. **A partial replay is not evidence.**

### Phase M — Resolve FINAL_AUDIT_REPORT_20261231.md findings (between K and L)

Resolve all 12 Critical defects and open items in `build/FINAL_AUDIT_REPORT_20261231.md` before merge to `post-quantum-bitshares`. Each fix: commit on working branch, annotation in TODO.md with commit SHA + what remains; never merge while EXT-1 open.

- [ ] **M-1 — P2P swapped session-key parameters (PT-04/05):** Confirm canonical ordering fix in `derive_p2p_session_key` (fc/hybrid.cpp) — both peers order shared secrets by peer public key byte comparison so IKM is identical regardless of call argument order. Re-run `p2p_pq_tests` 13/13.
- [ ] **M-2 — Cross-repo PQ memo wire format (DA-13):** Confirm C++ canonical flat `version(1)||sender_ek(1568)||kem_ct(1568)||nonce(12)||aead_ct` matches JS `pq_memo.js` and Python `memo.py`; sender_classical_pub + key_ids are metadata NOT on wire. Re-run `pq_memo_tests` 9/9 + cross-repo decrypt round-trip.
- [ ] **M-3 — Hybrid digest mismatch (DA-11):** Confirm C++ `pq_signature_store::hybrid_leg_digest()` = SHA-384("BTS-PQ-HYBRID/v1"||chain_id||tx_digest||classical_sig||key_id) matches JS/Python. Re-run `pq_authorization_tests` + Python `test_pq.py::TestPQHybridDigest`.
- [ ] **M-4 — Python pq_key_id hash mismatch (DA-20):** Confirm Python `bitsharesbase/pq/variants.py:481` uses SHA-384[:32] matching C++ `pq_key.cpp`. Re-run `test_pq_variants.py`.
- [ ] **M-5 — Dual verifier enforcement (PQ-DV-01/02/03):** Confirm `FC_PQ_REQUIRE_DUAL_VERIFIER=ON`, `verified()` fail-closed (primary && secondary), `db_block.cpp` FC_ASSERT on block production when unavailable. Re-run `pq_dual_verifier_test` 8/8 + `pq_signature_store_tests`.
- [ ] **M-6 — CBOMs committed (RS-05/CBOM-09):** Run `tooling/generate_cbom.py` for all 4 repos (core, fc, js, python); commit `cyclonedx.json` in each; fix CI `validate-cbom` paths.
- [ ] **M-7 — Operation tags 81-85 (PV-08):** Append tags 81–85 (KA-1 ops) to `docs/working/operation-tags.csv` (append-only). Update `tooling/check_operation_tags.py`. Re-run checker exit 0.
- [ ] **M-8 — Wire corpus interop (JS-R5-06/PY-R5-06):** Regenerate JS serializer from core C++ reflector; fix Python serializer PQ variants. Re-run `check_wire_byte_identity.py` exit 0.
- [ ] **M-9 — Fee quote next-block format (FE-07):** Change `get_required_fees` to use `serialization_format_for_block(head_block_num()+1)` in C++ API, JS `TransactionBuilder.js`, Python `transactionbuilder.py`.
- [ ] **M-10 — Crypto buffer memcpy/memset (CE-cont-01):** Replace `memcpy` on ML-KEM-1024 derived session keys with `OPENSSL_cleanse`/secure zeroized copy; ensure nonce buffers use secure memset that compiler cannot optimize away.
- [ ] **M-11 — Bare except / hard-coded sizes (CE-cont-02/03):** Fix Python `bitshares.py:2195` bare `except:`; replace hard-coded "2592 bytes" with `fc::ML_DSA_87_PUBLIC_KEY_SIZE` constant.
- [ ] **M-12 — Centralize JS error messages (CE-cont-04/05):** Centralize 12x "already finalized" + 5x "Checksum did not match" error messages in JS SDK.
- [ ] **M-13 — Enable dudect + 7 green days (SC-08/PR-08):** Set `BTS_RUN_PQ_TIMING_TESTS=1` in `nightly-pq.yml`; run dudect tests; achieve evidence of timing behavior (do not fabricate passing verdicts).
- [ ] **M-14 — Protected profile (BSIP-150):** Confirm protected profile not implemented — file as FIXME/S16 out-of-scope, do not invent.

### Phase L — Audits, workspace registration, documentation, push

- [ ] **11.1 Audits (internal only, D-11).** Dispatch read-only auditors for `cross-branch-merge-audit`, `hardfork-upgrade-safety-audit`, `legacy-coexistence-invariance-audit`, `stealth-composition-audit`, `consensus-determinism-audit`, `supply-invariant-audit`; emit JSON with `auditor_model` to `build/audit-round-N/`. Before dispatch, correct stale rule text "New ops at 78, 79 only" in `skills/legacy-coexistence-invariance-audit/SKILL.md` and `skills/cross-branch-merge-audit/SKILL.md` to §2.1 (incl. 117 reserved). Critical/Important findings close before any merge to `post-quantum-bitshares`. Auditors never commit; dispatcher commits; record baselines before/after.
- [ ] **11.2 Workspace registration.** Add S1 entries TODO.md lacks: a `WP-S1` item per phase (`### [ ] WP-S1-x — Title (Severity) — <difficulty-N>`), `bsip-index.json`, `PLAN.md`, `tooling/AUDIT_PLAN.md`, and the **Rank-5 precedence row for S1 directly below KA-1** in AGENTS.md (D-9). Re-pin `.github/workflows/ci.yml` to merged commits (core/JS/Python lines **[verify]**); `interop-matrix.yml` checks JS/Python at `master` → point at merged branches.
- [ ] **11.3 Documentation.** Branch README with §6 deviation register; update every whitepaper/BSIP reference from tags 104–109 to 112–116 (117 reserved, swap removed); pointer in `docs/deliverable/BSIP-141-confidential-ops-deprecation.md` to S1 retraction 2; add S1 retractions + D-10..D-14 to `retractions.md`; delete S14 from WP index; add S16 (key↔blind bridge) and S5 version-segregated-supply requirement (§12).
- [ ] **11.4 Consolidate and push.** When AX-MS-1..9 pass and findings closed, fast-forward `post-quantum-bitshares` to `pqb-stealth-merge` in core/js/python (fc unchanged); push through the proxy per AGENTS.md (`http://github-git-auth:8084/litepresence/<repo>.git`, never embed credentials, verify local=remote). **If reviewers still unassigned (EXT-1), stop before this task and report.**

---

## 9. Acceptance index

| ID | Gate | Test |
|---|---|---|
| AX-MS-1 | Tags/object ids/ext indices match §2; 0–85 unchanged; 117 reserved | `check_merge_reconciliation.py` exit 0; `merge_tag_order_tests` |
| AX-MS-2 | Committee-gated activation + S3/S5 readiness | `stealth_activation_tests`: floor passed + latch unset rejects; latch before PQ rejected; one-way; disable-bit mutual exclusion; **five**-fee precondition; readiness checklist (G2) |
| AX-MS-3 | Pre-vote behaviour equals PQ lineage | `pq_hardfork_gate_tests`, `confidential_tests`, BASELINE unchanged |
| AX-MS-4 | Track-B fail-closed at any block time | Task 6.1 test |
| AX-MS-5 | Historical 39/40/41 byte-identical; gated fields zero bytes in legacy | `stealth_replay_vector_tests`; full replay |
| AX-MS-6 | Maintenance order unchanged for pre-existing sweeps | `serialization_tests`; state-hash vs BASELINE |
| AX-MS-7 | JS byte-identical 0–125; Python byte-identical for implemented ops | `check_wire_byte_identity.py`, `check_js_operations_sync.py` |
| AX-MS-8 | Audits green with `auditor_model`; workspace registered | `build/audit-round-N/*.json`; TODO evidence |
| **AX-MS-9** | **Swap rejected at every block time, before/after activation, push + proposal** | `stealth_swap_disabled_tests` |

S1 gates carried forward: AX-S0 (lineage pins: `check_submodule_pins.py`, `generate_cbom.py` over `libraries/chain/stealth/vendor`), AX-REPLAY, AX-K2 (no ring operation carries a revealed key: add the static wire assertion from S1 §12 to `merge_tag_order_tests`). AX-K1/K3 bodies remain mandatory expected-fail/expected-pass records of the rung-1 boundary (S3 scope).

---

## 10. Stop rules

Never invent a cryptographic value; never weaken a check to pass a test; never move or reuse an existing tag/object id/ext index (117 is reserved, never reused); never serialize a PQ or stealth field in legacy format; never hand-edit `operations.js`; never claim a pass without pasted output; never auto-activate by date; **never vote `stealth_active` before S3+S5 readiness (G2)**; **never re-add the stealth swap (D-10)**; never touch the transparent-market parity funding path; if spec and plan disagree follow AGENTS.md precedence and file the deviation; when a primitive needs changes stop and tag it `frontier`; never merge to `post-quantum-bitshares` with EXT-1 open; never use external paid audits (D-11).

---

## 11. Self-review checklist for the implementing agent

1. Merged variant exactly 126 members; `check_merge_reconciliation.py` exit 0; tag 117 present, reserved, no evaluator?
2. `HARDFORK_STEALTH_PASSED` only in STEALTH.hf, `is_stealth_active()`, committee evaluator, tests?
3. All three blind evaluators read `is_pq_serialization_active() && !is_stealth_active()`?
4. `per_output_openings` `pq_gated` on 39 and 41, empty unless stealth active?
5. Every Track-B evaluator AND the swap fail closed regardless of block time?
6. `GRAPHENE_CURRENT_DB_VERSION` `"3"`; fc pin still `75879cee`; `v2_sunset_time` reflected?
7. `operations.js` generated not edited; JS matches core 0–125; Python matches for implemented ops; no swap builder in any client?
8. Ext indices 0–18 PQ unchanged, 19/20/21 appended; `stealth_active` one-way latch (not macro-only)?
9. Parity pool still funded via `db_market.cpp:2696`; `g2_route_market_fee_to_parity` removed; S14 deleted?
10. §6 deviations filed; every `[x]` in TODO backed by commit SHA + command + exit code + negative assertion (commit SHA alone ≠ completion)?

---

## 12. Future work packages (out of S1 scope — record in TODO.md, do not start)

| WP | Deliverable | Conversation finding |
|---|---|---|
| S2 | ML-DSA-87 seal primitive; **stealth key commitment = `pq_public_key_type` tag 6** (family-paired per M.9; 4=HQC, 5=FN-DSA stay reserved) | G5/D-8 |
| S3 | V4 sealed custody; seals on explicit legs only; seal-first order; nullifier transcript binding; adds seal-present precondition to `stealth_active` evaluator | G2 |
| S4 | Turnstile ladder; V2/V3 lifetimes capped to sunset; wire `v2_sunset_time` if needed | G8 |
| S5 | Containment: exposure cap, exit rate limit, halt-safe delay, canary, tripwire; **version-segregated supply buckets / per-lane exit solvency** so lane-C K1 forgery cannot drain V4 deposits; adds containment-present precondition to `stealth_active` | G1/G2/G6 |
| S6 | S-5 hybrid PQ memo (ML-KEM-1024) recognition; fail-closed, no ECIES fallback | — |
| S7 | V4 fee schedule; seal cost tighten-only; Rule R clause; fee multiple cap | — |
| S11–S15 | Lattice rung 2 (BDLOP + lattice one-out-of-many + MatRiCT-lineage range proof). **Dedicated V5 budget/state model** (D-12); QROM Fiat–Shamir analysis + relaxed-opening soundness slack handled by external cryptanalysis; second independent verifier is a `frontier` human WP, agent builds interface/harness/vectors only; internal audits (D-11). **No S14 swap.** Gated G-L0, non-blocking | G3/G4/D-11/D-12 |
| **S16** | **Key↔blind bridge (KA-1 composition):** deposit from `key_balance_object` (1.23) into the blind pool; exit to a fresh `bts1…` key hash; removes named-account linkage from stealth ramps → "true blind accounts" in the Monero sense (private within-system, unlinkable entry/exit). Design: new deposit/exit legs authorized by the key's ML-DSA signature; bridge must preserve version-segregated supply (S5) and perfect-hiding of unspent openings. Wallet defaults to fresh-key-per-payment | KA composition |

**Honest product framing (binding docs):** rung 1 is a migration bridge with containment, NOT true stealth; there is no stealth swap; KA-1 is key-addressed (public amounts, named senders) not stealth; "true blind accounts" arrives only via S16 + V5. The 160-bit KA address hash has a monetizable targeted-second-preimage cost ~2^80 quantum (below the 128-bit program floor); the reserved hash-widening agility slot should be exercised if the threat model tightens.

---

## 13. Late-verified facts (refine, do not contradict, the tasks)

| Fact | Consequence |
|---|---|
| `database::register_evaluator` asserts `!_operation_evaluators[tag]` ("evaluator slot already registered (tag collision)") | Wrong tag reconciliation fails at startup in every test, not silently. Keep the assert. Leaving 117 unregistered is the fail-closed mechanism |
| Stealth side calls `stealth_check_blind_gate` for 39/40/41 inside `if(HARDFORK_STEALTH_PASSED(...))` (`confidential_evaluator.cpp:52,174,260`) | These become `d.is_stealth_active()` in Task 4.4 |
| Stealth stamps `created_block`/`created_time` on new `blinded_balance_object`s and refuses post-fork outputs in 40/41 ("Post-fork stealth output must be spent via stealth_explicit_spend") | Switch on with the latch; pre-vote 39/40/41 rejected by BSIP-141 anyway |
| `stealth_status_object::v2_sunset_time` declared but unreflected (G8) | Fixed in Task 6.4 (post-merge), not in the merge commit |
| `freeze_blind` requires seated committee voter, 3 live votes within 24h, cannot resume while any asset supply-diverged | Committee "off switch" for anonymous paths post-activation; needs no change |
| fc `75879cee` provides `hkdf_sha384`, `mldsa87_*`, `mlkem1024_*`, `aes_256_gcm_seal/open`, `pq_dual_verify`, `pq_key_hash` (bech32m bts1); no `hmac_sha384` typedef, no counting backend (fault injection via `pq_dual_verification_available_test_hook`/`pq_secondary_verify_test_hook`) | Relevant to S2/S3 only; no fc change required by this merge; pin stays `75879cee` |
| Parity funding has two paths; transparent-market path (`db_market.cpp:2696`) is swap-independent | Swap removal does not defund the subsidy (D-10). `interval_routed` denominator preserved by the surviving path |
| PQ ext ends at index 18 (`pq_key_addressing_active`), not 22 | Stealth appends at 19/20/21 (§2.4). Prior draft's "0–22 / 23–25" was wrong for this tree |

---

*End of plan. Implement Phase A→L in order; obey AGENTS.md in full; file every deviation; never activate by date; never re-add the swap; stop before push while EXT-1 is open.*
