# BTS-PQ-1 audit repair plan

## Purpose

This plan coordinates repair of every open finding from audit rounds 9, 10, and 11.
`TODO.md` is the work queue. Every finding has an explicit checklist item with its severity, source skill, checklist item, finding, evidence, remediation, and source JSON.
Agents take work by file group so no two sessions edit the same file.
Auditors stay read-only. Implementation agents change source only inside their owned file set. The dispatcher claims, merges, builds, verifies, and closes items.

## Audit inputs

| Audit | Evidence | Findings | Scope |
|-------|----------|----------|-------|
| Round 9 | `build/audit-round-9/SUMMARY.json`, `build/audit-round-9/findings-ledger.md`, `build/audit-round-9/evidence/*.json` | 156 | Full workspace baseline: fc crypto, protocol and consensus, P2P, wallet, JS SDK, Python SDK, BSIPs, docs, formal model, release supply chain |
| Round 10 | `build/audit-round-10/SUMMARY_10.json` | 6 | Code-grounded follow-up: PQ key-type binding, post-sunset guard, Argon2id status drift, absent signature sentinel, malformed PQ signatures, confirmation enforcement |
| Round 11 | `build/audit-round-11/SUMMARY_11.json`, `build/audit-round-11/*-audit.json` | 13 | Current-tree verification: PQ-GCM writes, directional keys, framing, handshake transcript, confirmation and rekey, legacy framing, build blockers, message enum reflection, PQ key ID, hybrid digest |

Round 11 also records carryover status for `AD-10-001` through `AD-10-006`, `R9-001`, `R9-014`, and `R9-016`.
Those IDs remain open until the linked repair and re-audit pass.
The total explicit finding count is 175: 156 from round 9, 6 from round 10, and 13 from round 11.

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

### Ownership board

The dispatcher maintains this board in `PLAN.md` while work is active. Repository paths in the owned-files cell are exact paths or exact globs. Add new rows before an agent starts. Remove lock rows only after merge and verification.

| Group | Repo | Owned files | TODO finding IDs | Depends on | Owner | Status |
|-------|------|-------------|------------------|------------|-------|--------|
| `W0-WALLET` | `repos/bitshares-core` | libraries/wallet/wallet_sign.cpp | `CMP-11-001`, `R9-018` | none | build agent | complete |
| `W0-SNAPSHOT` | `repos/bitshares-core` | `libraries/plugins/snapshot/snapshot.cpp` | `R9-001`, `CMP-11-002` | none | build agent | complete |
| `CORE-NET` | `repos/bitshares-core` | exact net files claimed by dispatcher | `P2P-11-001` through `P2P-11-008`, `CMP-11-003`, `R9-014`, `R9-021`, `AD-10-006` | none for local framing; fc task for shared HKDF changes | unassigned | blocked by Wave 0 build |
| `CORE-PROTOCOL` | `repos/bitshares-core` | exact protocol files claimed by dispatcher | `R9-015`, `R9-016`, `AD-10-001`, `AD-10-004`, `AD-10-005`, `PROTO-11-001`, `PROTO-11-002` | Wave 0 build for AD-10-001 test proof | unassigned | blocked by Wave 0 build |
| `CORE-CONSENSUS` | `repos/bitshares-core` | exact chain and protocol files claimed by dispatcher | `AD-10-002`, `R9-019`, `R9-020`, `R9-022`, `R9-024` | Wave 0 build | unassigned | blocked by Wave 0 build |
| `FC-CRYPTO` | `repos/bitshares-fc` | exact fc files claimed by dispatcher | `R9-002` through `R9-013` | none | unassigned | ready |
| `JS-SDK` | `repos/bitshares-js` | exact JS files claimed by dispatcher | round 9 JS findings | core serializer task when operations change | unassigned | ready for non-generated files |
| `PY-SDK` | `repos/python-bitshares` | exact Python files claimed by dispatcher | round 9 Python findings | core digest decisions | unassigned | ready for independent codec and wallet files |
| `DOCS-BSIP` | `/workspace` | exact docs paths claimed by dispatcher | round 9 BSIP and deliverable findings | implementation evidence for status claims | unassigned | ready for draft reconciliation |
| `SUPPLY-CORE` | `repos/bitshares-core` | release workflows, `cyclonedx.json`, `sbom.json` claimed by dispatcher | round 9 core supply-chain findings | none | build agent | complete |
| `SUPPLY-FC` | `repos/bitshares-fc` | release workflows, `cyclonedx.json`, `sbom.json` claimed by dispatcher | round 9 fc supply-chain findings | none | build agent | complete |
| `JS-RELEASE` | `repos/bitshares-js` | release workflows, `package.json`, `cyclonedx.json`, `sbom.json` claimed by dispatcher | round 9 JS release and supply-chain findings | none | build agent | complete |
| `PY-RELEASE` | `repos/python-bitshares` | release workflows, `MANIFEST.in`, `requirements.txt`, `setup.py`, `cyclonedx.json`, `sbom.json`, changelog and migration docs claimed by dispatcher | round 9 Python release and supply-chain findings | none | build agent | complete |
| `FORMAL` | `/workspace` | `formal/**` | round 9 formal and attack-tree findings | core classification semantics | unassigned | ready |

The initial locks are intentionally coarse because the waves start there. Tighten a lock by exact file path when splitting a large lane across agents. Never tighten a lock in a way that leaves two active groups editing one file.

## Claim, worktree, and branch workflow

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

1. Run `python3 tooling/sync_audit_findings_to_todo.py --check` and confirm all 175 findings are present.
2. Open `W0-SNAPSHOT` and `W0-WALLET` as separate ready groups. Their files do not overlap.
3. Fix `CMP-11-001` and `CMP-11-002` first, rebuild `chain_test` and `witness_node`, and record the full build log.
4. Re-run the `AD-10-001` negative test on the new binary and record whether the dirty `k.first.which()!=0` change passes.
5. Lock `FC-CRYPTO` for the crypto and KDF prerequisites. Lock `CORE-NET` after the build exists, then lock protocol and consensus work with exact files from their TODO evidence.
6. Add each active lock to the ownership board before handing work to an agent.
