# BitShares PQC Hard Fork — Agentic Build Space

This workspace carries the BTS-PQ-1 program: migrating the BitShares blockchain
ecosystem from secp256k1 elliptic-curve cryptography to a CNSA 2.0-aligned
post-quantum suite (ML-DSA-87 signatures, ML-KEM-1024 key establishment,
AES-256-GCM symmetric, SHA-384 hashing, LMS release signing). The work is
executed as reviewable feature branches and commits across bitshares-core,
fc, graphene, bitshares-js, and python-bitshares — never one monolithic rewrite.

## Tone and Culture Rules

- Keep chat verbiage dense and agentic to conserve tokens; batch tool calls to minimize per-call costs.
- Be methodical and persistent; compartmentalize tasks so you do not become overwhelmed.
- Add new work to TODO.md; if a task is beyond your capacity, add it to FIXME.md with a sessionID + timestamp and find another TODO item. 
- Check items off when resolved; never delete unresolved items.
- Keep code DRY; comment complex crypto and constructions inline.
- Stay busy on other tasks while terminal processes compile.
- When asked to audit, only audit and append to TODO; commit; do not repair unless instructed to switch to repairs.
- When asked to repair, take responsibility for the task; when complete, commit, and choose a new TODO item.
- For complex repair, first write a spec, then a plan, then build, then audit your build, then revise, then commit.
- Use [o] to claim a task from TODO and [x] to mark it complete; [o] prevents race conditions with other agents.
- Run builds with `nice -n 19 -j3`; never use `-j$(nproc)` or bare `-j`.
- No inline scripts; any useful script lives in `/workspace/tooling/` with a descriptive name. Never lose work to a crash.
- Brainstorm before new code; invoke the brainstorming skill before creating tools, skills, features, or automation components.
- No branch mixes repos; each feature branch has one owner repo.
- No merge with failing acceptance tests; AX-x gates every branch.
- Auditors never commit; the dispatcher commits; audit subagents return JSON evidence only. Record baselines and diff after every round.
- Gates over dates; the hard fork activates on Gate G1 readiness, not a calendar date. If any G1 item slips, the fork date slips with it.
- auditor_model is mandatory; every skill JSON output carries the exact LLM model string that performed the work (AGENTS.md §11).
- One idea per sentence; active voice; plain words; follow the unslop writing rules when producing documentation.
- Standard wins on conflict; when this spec and an external standard conflict, the standard wins; file a deviation note in the branch README.
- If a task involves cryptographic primitives, formal verification, or side-channel analysis you cannot verify, tag it `frontier` and bow out; do not guess or implement crypto you cannot verify.

---

## Specification Precedence (Binding — No Ambiguity)

When documents conflict, the higher-ranked document wins. Lower-ranked
documents are subordinate and must be corrected to match.

| Rank | Document | Role | Location |
|------|----------|------|----------|
| 1 | **External Standards** (FIPS 203, 204, 205; SP 800-56C, 800-208, 800-227; CNSA 2.0; NIST IR 8547) | Binding. Conflict → deviation note in branch README. | N/A |
| 2 | **BTS-PQ-1 Base Specification** (Revision 1.0, Dec 2026) | Program policy, algorithm selection, economics, governance model. | `BitShares_PQC_Build_Specification.md` |
| 3 | **BTS-PQ-1-A3 Consolidated Repair Specification** (Revision 1.2) | Merged normative repair spec. Adjudicates A1 vs A2 conflicts. Wins over A1/A2 only where it records explicit adjudication. | `docs/BTS-PQ-1-A3-Repair-Specification.md` |
| 4 | **BTS-KA-1 Agent Build Specification** (Revision 1.0, Dec 2026) | Fork 3 Key-Addressed Transfers feature amendment subordinate to BTS-PQ-1. Defines ops 81-83, key_balance_object (1.23.x), bts1 bech32m address. | `docs/deliverable/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md` |
| 5 | **BTS-PQ-S1 Stealth Merge Specification** (Revision 1.0, Dec 2026) | Fork 2 Stealth/Track-B feature amendment subordinate to BTS-PQ-1. Defines ops 78-117, stealth_status_object (2.22.x), committee-gated activation, Track-B fail-closed. | `BTS-PQ-S1_FINAL_stealth_merge_plan.md` |
| 6 | **BTS-PQ-1-A3 Repair Implementation Plan** | Ordered task execution. Subordinate to A3 spec. If task and spec disagree, spec wins. | `docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md` |
| 7 | **BTS-PQ-1-A2** (bitshares-core PR #2869 adoption) | Later guidance. Qwen 4 wrote it with knowledge of A1. Wins over A1 where they differ. | `reviews/Comparison Spec vs Core Pull 2869.md` |
| 8 | **BTS-PQ-1-A1** (pi314x repository adoption) | Mechanism source. Adopted where A2 is silent. | `reviews/Comparison Spec vs Pi314.md` |
| 9 | **Audit Plan** | Coordinates skill execution. Subordinate to spec and plan. | `tooling/AUDIT_PLAN.md` |
| 10 | **Individual Skills** | Audit checklists. Subordinate to audit plan. | `skills/*/SKILL.md` |

**Three consequences from Rank 6 (A2 later than A1):**
1. Wire gating, activation, migration metrics, API compatibility, memo correctness, conformance, replay → A2 doctrine wins.
2. Where A1 and A2 conflict on wire format, activation, migration, P2P directionality, replay → A2 wins.
3. A1 wins only where A2 is silent: constant-time ECDH, canonical state anchor, canary, formal models, governance floors, KDF tiers, hash-family separation.

**Note:**
BTS-PQ-1 Base Specification, BTS-PQ-1-A1, and BTS-PQ-1-A2 were developed by a frontier model, are ground truth, and should not be edited, but should only be consulted if BTS-PQ-1-A3 Consolidated Repair Specification is ambiguous or clearly incorrect. 

---

## Strategic Vision

BitShares remains a live, value-bearing, quantum-resistant financial
infrastructure through 2035 and beyond. secp256k1 is treated as untrusted
today (NSA PP-26-4956 flags all non-P-384/P-521 curves; NIST IR 8547
deprecates quantum-vulnerable public-key algorithms after 2030 and disallows
them after 2035). The chain migrates directly to ML-DSA-87 / ML-KEM-1024 via a
hybrid transition (classical + post-quantum, both legs verified), with
crypto-agility slots reserved for HQC (FIPS 207) and FN-DSA (FIPS 206). The
hard fork activates on readiness gates, not calendar dates, and the legacy
path is frozen security-patch-only ahead of a 2030 sunset.

## Mission Statement

Execute the BTS-PQ-1 hard fork: replace every consensus-facing secp256k1
cryptographic primitive with CNSA 2.0-aligned post-quantum equivalents across
bitshares-core (fc + graphene), bitshares-js, and python-bitshares; close the
harvest-now-decrypt-later memo window before the fork with the PQ1 interim
registry; deprecate confidential operations (secp256k1-zkp) with a governed
exit window; and deliver client-library contracts that let exchanges,
custodians, and a future UI rebuild migrate without re-litigating decisions.
No code change lands without an acceptance test; no branch merges repos; no
fork activates without Gate G1.

## Objectives

1. **P0-Blocking critical path**: Upgrade the node toolchain (Ubuntu 24.04,
   Boost 1.83+, OpenSSL 3.5, AWS-LC), implement the fc PQ crypto module
   (ML-DSA-87, ML-KEM-1024, SLH-DSA agility, hybrid SP 800-56C combiner,
   AES-256-GCM, Argon2id), adopt variant key/signature types, and execute the
   BTS-PQ-1 hard fork with replay-validated consensus.
2. **Close the SNDL memo window early**: Ship the no-fork PQ1 memo registry
   (JS + Python) months ahead of the hard fork so new memos stop leaking to
   harvest-now-decrypt-later immediately.
3. **Client libraries ship PQ-capable releases**: bitshares-js 3.x-PQ and
   python-bitshares 0.8-PQ with PQ signing, PQ memos, wallet v2
   (Argon2id + AES-256-GCM), brainkey PQ derivation, and independent audits.
4. **Deprecate confidential operations**: Hard-fork-disable new blind/CA
   operations, run a governed 12-month+ unblinding exit window, freeze
   secp256k1-zkp for historical replay only.
5. **Sunset legacy by 2030**: Gate G2 requires 90% of active-account value
   migrated to PQ authorities; legacy-only transactions rejected at sunset T;
   PQ-signed checkpoints bound new-node sync; libsecp256k1 removable from
   new-node binaries by 2032-2035.
6. **Supply chain integrity**: Dual LMS + ML-DSA-87 release signing, SBOM +
   CycloneDX CBOM per repo, npm provenance and PyPI trusted publishing.
7. **Crypto-agility by design**: No hard-coded key/signature sizes; algorithm
   choices externalized to chain config; variant registry reserves tags for
   HQC and FN-DSA; every protocol negotiation has downgrade protection.

## Folder Structure

```
workspace/
├── AGENTS.md                                      # this file: culture, vision, mission, objectives, PRECEDENCE
├── FIXME.md                                       # deferred / out-of-scope / frontier tasks
├── TODO.md                                        # running todo list (commit after every item)
├── REQUIREMENTS.md                                # build environment requirements (apt packages, local toolchain)
├── docs/
│   ├── attack-tree.md                              # priced attack vectors (R6-AD-03)
│   ├── bsip-index.json                             # BSIP → gate mapping
│   ├── release-signing-runbook.md                  # dual LMS+ML-DSA release signing procedure
│   ├── deliverable/                                # full spec + BSIPs + whitepapers (PDF + MD)
│   │   ├── BitShares_PQC_Build_Specification.md    # converted spec (normative plan BTS-PQ-1, Rank 2)
│   │   ├── BitShares_PQC_Build_Specification.pdf   # source specification
│   │   ├── BitShares_PQC_Build_Specification_Version_2.0.md  # legacy v2.0
│   │   ├── BitShares_PQC_Build_Specification_Version_2.0.pdf # source v2.0 PDF
│   │   ├── BitShares_PQC_Developer_Whitepaper.md   # technical whitepaper
│   │   ├── BitShares_PQC_Developer_Whitepaper.pdf  # whitepaper PDF
│   │   ├── BitShares_PQC_Exchange_Pitchdeck.md     # investor pitch deck
│   │   ├── BitShares_PQC_Exchange_Pitchdeck.pdf    # pitchdeck PDF
│   │   ├── BitShares_PQC_Investor_Lightpaper.md    # investor lightpaper
│   │   ├── BitShares_PQC_Investor_Lightpaper.pdf   # lightpaper PDF
│   │   ├── BITSHAREs_PQC_Build_Specification_Version_2.0_DELIVERABLE_ALIGNMENT_AUDIT.md
│   │   ├── PQ_API_DOCUMENTATION.md
│   │   ├── gpg-key-rotation-transition.md
│   │   ├── replay-scope.md
│   │   ├── retractions.md
│   │   ├── security-target.md
│   │   ├── bsip-index.json                         # BSIP → gate mapping
│   │   ├── BSIP-137-variant-types.md               # BSIP drafts (137-153)
│   │   ├── BSIP-138-pq-key-derivation.md
│   │   ├── BSIP-139-pq-memo-format.md
│   │   ├── BSIP-140-pq-key-registry.md
│   │   ├── BSIP-141-confidential-ops-deprecation.md
│   │   ├── BSIP-142-fee-schedule.md
│   │   ├── BSIP-143-htlc-balance-claim.md
│   │   ├── BSIP-144-legacy-sunset.md
│   │   ├── BSIP-145-state-hash.md
│   │   ├── BSIP-146-dual-verifier.md
│   │   ├── BSIP-147-canonical-encoding.md
│   │   ├── BSIP-148-governance-invariants.md
│   │   ├── BSIP-149-ecdsa-canary.md
│   │   ├── BSIP-150-protected-profile.md
│   │   ├── BSIP-151-hash-families.md
│   │   ├── BSIP-152-commitment-mode.md
│   │   ├── BSIP-153-api-compat.md
│   │   ├── BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md   # BTS-KA-1 Fork 3 build spec (Rank 4, subordinate to BTS-PQ-1)
│   │   ├── BTS-KA-1_Technical_Overview.pdf         # BTS-KA-1 technical overview
│   │   └── BTS-KA-1_Marketing_Presentation.pdf     # BTS-KA-1 investor presentation
│   ├── superpowers/                                # superpowers skill plans & specs (canonical)
│   │   ├── plans/                                  # implementation plans (2026-12-*)
│   │   └── specs/                                  # design specs (wp-js-pq*-design.md)
│   └── working/                                    # working docs, evidence, fixtures, plans
│       ├── BTS-PQ-1-A3-FINAL-AUDIT-REPORT.md
│       ├── BTS-PQ-1-A3-Repair-Specification.md     # Rank 3: merged normative repair spec
│       ├── pre-implementation-formalization.md     # 90-day readiness plan
│       ├── wp-c1-implementation-plan.md            # WP-C1 implementation plan
│       ├── wp-x3-drift-response-procedure.md
│       ├── wp-x3-interop-matrix-design.md
│       ├── wp-x4-exchange-sandbox.md
│       ├── wp-x4-sunset-guard-drill.md
│       ├── wp-x4-testnet-rehearsal-plan.md
│       ├── wp-x4-witness-drill-procedure.md
│       ├── liboqs-commit-pin.md
│       ├── operation-tags.csv
│       ├── references.json
│       ├── bsip-index.json                         # BSIP → gate mapping
│       ├── attack-tree.md                          # priced attack vectors (R6-AD-03)
│       ├── release-signing-runbook.md              # dual LMS+ML-DSA release signing procedure
│       ├── evidence/                               # audit evidence (formal, timing, interop)
│       ├── fixtures/                               # test fixtures, ACVP vectors
│       └── superpowers/                            # superpowers working specs
│           ├── plans/                              # implementation plans (2026-12-*)
│           └── specs/                              # design specs (wp-js-pq*-design.md)
├── INDEX.md                                       # Cross-reference index: reviews/ ↔ build/audit-round-N/ ↔ TODO.md items
├── reviews/                                       # Source comparison documents (read-only) — external model reviews
│   ├── INDEX.md                                   # Optional: per-review index (if created)
│   ├── Comparison Spec vs Core Pull 2869.md       # Rank 5: A2 (PR #2869 adoption) — Qwen4-Max
│   ├── Comparison Spec vs Pi314.md                # Rank 6: A1 (pi314x adoption) — Qwen4-Max
│   ├── GLM Review 1.md                            # Deepening pass F1-F19 — GLM
│   ├── GLM-5.3 Review 3.md                        # Round 10 JSON — GLM-5.3 (76 Critical / 149 Important / 97 Minor)
│   ├── Nemotron_120B_Review_3.md                  # Round 3 self-audit — nemotron-3.5-super-vl-120b-a12b (7 Critical defects)
│   ├── Qwen Review 1.md                           # C1-C11, I1-I19 — qwen3.7-max
│   ├── Qwen Review 2.md                           # Second pass — qwen (broadcast stripping, key_id mismatch)
│   ├── Qwen Review 3.md                           # Phase status D0-D13 — claude-opus-4-6
│   ├── Grok Review 3.md                           # E2E wiring audit — Grok (6 seams, TODO honesty audit)
│   ├── Deepseek Review 1.json                     # CORE-01..09, PY-01..03, JS-01..03 — not-exposed-in-session
│   ├── Deepseek Review 2.md                       # PQC-AUD-001..004 — claude-sonnet-4-5
│   ├── Deepseek Review 3.md                       # NO_GO, blocker topology, TODO truthfulness — claude-sonnet-4-5
│   ├── gpt-6_Review 3.md                          # Intake/triage — GPT-6 (not an audit, no repo access)
│   ├── Arena Review 1.json                        # 130 findings — arena-agent (no model string — §11 non-compliant)
│   ├── arena-agent_ Review 3.md                   # FRESH-01..12, TODO truthfulness — arena-agent
│   ├── AUDIT_SUMMARY_20261218_ca6c5d2.json        # Round 0-3 summary — nemotron-3-ultra-550b-a55b
│   ├── GLM-5.3_Max_SUMMARY.json                   # Round 9 MAX master summary — zgo/glm-5.3 (65 findings)
│   ├── FOLLOWUP_WIRING_FINDINGS Review 3.md       # FRESH-09..12 — source trace follow-up
│   ├── END_TO_END_WIRING_TRACE Review 3.md        # E2E wiring trace — source trace
│   └── TODO_VERIFICATION Review 3.md              # TODO.md truthfulness audit — source audit
├── repos/                                         # acquired upstream copies (read-only reference)
│   ├── bitshares-core/                            # github.com/bitshares/bitshares-core (vendors fc, graphene)
│   │   ├── libraries/fc/                          # cryptographic core (submodule: bitshares-fc)
│   │   ├── libraries/chain/                       # graphene chain consensus
│   │   ├── libraries/protocol/                    # ops, authority, types (source of truth for JS serializer)
│   │   ├── programs/js_operation_serializer/      # C++ reflector: GENERATES bitshares-js serializer
│   │   ├── libraries/net/                         # P2P transport
│   │   ├── libraries/wallet/                      # cli_wallet
│   │   └── programs/                              # witness_node, cli_wallet
│   ├── bitshares-fc/                              # submodule of bitshares-core (libraries/fc)
│   ├── bitshares-js/                              # github.com/bitshares/bitsharesjs (+ bitsharesjs-ws)
│   │   ├── lib/serializer/src/operations.js       # AUTO-GENERATED from js_operation_serializer (decaffeinate)
│   │   ├── lib/serializer/src/types.js            # public_key (33-byte), signature (65-byte) — must match core
│   │   ├── lib/chain/                             # ChainStore, TransactionBuilder
│   │   ├── lib/ecc/                               # @noble/secp256k1
│   │   └── build/                                 # CI/test output
│   └── python-bitshares/                          # github.com/bitshares/python-bitshares (+ graphenelib)
│       ├── bitshares/                             # SDK surface
│       └── bitsharesapi/                          # RPC/WS bindings
│   [NOTE] `bitshares-pqc` on remote = this workspace on local: the `bitshares-pqc` program
│          space referenced in specs (BSIPs, attack tree, whitepaper addenda) lives under
│          `docs/deliverable/` and `docs/working/` — NOT as a separate `repos/bitshares-pqc/`
│          checkout. When a spec says "repo repos/bitshares-pqc", read it as `docs/deliverable/`
│          plus `docs/working/superpowers/` in this workspace.
├── skills/                                        # agentic skills for the PQC build (Rank 8)
│   ├── acceptance-criteria-audit/
│   ├── afk-keep-rolling/
│   ├── api-surface-audit/
│   ├── attack-tree-redteam-audit/
│   ├── audit-director/
│   ├── batch-dispatch-parallelism/
│   ├── bsip-readiness-review/
│   ├── build-feasibility-audit/
│   ├── chain-data-retrievability-audit/
│   ├── code-elegance-audit/
│   ├── compile-matrix-gate/
│   ├── complexity-audit/
│   ├── composability-interaction-audit/
│   ├── consensus-determinism-audit/
│   ├── cpp-code-quality-audit/
│   ├── cross-branch-merge-audit/
│   ├── cross-leg-integration-audit/
│   ├── crypto-agility-audit/
│   ├── cryptoeconomic-quant/
│   ├── deliverable-alignment-audit/
│   ├── docs-standard-enforcer/
│   ├── emergent-systems-specialist/
│   ├── external-audit-engagement/
│   ├── formal-verification-audit/
│   ├── hardfork-upgrade-safety-audit/
│   ├── legacy-coexistence-invariance-audit/
│   ├── mechanism-interaction-matrix-audit/
│   ├── novel-construct-audit/
│   ├── parameter-sensitivity-audit/
│   ├── pilot-coverage-audit/
│   ├── pqc-brainkey-derivation/
│   ├── pqc-cbom-inventory/
│   ├── pqc-crypto-primitive-audit/
│   ├── pqc-fee-economics/
│   ├── pqc-interop-matrix/
│   ├── pqc-js-sdk-audit/
│   ├── pqc-key-backup-recovery-audit/
│   ├── pqc-memo-registry-audit/
│   ├── pqc-p2p-transport-audit/
│   ├── pqc-protocol-variant-audit/
│   ├── pqc-python-sdk-audit/
│   ├── pqc-release-supply-chain/
│   ├── pqc-wallet-v2-audit/
│   ├── production-readiness-gate/
│   ├── protocol-claim-truthfulness-audit/
│   ├── repair-foreign-interference-audit/
│   ├── replay-soak-audit/
│   ├── repo-finalization-audit/
│   ├── self-heal-websearch/
│   ├── side-channel-timing-audit/
│   ├── stealth-composition-audit/
│   ├── supply-invariant-audit/
│   ├── test-vacuity-audit/
│   ├── wallet-prover-crypto-audit/
│   └── workspace-format-delint/
├── tooling/                                       # scripts: wrappers, auditors, repair tools (never inline)
│   ├── AUDIT_PLAN.md                              # Rank 7: master audit coordination
│   ├── generate_cbom.py                           # WP-X1: CycloneDX CBOM generator
│   ├── check_operation_tags.py
│   ├── check_wire_fixtures.py
│   ├── check_citations.py
│   ├── check_submodule_pins.py
│   ├── check_api_arity.py
│   ├── check_bsip_package.py
│   ├── gen_ecdh_vectors.cpp
│   ├── gen_wire_fixtures.js
│   ├── gen_wire_fixtures.py
│   ├── gen_kdf_vectors.py
│   ├── run_sanitizers.sh
│   ├── run_pq_kat.sh
│   ├── replay_mainnet_log.py
│   ├── state_hash_reference.py
│   ├── pq_canary.py
│   ├── audit_consensus_hashes.py
│   ├── websearch.py                    # POST helper for open-websearch /search endpoint
│   ├── websearch.sh                    # shell wrapper for local open-websearch daemon
│   └── ...
├── build/                                         # evidence, artifacts, audit rounds (gitignored)
│   ├── audit-round-N/                             # per-round auditor JSON + REPAIRS.md
│   ├── evidence/                                  # replay/soak scope docs, invariant checks
│   └── fixtures/                                  # interop golden vectors (shared with JS/Python)
├── scripts/                                       # companion economics script
│   └── pqc_economics.py
└── .gitignore                                     # excludes repos/ and build/
```

## Autogenerated Code Relationship (Critical)

**`bitshares-js/lib/serializer/src/operations.js` is auto-generated from `bitshares-core/programs/js_operation_serializer`** (a C++ reflector that reads `graphene::protocol::operation` via fc reflection and emits decaffeinated JavaScript serializers). The build chain is:

1. Core C++ `graphene::protocol::operation` (and `fee_parameters`, `transaction`, `signed_transaction`, etc.) defined in `libraries/protocol/`
2. `programs/js_operation_serializer/main.cpp` reflects these types at compile time
3. `js_operation_serializer` binary emits JavaScript serializer code
4. That output is decaffeinated into `bitshares-js/lib/serializer/src/operations.js`

**Implication:** Any change to core operation types (e.g., adding variant key/signature types in WP-C2, `account_migrate_pq` in WP-C2, PQ memo variant in WP-C3) MUST be regenerated through this pipeline before the JS serializer matches. Hand-editing `operations.js` in bitshares-js is a violation — the source of truth is core's C++ reflection.

Similarly, `bitshares-js/lib/serializer/src/types.js` defines `public_key` (33-byte) and `signature` (65-byte) that must match core's `fc::ecc::public_key_data` and `fc::ecc::compact_signature`. S-1/S-2 static_variant design is superseded by the gated-field design (fixed-size public_key_type/signature_type restored; separate pq_public_key_type/pq_signature_type per A3 §2.2). When PQ types change, both core and JS must be updated consistently, and the JS serializer regenerated.

The interop matrix (WP-X3) must verify byte-identical serialization between core-generated fixtures and the JS serializer output for 100% of cases (AX-J1).

---

## HTTP 402 Web Search (when the native tool is blocked)

The native `websearch` tool returns HTTP 402 (blocked at the backend / no quota)
when the backend quota is exhausted. To restore web search in this environment:


1. **Verify the daemon:** `curl -s http://127.0.0.1:3000/health`
   → `{"status":"ok","data":{"daemon":"running"},...}`
2. **If the daemon is not running:** start it with
   `nohup npx -y open-websearch@latest serve --host 127.0.0.1 --port 3000 \
     > /tmp/opencode/owsserver.log 2>&1 &` then wait ~8s and re-check `/health`.
3. **Query:** Use `tooling/websearch.py "<query>" [limit] [engine]` or
   `tooling/websearch.sh "<query>" [engine] [limit]`. The default engine is
   DuckDuckGo; use `bing` if DuckDuckGo is blocked.
4. **Ask the user to restart their VPN** — if after performing steps 1-3 
   websearch still fails: prompt user restart their VPN, then try again.

See `skills/self-heal-websearch/SKILL.md` for the full procedure, and
`tooling/websearch.py` / `tooling/websearch.sh` for the helper scripts.

## HTTP 429

Batch tool calls to reduce HTTP 429 delays. 

---

## How Work Flows Here

1. Pick a work package from the spec (WP-C0..C8, WP-J0..J5, WP-P0..P4,
   WP-X1..X4). Each maps to one feature branch in one repo.
2. Select the skills that cover the branch's acceptance criteria. Dispatch
   auditors (read-only, never commit) to review before implementation.
3. **Maintain TODO.md as the running todo list.** Check items off as they
   are complete; no item is done until its acceptance criteria (AX-x) pass.
4. **Commit at least once per TODO line item.** Do not batch multiple TODO
   items into a single commit; each completed item gets its own commit with
   a conventional-commit message. Audit baselines (`git rev-parse HEAD`) are
   recorded before and diffed after every round to verify auditors never
   committed.
5. Implement one logical change per commit, conventional-commit messages,
   each commit compiling and passing the test suite.
6. Run the relevant skill's checklist; emit the machine-readable JSON to
   `build/audit-round-N/<skill-name>.json`.
7. The dispatcher compiles findings, synthesizes repair TODOs, and commits
   only after all Critical/Important findings close.
8. Merge order follows Appendix B topological sort: pq0 → pq1 → pq2 → pq3
   (critical path), then pq4-pq6 around it; pq7 and pq8 independent and early.
   JS: jq0 → jq1 → jq2 → jq3 → jq4 → cut 3.x-PQ. Python: pq0-graphenelib →
   pq1-bitshares → pq2/pq3 → cut 0.8-PQ.
9. Gate G1 must pass before mainnet activation: core RC replay-validated,
   JS 3.x + Python 0.8 released with 30 days testnet use, 80% of witnesses
   committed, two explorers rendering PQ txs, exchange conformance passing,
   rollback rehearsed.

## Section 11 Reference (auditor_model)

Every machine-readable skill output must include `"auditor_model"` with the
exact model string of the LLM that produced it. Seats without it are rejected
at aggregation. This is AGENTS.md §11, carried forward from the prior
project's audit-director discipline.

---

## Urgency and Constraints (binding)

- **Funding:** Zero. All audits are internal via the 52 skills in `skills/`; no paid services, no external auditors.
- **Developers:** One (you). The Nemotron 3.5 120B agent is your primary agentic assistance; read-only audit subagents run in parallel, but you write code sequentially — one logical change per commit.
- **Target:** 2035-ready by early 2027.
- **Window:** 90 days dedicated to the task.
- **Objective for the 90 days:** Readiness, not activation. Make Gate G1 *passable* — all P0-Blocking work packages complete, legacy path frozen, CBOMs committed, JS/Python SDKs PQ-capable — without triggering a mainnet fork activation within the window.
- **Network:** Live, value-bearing. Consensus-critical; every change carries irreversible consequences.

## Build Scope & Pre-existing Errors

**All compilation errors within this workspace are within scope and must be resolved.** Pre-existing test or build failures are not exempt — any file touched during work must compile cleanly and pass tests. When you encounter a pre-existing error:

1. **Fix it** if it blocks the current work package or test target.
2. **Document the fix** in FIXME.md with sessionID + timestamp.
3. **Do not leave broken tests or builds** as "pre-existing" excuses — the acceptance criteria (AX-x) require clean builds.
4. **Core libraries take priority** (graphene_protocol, graphene_chain, graphene_db, witness_node). Test targets must pass before considering a work package complete.
5. **Build resource limit.** Run every build, make, and compile on low priority
   with `nice -n 19` and `-j3` (for example: `nice -n 19 cmake --build . -j3`).
   Never use `-j$(nproc)` or bare `-j`.

This applies to all repos in this workspace: bitshares-core, bitshares-js, python-bitshares.

## Current Work Package Status

**WP-C0 (core/pq0-toolchain): COMPLETE** — Toolchain on Ubuntu 24.04, Boost 1.83, OpenSSL 3.5, C++20, CMake 3.16+, FC_PQ_IMPL switch. `witness_node` builds.

**WP-C1 (core/pq1-fc-crypto): COMPLETE** — All 7 PQ crypto source files written (mldsa, mlkem, slhdsa, hybrid, aes_gcm, argon2id, pq_types), CMake registration, KAT tests. Compiles and links. ML-DSA-87, ML-KEM-1024, and SLH-DSA-128s run on the OpenSSL 3.5 provider and are pinned by NIST ACVP vectors (seed keyGen byte-equality, known-ciphertext decapsulation, negative sigVer rejection, sign/verify round-trips). Argon2id is available on the OpenSSL 3.5 backend via the vendored PHC reference implementation (argon2id_hash_raw), compiled into fc (vendor/argon2). The 64 MiB light-tier / 256 MiB high-tier memory floor is enforced in argon2id_derive(). Cross-language KAT vectors are pinned.

**WP-C2 (core/pq2-protocol): COMPLETE** — public_key_type restored as 33-byte fc::ecc::public_key_data; signature_type restored as 65-byte fc::ecc::compact_signature; pq_public_key_type is a separate type with tags 0=ML-DSA-87, 1=ML-DSA-65 (reserved), 2=SLH-DSA, 3=SHA-256 commitment; pq_signature_type envelope exists. account_migrate_pq operation added. HTLC hash variant updated. Serialization round-trip tests verified at runtime (operation_unit_tests: 15/15 pass). **P2P PQ key confirmation message added** (commit 62493c7): pq_key_confirmation_message core message type (type 5098) carrying HMAC-SHA-256(pq_session_secret, "confirm"); stcp_socket AES-256-GCM record layer after rekey_with_pq_secret with incrementing counter nonces; confirmation sent after handshake completion on both initiator and responder paths. Fork-gated sunset guard rejects legacy-only signatures after HARDFORK_BTS_PQ_1_TIME.

**WP-C3 (core/pq3-consensus): COMPLETE** — HARDFORK_BTS_PQ_1_TIME gate constant committed. PQ fee schedule parameters added to chain_parameters. Fork-gated sunset guard in db_block.cpp. tx_legacy_sig_rejected exception added. Witness node builds. Tasks 3.1-3.7 implemented and runtime-verified:
  - Task 3.1: PQ memo format — pq_memo_tests 9/9 pass (rebuilt chain_test resolved prior SIGABRTs)
  - Task 3.2: Bidirectional P2P KEM handshake — p2p_node_tests pass (4/4)
  - Task 3.3: Canonical state hash implemented; state_hash_tests.cpp missing (coverage gap)
  - Task 3.4: Governance invariants — governance_invariant_tests 4/4 pass (rebuilt chain_test resolved prior aborts)
  - Task 3.5: ECDSA canary implemented across C++/JS/Python
  - Task 3.6: Hash-family separation implemented; hash_family_tests.cpp exists (3 cases)
  - Task 3.7: Argon2id tiers implemented; 80-bit entropy floor enforced for light tier (60 bits) in both unlock() and set_password(); high-tier 80-bit enforcement is a refinement for protected profile (Fork 2 scope).

**WP-J0 (JS SDK revival): COMPLETE** — 5 steps: CI Node 20/22 (344e34d), dependency pinning (ba4b167), replace ecurve/bigi with @noble/secp256k1 (c32426d), npm provenance (6c65950), TypeScript types (84b350b). All tests green.

**WP-J1 (JS SDK variant serialization): COMPLETE** — 4 commits (4a5174b variant types+varbytes, 9cc041a serializer variants, 9be65ec TransactionBuilder PQ paths, 0d3771f golden fixtures+TS declarations). **62 tests passing** (up from 43). prettier/eslint formatting applied across lib/ and test/ (commit 6667c07). Unused Signature import removed from pq_canary.js.

**WP-J2 (JS SDK PQ memo/signing): COMPLETE** — variant types, variant serialization, PQ paths, golden fixtures. 43 tests passing.

**WP-J4 (JS SDK PQ UI kit): COMPLETE** — headless PQC UI components.

**WP-J5 (JS SDK release): COMPLETE** — 3.x-PQ released with provenance, CHANGELOG, MIGRATION, RELEASE docs.

**WP-P0 (Python SDK revival): COMPLETE** — 7 commits (86fefa8, 09eb2df, d709545, dc0d103, aaf3d18, e89e6ba, 5e4d05f). 29/29 tests passing.

**WP-P1 (Python variant serialization): COMPLETE** — 7 commits (c06299f variant serialization, b4499a4 account_migrate_pq, b4499a4 TransactionBuilder PQ paths, b65738d wallet v2, 3dbc21c uptick CLI, dff919e migration guide docs). 73 tests passing (baseline was 35; +38 new).

**WP-P2 (Python PQ memo/signing): COMPLETE** — PQ memo format, signing, wallet integration.

**Phase 4 (Client libraries and replay): COMPLETE** — All tasks 4.1-4.4 complete.

**BTS-KA-1 (Fork 3 Key-Addressed Transfers): COMPLETE** — All work packages merged to `post-quantum-bitshares` branch on every repo and pushed to `litepresence` forks:
  - **bitshares-core**: `post-quantum-bitshares` @ f87944ef (merged from pqr/ka-g18-core-protocol)
  - **bitshares-js**: `post-quantum-bitshares` @ 09e2442 (WP-K5 ops 81-83 + RK-3 receive code)
  - **python-bitshares**: `post-quantum-bitshares` @ d1bed74 (WP-K5/K6 + RK-3 + wire fix for Key_claim_operation)
  - **bitshares-fc**: `post-quantum-bitshares` @ 4d8bf24 (g0/fc-pq-pin-published with bech32m bts1 codec)
  - **workspace**: `master` @ 005aec6 (docs, TODO, FIXME, tooling) — remote `bitshares-pqc` master
  - RK-3 receive code (8791-byte bts1 address, fail-closed sender verification, ML-KEM-1024 memo encapsulation) implemented and verified in JS + Python
  - WP-K5: Python op IDs 81-83 registered (fc38104)
  - WP-K6: Python KA operation classes + wallet methods committed (6b9c226, dbc5bae, e701231)
  - Wire bug fixed: removed erroneous `extensions` field from Python `Key_claim_operation` (d1bed74)
  - WP-K7: BSIPs 154-157 for Fork 3 committed (a8bc23b)
  - WP-K8: UX conformance docs committed (58d9dd1)
  - All 117 PQ/KA unit tests passing; JS serializer suite 69/73 passing

**Gate G1 readiness: NOT PASSED** — P0-Blocking implementation code is complete across WP-C0..C3 and the client libraries (WP-J0..J5, WP-P0..P2, Phase 4) are shipped. Core runtime tests pass: pq_memo_tests 9/9, governance_invariant_tests 4/4, operation_unit_tests 15/15, p2p_node_tests 4/4, pq_signature_store_tests 19/19, pq_witness_tests 5/5. Qwen C4 end-to-end PQ authority acceptance tests: 4/4 pass. Arena critical findings resolved: R4-PM-06 (registry binding/codec), R4-PM-07 (confidential exit window), GLM F18 (PQ pre-verification), Qwen C4 (end-to-end PQ authority tests). AD-33 resolved: entropy floor (light tier 60 bits) enforced in unlock() and set_password(); high-tier 80-bit enforcement deferred to protected profile (Fork 2). AD-03 resolved: AWS-LC native backend implemented for ML-DSA-87 verify, ML-KEM-1024 keypair/encaps/decaps, and SLH-DSA sign/verify in fc submodule (mldsa.cpp, mlkem.cpp, slhdsa.cpp), guarded by FC_PQ_BACKEND_AWSLC; liboqs remains the functional secondary backend in default builds. OpenSSL 3.5 is the reference backend per A3 §2.5. Dual-verifier independence satisfied via FC_PQ_REQUIRE_DUAL_VERIFIER #error guard + liboqs secondary backend when enabled. R0-CM-01 (fc submodule gitlink) and R3-CP-01 (dual verifier enforcement) are RESOLVED. Remaining CRITICAL code-level findings (see TODO.md unchecked items): BLOCKER-3 (PQ op gates use compile-time macro not on-chain latch), BLOCKER-5 (recovery_commitment tag 80 is fee-taking no-op), BLOCKER-6 (account_migrate_pq checks new authority not current state), AR9-009 (witness PQ registration optional, no post-activation floor), AR9-019 (JS scoped_pq_format default emits PQ fields on pre-latch chains). Remaining EXTERNAL Gate G1 conditions: R7-PR-01..04 (mainnet replay, 30-day testnet, witness commitments, rollback rehearsal), PO-02, RS-12-001 (real mainnet block log). Gate G1 cannot pass until Critical findings close. Gate G1 activates on readiness, not calendar dates — if any G1 item slips, the fork date slips with it.
  - Task 3.7: Argon2id tiers + cross-language KDF vectors

---

## Next Phase: Implementation per BTS-PQ-1-A3 Repair Plan

The build agent (Nemotron 3.5 120B) will execute the ordered tasks in:
`docs/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md`

Starting with Phase 0 (Tasks 0.0-0.7), then Phase 1 (Tasks 1.1-1.10), etc.
Each task: write failing test → verify it fails → implement → verify passes → commit with evidence block.

---

## Onboarding Guide for Future Agents

### Quick Start Checklist
1. **Read AGENTS.md completely** — this is your constitution
2. **Read TODO.md** — current priorities and session summaries
3. **Read FIXME.md** — known issues, blockers, frontier items
4. **Run tests to verify environment**:
   ```bash
   cd /workspace/repos/bitshares-core
   GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=governance_invariant_tests   # 4/4 pass
   GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=p2p_node_tests                 # 4/4 pass
   GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=pq_memo_tests                  # 9/9 pass
   GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=operation_unit_tests           # 15/15 pass
   ```
5. **Understand the spec hierarchy** (PRECEDENCE in AGENTS.md §2):
   - Rank 1: External Standards (FIPS 203/204/205, SP 800-56C, CNSA 2.0)
   - Rank 2: BTS-PQ-1 Base Specification (BitShares_PQC_Build_Specification.md)
   - Rank 3: BTS-PQ-1-A3 Repair Specification (working/BTS-PQ-1-A3-Repair-Specification.md)
   - Rank 4: Repair Implementation Plan (working/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md)
   - Rank 5-6: Comparison docs (reviews/)
   - Rank 7: Audit Plan (tooling/AUDIT_PLAN.md)
   - Rank 8: Individual Skills (skills/*/SKILL.md)

### Key Files to Know
| File | Purpose |
|------|---------|
| `AGENTS.md` | This file — your constitution |
| `TODO.md` | Running task list, session summaries |
| `FIXME.md` | Blockers, frontier items, deferred work |
| `BitShares_PQC_Build_Specification.md` | Normative spec (Rank 2) |
| `docs/working/BTS-PQ-1-A3-Repair-Specification.md` | Normative repair spec (Rank 3) |
| `docs/working/superpowers/plans/2026-12-08-pqc-repair-adoption-plan.md` | Ordered task list (Rank 4) |
| `tooling/AUDIT_PLAN.md` | Master audit coordination (Rank 7) |
| `skills/*/SKILL.md` | Audit checklists (Rank 8) |

### Critical Workflows

**Before any coding:**
1. Check TODO.md for current priority
2. Invoke relevant skill (brainstorming, systematic-debugging, etc.)
3. Write failing test first (TDD)
4. Implement, test, commit with conventional message

**When blocked:**
1. Add to FIXME.md with sessionID + timestamp
2. Tag `frontier` if crypto/formal verification/side-channel beyond your ability
3. Pick next TODO item

**When done with a task:**
1. Run relevant tests
2. Update TODO.md (check off)
3. Commit with conventional message
4. Update FIXME.md if applicable

### Build Commands
```bash
# Low-priority build (always use nice -n 19)
cd /workspace/repos/bitshares-core
nice -n 19 cmake --build _build --target chain_test -j3

# Run specific test suites
# P2P tests pass (4/4):
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=p2p_node_tests
# NOTE: governance_invariant_tests abort at runtime (RF-20261214-002 in TODO.md). Not green yet.
# Serialization tests exist in source but binary is stale (built Dec 12; source Dec 14) — rebuild before running:
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=operation_tags_are_append_only --run_test=fee_parameter_tags_follow

# PQ KAT tests
./_build/libraries/fc/tests/all_tests --run_test=pq_*
./_build/libraries/fc/tests/all_tests --run_test=acvp_ml_dsa*  # ML-DSA-87 ACVP
./_build/libraries/fc/tests/all_tests --run_test=acvp_ml_kem*  # ML-KEM-1024 ACVP

# Timing tests (nightly only)
BTS_RUN_PQ_TIMING_TESTS=1 ./_build/libraries/fc/tests/all_tests --run_test=mldsa87_constant_time_test
```

### Build Efficiency (reduce build/compile time)

Build overhead is a major time sink across 3 repos × C++ backends × test suites. Use these helpers in `tooling/` to minimize iteration time:

| Script | Purpose | Default Scope |
|--------|---------|---------------|
| `tooling/build_core.sh [targets...]` | Build specific C++ targets | `chain_test witness_node all_tests` |
| `tooling/test_core.sh [suites...]` | Run specific chain_test suites | `pq_memo_tests p2p_node_tests operation_unit_tests governance_invariant_tests` |
| `tooling/build_js.sh [pattern]` | Regenerate JS serializer + run tests | `pq_variant\|pq_wire_interop\|pq_authority_weight\|pq_canary` |
| `tooling/test_python.sh [pattern]` | Run Python PQ tests | `pq` (all test_pq*.py) |
| `tooling/full_ci.sh` | Full pre-merge pipeline | All repos, all tests |

**Rule**: Build only what changed + direct dependents. Never rebuild everything for a single-file change.

**Target-specific build guide:**
| Repair Area | Command | Est. Time |
|-------------|---------|-----------|
| Python SDK fix | `tooling/test_python.sh pq_authority_wire` | ~30s |
| JS SDK fix | `tooling/build_js.sh pq_variant` | ~1m |
| Core protocol | `tooling/build_core.sh graphene_protocol` | ~2-5m |
| Core chain tests | `tooling/build_core.sh chain_test` | ~5-15m |
| Full verification | `tooling/full_ci.sh` | ~30-60m |

**Build rules (binding):**
1. Always use `nice -n 19` and `-j3`. Never use `-j$(nproc)` or bare `-j`.
2. Run full test suite **once** before committing; during iteration run only affected tests.
3. Each completed TODO item gets its own commit after its tests pass.
4. Fix pre-existing errors in any file you touch — do not leave broken builds.
5. ccache is configured; ensure `CCACHE_DIR` is set for local dev (`/workspace/.ccache` recommended).

### Git Proxy Push Workflow (Binding)

All pushes go through the pre-authenticated Git proxy at `http://github-git-auth:8084/`. The proxy embeds credentials; no token, PAT, or key is ever read, stored, or written to any `.git/config`, shell history, `.netrc`, or committed file. Do not embed credentials in remote URLs.

**Push procedure (always):**

1. **Consolidate locally first.** All feature work lands on `post-quantum-bitshares` (or `master` for workspace). Merge any remote-only commits from the proxy into the local branch before pushing:
   ```bash
   git fetch http://github-git-auth:8084/litepresence/<repo>.git post-quantum-bitshares
   git merge --no-ff FETCH_HEAD   # resolve conflicts preserving P0 work
   ```

2. **Push via the proxy URL directly** (do not add the proxy as a named remote to avoid credential leakage):
   ```bash
   git push http://github-git-auth:8084/litepresence/<repo>.git post-quantum-bitshares:refs/heads/post-quantum-bitshares
   ```

3. **Verify local = remote after push.** The proxy does not update local remote-tracking refs. Always verify:
   ```bash
   loc=$(git rev-parse HEAD)
   rem=$(git ls-remote http://github-git-auth:8084/litepresence/<repo>.git refs/heads/post-quantum-bitshares | awk '{print $1}')
   [ "$loc" = "$rem" ] && echo MATCH || echo MISMATCH
   ```

4. **Force-push only when local is a strict superset.** If the remote has commits not in local, fetch and merge first (step 1). Never force-push to discard remote work. Use `--force` only to overwrite a stale remote tip that your local already contains (fast-forward was rejected due to proxy caching).

5. **Use `tooling/push-all.sh` for the full fleet.** It encodes the correct proxy URLs and branch mappings for all 4 repos + workspace. Run it after local consolidation:
   ```bash
   ./tooling/push-all.sh
   # If any target rejects non-fast-forward, verify local contains remote, then:
   ./tooling/push-all.sh --force
   ```

### Repository Map
| Repo | Purpose | Key Files |
|------|---------|-----------|
| `repos/bitshares-core` | Core blockchain (C++) | `libraries/fc/` (crypto), `libraries/chain/` (consensus), `libraries/net/` (P2P) |
| `repos/bitshares-fc` | Crypto library (submodule) | `src/crypto/` (ML-DSA, ML-KEM, SLH-DSA) |
| `repos/bitshares-js` | JavaScript SDK | `lib/serializer/` (auto-generated), `lib/ecc/` |
| `repos/python-bitshares` | Python SDK | `bitshares/`, `bitsharesapi/` |

### Critical Reminders
- **Never hand-edit `bitshares-js/lib/serializer/src/operations.js`** — it's auto-generated from core's `js_operation_serializer`
- **Always use `nice -n 19 -j3`** for builds (resource limits)
- **Pre-existing test failures are not exempt** — fix if you touch the code
- **Audit subagents are read-only** — they return JSON evidence, never commit
- **One logical change per commit** with conventional messages
- **Funding = Zero** — all audits internal via skills
- **Network is live, value-bearing** — every consensus change is irreversible

### TODO.md Verification Discipline (binding)

Round 3 audits found 715 of 745 TODO checkboxes marked `[x]` were paper closures: claimed passing tests never reproduced, deferred items marked complete, duplicate same-ID entries with contradictory statuses, and stale references to non-existent files and audit rounds. Every agent must follow these rules when checking or unchecking TODO items:

1. **Every `[x]` requires evidence.** A checked item must cite: repo + commit SHA, exact command run, exit code, dated log or artifact hash, test name, and at least one relevant negative assertion. "Verified in audit round 0" without a file:line citation is not evidence.
2. **Deferment is never completion.** If an item's text contains `DEFERRED`, `NOT_COVERED`, `qualified`, `documented as`, or `pending`, the item is still open. Check the box only when the original requirement is fully met.
3. **No duplicate same-ID entries.** One canonical status record per finding ID: `OPEN`, `IMPLEMENTED_UNVERIFIED`, `VERIFIED`, or `DEFERRED`. Do not append a new checked closure with the same ID as an open item without reconciling the original.
4. **No stale references.** Submodule pins must be reachable from upstream. CI workflow paths must exist. Test expectations must not be placeholders (e.g., all-zero `expected_hex`). Audit round directories must contain the JSON they are cited from.
5. **Every reopened item cites its contradiction.** When reopening a previously checked item, cite the specific review finding (reviewer, finding ID, file:line) that contradicts the prior claim.
6. **No checkbox without a test.** If an acceptance criterion (AX-x) exists for the item, the test must run and pass before the box is checked. Source inspection alone is insufficient.
7. **Audit evidence carries `auditor_model`.** Every skill JSON in `build/audit-round-N/` must carry the exact model string per AGENTS.md §11, and baselines (`git rev-parse HEAD`) must be recorded before and after each round.

8. **Commit SHA without completion is not a checkmark.** If a commit exists for a TODO/PLAN item but the item's full acceptance criteria (all tests, negative assertions, cross-repo verification) are not met, annotate the item with the commit SHA(s) and what remains — do NOT change `[ ]` to `[x]`. A commit is evidence of partial work, not evidence of completion. Annotation without checking is the correct, honest state when frontier or cross-group dependencies block full closure.

### Commits ≠ Correctness (binding)

Round 3 audits found that commit activity does not equal correct implementation. Individual primitives passed KATs, but cross-repo wire compatibility (memo layout, signature encoding, authority widths) was never verified end-to-end. Governance latches, emergency sunset, format serving, and migration deadlines were claimed as done but contain omission bypasses, macro-only gates, and sliding grace periods. Every agent must follow these rules:

1. **Integration trumps unit.** A passing unit test on a primitive does not certify cross-repo interop. JS, Python, and core must produce byte-identical wire output for every shared construction (SLH-DSA keys/signatures, memo envelopes, authority widths, PQ signature envelopes). Verify with golden fixtures, not source inspection alone.
2. **Broadcast ≠ construction.** Constructing a PQ signature or memo in an SDK does not mean it reaches the wire. Verify that PQ signatures are actually serialized into the broadcast payload and received by the node — not just that the SDK method returns without error.
3. **Governance gates are code, not assumptions.** One-way latches, emergency sunset, format serving, and migration deadlines must be tested as executable code paths (omission bypasses, two-proposal races, sliding grace periods, macro-only gates). Do not assume they work because they were "designed" to work.
4. **Source inspection is not a test.** Grepping for a symbol or reading a function body does not prove it runs correctly at runtime. Build, run, and assert behavior against real inputs before marking anything complete.
5. **No cosmetic commits.** Changing test names, reformatting, or adding comments does not fix a defect. A fix must change the behavior under test — verify by reverting the fix and confirming the test fails.

### Escalation Path
1. Skill checklists → `build/audit-round-N/<skill>.json`
2. Dispatcher compiles findings → synthesizes repair TODOs
3. Critical/Important findings must close before merge
4. Gate G1 must pass before mainnet activation (see AGENTS.md §10)

---
*Last updated: 2026-12-25. Added Commits ≠ Correctness section; update this section when processes change.*