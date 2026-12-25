# TODO.md truthfulness audit — current checkout

**Verdict: NO. The checked boxes do not demonstrate completion.** Inspected `bitshares-pqc/TODO.md` at `a79cc2cf075106a75d1994ef9d233d78da2e0ea3` against the four other pinned heads listed in `arena-agent_SUMMARY.json`. Parsed every checkbox into [TODO_VERIFICATION_LEDGER.csv](TODO_VERIFICATION_LEDGER.csv): **745 checklist entries, 715 checked and 30 open**. The ledger assigns `NOT_INDEPENDENTLY_VERIFIED` to every entry unless a specific check below was actually run; its lexical flags are *triage*, not judgments of correctness. Among checked entries, 76 contain deferred/not-yet/not-implemented wording, 47 contain partial/pending/unverified/with-concerns wording, and 108 claim passing tests not reproduced here. These counts can overlap.

## Confirmed misleading closures / contradictions

| TODO claim | Fresh contradictory evidence | Disposition |
|---|---|---|
| Line 6 `[x]` says C++ memo matches Python exactly; "Interop resolved." Line 1370 `[x] R14-13` says SDK wire interop passes. | Core `libraries/protocol/pq_memo.cpp:76-123` serializes/requires **two trailing 32-byte key IDs**; Python `bitsharesbase/pq/memo.py:174-185,229-237` and JS `lib/ecc/src/pq_memo.js:205-226` do not. Core `tests/tests/pq_memo_tests.cpp:46-65` pins the 64-byte addition. | **REOPEN cross-repo memo interop**. Round-12 `MR-12-001` line 1198 fixed a KDF-context mismatch, not this independent framing mismatch. Require actual bidirectional C++↔SDK decrypt tests. |
| Line 1359 `[x] R14-02` calls all three *core* digest sites consistent and closes the broader issue; line 1332 `[ ] R14-02` explicitly includes Python. | Python `bitshares/transactionbuilder.py:47-60,268-335` still signs tag 0 using truncated SHA-384 raw concatenation. Core `libraries/protocol/transaction.cpp:60-76,237-273` verifies nested SHA-256 with FC-packed domain/base/key ID. | **REOPEN R14-02 end-to-end**. Core-only internal tests do not prove Python-produced signatures authorize. |
| Line 1363 `[x] R14-06 REPAIRED_WITH_CONCERNS` closes P2P despite its own text reporting 5/6 tests and uncorrected transcript asymmetry/confirmation ordering; line 1336 `[ ] R14-06` remains open. | The checkbox's own admission is a failure of full completion, independently of whether the external test result is reproducible. | **PARTIAL / open**, not complete. |
| Line 1365 `[x] R14-08` closes constant-time work while explicitly stating vendored secret-dependent wNAF reads remain FRONTIER; line 1338 `[ ]` still demands a constant-time path and timing evidence. | The unresolved problem is explicitly named in the checkbox text. | **PARTIAL / open**. |
| Line 1366 `[x] R14-09` closes independent dual verifier while acknowledging a backend incompatibility that could halt consensus; TODO lines 1398-1402 say a later repair deliberately made absent-secondary nodes continue single-verifier operation. | Core `db_block.cpp:660-675` warns and continues; `transaction.cpp:256-271,302-317` falls back to primary; FC `pq_verifier.hpp:35-43` returns primary when secondary unavailable. | **PARTIAL / policy unresolved**. A passing disagreement unit test is not proof of production dual enforcement. |
| Line 1371 `[x] R14-14` says real-replay finding repaired, but text admits only synthetic replay; line 1344 `[ ] R14-14` and line 1204 `[ ] RS-12-001` still require recorded mainnet. | `docs/evidence/replay-scope.md:22-25,120` explicitly says synthetic, no value coverage. | **REOPEN acceptance gate**; synthetic tool exercise is not mainnet validation. |
| Lines 27/283/339/385 check off codec fuzz target despite explicitly saying deferred/not created. | A core `tests/fuzz/pq_codec_fuzz.cpp` now exists (later implementation), so file-existence alone may be obsolete, but no nightly 1M ASan+UBSan run was executed here; the exact FC target originally requested is not present in the separate FC checkout. | **SPLIT item** into source-implemented vs nightly execution; do not retroactively count an unexecuted fuzz run. |
| Line 1156 `[x] AR9-021` says CI checks out pinned core/JS/Python and proves interop. | `.github/workflows/ci.yml:29,67,110` pins `94c27ee8`, `66450da5`, `c7a926aa`, whereas latest inspected heads are `c1ed21b0`, `88c092a1`, `316a10b9`. A run of that workflow does not exercise current heads unless updated. | **STALE EVIDENCE** for current HEADs; pin and run intended commit matrix. |

## Evidence handling defects

* `TODO.md:1325-1354` preserves open R14 items; `:1355-1388` then appends checked closures with the **same R14 IDs**, without reconciling the original boxes. A simple count of `[x]` is therefore misleading even before source inspection.
* The committed checkout has **no `build/audit-round-14/` directory**, although TODO.md:1325-1329 cites per-skill JSON and director runtime evidence there. This does not prove the audits never ran—build artifacts may be uncommitted or excluded—but the cited evidence is not available in this delivered snapshot.
* `tooling/verify_todo_completion.py:~120-150` searches for strings in files and reports baselines with an ambiguous "no changes detected (or baseline not in history)"; pattern presence is not a behavioral test. It is **not** a verifier of all 745 checklist entries. Do not upgrade its FOUND output to PASS.
* The core FC gitlink points to `a177b5aef2a7937438dd9b042d6038f65780657f`, while the separately fetched FC branch head is `fbd563302cbb964952e9cb8c81f8227df0d9a5d2`. Our shallow FC checkout cannot inspect the gitlink commit. Findings that compare core and FC are provisional until the exact pinned submodule is fetched, built and tested.

## Checks actually run now

- `python3 bitshares-pqc/formal/pq_authority/model.py --all`: **exit 0**, emits expected-match JSON for sampled tail of 13 configurations. This is the Python model only; TLC cross-check was **not run**.
- `python3 bitshares-pqc/tooling/check_bsip_package.py`: **exit 0**, BSIP package presence/checker passes. This is not protocol correctness.
- Earlier source-level static checks: `check_operation_tags.py` 81 tags and `check_wire_fixtures.py` 13 cases passed with repo symlinks. They do not exercise the runtime codecs.
- C++ chain and FC test binaries were **not available** in this shallow workspace, so TODO's runtime pass counts are unverified; neither nightly history nor external gate evidence was checked.

## Repair the process before checking more boxes

1. Replace duplicate same-ID entries with one canonical status record: `OPEN`, `IMPLEMENTED_UNVERIFIED`, `VERIFIED` or `DEFERRED`; deferment is never completion of the original requirement.
2. For each verified item store **repo+commit**, command, exit code, dated log or artifact hash, test name, relevant negative assertion, independent reference if needed, and acceptance gate. For cross-repo items store all pinned SHAs and two-way executed fixtures.
3. Immediately reopen memo interop and Python signing, mark P2P/constant-time/dual-verifier/replay as partial or blocked, and separate their subclaims that genuinely passed.
4. Run exact-core-gitlink builds, full tests, independent verifier, TLC, historical upstream wire corpus, and actual replay before declaring broad readiness. Do not equate a green unit suite on synthetic fixtures with production Gate G1.

This is a **complete inventory of checkboxes**, not 745 independent execution proofs. Claims of cheating or hallucination cannot be assigned to particular people from source text; what can be established is that multiple checked statements are contradicted by current source or by their own qualification.
