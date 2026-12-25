{
  "schema": "arena-audit-handoff-v1",
  "auditor_model": "arena-agent (underlying model ID not available)",
  "generated_at": "2026-12-25T03:01:03.471916+00:00",
  "overall_verdict": "PARTIAL_AUDIT; RELEASE/ACTIVATION NOT CERTIFIED",
  "requested_scope": "49 skills in tooling/AUDIT_PLAN.md across five repositories",
  "actual_scope": "Fresh source/document spot checks and three lightweight static checkers; no C++ build, full tests, formal verifier, mainnet replay, supply-chain or external attestations. Existing repo audit files are historical and not revalidated. Expanded end-to-end source trace of transaction signing/serialization/verification, activation/storage, migration, memo, APIs and release gate boundaries.",
  "repositories": {
    "bitshares-pqc": {
      "commit": "a79cc2cf075106a75d1994ef9d233d78da2e0ea3",
      "branch": "master",
      "dirty": false
    },
    "bitshares-core": {
      "commit": "c1ed21b03d28485450c7dac1d8f4f76ff2e691fc",
      "branch": "post-quantum-bitshares",
      "dirty": false
    },
    "bitshares-fc": {
      "commit": "fbd563302cbb964952e9cb8c81f8227df0d9a5d2",
      "branch": "post-quantum-bitshares",
      "dirty": false
    },
    "bitsharesjs": {
      "commit": "88c092a111e1f1d3aed68ef2019394bacadb19c9",
      "branch": "post-quantum-bitshares",
      "dirty": false
    },
    "python-bitshares": {
      "commit": "316a10b9b7f72e08118e8fdc53436c8935388aaf",
      "branch": "post-quantum-bitshares",
      "dirty": false
    }
  },
  "fresh_findings": [
    {
      "id": "FRESH-01",
      "severity": "Critical",
      "confidence": "high (source inspection; runtime not tested)",
      "skill_links": [
        "chain-data-retrievability-audit",
        "hardfork-upgrade-safety-audit",
        "legacy-coexistence-invariance-audit",
        "consensus-determinism-audit"
      ],
      "location": "bitshares-core/libraries/chain/db_block.cpp:93-134",
      "finding": "When latch/time floor is active but both recorded activation heights are zero, historical block wire format is guessed from head time using a hard-coded 5-second block interval. Variable/missed blocks, replay from differing heads, or emergency sunset can misclassify old blocks and corrupt historical fetch/ID round trips. Existing height-based paths precede fallback, so trigger only if neither height exists.",
      "next_fix": "Never infer activation block from elapsed seconds. Persist a consensus-deterministic activation height at every promotion path including time floor and emergency sunset, define migration behavior for existing states without height, fail closed if unknown; add reindex/storage/serving tests with missed blocks and changing head time."
    },
    {
      "id": "FRESH-02",
      "severity": "Important",
      "confidence": "high (test source inspection)",
      "skill_links": [
        "test-vacuity-audit",
        "legacy-coexistence-invariance-audit"
      ],
      "location": "bitshares-core/tests/tests/wire_corpus_tests.cpp:299-333",
      "finding": "pre_activation_block_serves_legacy_bytes tests only nonempty whole-header serialization in each mode and tautological timestamp comparisons; no byte equality, PQ-field omission, historical block serving or cross-format difference assertion. Its name overstates coverage.",
      "next_fix": "Construct a nonempty PQ-gated header and compare pre-activation bytes to pinned legacy fixture byte-for-byte; assert PQ field emits zero bytes and post-activation bytes differ as expected; exercise database::fetch_block_for_serving with actual stored pre/post activation blocks."
    },
    {
      "id": "FRESH-03",
      "severity": "Critical",
      "confidence": "high (documentary evidence, not mainnet runtime)",
      "skill_links": [
        "replay-soak-audit",
        "production-readiness-gate",
        "acceptance-criteria-audit"
      ],
      "location": "bitshares-pqc/docs/evidence/replay-scope.md:22-25,120",
      "finding": "Replay evidence explicitly says input is synthetic, not recorded mainnet; value-weighted coverage G2 is N/A. Therefore AX-R23 and core RC real-mainnet replay cannot be certified by this evidence.",
      "next_fix": "Acquire authorized recorded mainnet snapshot/log, pin chain ID/head and independent expected state hash, run replay and report height range, operation coverage, exact checks and failures. Keep synthetic results explicitly separate."
    },
    {
      "id": "FRESH-04",
      "severity": "Important",
      "confidence": "high (plan-document inconsistency)",
      "skill_links": [
        "audit-director",
        "acceptance-criteria-audit",
        "protocol-claim-truthfulness-audit"
      ],
      "location": "bitshares-pqc/tooling/AUDIT_PLAN.md: Current State of the Build / What remains / Next Immediate Action",
      "finding": "Plan simultaneously calls multiple work packages complete and lists the same defects/tasks as pending; next action references a background build from an older session. All 49 skill inventory boxes remain unchecked. A completion assertion based on plan text is not reliable.",
      "next_fix": "Reconcile with current five commit SHAs and evidence dates; mark each skill/gate PASS/FAIL/SKIP only after fresh reproducible checks; archive stale status prose and link run logs."
    },
    {
      "id": "FRESH-05",
      "severity": "Important",
      "confidence": "high (published plan vs evidence)",
      "skill_links": [
        "production-readiness-gate",
        "external-audit-engagement"
      ],
      "location": "bitshares-pqc/skills/production-readiness-gate/SKILL.md:34-72; bitshares-pqc/docs/evidence/replay-scope.md:22-25",
      "finding": "G1 requires real replay, 30-day testnet client use, 80% witness vote-weight commitment, two explorers, exchange conformance, rollback rehearsal, and seven green nightlies. These external attestations were not verified in this run; G1 must remain BLOCKED, not inferred from source/tests or workflow existence.",
      "next_fix": "Collect dated independent links/logs and signatures for each condition; evaluate the exact threshold; keep blockers unresolved until evidence validated."
    },
    {
      "id": "FRESH-06",
      "severity": "Critical",
      "confidence": "high source-level mismatch; runtime confirmation pending",
      "skill_links": [
        "pqc-python-sdk-audit",
        "cross-leg-integration-audit",
        "pqc-interop-matrix",
        "consensus-determinism-audit"
      ],
      "location": "python-bitshares/bitshares/transactionbuilder.py:47-60,268-335 versus bitshares-core/libraries/protocol/transaction.cpp:60-76,237-273",
      "finding": "Python signs tag-0 ML-DSA with SHA-384(raw domain||chain||tx id||classical signatures||key id) truncated; C++ tag-0 authority checks SHA-256(fc_pack(SHA-256(fc_pack(domain)||fc_pack(chain)||fc_pack(tx digest)))||fc_pack(key id)). Different algorithm/framing; Python signatures cannot satisfy this verifier without changes. Confirm with executable fixture.",
      "next_fix": "Pin exact 32-byte transaction digest and fc string framing in shared golden fixtures; fix Python tag-0 signer and test real C++ verify_authority, with/without classical signatures."
    },
    {
      "id": "FRESH-07",
      "severity": "Critical",
      "confidence": "high source-level; policy decision and runtime coverage pending",
      "skill_links": [
        "pqc-crypto-primitive-audit",
        "cross-leg-integration-audit"
      ],
      "location": "bitshares-core/libraries/protocol/transaction.cpp:256-271,302-317; bitshares-fc/include/fc/crypto/pq_verifier.hpp:35-43",
      "finding": "Despite core build option FC_PQ_REQUIRE_DUAL_VERIFIER default ON, unavailable secondary backend triggers primary-only verification. verify_result::verified() likewise falls back to primary. Fail-closed dual verifier is not assured at runtime.",
      "next_fix": "Decide and document consensus policy for absent secondary backend; enforce fail-closed or mandatory startup validation, add tests with backend unavailable and mixed deployment before consensus changes."
    },
    {
      "id": "FRESH-08",
      "severity": "Important",
      "confidence": "source-level, executable behavior not confirmed",
      "skill_links": [
        "pqc-js-sdk-audit",
        "pqc-interop-matrix"
      ],
      "location": "bitsharesjs/lib/chain/src/TransactionBuilder.js:925-966,1040-1070",
      "finding": "add_signer accepts PQ PublicKeyVariant but sign() sends all signer entries through classical Signature.signBuffer; external precomputed add_pq_signature is a separate working-intent route. PQ add_signer route is at least misleading and likely fails.",
      "next_fix": "Test PQ add_signer/sign route; implement PQ dispatch consistent with C++ preimage or reject with a precise error and require precomputed envelope."
    },
    {
      "id": "FRESH-09",
      "severity": "Critical",
      "confidence": "high source-level byte-layout disagreement",
      "skill_links": [
        "pqc-memo-registry-audit",
        "pqc-interop-matrix",
        "deliverable-alignment-audit"
      ],
      "location": "bitshares-core/libraries/protocol/pq_memo.cpp:76-123; bitsharesjs/lib/ecc/src/pq_memo.js:205-226; python-bitshares/bitsharesbase/pq/memo.py:174-185,229-237",
      "finding": "C++ memo envelope appends two 32-byte key IDs after AES-GCM tag and requires them at parse; JS and Python do not append or parse key IDs and treat all trailing bytes as ciphertext/tag. Core test pins extra 64 bytes. Cross-repo canonical memo interop cannot hold for both layouts.",
      "next_fix": "Settle versioned canonical layout from BSIP, align all codecs and four-direction encrypt/decrypt tests including short and long messages."
    },
    {
      "id": "FRESH-10",
      "severity": "Important",
      "confidence": "high source inspection; full script not executed",
      "skill_links": [
        "pqc-interop-matrix",
        "test-vacuity-audit"
      ],
      "location": "bitshares-pqc/tooling/cross_repo_memo_interop.py:1-22,26,47,108-136",
      "finding": "Cross-repo memo interop script has hardcoded /workspace paths and offset slices that omit the 33-byte classical key emitted by both SDKs. No workflow filename reference found. Prior interop conclusions require rerun after fixing harness.",
      "next_fix": "Use repo-relative paths and canonical parser, assert actual C++ codec participation, add to CI."
    },
    {
      "id": "FRESH-11",
      "severity": "Important",
      "confidence": "high source-level policy observation",
      "skill_links": [
        "production-readiness-gate",
        "pqc-crypto-primitive-audit"
      ],
      "location": "bitshares-core/libraries/chain/db_block.cpp:660-675",
      "finding": "Witness block production explicitly warns and continues with single verification despite dual-verifier-required option; reinforces FRESH-07.",
      "next_fix": "Define and enforce production policy for unavailable independent backend; test startup/production/validation."
    },
    {
      "id": "FRESH-12",
      "severity": "Important",
      "confidence": "high feature boundary",
      "skill_links": [
        "pqc-js-sdk-audit",
        "pqc-memo-registry-audit"
      ],
      "location": "bitsharesjs/lib/ecc/src/pq_memo.js:105-110,172-177,252-256",
      "finding": "JS explicitly rejects hybrid memo mode while core and Python implement hybrid; hybrid interop claims must be qualified.",
      "next_fix": "Publish mode support matrix; implement/test hybrid JS or defer claims and gates."
    }
  ],
  "fresh_checks": [
    {
      "command": "python3 tooling/check_operation_tags.py",
      "result": "PASS: 81 tags (0-77 frozen, 78-79 new)",
      "limits": "static parser only; local repos symlinked into tooling expected layout"
    },
    {
      "command": "python3 tooling/check_wire_fixtures.py",
      "result": "PASS: 13 cases (1-13 defined)",
      "limits": "fixture structure only, not runtime cross-language conformance"
    },
    {
      "command": "python3 tooling/check_bsip_package.py",
      "result": "PASS: BSIP package presence checks",
      "limits": "presence not technical correctness"
    },
    {
      "command": "python3 tooling/check_api_arity.py",
      "result": "exit 0, no stdout",
      "limits": "does not establish API surface runtime compatibility"
    }
  ],
  "skills": [
    {
      "order": 1,
      "skill": "audit-director",
      "scope": "Coordinates all audit rounds, aggregates findings, tracks baselines/diffs",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 2,
      "skill": "hardfork-upgrade-safety-audit",
      "scope": "Hard fork safety (pq0\u2192pq3, ML-DSA signing)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 3,
      "skill": "crypto-agility-audit",
      "scope": "PQC agility slots, CNSA 2.0 anchors",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 4,
      "skill": "consensus-determinism-audit",
      "scope": "Hybrid signature determinism",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 5,
      "skill": "replay-soak-audit",
      "scope": "Mainnet snapshot replay at pq3",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 6,
      "skill": "side-channel-timing-audit",
      "scope": "Constant-time PQ paths, dudect/ctgrind",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 7,
      "skill": "attack-tree-redteam-audit",
      "scope": "PQC threat model, priced attacks",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 8,
      "skill": "bsip-readiness-review",
      "scope": "BSIP-137..153 package review",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 9,
      "skill": "compile-matrix-gate",
      "scope": "Toolchain/build matrix gating",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 10,
      "skill": "build-feasibility-audit",
      "scope": "Ubuntu 20.04\u219224.04 feasibility",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 11,
      "skill": "cross-branch-merge-audit",
      "scope": "Variant-type merge invariants",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 12,
      "skill": "code-elegance-audit",
      "scope": "Hacky solutions \u2014 reinvented wheels, missing abstractions, dependency misuse",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 13,
      "skill": "pqc-crypto-primitive-audit",
      "scope": "ML-DSA-87, ML-KEM-1024, SLH-DSA implementations",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 14,
      "skill": "pqc-protocol-variant-audit",
      "scope": "gated-field key/sig types (BSIP-137)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 15,
      "skill": "pqc-p2p-transport-audit",
      "scope": "Noise handshake, hybrid KEM (Section 7.1)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 16,
      "skill": "pqc-memo-registry-audit",
      "scope": "PQ1 memo format + registry (Section 5.2/5.3)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 17,
      "skill": "pqc-js-sdk-audit",
      "scope": "bitshares-js PQ path (WP-J0..J5)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 18,
      "skill": "pqc-python-sdk-audit",
      "scope": "python-bitshares PQ path (WP-P0..P4)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 19,
      "skill": "pqc-wallet-v2-audit",
      "scope": "wallet v2 Argon2id/AES-256-GCM (Section 7.2)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 20,
      "skill": "pqc-interop-matrix",
      "scope": "cross-repo interop (WP-X3)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 21,
      "skill": "pqc-cbom-inventory",
      "scope": "CycloneDX CBOM per repo (WP-X1)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 22,
      "skill": "pqc-release-supply-chain",
      "scope": "LMS+ML-DSA signing, SBOM/CBOM (Section 8.2)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 23,
      "skill": "pqc-brainkey-derivation",
      "scope": "HKDF-SHA-384 brainkey derivation (Section 3.3)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 24,
      "skill": "pqc-fee-economics",
      "scope": "BSIP-142 fee schedule & state bloat (Section 4)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 25,
      "skill": "pqc-key-backup-recovery-audit",
      "scope": "Key backup and recovery (brainkey as recovery root)",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 26,
      "skill": "deliverable-alignment-audit",
      "scope": "Cross-cutting: spec v2.0, BSIPs, papers vs code across all repos",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 27,
      "skill": "formal-verification-audit",
      "scope": "Python BFS and TLC authority model cross-check",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 28,
      "skill": "acceptance-criteria-audit",
      "scope": "Acceptance criteria (AX-R*) verification per work package",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 29,
      "skill": "api-surface-audit",
      "scope": "API arity and surface compatibility across core/JS/Python",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 30,
      "skill": "chain-data-retrievability-audit",
      "scope": "Ensures chain state and history remain retrievable after migration",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 31,
      "skill": "complexity-audit",
      "scope": "Flags cyclomatic and structural complexity in new code",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 32,
      "skill": "composability-interaction-audit",
      "scope": "Checks interactions between composed crypto modules and protocol layers",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 33,
      "skill": "cpp-code-quality-audit",
      "scope": "C++ style, safety, and correctness review for core changes",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 34,
      "skill": "cross-leg-integration-audit",
      "scope": "Validates classical + PQ hybrid leg cross-verification",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 35,
      "skill": "external-audit-engagement",
      "scope": "Coordinates external audit engagements and artifact hand-off",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 36,
      "skill": "legacy-coexistence-invariance-audit",
      "scope": "Legacy bytes unchanged with PQ data; format gate zero-byte emission",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 37,
      "skill": "mechanism-interaction-matrix-audit",
      "scope": "Maps mechanism interactions and rules out interference",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 38,
      "skill": "novel-construct-audit",
      "scope": "Reviews novel cryptographic constructions for soundness",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 39,
      "skill": "parameter-sensitivity-audit",
      "scope": "Audits parameter choices for sensitivity and robustness",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 40,
      "skill": "pilot-coverage-audit",
      "scope": "Measures test coverage gaps in pilot and rollout scenarios",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 41,
      "skill": "pqc-blocksize-tps-audit",
      "scope": "PQC block size and TPS impact analysis",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 42,
      "skill": "production-readiness-gate",
      "scope": "Gate G1: core RC replay, JS/Python released, witnesses, explorers, conformance, rollback",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 43,
      "skill": "protocol-claim-truthfulness-audit",
      "scope": "Verifies protocol claims match implemented behavior",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 44,
      "skill": "repair-foreign-interference-audit",
      "scope": "Detects and repairs foreign interference in the codebase",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 45,
      "skill": "repo-finalization-audit",
      "scope": "Final repo hygiene: licenses, READMEs, CI, changelogs before release",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 46,
      "skill": "stealth-composition-audit",
      "scope": "Detects stealthy compositional attacks across layered crypto",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 47,
      "skill": "supply-invariant-audit",
      "scope": "Verifies supply invariants (token supply, fee burning) remain intact",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 48,
      "skill": "test-vacuity-audit",
      "scope": "Detects vacuous or empty tests that pass without asserting behavior",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    },
    {
      "order": 49,
      "skill": "wallet-prover-crypto-audit",
      "scope": "Wallet prover cryptography and key backup/recovery verification",
      "fresh_status": "NOT_COMPLETED",
      "reason": "No fresh checklist execution or runtime verification in this assessment; do not mark PASS."
    }
  ],
  "historical_audit_artifacts": [
    {
      "path": "build/audit-round-4/pqc-memo-registry-audit.json",
      "skill": "pqc-memo-registry-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 10
    },
    {
      "path": "build/audit-round-4/pqc-p2p-transport-audit.json",
      "skill": "pqc-p2p-transport-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 10
    },
    {
      "path": "build/audit-round-4/pqc-wallet-v2-audit.json",
      "skill": "pqc-wallet-v2-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 11
    },
    {
      "path": "build/audit-round-5/bsip-readiness-review.json",
      "skill": "bsip-readiness-review",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 21
    },
    {
      "path": "build/audit-round-5/pqc-js-sdk-audit.json",
      "skill": "pqc-js-sdk-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 10
    },
    {
      "path": "build/audit-round-5/pqc-python-sdk-audit.json",
      "skill": "pqc-python-sdk-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 10
    },
    {
      "path": "build/audit-round-5/replay-soak-audit.json",
      "skill": "replay-soak-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 8
    },
    {
      "path": "build/audit-round-6/attack-tree-redteam-audit.json",
      "skill": "attack-tree-redteam-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 9
    },
    {
      "path": "build/audit-round-6/formal-verification-audit.json",
      "skill": "formal-verification-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 5
    },
    {
      "path": "build/audit-round-6/pqc-cbom-inventory.json",
      "skill": "pqc-cbom-inventory",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 9
    },
    {
      "path": "build/audit-round-6/pqc-release-supply-chain.json",
      "skill": "pqc-release-supply-chain",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 10
    },
    {
      "path": "build/audit-round-7/acceptance-criteria-audit.json",
      "skill": "acceptance-criteria-audit",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 5
    },
    {
      "path": "build/audit-round-7/audit-director.json",
      "skill": "audit-director",
      "baseline_commit": "ca6c5d2df58a82c67af212fe1d2c470927610c5b",
      "timestamp": "2026-12-18T00:00:00Z",
      "finding_count": 0
    },
    {
      "path": "build/audit-round-7/production-readiness-gate.json",
      "skill": "production-readiness-gate",
      "baseline_commit": null,
      "timestamp": null,
      "finding_count": 8
    }
  ],
  "implementation_priority": [
    {
      "order": 0,
      "finding": "FRESH-09",
      "verification": "C++/JS/Python cross-decrypt canonical memo bytes with same exact layout"
    },
    {
      "order": 0,
      "finding": "FRESH-06",
      "verification": "Python tag-0 envelope passes actual C++ authority check using shared intermediates"
    },
    {
      "order": 1,
      "finding": "FRESH-07",
      "verification": "Unavailable secondary behavior matches documented policy and mixed-node tests"
    },
    {
      "order": 1,
      "finding": "FRESH-01",
      "verification": "activation heights always persisted; replay/fetch format stable across varying head and missed block times"
    },
    {
      "order": 2,
      "finding": "FRESH-02",
      "verification": "byte-level pinned corpus and real historical fetch tests"
    },
    {
      "order": 3,
      "finding": "FRESH-03",
      "verification": "recorded mainnet replay with independent expected head/state hash"
    },
    {
      "order": 4,
      "finding": "FRESH-04",
      "verification": "49 fresh skill checklists per AGENTS.md \u00a711 with baseline/post SHAs and real test logs"
    },
    {
      "order": 5,
      "finding": "FRESH-05",
      "verification": "all G1 third-party and operational evidence validated"
    }
  ],
  "handoff_instructions": "Read this as triage, NOT a completed 49-skill audit. Do not merge or activate based on this file. For each skill run its SKILL.md checklist against pinned SHAs, emit build/audit-round-N/<skill>.json with honest SKIP reasons, and rerun after fixes. Read historical artifacts for leads, verify on current heads before carrying findings forward. Preserve read-only auditor behavior and baseline/post checks.",
  "limitations": [
    "Shallow clones for four implementation repositories; core fc submodule not initialized.",
    "No independent crypto primitive verification or mainnet replay performed.",
    "No external release, witness, explorer, exchange, testnet or rollback validation.",
    "The workspace checkout contains untracked symlinks under bitshares-pqc/repos for tool path compatibility; no tracked code changes."
  ],
  "end_to_end_trace": "END_TO_END_WIRING_TRACE.md",
  "followup_trace": "FOLLOWUP_WIRING_FINDINGS.md",
  "todo_truthfulness_audit": {
    "report": "TODO_VERIFICATION_REPORT.md",
    "ledger": "TODO_VERIFICATION_LEDGER.csv",
    "inventory": {
      "total": 745,
      "checked": 715,
      "open": 30,
      "checked_deferred_or_unimplemented_language": 76,
      "checked_partial_or_qualified_language": 47,
      "checked_claiming_unreproduced_pass": 108
    },
    "verdict": "Checked does not imply verified; multiple contradictory closures; runtime and external gates unverified",
    "concrete_reopen_candidates": [
      "TODO.md:6 memo interop",
      "TODO.md:1359 R14-02 Python signature digest",
      "TODO.md:1363 R14-06 P2P",
      "TODO.md:1365 R14-08 timing",
      "TODO.md:1366 R14-09 dual verifier",
      "TODO.md:1371 R14-14 mainnet replay"
    ]
  }
}
