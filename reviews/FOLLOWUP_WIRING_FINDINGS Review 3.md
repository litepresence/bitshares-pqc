# Additional wiring findings — source inspection follow-up

Pinned heads as in `END_TO_END_WIRING_TRACE.md`. These are **new** findings from tracing memo serialization, verification policy and audit tooling. No runtime crypto tests were performed; distinguish demonstrated byte-layout disagreements from hypothetical exploitation.

## FRESH-09 — Critical: core memo payload is not the JS/Python memo payload

Core `libraries/protocol/pq_memo.cpp:76-123` serializes `version(1) || sender_ek(1568) || kem_ct(1568) || sender_classical_pub(33) || nonce(12) || AES-GCM ct+tag || sender_key_id(32) || recipient_key_id(32)` and its parser requires **64 trailing key-ID bytes**. Core's own test pins that size (`tests/tests/pq_memo_tests.cpp:46-65`). JS `lib/ecc/src/pq_memo.js:205-226` and Python `bitsharesbase/pq/memo.py:174-185` stop at **ct+tag**; their decoders treat the remainder after nonce as ciphertext+tag (`memo.py:229-237`). Core-produced payloads append 64 bytes that SDK decoders will mistake for ciphertext/tag; SDK-produced short memos fail core's minimum length, while longer ones have final ciphertext bytes mistaken for IDs/tag. This directly contradicts the 'canonical/byte-identical' comments in core header `pq_memo.hpp:10-28` and JS module header `pq_memo.js:10-23`.

**Action:** Decide whether on-wire key IDs are mandatory under the current BSIP, then align all three encoders/decoders and fixture versioning. Test C++→JS, JS→C++, C++→Python and Python→C++ using actual keys; test short and >=64-byte messages; test tampering of key IDs and ciphertext. Do not silently accept both layouts without an unambiguous version/gate.

## FRESH-10 — Important: nominal cross-repo memo interop script does not establish C++ interop

`bitshares-pqc/tooling/cross_repo_memo_interop.py:1-22` claims C++/Python/JS interop, yet at `:26` hardcodes `/workspace/repos/python-bitshares`, at `:47` hardcodes `/workspace/repos/bitshares-js`, and at `:108-136` slices payload as though no 33-byte classical-public-key field exists (despite Python and JS both emitting one). No invocation of this script was found in the coordination repo's workflow YAML by a targeted filename search. Inspect the rest of the script before treating any previous result as valid; fix paths, parse from one canonical layout, assert the C++ leg actually runs, and gate CI on genuine cross-decryption.

## FRESH-11 — Important: runtime dual-verifier requirement is advisory in witness producer too

Core `libraries/chain/db_block.cpp:660-675` logs a warning and continues producing blocks when `fc::dual_verification_required()` is true but `dual_verification_available()` is false. This independently corroborates the authority verifier's primary-only fallback (`libraries/protocol/transaction.cpp:256-271,302-317`) and FC's `verify_result::verified()` behavior (`fc/include/fc/crypto/pq_verifier.hpp:35-43`). Treat a 'dual required' readiness claim as **not established**. Decide whether dual verification is mandatory for production, test missing backend at startup, block production and transaction verification, and ensure nodes cannot diverge because backend availability differs.

## FRESH-12 — Important: JS hybrid memo is explicitly unsupported

`bitsharesjs/lib/ecc/src/pq_memo.js:105-110,172-177,252-256` rejects hybrid mode, while core and Python contain classical-ECDH + ML-KEM paths. This may be an intentional staged feature, not a bug in the pure-PQ path, but claims of full hybrid memo interoperability are premature. In particular, the JS module header advertises a hybrid combiner while its implementation rejects it. Specify a supported-mode matrix and test/ship only what each client can actually produce and read.

## What this round did *not* establish

- No actual Python↔JS or C++↔SDK encryption/decryption was executed. The 64-byte layout discrepancy follows directly from source and the core length test, but error messages and deployed behavior require runtime tests.
- A self-generated block's `push_block(..., skip_transaction_signatures)` (`core/db_block.cpp:651,803`) bypasses re-verification on that push; this does **not** by itself prove an invalid external block is accepted, because pending transactions are processed earlier and normal external validation uses different flags. Audit those paths before assigning a security verdict.
- No change was made to the repositories or consensus protocol. Findings are for remediation planning, not activation approval.
