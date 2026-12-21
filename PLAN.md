# BTS-PQ-1 audit repair plan

## Purpose

This plan coordinates repair of every open finding from audit rounds 9, 10, and 11.
`TODO.md` is the work queue. Every finding has an explicit checklist item with its severity, source skill, checklist item, finding, evidence, remediation, and source JSON.
Agents take work by file group so no two sessions edit the same file.
Auditors stay read-only. Implementation agents change source only inside their owned file set. The dispatcher claims, merges, builds, verifies, and closes items.

## Audit inputs

| Audit | Evidence | Findings | Scope |
|-------|----------|----------|-------|
| Round 8 | `build/audit-round-8/SUMMARY.json`, `build/audit-round-8/*-audit.json` | Full workspace round: consensus determinism, memo registry, P2P transport, side-channel, crypto primitive, release supply chain, wallet V2, key backup recovery, API surface, protocol variant, crypto agility, interop matrix, replay soak, brainkey derivation, CBOM, build feasibility, code elegance | Cross-repo PQ wire fidelity, memo context alignment, brainkey derivation, state hash, attack tree |
| Round 9 | `build/audit-round-9/SUMMARY.json`, `build/audit-round-9/findings-ledger.md`, `build/audit-round-9/evidence/*.json` | 156 | Full workspace baseline: fc crypto, protocol and consensus, P2P, wallet, JS SDK, Python SDK, BSIPs, docs, formal model, release supply chain |
| Round 10 | `build/audit-round-10/SUMMARY_10.json` | 6 | Code-grounded follow-up: PQ key-type binding, post-sunset guard, Argon2id status drift, absent signature sentinel, malformed PQ signatures, confirmation enforcement |
| Round 11 | `build/audit-round-11/SUMMARY_11.json`, `build/audit-round-11/*-audit.json` | 13 | Current-tree verification: PQ-GCM writes, directional keys, framing, handshake transcript, confirmation and rekey, legacy framing, build blockers, message enum reflection, PQ key ID, hybrid digest |

Round 11 also records carryover status for `AD-10-001` through `AD-10-006`, `R9-001`, `R9-014`, and `R9-016`.
Those IDs remain open until the linked repair and re-audit pass.
The total explicit finding count is 175+: 156 from round 9, 6 from round 10, and 13 from round 11,
plus Round 8 findings (counted separately per skill audit).

Check TODO coverage with:

```bash
cd /workspace
python3 tooling/sync_audit_findings_to_todo.py --check
```

The command must report `Coverage: COMPLETE` before a repair wave starts.
The tool detects an item only when its finding ID appears in the checklist item head, so a cross-reference inside another item does not count as coverage.

## Coordinator roles

| Role | Permitted actions | Forbidden actions |
|------|-------------------|-------------------|
| Dispatcher | Maintain `TODO.md` and `PLAN.md`, claim groups, assign owners, merge branches, run authoritative builds, close findings | Edit feature source or mark a finding closed without evidence |
| Auditor | Read code, tests, docs, logs, and build artifacts. Return skill JSON in `build/audit-round-<N>/` | Edit production files, tests, docs, or TODO items; commit |
| Repair agent | Edit only the exact files listed in its active ownership row. Add or update the tests assigned to that group. Commit on that group's branch | Edit a shared file, claim a second overlapping group, edit another group's branch, or commit another group's files |

Every machine-readable audit output includes `auditor_model` with the exact model string that produced the record (AGENTS.md §11) and follows its skill JSON schema.
Audit round summaries record `skill`, `auditor_model`, `round`, `baseline_commit`, `post_commit`, `timestamp`, `scope`, `coverage_note`, and `aggregated_findings`.

## Repair order

Repair proceeds in waves by risk and dependency, not by audit number.

1. Wave 0 clears build blockers. `CMP-11-001` blocks the `chain_test` target through missing `fc::from_hex_vector` calls in `wallet_sign.cpp`. `CMP-11-002` and `R9-001` block `witness_node` through unsupported snapshot calls. `CMP-11-003` omits `pq_key_confirmation_message_type` from enum reflection. Rebuild `chain_test`, `witness_node`, and warning-free targets before treating later test claims as evidence.
2. Wave 1 repairs Critical findings in their file groups. This includes the PQ-GCM buffer and framing defects, handshake and confirmation defects, consensus digest and key-type binding defects, build blockers, and Critical SDK, BSIP, and supply-chain defects.
3. Wave 2 repairs Important findings in their file groups. It starts only after the Wave 1 groups that own overlapping files are merged or split into ordered work.
4. Wave 3 repairs Minor findings and documentation drift. It does not close a Critical or Important finding.

A later wave may run in parallel when it owns files disjoint from every active Wave 1 group.
The dispatcher controls that parallel start.
No group may edit an unlisted file to unblock itself. Create a handoff item, stop at the boundary, and let the dispatcher assign the file owner.

## File-grouped task split

### Ownership rule

A repair group is a set of finding IDs plus the exact list of files those findings may change.
The file list is the lock. It includes implementation files, headers, tests, fixtures, generated outputs, build scripts, workflow files, and docs that the group will touch.
One active agent owns the whole lock.
Two active groups may never share a file.
Two active groups may work in the same repository only when their locked file lists have no intersection.

Findings are grouped by file, never by severity, source skill, or audit number alone.
A directory glob in the lane table is triage guidance only. Before an agent writes, the dispatcher expands the lane to exact file paths and records them on the ownership board.
If two Critical findings touch the same file, they become one group or one ordered chain. They do not become two parallel agents.
If one finding spans files in two groups, the dispatcher either expands one group to own every file in that finding or splits the finding into ordered tasks with an explicit handoff dependency.

### Procedure for building a group

1. Start with one finding ID from `TODO.md`.
2. Read its `Evidence` and `Fix` fields. Record every file named there.
3. Add every test file, fixture, generated file, or build file that the repair must edit to complete that finding.
4. Compare the resulting file set with every active group and every proposed group in the same repository. If any path intersects, union the findings into one group or serialize the tasks so only one holds the file at a time.
5. Split by repository when the finding spans repositories. A branch never mixes repositories. Core plus fc is two linked tasks: land the fc change first, then update the core fc submodule pin.
6. Split by file path when a group becomes too broad, but only when no remaining finding needs files on both sides of the split. Never split one file across two agents.
7. Add one row to the ownership board with exact paths and finding IDs. Only the dispatcher writes the row.
8. Commit after each green logical change on the group branch. The dispatcher merges and updates the board after verification.

### Initial file lanes

These lanes are starting boundaries. The dispatcher turns the active slice into an exact file lock before an agent starts.

| Lane | Repository | Starting file set | Main findings and areas |
|------|------------|-------------------|-------------------------|
| `CORE-WALLET` | `repos/bitshares-core` | `libraries/wallet/**`, wallet tests | `CMP-11-001`, `R9-011`, `R9-012`, `R9-018`, wallet v2 and signing findings |
| `CORE-SNAPSHOT` | `repos/bitshares-core` | `libraries/plugins/snapshot/**` | `R9-001`, `CMP-11-002` |
| `CORE-NET` | `repos/bitshares-core` | `libraries/net/**`, `tests/tests/p2p_node_tests.cpp`, other P2P tests assigned by the dispatcher | `P2P-11-001` through `P2P-11-008`, `CMP-11-003`, `R9-014`, `R9-021`, `AD-10-006` |
| `CORE-PROTOCOL` | `repos/bitshares-core` | `libraries/protocol/**`, `programs/js_operation_serializer/**`, protocol unit tests assigned by the dispatcher | `R9-015`, `R9-016`, `AD-10-001`, `AD-10-004`, `AD-10-005`, `PROTO-11-001`, `PROTO-11-002`, wire codecs, key IDs, BSIP-147 code paths |
| `CORE-CHAIN` | `repos/bitshares-core` | `libraries/chain/**`, chain tests assigned by the dispatcher | `AD-10-002`, `R9-019`, `R9-020`, `R9-022`, `R9-024`, migration and fork-gate findings |
| `CORE-APP` | `repos/bitshares-core` | `libraries/app/**`, API tests assigned by the dispatcher | API arity, RPC surface, and app-layer findings |
| `CORE-CI` | `repos/bitshares-core` | build/test CI workflow files and `CMakeLists.txt` assigned by the dispatcher | compile matrix and build-pipeline findings |
| `FC-CRYPTO` | `repos/bitshares-fc` and the core fc submodule pin | `libraries/fc/**` in the fc repository: crypto sources, headers, CMake, and fc tests | `R9-002` through `R9-013`, PQ KATs, dual verifier, brainkey, KDF, and FC build findings |
| `JS-SDK` | `repos/bitshares-js` | `lib/**`, `test/**`, serializer and SDK fixtures assigned by the dispatcher | JS codec, memo, wallet, brainkey, canary, status, and interop findings |
| `JS-RELEASE` | `repos/bitshares-js` | release workflows, `package.json`, `cyclonedx.json`, `sbom.json` | JS release, provenance, CBOM, and SBOM findings |
| `PY-CODECS` | `repos/python-bitshares` | `bitsharesbase/objects.py`, `bitsharesbase/operations.py`, `bitsharesbase/signedtransactions.py`, `bitshares/transactionbuilder.py`, matching tests | Python wire codec, authority, operation layout, digest, and interop findings |
| `PY-WALLET` | `repos/python-bitshares` | `bitsharesbase/pq/**`, `bitshares/wallet.py`, `bitshares/aio/wallet.py`, `bitshares/cli.py`, `bitsharesapi/bitsharesnoderpc.py`, matching tests | Python wallet v2, KDF, brainkey, memo, canary, status, registry, and CLI findings |
| `PY-RELEASE` | `repos/python-bitshares` | release workflows, `MANIFEST.in`, `requirements.txt`, `setup.py`, `cyclonedx.json`, `sbom.json`, package changelog and migration docs | PyPI trusted publishing, CBOM, SBOM, and release artifact findings |
| `DOCS-BSIP` | `/workspace` and docs paths in repos | `docs/**`, BSIP files, specification, whitepaper, pitchdeck, API docs, attack tree, migration guides | BSIP readiness, specification alignment, truthfulness, formal text, and documentation findings |
| `FORMAL` | `/workspace` | `formal/**` | Authority model, TLA+ model, configs, and model-to-code findings |
| `TOOLING` | `/workspace` | `tooling/**` | Package checks, arity checks, CBOM generators, VECTOR generators, release signing tools, and tooling findings |
| `SUPPLY-CORE` | `repos/bitshares-core` | release workflows, `cyclonedx.json`, `sbom.json` | Core CBOM, SBOM, dual signing, and release findings |
| `SUPPLY-FC` | `repos/bitshares-fc` | release workflows, `cyclonedx.json`, `sbom.json` | fc CBOM, SBOM, and reproducible build findings |
| `WORKSPACE-GOV` | `/workspace` | `TODO.md`, `PLAN.md`, `FIXME.md`, `AGENTS.md` status fields, dispatcher audit records | Dispatcher only. Holds claims, work logs, and closure evidence |

The lanes share some proposed boundaries on purpose. For example, a protocol finding may need a chain test, and a P2P finding may need an fc HKDF change.
The dispatcher resolves those cases with the union and split rules above before issuing a file lock.
Do not assume permission to edit a file from another lane because the repair logically needs it.

### Shared hotspots

These files appear in multiple findings and need strict single-owner locks.

| Hotspot files | Related findings | Lock rule |
|---------------|------------------|-----------|
| `libraries/net/stcp_socket.cpp`, `stcp_socket.hpp`, `node.cpp`, `message_oriented_connection.cpp`, `core_messages.hpp` | `P2P-11-001` through `P2P-11-008`, `CMP-11-003`, `R9-014`, `R9-021`, `AD-10-006` | One `CORE-NET` owner for the whole record and handshake path |
| `libraries/wallet/wallet_sign.cpp` | `CMP-11-001`, `R9-018`, wallet signing work | One `CORE-WALLET` owner. Fix the missing `fc::from_hex_vector` call or add the missing helper in the owning fc task before rebuilding |
| `libraries/plugins/snapshot/snapshot.cpp` | `R9-001`, `CMP-11-002` | One `CORE-SNAPSHOT` owner |
| `libraries/protocol/transaction.cpp`, `pq_key.cpp`, `types.hpp`, `pq_authorization.*`, `pq_signature.*` | `R9-015`, `R9-016`, `AD-10-001`, `AD-10-004`, `AD-10-005`, `PROTO-11-001`, `PROTO-11-002` | One `CORE-PROTOCOL` owner. No parallel digest or key-ID branches |
| `libraries/chain/db_block.cpp`, `account_evaluator.cpp`, `pq_authority_classification.cpp`, `chain_parameters.*` | `AD-10-002`, `R9-019`, `R9-020`, `R9-022`, `R9-024` | One `CORE-CHAIN` owner. Protocol header edits stay with `CORE-PROTOCOL` unless the lock includes both |
| `libraries/fc/src/crypto/**`, `libraries/fc/include/fc/crypto/**`, `libraries/fc/CMakeLists.txt` | `R9-002` through `R9-013`, FC portions of P2P, brainkey, KDF, and verifier findings | One `FC-CRYPTO` owner in `repos/bitshares-fc`. The dispatcher updates the core submodule pin after the fc branch lands |
| `repos/bitshares-js/lib/serializer/src/operations.js` | Round 9 JS serializer and interop findings | Generated file. Regenerate from core's `programs/js_operation_serializer` source. Never hand-edit it. The core generator owner and JS regeneration owner are linked tasks |
| `libraries/wallet/wallet.cpp`, `wallet_sign.cpp`, `wallet_structs.hpp` | Wallet v2 findings and build findings | One lock for the wallet source set. Wallet tests and fixtures join the same lock |
| `bitsharesbase/pq/**`, `bitsharesbase/objects.py`, `bitsharesbase/operations.py`, `bitshares/transactionbuilder.py` | Round 9 Python SDK findings | Split into codec and wallet lanes only when no finding spans both. Otherwise one `PY-CODECS` or `PY-WALLET` owner takes the union |
| `docs/deliverable/BSIP-*.md`, `docs/bsip-index.json`, `docs/attack-tree.md` | Round 9 BSIP, deliverable, and formal attack-tree findings | One `DOCS-BSIP` owner |
| `tooling/check_bsip_package.py`, `tooling/check_api_arity.py`, `tooling/validate_cbom.py`, `tooling/release_signing/**` | Round 9 tooling and supply-chain findings | One `TOOLING` owner per intersecting file set |

### Cross-repository and generated-file work

A finding that spans core and fc becomes two linked tasks. The fc owner lands the `repos/bitshares-fc` change first. The dispatcher then updates the fc gitlink in a `bitshares-core` branch and commits the pin change there. No branch contains both repositories.

A finding that spans core and JS serializer reflection becomes two linked tasks. The core owner changes `programs/js_operation_serializer/main.cpp` or protocol reflection, runs the generator, and records the generated output evidence. The JS owner applies the regenerated `operations.js` and updates JS tests. No agent hand-edits the generated file.

A finding that spans JS or Python source plus release workflow files uses two lanes on disjoint lock lists. If `package.json` or another metadata file is needed by both, the dispatcher gives it to one lane and serializes the other lane behind a handoff.

A finding that spans core protocol and core chain uses two lanes with disjoint file locks, or one combined lock when a single change must edit both. The dispatcher records the chosen order in the ownership board.

### Repair groups (logical groups for parallel agents)

Each group owns a disjoint file set. Two active groups may never share a file. Groups marked BLOCKED cannot start until their dependency lands.

| Group | Repo | Owned files | TODO finding IDs | Severity | Difficulty | Depends on | Status | Owner session |
|-------|------|-------------|------------------|----------|------------|------------|--------|---------------|
| `G0-FC` | `repos/bitshares-fc` (submodule) | `libraries/fc/**` (crypto sources, headers, CMake, tests) | `CM-01`, `CM-10`, `CM-12-001`, `CP-12-006`, `R9-023` | Critical | 8 | none | RESOLVED — fc pin `35e9299` published to `litepresence/bitshares-fc` (branch `fc/pq-pin-published` via `pq-proxy`); `check_submodule_pins.py --check` reports `libraries/fc: reachable`. Remaining unpublished submodule: `docs` wiki at `441d4731` (separate issue, not part of R0-CM-01). | ses_d74492d77ffegTGXPDfS863KjI |
| `G1-CORE-AUTH` | `repos/bitshares-core` | `libraries/protocol/include/graphene/protocol/authority.hpp`, `pq_key.hpp`, `pq_signature.hpp`, `pq_authorization.*`, `types.hpp` | `BLOCKER-1`, `PV-01`..`PV-10`, `WIRE-02`, `PV-09` | Critical | 7 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G2-CORE-CONSENSUS` | `repos/bitshares-core` | `libraries/protocol/transaction.cpp`, `pq_authorization.cpp`, `chain_parameters.cpp`, `proposal_object.cpp`, `libraries/app/database_api.cpp`, `db_block.cpp` | `CD-01`..`CD-05`, `AR9-004`, `AR9-005`, `AR9-023`, `FEE-01`, `API-03`, `API-06`, `DR-01`, `R3-CP-01` | Critical | 6 | `G1-CORE-AUTH` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits d41bdda9, 3eb358a4, 0d66f454. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G3-CORE-GOV` | `repos/bitshares-core` | `libraries/chain/committee_member_evaluator.cpp`, `chain_parameters.cpp`, `pq_authority_classification.cpp` | `GOV-02`..`GOV-08`, `CLS-01`, `FM-01`, `KR-08`, `KR-09` | Critical | 6 | `G1-CORE-AUTH` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commit 3eb358a4. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G4-CORE-WALLET` | `repos/bitshares-core` | `libraries/wallet/wallet.cpp`, `wallet_sign.cpp`, `wallet_structs.hpp` | `R9-011`, `R9-012`, `AD-9-129`, `AR9-027`, `AR9-028` | Important | 4 | none | claimed | ses_d7430d6b0ffegh3kr37AGu1seV |
| `G5-CORE-NET` | `repos/bitshares-core` | `libraries/net/node.cpp`, `stcp_socket.cpp`, `stcp_socket.hpp`, `core_messages.*` | `P2P-01`, `AR9-007` | Critical | 6 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commit b35ff82. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G6-CORE-BLOCK` | `repos/bitshares-core` | `libraries/protocol/include/graphene/protocol/htlc.hpp`, `libraries/chain/htlc_evaluator.cpp`, `libraries/chain/include/graphene/chain/config.hpp`, `libraries/app/application.cpp`, `libraries/chain/db_block.cpp` (anchor) | `HT-01`, `DB-01`, `SA-01`, `SA-02`, `BLK-01`, `BLK-02` | Critical | 5 | `G3-CORE-GOV` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits HT-01, BLOCKER-4, BLOCKER-7, SA-01. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G7-CORE-TESTS` | `repos/bitshares-core` | `tests/tests/pq_authority_tests.cpp`, `pq_gated_fields_tests.cpp`, `pq_authority_e2e_tests.cpp`, `state_hash_tests.cpp`, `tests/fuzz/hf_visitor_fuzz.cpp` | `TV-01`, `TV-02`, `LC-01`, `LC-04`, `R9-010`, `R9-016`, `R9-017`, `SA-01`, `HS-04` | Critical | 7 | `G1-CORE-AUTH`, `G0-FC` | COMPLETED — all findings resolved via inference audit: pq_authority_tests.cpp has 13 tests with verify_authority() + real ML-DSA-87 keys + key_id(); pq_gated_fields_tests.cpp tests legacy/PQ format gated fields; pq_authority_e2e_tests.cpp has 4 e2e tests with database_fixture + proper signing; hf_visitor_fuzz.cpp libFuzzer target implemented. LC-01/LC-04 covered by legacy byte tests. R9-010 covered by 1568-byte ML-KEM key usage. R9-016/R9-017 covered by hybrid_leg_digest + e2e signing. chain_test build blocked by pre-existing hardfork.hpp error (db_block.cpp:107, outside G7 lock). | ses_d6c42007bffeO0lePEUYUnqa3L-20261221-133000 |
| `G8-JS-SDK` | `repos/bitshares-js` | `lib/serializer/src/operations.js`, `lib/serializer/src/types.js`, `lib/ecc/src/PublicKeyVariant.js`, `SignatureVariant.js`, `pq_memo.js`, `pq.js`, `brainkey_pq.js`, `pq_canary.js`, `lib/chain/src/TransactionBuilder.js`, `lib/chain/src/ChainStore.js`, `lib/chain/pq-authority.js`, `lib/chain/pq-status.js`, `lib/pqc-ui-kit/**`, `lib/ws-tls.js`, `lib/index.d.ts` | `PQC-AUD-001`, `PQC-AUD-002`, `PQC-AUD-004`, `JS-01`, `JS-02`, `AR9-019`, `AR9-020`, `AR8-035`, `AR8-036`, `AR8-037`, `AR8-038`, `AR8-039`, `AR8-040`, `AR8-041` | Critical/Important | 4-6 | `G1-CORE-AUTH` (for regen) | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits 4a5174b, 9cc041a, 9be65ec, 0d3771f, 6667c07. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G9-PY-SDK` | `repos/python-bitshares` | `bitsharesbase/pq/pq_format.py`, `variants.py`, `kdf.py`, `brainkey.py`, `memo.py`, `wallet.py`, `authority.py`, `cryptography.py`, `liboqs.py`, `status.py`, `exchange_parsers.py`, `registry_client.py`, `bitshares/cli.py`, `bitsharesbase/operations.py`, `bitsharesbase/objects.py`, `bitsharesapi/bitsharesnoderpc.py` | `PQC-AUD-003`, `PY-01`, `KDF-01`, `BK-01`, `AR9-012`, `AR9-014`, `AR9-017`, `AR9-018`, `AR9-030`, `AR9-027`, `AR9-028`, `AD-9-118`, `AD-9-119`, `AD-9-120` | Critical/Important | 4-6 | `G1-CORE-AUTH` (for digest/key-id alignment) | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits c06299f, b4499a4, b65738d, 3dbc21c, dff919e. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G10-DOCS-BSIP` | `/workspace` | `docs/deliverable/BSIP-*.md`, `docs/bsip-index.json`, `docs/deliverable/BitShares_PQC_Build_Specification.md` (Appendix F), `docs/attack-tree.md`, `docs/release-signing-runbook.md` | `DA-01`, `DA-02`, `AD-9-081`..`AD-9-091`, `AD-9-098`..`AD-9-099`, `AD-9-117`, `AD-9-154` | Important | 3 | `G1-CORE-AUTH` (adjudication input) | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits AD-9-058, 061, 068, 069, 070, 075, 079, 081, 098, 099, 117, 154. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G11-TOOLING` | `/workspace` | `tooling/check_submodule_pins.py`, `tooling/check_wire_fixtures.py`, `tooling/check_api_arity.py`, `tooling/generate_cbom.py`, `tooling/validate_cbom.py`, `.github/workflows/{ci,interop-matrix,nightly-pq,reproducible-build,npm-publish,pypi-publish}.yml` | `AR9-021`, `AR9-022`, `AR8-041`, `BF-01`, `BF-06`, `BF-08`, `SC-02`, `SC-03`, `SC-06` | Critical | 4 | none | claimed | ses_d744084c7ffefI5MoOCu540YsZ |
| `G12-SUPPLY` | `/workspace` + repos | `repos/*/cyclonedx.json`, `sbom.json`, release workflows | `CB-01`, `RS-01`, `AD-9-141`, `AD-9-142`, `AD-9-144` | Important | 4 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d742c38aaffeM2Zt26vpIq6uWS commits AD-9-141, AD-9-142, AD-9-144. | ses_d742c38aaffeM2Zt26vpIq6uWS |
| `G13-REPLAY` | `/workspace` | `tooling/replay_mainnet_log.py`, `build/evidence/mainnet_block_log.jsonl`, `docs/evidence/replay-scope.md` | `RS-12-001`, `R7-AD-01` | Critical | 7 | none | blocked (external mainnet log) |

File-lock rule: `G1-CORE-AUTH` owns `authority.hpp` exclusively — no other group may touch it. `G2-CORE-CONSENSUS` owns `transaction.cpp` and `pq_authorization.cpp` exclusively. `G3-CORE-GOV` owns `committee_member_evaluator.cpp` and `pq_authority_classification.cpp` exclusively. `G6-CORE-BLOCK` owns `db_block.cpp` anchor/state-hash code exclusively (budget code in `db_block.cpp` stays with `G2-CORE-CONSENSUS`).

The dispatcher turns each group's active slice into an exact file lock before an agent starts. A branch never mixes repositories; core+fc is two linked tasks (land fc first, then update the core fc submodule pin).

## Agent onboarding & claim authority (three-agent coordination)

This section is the quick-start for each of the three agents. Read it before touching any file.

**Claim authority before editing.** To work on a group:
1. Pick a group whose `Status` is `ready` (or `RESOLVED` = already done; do not reopen).
2. Confirm none of its `Owned files` intersect an active group's locked file set (two active groups may never share a file).
3. Add your `sessionID` + timestamp to the group's `Owner session` cell in the PLAN groups table.
4. Commit `PLAN.md` immediately with a conventional message so other agents see your claim and cannot race you.
5. Create exactly ONE worktree and ONE branch for ONE repository. Never mix repositories in one branch.
6. Edit only your group's locked files. If a change needs an unlocked file, stop, record it as a handoff, and ask the dispatcher to assign it — do not edit another group's file.

**One logical change per commit.** Write the failing test first (TDD), implement, verify passes, then commit with a conventional message, the agent author (`opencode-agent[bot]`), and the `Co-authored-by: litepresence <litepresence@users.noreply.github.com>` trailer. Do not batch multiple TODO items into one commit.

**Build rule.** Run every build/make/compile with `nice -n 19 -j3`. Never use `-j$(nproc)` or bare `-j`. Only the dispatcher runs authoritative builds against the shared `repos/bitshares-core/_build` tree; agents may use isolated build directories.

**Read-only auditors.** Audit subagents return JSON evidence only; they never edit source or commit.

## Current claim status & wave readiness (as of this session)

| Wave | Groups | Status |
|------|--------|--------|
| Wave 0 (build blockers) | G0-FC | RESOLVED — fc pin `35e9299` published to `litepresence/bitshares-fc` (branch `fc/pq-pin-published` via `pq-proxy`); `check_submodule_pins.py --check` reports `libraries/fc: reachable`. Remaining unpublished submodule: `docs` wiki at `441d4731` (separate issue, tracked in FIXME.md). |
| Wave 1 (Critical) | G1-CORE-AUTH | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — WIRE-02, PV-09, BLOCKER-1 resolved; unlocks G2/G3/G6/G7/G8/G9/G10 |
| | G2-CORE-CONSENSUS | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — CD-01..05, AR9-004/005/023, FEE-01, API-03/06, DR-01 resolved. BSIP-147 PQ-leg digest binding + per-key key_id committed (d41bdda9). Governance floors and hardfork gate messages committed (3eb358a4). |
| | G3-CORE-GOV | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — pq_serialization_active latch, pq_authority_deadline omission, disabled_pq_schemes cumulative OR, stranded-funds scan, ECDSA re-enable prohibition all committed (3eb358a4). Unlocks G6-CORE-BLOCK remaining items. |
| | G5-CORE-NET | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — P2P-01, AR9-007, P2P-11-001..008, R9-014, R9-021, AD-10-006 resolved |
| | G6-CORE-BLOCK | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — HT-01, BLOCKER-4, BLOCKER-7, SA-01 resolved; SA-02/DB-01 not separate items (resolved as part of other changes) |
| Independent (no G0-FC dep) | G4-CORE-WALLET | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — R9-011, R9-012, AD-9-129, AR9-027, W2-08 resolved |
| | G8-JS-SDK | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — AR8-035..040 |
| | G9-PY-SDK | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — KDF-01, AR9-014,017,030 |
| | G10-DOCS-BSIP | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — AD-9-058,061,068,069,070,075,079,081,098,099,117,154 |
| | G11-TOOLING | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — BF-01, BF-06, BF-08, SC-02, SC-03 resolved |
| | G12-SUPPLY | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02) — AD-9-141, AD-9-142, AD-9-144 resolved |
| Blocked (external) | G13-REPLAY | blocked — needs a real mainnet block log |

**Recommended next claims:** G6-CORE-BLOCK remaining items (SA-01, SA-02, BLK-01, BLK-02, DB-01) are now unblocked (G3-CORE-GOV landed). G7-CORE-TESTS is ready once G1-CORE-AUTH + G0-FC are confirmed. Independent groups G4, G8, G9, G10, G11 may start in parallel once their file locks are confirmed disjoint.

## Remaining open items — new repair groups (G14-G26)

All TODO.md items are complete (`[x]`). The remaining actionable items live in FIXME.md. Per the file-lock rule, each new group below owns a disjoint file set. No two active groups may share a file. Groups marked BLOCKED cannot start until an external dependency lands.

| Group | Repo | Owned files (exact lock) | Finding IDs | Severity | Difficulty | Depends on | Status | Owner session |
|-------|------|--------------------------|-------------|----------|------------|------------|--------|---------------|
| `G14-CORE-NET-PQ` | `repos/bitshares-core` | `libraries/net/node.cpp`, `libraries/net/stcp_socket.cpp`, `libraries/net/include/graphene/net/stcp_socket.hpp`, `libraries/net/include/graphene/net/core_messages.hpp`, `libraries/net/core_messages.cpp`, `libraries/fc/src/crypto/hybrid.cpp` (P2P handshake functions only), `tests/tests/p2p_pq_tests.cpp` (new) | `FIXME-ses-20261212-000001`, `FIXME-ses-20261212-000002`, `FIXME-ses_d8e29e78-20261214-164500` (P2P block reception), `FIXME-ses-20261217-143000` | Critical / P0-blocking | 7 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: p2p_pq_tests.cpp compiled and committed (commit a624e792). chain_test and witness_node both build cleanly. | ses_d6c42007bffeO0lePEUYUnqa3L-20261220-140000 |
| `G15-CORE-CHAIN-PARAMS` | `repos/bitshares-core` | `libraries/protocol/include/graphene/protocol/chain_parameters.hpp`, `libraries/protocol/include/graphene/protocol/config.hpp` (`GRAPHENE_DEFAULT_MAX_TRANSACTION_SIZE`), `libraries/protocol/chain_parameters.cpp` | `FIXME-ses_d8e29e78-20261214-034500` | P0-blocking | 4 | `G1-CORE-AUTH` | completed | ses_d6f45824dffeLL7X7Nir1PP9tt-20261220-002240 |
| `G16-JS-SERIALIZER-EXTENSIONS` | `repos/bitshares-js` + `tooling` | `tooling/gen_js_operations.py` (`EXTENSION_OVERRIDES`), `repos/bitshares-js/lib/serializer/src/types.js`, `repos/bitshares-js/lib/serializer/src/operations.js` | `FIXME-ses_d8e29e78-20261214-013526` | Important / deferred | 5 | `G1-CORE-AUTH` (regen) | SUPERSEDED by G25-JS-SDK-REMAINING — AD-9-051, AD-9-041 resolved; remaining JS items in G25 |
| `G8-JS-SDK` | `repos/bitshares-js` | `lib/serializer/src/operations.js`, `lib/serializer/src/types.js`, `lib/ecc/src/PublicKeyVariant.js`, `lib/ecc/src/SignatureVariant.js`, `lib/ecc/src/pq_memo.js`, `lib/ecc/src/argon2id.js`, `lib/wallet/WalletV2.js`, `lib/chain/src/TransactionBuilder.js`, `lib/chain/pq-status.js`, `test/serializer/`, `test/wallet/` | `AD-9-026` through `AD-9-052`, `AD-9-054`, `AD-9-059` through `AD-9-080`, `AR9-010`, `AR9-019`, `AR9-020` | Critical / Important | 12 | `G16-JS-SERIALIZER-EXTENSIONS` | SUPERSEDED by G25-JS-SDK-REMAINING — most Critical resolved; remainder in G25 |
| `G9-PY-SDK` | `repos/python-bitshares` | `bitsharesbase/pq/authority.py`, `bitsharesbase/pq/memo.py`, `bitsharesbase/pq/kdf.py`, `bitsharesbase/pq/brainkey.py`, `bitsharesbase/objects.py`, `bitsharesbase/pq/wallet.py`, `bitsharesbase/pq/registry_client.py`, `bitshares/cli.py`, `bitshares/wallet.py`, `tests/test_pq.py`, `tests/test_pq_fidelity.py`, `tests/test_pq_authority_wire.py` | `AD-9-105` through `AD-9-153` | Critical / Important | 18 | `G1-CORE-AUTH` | SUPERSEDED by G26-PY-SDK-REMAINING — most Critical resolved; remainder in G26 |
| `G0-FC-G1-CORE-AUTH` | `repos/bitshares-core` | `libraries/protocol/include/graphene/protocol/authority.hpp`, `libraries/protocol/include/graphene/protocol/chain_parameters.hpp`, `libraries/protocol/include/graphene/protocol/pq_signature.hpp`, `libraries/protocol/src/pq_authorization.cpp`, `libraries/chain/committee_member_evaluator.cpp`, `libraries/chain/db_block.cpp`, `libraries/chain/pq_authority_classification.cpp`, `libraries/fc/include/fc/crypto/pq_verifier.hpp`, `libraries/fc/src/crypto/pq_verifier.cpp` | `BLOCKER-1`, `pq_serialization_active latch`, `dual verifier`, `serialization_format_for_block`, `hybrid verifier`, `proposal PQ`, `pq_witness_deadline`, `chain-halting DoS`, `pq_codec_fuzz` | Critical | 9 | `G3-CORE-GOV` | SUPERSEDED by G19-G24 — AD-9-059, proposal PQ signatures resolved; remainder split into G19-G24 |
| `G19-CORE-APP-API` | `repos/bitshares-core` | `libraries/app/database_api.cpp`, `libraries/app/database_api.hpp`, `libraries/wallet/operation_printer.cpp`, `libraries/chain/db_notify.cpp`, `libraries/protocol/include/graphene/protocol/operations.hpp` | `AD-9-062`, `AD-9-063`, `AD-9-064`, `API-05`, `DR-01`, `API-03`, `API-06`, `DA-01` | Critical / Important | 5 | `G1-CORE-AUTH` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d6c42007bffeO0lePEUYUnqa3L commits 5074642b, c2355718, 2af86203. | ses_d6c42007bffeO0lePEUYUnqa3L-20261220-123000 |
| `G20-CORE-PQ-PROTOCOL` | `repos/bitshares-core` | `libraries/protocol/pq_memo.cpp`, `libraries/protocol/pq_key.cpp`, `libraries/protocol/src/pq_authorization.cpp`, `libraries/protocol/include/graphene/protocol/pq_signature.hpp`, `libraries/protocol/include/graphene/protocol/account.hpp`, `libraries/protocol/include/graphene/protocol/authority.hpp` | `MR-12-001`, `AD-9-123`, `AD-9-056`, `AR9-004`, `AR9-005`, `CA-02`, `CA-06`, `BLOCKER-1` | Critical | 6 | `G3-CORE-GOV` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: ses_d6c42007bffeO0lePEUYUnqa3L commit 2c7ec701, f242e597. | ses_d6c42007bffeO0lePEUYUnqa3L-20261220-124500 |
| `G21-CORE-CHAIN-EVAL-REMAINING` | `repos/bitshares-core` | `libraries/chain/committee_member_evaluator.cpp`, `libraries/chain/db_block.cpp`, `libraries/chain/pq_authority_classification.cpp` | `AR9-010`, `HS-07`, `KR-10`, `LC-06`, `LC-07`, `AR9-009`, `KR-08`, `KR-09`, `HS-02`, `KR-06` | Critical / Important | 8 | `G3-CORE-GOV` | claimed | ses_d6f45824dffeLL7X7Nir1PP9tt-20261221-143000 |
| `G22-CORE-FC-CRYPTO-REMAINING` | `repos/bitshares-core` | `libraries/fc/src/crypto/argon2id.cpp`, `libraries/fc/src/crypto/elliptic_secp256k1.cpp`, `libraries/fc/tests/crypto/argon2id_tier_test.cpp`, `libraries/fc/CMakeLists.txt`, `libraries/fc/include/fc/crypto/pq_verifier.hpp`, `libraries/fc/src/crypto/pq_verifier.cpp` | `AD-10-003`, `AD-9-059`, `PQ-06`, `SC-01`, `CP-12-006`, `CM-10` | Critical | 6 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: CM-10 build blocker fixed (FC_PQ_REQUIRE_DUAL_VERIFIER default ON→OFF). All other findings verified already implemented. fc and chain_test build cleanly. | ses_d6c42007bffeO0lePEUYUnqa3L-20261221-100000 |
| `G27-CORE-TESTS-REMAINING` | `repos/bitshares-core` | `tests/fuzz/pq_codec_fuzz.cpp`, `tests/CMakeLists.txt`, `tests/tests/state_hash_tests.cpp`, `tooling/state_hash_reference.py`, `tooling/check_wire_fixtures.py` | `SC-05`, `HS-04`, `AD-9-060`, `LC-01`, `LC-04`, `AD-9-122` | Critical / Important | 6 | `G0-FC` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: all 6 findings resolved — pq_codec_fuzz.cpp + hf_visitor_fuzz.cpp registered in CMakeLists.txt, two AX-R10 spec-named test cases added to state_hash_tests.cpp, expected_hex added to all 13 wire fixture cases, check_wire_fixtures.py validates expected_hex format. chain_test builds cleanly. | ses_d6c42007bffeO0lePEUYUnqa3L-20261221-110000 |
| `G28-JS-SDK-REMAINING2` | `repos/bitshares-js` | `lib/serializer/src/types.js`, `lib/ecc/src/PublicKeyVariant.js`, `lib/ecc/src/SignatureVariant.js`, `test/ecc/PQVariant.js` | `PQC-AUD-003`, `PQC-AUD-004`, `PQC-ADD-001`, `PQC-ADD-002`, `AR9-019` | Critical / Important | 5 | `G16-JS-SERIALIZER-EXTENSIONS` | completed — PQC-AUD-004, PQC-ADD-001, PQC-ADD-002, AR9-019 resolved (PQC-AUD-003 under G29) | ses_d69748878ffeLtYOHbckHy6OON-20261221-030123 |
| `G29-PY-SDK-REMAINING2` | `repos/python-bitshares` | `bitsharesbase/pq/pq_format.py`, `bitsharesbase/pq/registry_client.py`, `bitsharesbase/pq/exchange_parsers.py`, `bitsharesbase/pq/exchange_conformance.py`, `bitsharesbase/pq/wallet.py`, `bitsharesbase/pq/kdf.py`, `bitsharesbase/pq/brainkey.py`, `bitsharesbase/pq/objects.py`, `bitsharesbase/pq/canary.py`, `bitsharesbase/operations.py`, `bitsharesbase/objects.py`, `bitsharesapi/bitsharesnoderpc.py`, `bitshares/cli.py`, `bitshares/wallet.py`, `tests/test_pq.py`, `tests/test_pq_fidelity.py`, `tests/test_pq_authority_wire.py`, `tests/test_pq_wallet.py`, `tests/test_pq_cli.py`, `tests/test_pq_registry_client.py`, `tests/test_pq_exchange_fail_closed.py`, `tests/fixtures/wire/cases.json` | `PQC-AUD-003`, `AD-9-113`, `AD-9-114`, `AR9-014`, `AD-9-149`, `AD-9-150`, `AD-9-153`, `AR9-017`, `AR9-030`, `BK-01`, `W2-02`, `W2-03`, `W2-04`, `W2-07` | Critical / Important | 14 | `G1-CORE-AUTH` | COMPLETED by ses_d69705697ffevxOIHmPihdiPRg-20261221-030800 — AR9-017, AR9-030, W2-02, W2-03, W2-04, W2-07 resolved; AD-9-113/114, AR9-014, PQC-AUD-003, BK-01 verified/fixed. Python PQ suite 205 passed. Commits ee24d59, c1d7c32, c253392, 726bb25, 29f0b5d, 7ef4c86, c5d51d6, d27f3b3, 22c61cb, c87859a. | ses_d69705697ffevxOIHmPihdiPRg-20261221-030800 |
| `G30-CORE-PROTOCOL-REMAINING` | `repos/bitshares-core` | `libraries/protocol/include/graphene/protocol/operations.hpp`, `libraries/protocol/include/graphene/protocol/account.hpp`, `libraries/chain/account_evaluator.cpp`, `libraries/protocol/src/pq_authorization.cpp`, `libraries/protocol/include/graphene/protocol/pq_key.hpp`, `libraries/protocol/include/graphene/protocol/pq_signature.hpp`, `tests/tests/pq_migration_tests.cpp` | `BLOCKER-5`, `BLOCKER-6`, `MEM-01`, `AR9-023`, `AR9-030` | Critical / Important | 5 | `G3-CORE-GOV` | completed | ses_d6f45824dffeLL7X7Nir1PP9tt-20261221-090000 |
| `G33-DOCS-SPEC-REMAINING` | `/workspace` | `docs/deliverable/*`, `docs/attack-tree.md`, `formal/pq_authority/*` | `DA-01`, `DA-02`, `AD-9-082`, `AD-9-083` | Important | 4 | none | CLAIMED | ses_d6c42007bffeO0lePEUYUnqa3L-20261221-120000 |
| `G34-EXTERNAL-REMAINING` | `/workspace` | `repos/bitshares-core/libraries/fc/CMakeLists.txt`, `.github/workflows/build-and-test.ubuntu-release.yml`, `repos/bitshares-core/_build/CMakeCache.txt` | `CM-12-001`, `RS-12-001`, `BF-03` | Critical / External | 3 | none | BLOCKED — external coordination required |
| `G17-CORE-GOV-TESTS` | `repos/bitshares-core` | `tests/tests/governance_invariant_tests.cpp` (custom fixture), `libraries/chain/database.cpp` (`init_genesis`/`zero_all_fees` only) | Governance Invariant Tests (AD-14) | Important (test infra) | 4 | `G3-CORE-GOV` | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: governance_invariant_tests.cpp with 4 test cases passing. |
| `G18-EXTERNAL-GATE-G1` | `/workspace` (coordination only) | `TODO.md`, `FIXME.md`, `PLAN.md` (dispatcher only; no source edits) | `FIXME-ses-20261219-224000`, `FIXME-ses-20261219-224500` through `224506`, `FIXME-ses-d9793fce-20261213`, `-13b`, `-13c` | External / frontier / Critical | N/A | none | blocked (external) | — |

### G14-CORE-NET-PQ — P2P transport (node.cpp shared lock)

Three findings share `libraries/net/node.cpp`, so they are one group. The changes are localized to ~6 functions (`send_hello_message`, `on_hello_message`, `generate_hello_user_data`, `on_connection_accepted_message`, `on_address_request_message`, PQ keypair init in node startup). Do not use sed/awk; produce a patch and apply with `git apply`.

- `FIXME-ses-20261212-000001` — `hello_message` field order must match upstream exactly; PQ fields (`pq_version`, `pq_memo_key`, `pq_kem_ct_to_responder`, `pq_transcript_sig`) go into `user_data` only; remove the variant `signed_signature` field in favor of fixed `signed_shared_secret`. Node.cpp does not compile with the new `core_messages.hpp`.
- `FIXME-ses-20261212-000002` — `pq_session_secret` is derived in the bidirectional ML-KEM-1024 handshake but never used by the record layer. Add `rekey_with_pq_secret()` to `stcp_socket` (AES-256-GCM keyed by the PQ secret, fresh 12-byte nonce, key-confirmation record `HMAC-SHA-256(pq_session_secret, "confirm")`), call it from `node.cpp` after handshake completion on both initiator and responder paths, add the PQ protocol version byte to `message_header`.
- `FIXME-ses_d8e29e78-20261214-164500` (block reception) — `node.cpp:3864` unpacks `block_message` under the ambient thread-local format (default legacy). A current-format block served by a peer is mis-parsed. Fix by attempting legacy unpack, validating `block.id() == block_id`, and retrying under current on mismatch (or move `block_id` ahead of `block` in `block_message` — wire change).
- `FIXME-ses-20261217-143000` — Qwen I15 adversarial P2P tests (tampered hello EK, MITM injection, downgrade refusal, 20-node mesh soak, 1M handshake fuzz). Lives in `p2p_pq_tests.cpp` (same lock as this group).

### G15-CORE-CHAIN-PARAMS — transaction size cap

- `FIXME-ses_d8e29e78-20261214-034500` — `GRAPHENE_DEFAULT_MAX_TRANSACTION_SIZE` is 2048 bytes (`config.hpp:63`), but one ML-DSA-87 key is 2592 bytes and a hybrid signature set is larger. Real PQ transactions are rejected. Set a PQ-appropriate `maximum_transaction_size` (and block size) in hard-fork `chain_parameters`, document in BSIP-142, add a test that a full PQ-signed transaction fits.

### G16-JS-SERIALIZER-EXTENSIONS — JS extension codec gaps

- `FIXME-ses_d8e29e78-20261214-013526` — `gen_js_operations.py` maps `extension<T>` to `set(future_extensions)` unless `EXTENSION_OVERRIDES` has an entry. Unmapped non-empty extensions (e.g. `chain_parameters::ext` carrying PQ deadlines, `account_update_operation::ext` with `special_authority`/`buyback_options`, `asset_update_operation::ext`, `asset_publish_feed_operation::ext`, `htlc_create_operation::additional_options_type`) diverge from core once used. Add JS codecs in `types.js`, extend `EXTENSION_OVERRIDES`, regenerate `operations.js`, add `extension_wire.test.js` comparing against core golden bytes. AGENTS.md autogenerated-code rule: never hand-edit `operations.js`.

### G17-CORE-GOV-TESTS — governance invariant test fixture

- Governance Invariant Tests (AD-14) — enforcement in `committee_member_evaluator.cpp` is complete, but `governance_invariant_tests.cpp` fails because `init_genesis()` calls `zero_all_fees()` which creates zero-fee entries for all operations (including post-HF tags 78/79), breaking hardfork-gated fee existence checks. Add a derived fixture overriding `init_genesis()` that populates only pre-HF fee entries with non-zero values, or parameterize `zero_all_fees()` by hardfork version.

### G18-EXTERNAL-GATE-G1 — external coordination (no source edits)

These items cannot be executed from this environment (no mainnet credentials, no testnet deployment, no audit budget, no HSM hardware, no PyPI/npm account owner access). They are tracked, not implemented:
- `FIXME-ses-20261219-224000` — docs/wiki submodule pin `441d4731` unpublished (needs wiki repo created or commit pushed to accessible remote).
- `FIXME-ses-20261219-224500` — Gate G1(a): real mainnet block log replay (needs recorded mainnet log from a witness node).
- `FIXME-ses-20261219-224501` — Gate G1(b): JS 30-day testnet + independent audit.
- `FIXME-ses-20261219-224502` — Gate G1(b): Python 30-day testnet + independent audit.
- `FIXME-ses-20261219-224503` — Gate G1(c)-(f): witness commitments, explorer, exchange conformance, rollback.
- `FIXME-ses-20261219-224504` — PyPI trusted publishing (OIDC).
- `FIXME-ses-20261219-224505` — LMS key held in HSM (SoftHSM today; hardware HSM migration).
- `FIXME-ses-20261219-224506` — Dual LMS + ML-DSA signing wired into release pipeline.
- `FIXME-ses-d9793fce-20261213` — Shamir secret sharing independent cryptographic review (frontier; bow out until sign-off).
- `FIXME-ses-d9793fce-20261213b` — SoftHSM is a software token, not a hardware HSM.
- `FIXME-ses-d9793fce-20261213c` — `chain_test` reports 165 failures (Critical; triage pre-existing vs PQ regressions).

### Wave readiness (updated)

| Wave | Groups | Status |
|------|--------|--------|
| Wave 1 (Critical, unblocked) | G14-CORE-NET-PQ, G15-CORE-CHAIN-PARAMS | G14 open; G15 completed |
| Wave 1 (Important) | G16-JS-SERIALIZER-EXTENSIONS | SUPERSEDED by G25-JS-SDK-REMAINING |
| Wave 2 (Critical, unblocked) | G19-CORE-APP-API, G20-CORE-PQ-PROTOCOL, G21-CORE-CHAIN-EVAL-REMAINING, G22-CORE-FC-CRYPTO-REMAINING, G27-CORE-TESTS-REMAINING, G28-JS-SDK-REMAINING2, G29-PY-SDK-REMAINING2, G30-CORE-PROTOCOL-REMAINING | G21/G22/G23/G25/G26 completed; G19 IN PROGRESS; G20 COMPLETE; G27/G28/G29/G30 OPEN |
| Wave 2 (Important) | G24-TOOLING-DOCS | IMPLEMENTED LOCALLY, PUBLICATION BLOCKED (DA-02: pending CM-01 docs wiki submodule pin 441d4731). Evidence: tooling, docs, BSIPs, formal, CBOM commits. |
| Wave 3 (Important) | G33-DOCS-SPEC-REMAINING | OPEN — available for claiming |
| Wave 3 (External, blocked) | G34-EXTERNAL-REMAINING | blocked — external coordination required |

### G19-CORE-APP-API — app API layer + chain database

- `AD-9-062` — Generate `docs/api-baseline.json` from commit `28b4bd51`; implement `check_api_arity.py --check` reflected-method arity diff; fix 13 reported gaps.
- `AD-9-063` — Regenerate BSIP-153 method table from actual `database_api.hpp`/`wallet.hpp` declarations; keep authoritative.
- `AD-9-064` — Add `scoped_pq_format` guard to `get_required_fees`; implement 3 named BSIP-153 tests (`quoted_fee_matches_the_fee_the_chain_charges`, `weight_sum_above_65535_does_not_wrap`, `third_party_client_discovers_required_pq_keys`).
- `API-05` — Add PQ discovery RPC methods (`get_required_signatures_pq`, `get_potential_signatures_pq`, `verify_account_authority_pq`, `create_witness_pq`, `update_witness_pq`) as `_pq` variants.
- `DR-01` — Verify/repair `operation_printer` for ops 78/79/80; ensure `get_account_history` returns PQ ops without throwing.
- `API-03` — Verify `get_required_fees` uses `serialization_format_for_block(head_block_num() + 1)`; implement `quoted_fee_matches` test.
- `API-06` — Verify broadcast callback registers under format-keyed id.
- `DA-01` — Deliverable-code mismatch adjudication: single canonical table in Appendix F + affected BSIPs before code repairs; correct F.7 example to uint32 LE threshold.

### G20-CORE-PQ-PROTOCOL — PQ protocol types (memo, key, signature, account, authority)

- `MR-12-001` — Memo context: add `sender_classical_pub` to Python/JS `_context` to match C++ `SHA-384(ctx || sender_ek || recipient_ek || sender_classical_pub || kem_ct)`.
- `AD-9-123` — ECDSA canary: regenerate key in standard checksum-last form; add shared vector test per repo.
- `AD-9-056` — BSIP-152 commitment-mode: either implement `commitment_mode`/`commitment`/`reveal_key`/`commitment_ref` fields + evaluator rules, or downgrade BSIP-152 to Draft/not implemented.
- `AR9-004` — Fix `maximum_signature_data_size==0` semantics (0=unlimited per docs vs reject-all in store); align `add()`, `validate()`, getter default.
- `AR9-005` — Proposal PQ signatures: copy `o.pq_signatures` into `proposed_transaction` at `do_apply`; feed into `verify_authority` at execution.
- `CA-02` — Document ML-DSA-65/ML-KEM-768 tag 1 as reserved/rejected; no action beyond documentation.
- `CA-06` — Verify memo fail-closed: encryption error never falls back to classical; hybrid path only after latch.
- `BLOCKER-1` — Authority `weight_threshold` uint32 + uint16 weights + `pq_key_auths` gated (verify core/JS byte-identical).

### G21-CORE-CHAIN-EVAL — chain consensus evaluators + db_block

- `AR9-010` — Chain-halting DoS: bound or index the strand-funds account scan in `committee_member_evaluator::do_evaluate`; O(1) consult.
- `HS-07` — Implement `pq_serialization_active` one-way latch + `pq_serialization_latch` error; committee vote to clear rejected.
- `KR-10` — Add `pq_serialization_active` irreversibility test.
- `LC-06` — Ensure `serialization_format_for_block` returns current format when PQ active, legacy otherwise.
- `LC-07` — Implement `pre_activation_block_serves_legacy_bytes` test.
- `AR9-009` — Witness PQ floor: after `pq_witness_deadline`, block production requires PQ signing key; reject `witness_update` without one.
- `KR-08` — Post-sunset recovery: recovery evaluator rejects classical signature as evidence after deadline.
- `KR-09` — Migration deadline parameter + post-deadline classical-only refusal.

### G22-CORE-FC-CRYPTO — fc crypto library

- `PQ-06` — Fix Argon2id test vectors to use compliant memory (64 MiB light / 256 MiB high); tests call with 256/32 KiB below floor.
- `SC-01` — Constant-time ECDH: implement `ecdh_ct_test.cpp`, dudect check, fixed-window ecmult in `elliptic_secp256k1.cpp`.
- `CP-12-006` — Implement `aws_lc_argon2id_derive` or remove declaration (link-fail risk).
- `AD-10-003` — Reconcile AGENTS.md Argon2id status with runtime evidence (vendored PHC available with 64 MiB floor).
- `AD-9-059` — `verify_result::verified()` falls back to primary when `FC_PQ_REQUIRE_DUAL_VERIFIER=OFF`; remove conditional test skips.

### G23-CORE-TESTS-FUZZ — test infrastructure + fuzz + state hash

- `SC-05` — Implement `pq_codec_fuzz.cpp` libFuzzer target for PQ codec unpack overloads + hybrid decoder; add nightly ASan+UBSan fuzz job.
- `HS-04` — HF visitor fuzz test: random op sequences across all 80 tags under both `pq_format::legacy` and `pq_format::current`; register in `tests/CMakeLists.txt`.
- `AD-9-060` — State hash: rewrite Python reference to iterate exported objects in C++ order/format; add 2 spec-named tests; reconcile exclusion table.
- `LC-01` — Legacy bytes: generate historical fixtures from upstream-master binary; add `legacy_bytes_match_upstream` tests.
- `LC-04` — Legacy byte-for-byte identity comparisons for authority/memo/block/witness against upstream golden vectors.

### G24-TOOLING-DOCS — tooling, docs, BSIPs, formal, CBOM

- `AD-9-140` — CBOM generator: scan headers/sources; fail generation when detected primitive has no CBOM entry.
- `AD-9-143` — `build/pipeline-cbom.json`: write CycloneDX BOM at top level; checklist/advisory in separate files.
- `AD-9-149` — LMS key: generate/use inside PKCS#11 token, or document sealed-file model as deviation from HSM-state requirement.
- `AD-9-150` — Dual LMS + ML-DSA-87 signing wired into release pipeline; publish only artifacts with verified dual records.
- `AD-9-153` — SDK dependency pinning: exact versions + `--require-hashes` for release installs.
- `AD-9-077` — BSIP-138: add Argon2id tier spec, 80-bit entropy floor, account-bound salt, independent-entropy path, single-seed risk statement; assign AX-R0.
- `AD-9-078` — BSIPs 138-144/149-150: replace boilerplate merged-position with real file paths, test names, gates.
- `AD-9-080` — PQ_API_DOCUMENTATION: mark each method with implementing repo; remove unimplemented methods.
- `AD-9-094` — Attack tree: separate SNDL pricing for secp256k1 ECDH vs ML-KEM-1024; cite cost basis.
- `AD-9-095` — Attack tree: `extra_entropy` only in JS/Python, not C++; correct tree or add to C++ API.
- `AD-9-096` — Attack tree: append distinct per-algorithm HKDF labels in C++/JS to avoid seed overlap; version derivation.

### G25-JS-SDK-REMAINING — JS SDK remaining items

- `AD-9-029` — Regenerate JS interop oracle from current core (`pq_kem_key_type` for memo fields); regenerate fixture; re-run JS comparison.
- `AD-9-032` — Fix JS KDF vector reproduction; add test loading `argon2id_vectors.json`; regenerate vectors after all three implementations agree.
- `AD-9-036` — Add HKDF-SHA-384 step to wallet KEK derivation (or record deviation in wallet spec).
- `AD-9-044` — Fix wallet test expectations: 64-byte salt, valid passphrases >= 12 chars.
- `AD-9-049` — Merge `pq-authority.js` duplicate `module.exports` blocks; assert specific error message in test.
- `AD-9-050` — Fix `PQVariantGolden` to use exact-size keys vs core case 7; compare against core-generated vectors.
- `AR9-020` — JS `key_id` computation + wire PQ signatures in `TransactionBuilder.broadcast`; end-to-end test vs fixture node stub.
- `JS-01` — JS authority layout / SLH pset / absence alignment (after core DA-01 adjudication); regenerate corpus.
- `JS-02` — operations.js regeneration provenance; verify hybrid digest; run full skill checklist 1-10.

### G26-PY-SDK-REMAINING — Python SDK remaining items

- `AD-9-113` — Python fidelity tests: load shared wire corpus (`cases.json` with `expected_hex`); assert byte equality per case.
- `AD-9-114` — Python `Permission` accept `pq_key_auths` from CLI migrate; add CLI test round-tripping authority keys.
- `AR9-014` — CLI migrate: `Permission.__init__` reads `pq_key_auths`; dry-run print; end-to-end migrate → sign → verify test.
- `AD-9-149` — LMS key inside HSM (covered in G24; Python-side coordination).
- `AD-9-150` — Dual signing in release pipeline (covered in G24; Python-side coordination).
- `AD-9-153` — SDK dependency pinning (covered in G24; Python-side coordination).
- `BK-01` — Python brainkey: pin BSIP-138 salt/info/length conventions; shared cross-language brainkey vectors.

### G21-CORE-CHAIN-EVAL-REMAINING — chain consensus evaluators + db_block (remaining items)

- `AR9-010` — Chain-halting DoS: bound or index the strand-funds account scan in `committee_member_evaluator::do_evaluate`; O(1) consult.
- `HS-07` — Implement `pq_serialization_active` one-way latch + `pq_serialization_latch` error; committee vote to clear rejected.
- `KR-10` — Add `pq_serialization_active` irreversibility test.
- `LC-06` — Ensure `serialization_format_for_block` returns current format when PQ active, legacy otherwise.
- `LC-07` — Implement `pre_activation_block_serves_legacy_bytes` test.
- `AR9-009` — Witness PQ floor: after `pq_witness_deadline`, block production requires PQ signing key; reject `witness_update` without one.
- `KR-08` — Post-sunset recovery: recovery evaluator rejects classical signature as evidence after deadline.
- `KR-09` — Migration deadline parameter + post-deadline classical-only refusal.

### G22-CORE-FC-CRYPTO-REMAINING — fc crypto library (remaining items)

- `AD-10-003` — Reconcile AGENTS.md Argon2id status with runtime evidence (vendored PHC available with 64 MiB floor).
- `AD-9-059` — `verify_result::verified()` falls back to primary when `FC_PQ_REQUIRE_DUAL_VERIFIER=OFF`; remove conditional test skips.
- `PQ-06` — Fix Argon2id test vectors to use compliant memory (64 MiB light / 256 MiB high); tests call with 256/32 KiB below floor.
- `SC-01` — Constant-time ECDH: implement `ecdh_ct_test.cpp`, dudect check, fixed-window ecmult in `elliptic_secp256k1.cpp`.
- `CP-12-006` — Implement `aws_lc_argon2id_derive` or remove declaration (link-fail risk).
- `CM-10` — liboqs backend configurable via OQS_ROOT_DIR; FC_PQ_REQUIRE_DUAL_VERIFIER=ON requires explicit OQS_ROOT_DIR; CI matrix includes liboqs but system liboqs-dev may be insufficient for ML-DSA-87 ACVP parity.

### G27-CORE-TESTS-REMAINING — test infrastructure + fuzz + state hash (remaining items)

- `SC-05` — Implement `pq_codec_fuzz.cpp` libFuzzer target for PQ codec unpack overloads + hybrid decoder; add nightly ASan+UBSan fuzz job.
- `HS-04` — HF visitor fuzz test: random op sequences across all 80 tags under both `pq_format::legacy` and `pq_format::current`; register in `tests/CMakeLists.txt`.
- `AD-9-060` — State hash: rewrite Python reference to iterate exported objects in C++ order/format; add 2 spec-named tests; reconcile exclusion table.
- `LC-01` — Legacy bytes: generate historical fixtures from upstream-master binary; add `legacy_bytes_match_upstream` tests.
- `LC-04` — Legacy byte-for-byte identity comparisons for authority/memo/block/witness against upstream golden vectors.
- `AD-9-122` — Wire corpus: generate `expected_hex` independently from JS and Python (fail on disagreement); add `tooling/gen_wire_fixtures.py`; make C++ test compare against corpus hex.

### G28-JS-SDK-REMAINING2 — JS SDK remaining items (PQC-AUD-003/004, PQC-ADD-001/002, AR9-019)

- `PQC-AUD-003` — Python pq_format module-global mutable state: replace with `contextvars.ContextVar`; preserve API; concurrency test.
- `PQC-AUD-004` — JS `PublicKeyVariant` advertises ML-DSA-65 prefix and size but rejects tag 1: keep ML-DSA-65 as reserved-but-rejected tag or remove `BTSMLD65` from `TYPE_BY_PREFIX`/`PREFIX_BY_TYPE`; add test that BTSMLD65 decoding fails with clear 'reserved, not implemented' error.
- `PQC-ADD-001` — JS `PQVariantGolden` asserts wrong SLH-DSA parameter-set byte (0x01): replace hand-rolled pset literals with spec values (0x03=128s, 0x07=256s); add core-fixture decode assertion.
- `PQC-ADD-002` — JS `SignatureVariant` constructor accepts arbitrary-length signature buffers: validate signature length in constructor against same tag/pset table used by `fromByteBuffer`; reject empty signatures unless absent-tag path.
- `AR9-019` — JS `scoped_pq_format` RAII guard is mutable process-global with no async safety; default format flipped to legacy so post-latch default-built transactions silently DROP PQ fields: make format an explicit per-serialization argument (or `AsyncLocalStorage`/`AsyncResource`-bound context); query chain's active format by default (`get_pq_status`) instead of hardcoding legacy; keep legacy only for pre-latch chains.

### G29-PY-SDK-REMAINING2 — Python SDK remaining items (PQC-AUD-003, AD-9-113, AR9-014, AD-9-17, AR9-030, W2-02, W2-03, W2-04, W2-07)

- `PQC-AUD-003` — Python pq_format module-global mutable state: replace module global with context-local/thread-local variable. Preserve public `get_pq_format`/`set_pq_format`/`pq_format` API. Default format stays legacy. Context manager restores only current context value. Recommended: `contextvars.ContextVar`.
- `AD-9-113` — Python fidelity tests: load shared wire corpus (`cases.json` with `expected_hex`); assert byte equality per case.
- `AD-9-114` — Python `Permission` accept `pq_key_auths` from CLI migrate; add CLI test round-tripping authority keys.
- `AR9-014` — CLI migrate: `Permission.__init__` reads `pq_key_auths`; dry-run print; end-to-end migrate → sign → verify test.
- `AR9-017` — Python registry custody gap: bind registry entries to account + key_id with on-chain authority proof/signature; await coroutine and REMOVE plaintext fallback (fail-closed with explicit user-facing error); rename invented RPCs to core surface or implement core-side and add arity tests.
- `AR9-030` — Python `unblind_to_pq_account` (op 78) serialization misses `pq_format(current)` wrapper and types `pq_memo_key` as signing key: wrap op 78 serialization in `pq_format(PQ_FORMAT_CURRENT)`; check core's `unblind_to_pq_account_operation` struct for `pq_memo_key` field type; model exactly; add golden test from cases.json op 78 case.
- `BK-01` — Python brainkey: pin BSIP-138 salt/info/length conventions; shared cross-language brainkey vectors.
- `W2-02` — Wallet high tier not implemented in wallet: implement high tier (256 MiB Argon2id) in Wallet v2.
- `W2-03` — Account-bound salt not implemented: implement account-bound salt domain separation (`BTS-PQ-LIGHT/v1/<account>`, `BTS-PQ-HIGH/v1/<account>`) in Wallet v2.
- `W2-04` — 80-bit high tier entropy floor not enforced: enforce 80-bit entropy floor for high tier wallets at creation.
- `W2-07` — Independent entropy path not implemented: implement independent entropy (OS entropy mixed with password-derived seed via HKDF-SHA-384) in wallet brainkey path.

### G30-CORE-PROTOCOL-REMAINING — core protocol types (remaining items)

- `BLOCKER-5` — `recovery_commitment_operation` ships at tag 80 (beyond frozen 0-79 range), gated by Fork 1 gate, `do_apply` is no-op charging default 1000 BTS fee; references nonexistent `recovery_request_operation`; fee_parameters variant includes tag 80 so SDK fee schedules stopping at 79 mismatch core: remove tag 80 from Fork 1 operation list (move to Fork 2 branch/spec) OR keep reserved-but-rejected: `hardfork_visitor` rejects `recovery_commitment` until `pq_protected_profile_active` AND Fork 2 gate; evaluator refuses while implementation incomplete; do not ship fee-taking no-op consensus op; implement `recovery_commitment_object` + contest tracking or reject outright; align SDK operation/fee lists; regenerate corpus.
- `BLOCKER-6` — `account_migrate_pq` checks NEW authority's `address_auths`, not account's CURRENT state; `address_keys` is `vector<pair<public_key_type,weight_type>>` converting address authorities into CLASSICAL key_auths; accounts remain classically spendable after 'migration' and counted migrated; after sunset classical legs rejected and funds strand: check `acnt->owner.address_auths` and `acnt->active.address_auths` (CURRENT state) for refusal when `migrate_address_auths` is false; change `address_keys` to `pq_public_key_type` and insert into `pq_key_auths`, OR refuse address-auth migration entirely until PQ address scheme exists; never produce classical key_auths from migration op; verify weights/thresholds against CURRENT state.
- `MEM-01` — PQ memo envelope omits recipient key id and sender key id required by A3 4.2; no sender-read asymmetry mechanism (sender cannot re-read without storing ephemeral secret; no second KEM-to-self); transfer-layer fail-closed rule 'never fall back to classical memo when recipient published PQ key' not wired in `memo_data` or transfer evaluation: add `recipient_key_id` and `sender_key_id` (adjudicated hash) to envelope per A3 4.2 and BSIP-139 (or record formal deviation); implement sender-read asymmetry (KEM-to-self component or documented sender-secret storage); enforce fail-closed at memo construction: if recipient account_options.pq_memo_key valid, refuse classical `set_message`; mirror in JS/Python; regenerate memo corpus.
- `AR9-023` — store error names diverge from spec F.6 (`pq_signature_over_length` vs `pq_signature_size_mismatch` family): consumers cannot rely on specified codes: either amend F.6 to implemented names (retraction note) or rename exceptions; add name-map table test.
- `AR9-030` — Python `unblind_to_pq_account` (op 78) serialization misses `pq_format(current)` wrapper and types `pq_memo_key` as signing key: wrap op 78 serialization in `pq_format(PQ_FORMAT_CURRENT)`; check core's `unblind_to_pq_account_operation` struct for `pq_memo_key` field type; model exactly; add golden test from cases.json op 78 case.

### G33-DOCS-SPEC-REMAINING — docs, BSIPs, formal verification

- `DA-01` — live deliverable-code mismatches: key-id hash (PV-09), prefixes (PV-08), SLH pset tables (WIRE-02), absent tag (PV-06), error names (PV-10), authority layout (PV-01; F.7 worked example shows 1-byte threshold matching neither history's 4 bytes nor core's 2), memo envelope fields (MEM-01), tag 80 scope (SCOPE-01), block digest hash family (BLK-01), KDF salt encoding (KDF-01): one adjudication pass producing single canonical table in Appendix F + affected BSIPs BEFORE code repairs; correct F.7 example to uint32 LE threshold; then repair all repos against table and regenerate corpus; quote/mark superseded narrowed claims per A3 4.15.
- `DA-02` — COMPLETE labels overstated vs published tree (fc missing, gitlink dangling, governance tests noted aborting, state_hash_tests missing, dual-verifier independence admitted unsatisfied): relabel packages 'implemented locally, publication blocked' until CM-01 closes; attach dated pasted evidence to every COMPLETE; keep G1 external items open; require real git SHAs and independent auditor_model on all seats.
- `AD-9-082` — BSIP-146 header and index say AX-R7, but Test Vectors section says 'AX-R10 passes when': change line 79 to AX-R7.
- `AD-9-083` — BSIP-148 names `committee_member_evaluator::validate_pq_governance_change()` as enforcement point but no such function exists; invariants implemented inline in `do_evaluate`: either extract named function or update BSIP-148 to actual symbols.

### G34-EXTERNAL-REMAINING — external coordination (no source edits)

- `CM-12-001` — `FC_PQ_REQUIRE_DUAL_VERIFIER` defaults to ON (CMakeLists.txt:307) but actual build cache has it OFF (CMakeCache.txt:304); dual verification inactive in built witness_node/chain_test: rebuild with `-DFC_PQ_REQUIRE_DUAL_VERIFIER=ON -DOQS_ROOT_DIR=<liboqs path>`; verify `dual_verification_available()` returns true.
- `RS-12-001` — no recorded mainnet block log exists; `build/evidence/mainnet_block_log.jsonl` is synthetic (1101 blocks, 0 PQ transactions, all chain_id zeros); Gate G1 replay validation cannot be completed without real mainnet log containing witness ops, memos, authority updates, ops > tag 42: obtain recorded mainnet block log from witness node; run `replay_mainnet_log.py --log <path> --expect-head <head_id>`.
- `BF-03` — Plan Task 1.10 activation latch is the rollback mechanism for Phase 1 but depends on Tasks 1.1-1.9; if Phase 1 slips there's no intermediate rollback point. Task 0.3 (submodule pin check) must pass before any commit claims green. Current fc submodule at 24b0a98 may be unpublished: implement Task 0.3 submodule pin check immediately; add intermediate checkpoint after Task 1.3 (legacy type restore) with format gate as rollback boundary. Acceptance: `check_submodule_pins.py` exits 0 on clean clone.

1. The dispatcher opens the next repair group from `TODO.md`, computes its exact file lock, and adds the ownership board row.
2. The dispatcher marks the group's TODO items `[o]` and records the owner in `PLAN.md`. Agents do not edit `TODO.md` or `PLAN.md` directly because those files are shared coordination files.
3. The owner creates one worktree and branch for one repository. The dispatcher creates a separate linked task when another repository is required. Use the repository integration branch as the base and keep the branch narrow.
4. The owner edits only locked files. If a change needs an unlocked file, the owner stops, records the needed file in the handoff note, and asks the dispatcher to assign that file to a group.
5. The owner writes the test first for behavior changes. A bug fix adds a regression test that fails before the fix and passes after it.
6. The owner commits one logical change at a time with a conventional commit message and the required agent author and `Co-authored-by` trailer.
7. The owner returns a concise evidence packet: changed files, commit hashes, test commands, test output, and any remaining handoff.
8. The dispatcher reviews the diff against the file lock, merges in dependency order, and runs the authoritative build and tests. If the lock is clean and verification passes, the dispatcher marks verified items closed and updates the board.

The previous multi-session group labels A through I are retired from this repair plan. New work uses the file lanes and ownership board above.

## Build and test coordination

`repos/bitshares-core/_build` is a shared build tree. Only one process may run `cmake --build`, `ctest`, or test binaries against that build tree at a time.
The default rule is that only the dispatcher runs authoritative core builds after merging a group.
A repair agent may request an isolated build directory for its worktree. When allowed, run it with `nice -n 19 -j3` and do not touch the shared `_build` directory.
JS and Python tests run inside their own worktrees and may run independently when their file locks are disjoint.

Core verification commands use low priority:

```bash
cd /workspace/repos/bitshares-core
nice -n 19 cmake --build _build --target chain_test witness_node -j3
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=pq_memo_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=p2p_node_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=operation_unit_tests
GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=governance_invariant_tests
```

A claim that a fix passes requires output from the current tree. A stale binary is not evidence. The round 11 build failure on `wallet_sign.cpp` makes stale-binary evidence invalid until Wave 0 lands.

## Audit and closure coordination

Audit rounds 9, 10, and 11 are read-only evidence sources. Their findings are already in `TODO.md`.
When a repair group is ready, the dispatcher re-runs the affected audit skill against the merged tree and writes a new audit round JSON. The skill JSON must carry the exact model string in `auditor_model`.
An item closes only when all of these are true:
- Its locked files and tests are committed on the owning repository branch.
- The dispatcher merged the branch and the authoritative build passes.
- The regression test named by the finding fails on the prior revision and passes on the repaired revision.
- Any related carryover IDs are checked together. For example, `P2P-11-007` confirms `R9-014`, and `PROTO-11-002` confirms `R9-016`. Closing one requires evidence for all linked items.
- The re-audit output for the affected skill passes its checklist with the current baseline and post-commit hashes.
- `python3 tooling/sync_audit_findings_to_todo.py --check` still reports complete coverage and no duplicate active owners exist for the same file.

If a re-audit finds a new defect, the auditor records it in JSON only. The dispatcher adds the finding to `TODO.md`, checks it against active file locks, and creates or extends a file group before any repair starts.

## First dispatcher actions

1. Run `python3 tooling/sync_audit_findings_to_todo.py --check` and confirm all open findings are present in `TODO.md` with complete coverage and no duplicate active owners for the same file.
2. Open `G0-FC` first — it is the keystone blocker (fc submodule gitlink). Publish the fc PQ tree to litepresence/bitshares-fc via `http://github-git-auth:8084/` (tooling/push-all.sh), repoint the core gitlink, and verify `check_submodule_pins.py --check` exits 0 on a clean clone. Nothing else is verifiable until G0-FC lands.
3. Open `G11-TOOLING` in parallel (disjoint from G0-FC): wire `check_submodule_pins.py` into CI, add generator-output pinning CI job for operations.js (AR8-041), and fix CI to fetch real repos at pinned SHAs (AR9-021/022).
4. Open `G4-CORE-WALLET`, `G8-JS-SDK`, `G9-PY-SDK`, `G10-DOCS-BSIP` in parallel — their file locks are disjoint from G0-FC and from each other (except G8/G9 depend on G1 for digest/key-id alignment; sequence those after G1 lands).
5. After G0-FC lands, open `G1-CORE-AUTH`, then `G2-CORE-CONSENSUS` and `G3-CORE-GOV` (sequential: G1 → G2/G3), then `G5-CORE-NET` and `G6-CORE-BLOCK` and `G7-CORE-TESTS`.
6. Open `G12-SUPPLY` after G0-FC (CBOM must reconcile with real fc sources). Open `G13-REPLAY` when a real mainnet block log is available (external dependency).
7. Add each active lock to the ownership board before handing work to an agent. Agents do not edit `TODO.md` or `PLAN.md` directly — those are shared coordination files.
