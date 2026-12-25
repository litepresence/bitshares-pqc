# Workspace Index: Audit Reviews & Evidence

## Folder map

| Folder | Producer | Format | Purpose |
|--------|----------|--------|---------|
| `build/audit-round-N/` | Opencode build agent (internal) | Machine-readable JSON (`auditor_model`, baselines, checklists) | Audit evidence, skill checklists, per-round findings |
| `reviews/` | External chatbots/models (off-opencode) | Markdown / JSON | External peer review findings and contradictions |

## Cross-reference index: review → TODO → audit → fix

Each row maps a review finding to its TODO item, audit evidence, and fix status. Duplicate findings across reviews indicate corroboration; contradictory findings indicate open adjudication.

| Review file | Finding ID | Defect | TODO.md item | Audit evidence | Fix status |
|-------------|-----------|--------|--------------|----------------|------------|
| Nemotron_120B_Review_3.md | BLOCKER-1 | P2P swapped EK params (node.cpp:2473-2479) | BLOCKER-1 | — | Open |
| Nemotron_120B_Review_3.md | BLOCKER-2 | Memo wire mismatch: core appends 64B key-ID trailer, JS/Python omit | BLOCKER-2 | `build/audit-round-N/pqc-memo-registry-audit.json` | Open |
| Nemotron_120B_Review_3.md | BLOCKER-3 | Hybrid digest: PQ leg does not bind classical_sig | BLOCKER-3 | — | Open |
| Nemotron_120B_Review_3.md | BLOCKER-4 | Dual verifier fail-open, warn-only, primary-only fallback | BLOCKER-4 | `build/audit-round-N/pqc-crypto-primitive-audit.json` | Open |
| Nemotron_120B_Review_3.md | BLOCKER-5 | Side-channel timing: dudect failures, nightly env-gated off | BLOCKER-5 | — | Open |
| Nemotron_120B_Review_3.md | BLOCKER-6 | Python `pq_key_id`: SHA-256 vs core SHA-384[:32] | BLOCKER-6 | — | Open |
| Nemotron_120B_Review_3.md | BLOCKER-7 | JS canary prehash bug (double-hash vs single-hash) | BLOCKER-7 | — | Open |
| GLM-5.3 Review 3.md | AX-R7 | Dual verifier not enforced (top fix #1) | BLOCKER-4 | `build/audit-round-N/pqc-crypto-primitive-audit.json` | Open |
| GLM-5.3 Review 3.md | AX-R3 | Python `pq_key_id` SHA-256 vs SHA-384[:32] | BLOCKER-6 | — | Open |
| GLM-5.3 Review 3.md | AX-RJ | JS broadcast strips PQ signatures | BLOCKER-8 | — | Open |
| GLM-5.3 Review 3.md | AX-RP | Python broadcast strips PQ signatures | BLOCKER-9 | — | Open |
| GLM-5.3 Review 3.md | AX-R21 | Entropy floor unenforced in pinned fc | BLOCKER-11 | — | Open |
| GLM Review 1.md | F1 | Sunset guard presence-only, not crypto-verified | GOV-6 | — | Open |
| GLM Review 1.md | F2 | Classical-transfer sunset hard-codes activation+182 days | GOV-3 | — | Open |
| GLM Review 1.md | F3 | `get_pq_migration_stats` counts weights, not account value | GOV-16 | — | Open |
| GLM Review 1.md | F4 | Hybrid tag-3 verifies only ML-DSA leg | BLOCKER-3 | — | Open |
| GLM Review 1.md | F5 | No bound validation on PQ parameters | GOV-11 | — | Open |
| GLM Review 1.md | F6 | State anchor signature-protected but not state-verified | GOV-12 | — | Open |
| GLM Review 1.md | F7 | P2P message header adds 9th byte, breaks legacy peers | GOV-13 | — | Open |
| GLM Review 1.md | F9 | `read_memo_pq` fails open across accounts via global cache | WALLET-10 | — | Open |
| GLM Review 1.md | F12 | `account_migrate_pq` address-key mapping applies same list to owner+active | GOV-8 | — | Open |
| GLM Review 1.md | F15 | Three key-identity schemes in one codebase | GOV-20 | — | Open |
| GLM Review 1.md | F18 | `precompute_parallel` has no PQ precompute | GOV-21 | — | Open |
| arena-agent_ Review 3.md | FRESH-01 | Activation height guessed from head time, not immutable | GOV-4 | — | Open |
| arena-agent_ Review 3.md | FRESH-03 | Replay evidence is synthetic, not recorded mainnet | SC-4 | — | Open |
| arena-agent_ Review 3.md | FRESH-06 | Python tag-0 ML-DSA signs different digest than C++ verifies | SDK-2 | — | Open |
| arena-agent_ Review 3.md | FRESH-07 | Dual verifier fail-open (unavailable secondary → primary-only) | BLOCKER-4 | — | Open |
| arena-agent_ Review 3.md | FRESH-09 | C++ memo appends 2x32B key IDs; JS/Python omit them | BLOCKER-2 | — | Open |
| arena-agent_ Review 3.md | FRESH-12 | JS explicitly rejects hybrid memo mode | — | — | Open |
| Deepseek Review 1.json | CORE-01 | PQ authority requires every key (unanimity), breaks 2-of-3 | GOV-8 | — | Open |
| Deepseek Review 1.json | CORE-02 | Mixed authority cannot satisfy classically | GOV-8 | — | Open |
| Deepseek Review 1.json | CORE-03 | PQ verification skipped when digest first byte is 0x00 | GOV-6 | — | Open |
| Deepseek Review 1.json | CORE-04 | Hybrid verifies only ML-DSA leg | BLOCKER-3 | — | Open |
| Deepseek Review 1.json | CORE-05 | PQ witness signature not validated in block path | GOV-9 | — | Open |
| Deepseek Review 1.json | CORE-06 | Default block generation never attaches PQ witness signature | GOV-9 | — | Open |
| Deepseek Review 1.json | PY-01 | Python weight_threshold Uint32 vs core uint64 | WIRE-5 | — | Open |
| Deepseek Review 1.json | PY-02 | Python Memo lacks `pq_ciphertext` gated field | SDK-3 | — | Open |
| Deepseek Review 1.json | JS-01 | JS `operations.js` lacks `account_migrate_pq` serializer | WIRE-8 | — | Open |
| Deepseek Review 2.md | PQC-AUD-001 | JS SLH-DSA pset bytes 0x00/0x01 vs core 0x03/0x07 | WIRE-1 | — | Open |
| Deepseek Review 2.md | PQC-AUD-002 | JS cannot decode absent PQ signature tag 0xFF | WIRE-2 | — | Open |
| Deepseek Review 2.md | PQC-AUD-003 | Python `pq_format` module-global mutable state | WIRE-3 | — | Open |
| Deepseek Review 2.md | PQC-AUD-004 | JS advertises ML-DSA-65 but rejects tag 1 | WIRE-4 | — | Open |
| Deepseek Review 3.md | AC-01 | Missing acceptance criteria tests (AX-R0 through AX-R23) | EVID-2 | — | Open |
| Deepseek Review 3.md | PR-01 | Core RC replay not validated with recorded mainnet log | SC-4 | — | Open |
| Deepseek Review 3.md | W2-02 | High Argon2id tier defined but unused | WALLET-1 | — | Open |
| Deepseek Review 3.md | W2-03 | Argon2id salt empty instead of account-bound prefix | WALLET-2 | — | Open |
| Deepseek Review 3.md | W2-04 | 80-bit entropy floor not enforced for high tier | WALLET-3 | — | Open |
| Qwen Review 1.md | C1 | `is_pq_serialization_active()` auto-activates at time floor, no latch | GOV-2 | — | Open |
| Qwen Review 1.md | C2 | `serialization_format_for_block` uses moving `head_block_num` boundary | GOV-4 | — | Open |
| Qwen Review 1.md | C5 | Python Memo serializer lacks PQ fields/gated `pq_ciphertext` | SDK-3 | — | Open |
| Qwen Review 1.md | C7 | Python op tag table missing tags 64-75 and 80 | WIRE-8 | — | Open |
| Qwen Review 1.md | C11 | SLH-DSA pset bytes Python 0x00/0x01 vs JS 0x03/0x07 | WIRE-1 | — | Open |
| Qwen Review 3.md | D0-D12 | Claims RESOLVED (contested by Nemotron/GLM/Deepseek) | — | — | Contested |
| Qwen Review 3.md | D13 | Claims PARTIAL | — | — | Open |
| FOLLOWUP_WIRING_FINDINGS Review 3.md | FRESH-09 | Core memo payload appends 64B key IDs; JS/Python stop at ct+tag | BLOCKER-2 | — | Open |
| FOLLOWUP_WIRING_FINDINGS Review 3.md | FRESH-11 | Dual-verifier requirement advisory in witness producer | BLOCKER-4 | — | Open |
| TODO_VERIFICATION Review 3.md | — | 715 of 745 TODO checkboxes are paper closures | — | — | Addressed |

## Unresolved contradictions between reviews

| Defect | Qwen Review 3 claim | Nemotron/GLM/Deepseek claim | Status |
|--------|-------------------|---------------------------|--------|
| D0-D12 resolution | RESOLVED | Open Critical defects | Contested — trust Nemotron/GLM/Deepseek |
| Hybrid digest implemented | RESOLVED (Qwen C4) | Dead code, inline path differs (Nemotron BLOCKER-3, GLM F4) | Contested |
| Dual verifier complete | Not explicitly claimed | Fail-open, warn-only, same-OpenSSL-family (Nemotron BLOCKER-4, GLM AX-R7) | Contested |
| fc submodule published | Not claimed | Pin unreachable, litepresence/bitshares-fc returns 404 (arena R0-CM-01, GLM AR9-001) | Contested |

## How to use this index

1. **Start at a review finding** → follow to `TODO.md` item → find `build/audit-round-N/` evidence → see fix commit
2. **Start at an audit round** → find corresponding reviews → see if they agree or contradict
3. **Start at a `TODO.md` item** → find all reviews that mention it → see the evidence trail
4. **Check the Unresolved contradictions table** before treating any finding as settled

## Source of truth hierarchy

When review findings conflict:

1. `build/audit-round-N/*.json` with `auditor_model` and recorded baselines (machine-readable, verifiable)
2. Source code at `file:line` cited in the review (directly verifiable)
3. Review consensus (2+ independent reviewers agree)
4. Single-reviewer claims without executable evidence (treat as hypothesis)

## Maintenance

Update this index when:
- A new review file is added to `reviews/`
- A new audit round is added to `build/audit-round-N/`
- A TODO item is opened, closed, or reopened
- A contradiction between reviews is adjudicated
