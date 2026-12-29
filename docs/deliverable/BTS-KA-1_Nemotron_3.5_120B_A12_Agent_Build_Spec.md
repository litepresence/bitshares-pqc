# BitShares Key-Addressed Transfers — BTS-KA-1
## Agent Build Specification for Nemotron 3.5 120B A12 — Fork 3 of the BTS-PQ-1 Program

| Field | Value |
|---|---|
| Program | BTS-KA-1 (Key-Addressed Transfers) |
| Program tier | Feature amendment subordinate to BTS-PQ-1 Build Specification Revision 2.0 |
| Activates as | Fork 3 (after Fork 1 = BTS-PQ-1 PQ hardfork, Fork 2 = protected profile latch) |
| Target executor | Autonomous engineering agent, Nemotron 3.5 120B A12 class, opencode environment, repository write access |
| Repositories | bitshares-core, bitshares-fc, bitshares-js, python-bitshares, bitshares-pqc (docs/BSIP program space) |
| Cryptographic suite (inherited) | ML-DSA-87 signatures · ML-KEM-1024 key establishment · AES-256-GCM · SHA-384 · LMS release signing |
| New BSIPs | BSIP-154, BSIP-155, BSIP-156, BSIP-157 (158 deferred) |
| New operations | `key_transfer_operation` (op id 81), `key_claim_operation` (82), `key_account_create_operation` (83) |
| New object | `key_balance_object` — protocol object space 1.23.x |
| Address format | `bts1…` bech32m (BIP-350) over a 20-byte SHA-384-derived PQ key hash |
| Status | Revision 1.0 · December 2026 · Gate-controlled activation (no calendar date) |

---

## 0. Reading Rules and the Agent Operating Contract

This document is a **build specification, not a discussion paper**. It is written to be executed by you, the Nemotron 3.5 120B A12 agent, operating with repository write access across the litepresence BitShares forks. You implement; you do not re-litigate decisions recorded in §5. MUST / MUST NOT / SHOULD are used in the RFC 2119 sense and are binding.

### 0.1 Precedence

This spec is subordinate to the BTS-PQ-1 stack and must be corrected if it conflicts with a higher rank. Precedence order (from workspace `AGENTS.md`):

1. External standards (FIPS 203/204/205, SP 800-56C/208/227, CNSA 2.0, NIST IR 8547; BIP-350 for bech32m).
2. BTS-PQ-1 Base Specification (Revision 1.0) and Build Specification Revision 2.0 (`docs/deliverable/BitShares_PQC_Build_Specification_Version_2.0.md`).
3. BTS-PQ-1-A3 Consolidated Repair Specification (Revision 1.2).
4. BTS-KA-1 (this document).
5. Workspace `AGENTS.md` culture rules and `PLAN.md` file-lane ownership discipline.
6. Individual skills and audit checklists.

When this document and an external standard conflict, the standard wins; file a deviation note in the branch README and continue.

### 0.2 Context payload (dense completist baseline — do not rediscover, verify once)

- The BTS-PQ-1 program migrates BitShares from secp256k1 to a CNSA 2.0-aligned suite: **ML-DSA-87** signatures, **ML-KEM-1024** key establishment, **AES-256-GCM** symmetric, **SHA-384** hashing, **LMS** for release signing only. Variant key/signature types, canonical encoding, PQ memo format, PQ key registry, fee schedule, state hash, dual verifier, and governance invariants are already specified in BSIP-137…BSIP-153 and are merged into the current build baseline.
- **Fork 1** (BTS-PQ-1 hardfork): gate time placeholder Jan 1 2031 (`HARDFORK_BTS_PQ_1_TIME = fc::time_point_sec(1924992000)` in `libraries/chain/hardfork.d/CORE_PQ_1.hf`; mirrored by `PQ_HARDFORK_BTS_PQ_1_TIME_SEC` in `libraries/protocol/chain_parameters.cpp`). **Fork 2**: `pq_protected_profile_active` — an `optional<bool>` one-way latch in `chain_parameters` extensions (BSIP-150). **Fork 3 (this program)** follows the same latch pattern: `pq_key_addressing_active`.
- Post-quantum serialization is gated: `fc::raw::pq_gated<T>` fields serialize as zero bytes in legacy format and are latched on by `pq_serialization_active` (chain parameter). Every new wire field you add MUST follow this pattern where legacy compatibility matters.
- The operation enum in `libraries/protocol/include/graphene/protocol/operations.hpp` currently ends at **`/* 80 */ recovery_commitment_operation`**. New BTS-KA-1 operations append at **81, 82, 83** and MUST NOT reorder or renumber existing entries.
- Protocol object space currently ends at **1.22.x (`credit_deal`)** in `GRAPHENE_DEFINE_IDS` (`libraries/protocol/include/graphene/protocol/types.hpp`). `key_balance_object` takes **1.23.x**.
- The `account_member_index` secondary index in `libraries/chain/include/graphene/chain/account_object.hpp` already maintains `account_to_pq_key_hash_memberships` — a map of **SHA-384 hashes of PQ public keys → account ids**. BTS-KA-1 reuses this hashing convention and this lookup direction.
- `balance_claim_operation` (`libraries/protocol/include/graphene/protocol/balance.hpp`) is the in-chain precedent for "funds held at a key, claimed by signature": it requires `authority(1, balance_owner_key, 1)` and its fee is zero. Mirror both properties.
- The JS serializer file `bitshares-js/lib/serializer/src/operations.js` is **generated output** of `bitshares-core/programs/js_operation_serializer`. You MUST NOT hand-edit it. The core-side protocol change and the JS regeneration are linked tasks (see §9).
- Branches never mix repositories. fc-first-then-pin ordering applies (see §9.7). Builds run under `nice -n 19 -j3`. Useful scripts live in `tooling/` — never inline long scripts.
- Every machine-readable record you emit carries `auditor_model` with your exact model string (AGENTS.md §11).

### 0.3 A12 execution protocol (binding)

1. **Read order.** §0–§5 of this spec → workspace `AGENTS.md` → `PLAN.md` ownership board → the exact §9 work package you claimed. Do not preload all five repositories into context; §2 gives you the verified anchors, and §9 names exact paths per task.
2. **Verify-before-edit.** File paths in this document were verified against the current tree at authoring time. Layouts drift. Before your first edit to any file, open it, confirm the anchor pattern from §2/Appendix A exists, and if it does not match, STOP: write a deviation note in the branch README, record the handoff in `TODO.md`, and move to the next item. Never edit blind.
3. **Claim discipline.** Take work only through the dispatcher's TODO items (`[o]` to claim, `[x]` to close). One group, one file lock, one repository per branch. Never edit a file outside your lock; create a handoff instead.
4. **Test-first.** For every behavior change, write the regression test that fails before the change and passes after. Each acceptance gate AX-K* in §11 names its test body.
5. **Commit rhythm.** One logical change per commit, conventional commit message, agent author plus `Co-authored-by` trailer per house style. After each green change, emit an evidence packet: changed files, commit hash, test command, test output, remaining handoff.
6. **Context budgeting.** Work one work package at a time to completion. Batch tool calls. Do not interleave WP-K4 (JS) with WP-K6 (Python) in one session.
7. **Crypto frontier rule.** You implement plumbing around ML-DSA-87 / ML-KEM-1024 / SHA-384 / bech32m primitives already provided by the fc PQ module and the existing SDK PQ backends. If a primitive you need is missing or you cannot verify a construction against the BSIP-137/147 canonical rules, tag the task `frontier` in TODO.md and stop — do not improvise cryptography.
8. **Stop rules.** Any of: consensus-affecting file you are not qualified to judge, failing interop vectors across two SDKs, or an §2 anchor that no longer matches the tree → stop, document, hand off.

### 0.4 Definitions

| Term | Meaning |
|---|---|
| PQ key | A `pq_public_key_type` (BSIP-137 variant type) wrapping an ML-DSA-87 public key (~2592 bytes) |
| Key hash | 20-byte truncation of SHA-384 over the canonical serialization of a PQ key (§6) |
| `bts1` address | bech32m (BIP-350) encoding, HRP `bts`, payload = key hash |
| Key balance | An amount of one asset held at a key hash in a `key_balance_object`; no account object exists |
| Claim | A `key_claim_operation` sweeping key balances into an existing account under a PQ key signature |
| Name purchase | A `key_account_create_operation` registering a chosen name and materializing the account bound to the key; this is how `account_name` and `account_id` become purchased attributes of the key |
| Fork 3 | The BTS-KA-1 activation, gated by `pq_key_addressing_active` and the `BSIP_154.hf` hardfork gate |

---

## 1. Executive Mandate and Scope

**Mission.** Change the default receiving primitive of the BitShares chain from "registered account name / 1.2.x account id" to "post-quantum public key". A user with no account, no registrar, and no faucet MUST be able to: generate a PQ key offline, publish a `bts1…` address, receive funds into a key-scoped balance, and later — optionally — purchase the `account_name` and `account_id` attributes for that key by paying the name fee. Account names stop being a prerequisite for receiving value and become a display/product layer.

**Why (in priority order).**

1. **Kill the vanity-name misdirection scam at the protocol layer.** Today the payment target *is* a human-readable name, and names are first-come-first-served. An attacker registers `some-exchange-name` on BitShares and socially engineers victims into believing a "cross-chain swap" exists — there is no bridge, only a same-chain transfer to a lookalike name. Key-addressed transfers make the cryptographic key the default target; a name can no longer impersonate an address it does not control. Wallets render names as labels with an explicit key-fingerprint verification step (§9.8).
2. **Close the faucet chicken-and-egg.** Receiving funds today requires an account; creating an account requires fees paid by a registrar or a faucet; the faucet is a centralized, rate-limited, sybil-attacked, privacy-leaking gate. Key-addressing makes onboarding receive-first and self-custody-from-the-first-satoshi, matching Bitcoin-grade simplicity, while keeping the referral economy alive as an optional name-retail service.
3. **PQC fit.** ML-DSA-87 public keys are ~2592 bytes. Key-addressed transfers carry only the 20-byte hash on the wire; the raw PQ key is published exactly once, at claim/name-purchase time. Memos to keys are ML-KEM-1024 encapsulations (BSIP-139 pattern), so the receive path is SNDL-resistant by construction.
4. **Operational parity for exchanges.** `bts1…` deposit addresses behave like Bitcoin-style deposit addresses: generated per customer, verifiable offline, no account creation RPC round-trips.

**In scope for direct modification:** bitshares-core (protocol, chain, wallet, app API, js_operation_serializer), bitshares-fc (address codec + hash helper), bitshares-js, python-bitshares, and the bitshares-pqc program space (BSIPs, bsip-index, attack tree, whitepaper addenda). **Out of scope:** bitshares-ui (library-level contracts + UX guidelines only), witness P2P transport (no changes), confidential operations (already deprecated by BSIP-141).

**Definition of done.** All work packages WP-K1…WP-K9 merged in dependency order, all acceptance gates AX-K1…AX-K12 green on the authoritative build, the BSIP-154…157 package passing `tooling/check_bsip_package.py`, the ownership board clean, and a re-audit round recorded with `auditor_model`.

---

## 2. Grounding: Verified Current State (anchors)

Every anchor below was read from the current tree. Use them as your orientation points; when a pattern surprises you, re-read the file before concluding the spec is wrong.

### 2.1 bitshares-core (`repos/bitshares-core`)

| Anchor | File | Fact you rely on |
|---|---|---|
| Transfer op | `libraries/protocol/include/graphene/protocol/transfer.hpp` | `struct transfer_operation : base_operation` with `asset fee; account_id_type from; account_id_type to; asset amount; optional<memo_data> memo; extensions_type extensions;` — `to` is an account. Fee params: `fee = 20*GRAPHENE_BLOCKCHAIN_PRECISION`, `price_per_kbyte = 10*GRAPHENE_BLOCKCHAIN_PRECISION`. Also `override_transfer_operation` (issuer/from/to). |
| Claim precedent | `libraries/protocol/include/graphene/protocol/balance.hpp` | `balance_claim_operation` fields `deposit_to_account, balance_to_claim, balance_owner_key(public_key_type), total_claimed`; `get_required_authorities` pushes `authority(1, balance_owner_key, 1)`; `calculate_fee` returns 0. |
| Balance object | `libraries/chain/include/graphene/chain/balance_object.hpp` | `class balance_object : abstract_object<balance_object, protocol_ids, balance_object_type>` — protocol space **1.15.x**; `address owner; asset balance; optional<linear_vesting_policy> vesting_policy; time_point_sec last_claim_date;` with `by_owner` composite index on (owner, asset_type). This is the "value at a key" precedent; do **not** reuse this object (its `owner` is a classical secp256k1-derived `fc::ecc::address`). |
| Account object | `libraries/chain/include/graphene/chain/account_object.hpp` | `string name` with unique `by_name` index; `authority owner, active;` `account_options options;` registrar/referrer/lifetime_referrer ids; statistics id; `account_member_index` secondary index with `account_to_pq_key_hash_memberships` (map SHA-384 PQ key hash string → set of account ids). `account_balance_object` is implementation-space, keyed by `account_id_type owner` + `asset_id_type`. |
| Account ops | `libraries/protocol/include/graphene/protocol/account.hpp` | `bool is_valid_name(const string&)`, `bool is_cheap_name(const string&)` (defined in `libraries/protocol/account.cpp`); `account_create_operation` with `registrar, referrer, referrer_percent, name, owner, active, options, extensions`; fee params `basic_fee = 5*precision`, `premium_fee = 2000*precision`, `price_per_kbyte = precision`. `account_options` carries gated `pq_memo_key` and `pq_protected_profile` fields. |
| Memo | `libraries/protocol/include/graphene/protocol/memo.hpp` | `memo_data { public_key_type from, to; uint64_t nonce; vector<char> message; fc::raw::pq_gated<vector<char>> pq_ciphertext; }` — classical fields plus gated PQ ciphertext slot per BSIP-139. |
| Op enum | `libraries/protocol/include/graphene/protocol/operations.hpp` | `using operation = fc::static_variant<…>` ending `/* 78 */ unblind_to_pq_account_operation, /* 79 */ account_migrate_pq_operation, /* 80 */ recovery_commitment_operation`. Append after 80. |
| Object ids | `libraries/protocol/include/graphene/protocol/types.hpp` | `GRAPHENE_DEFINE_IDS(protocol, …)` lists protocol space through `/* 1.22.x */ (credit_deal)`. The file ends by including `graphene/protocol/pq_key.hpp` (exact-size PQ key codec with fc::raw overloads). |
| Chain params | `libraries/protocol/include/graphene/protocol/chain_parameters.hpp` | `chain_parameters::extensions` carries the optional gates: `pq_signature_data_fee`, `maximum_signature_data_size`, `pq_serialization_active`, `disabled_pq_schemes`, `pq_emergency_sunset`, `pq_authority_deadline`, `pq_witness_deadline`, `pq_protected_profile_active`, `pq_migration_percent`, `pq_exit_window_seconds`, `pq_activation_block_num`. Add the Fork 3 latch beside these. |
| Hardfork gate | `libraries/chain/hardfork.d/CORE_PQ_1.hf` | Pattern: `#define HARDFORK_BTS_PQ_1_TIME (fc::time_point_sec(1924992000))` + `HARDFORK_BTS_PQ_1_PASSED(head_block_time)`, comment says it must match `PQ_HARDFORK_BTS_PQ_1_TIME_SEC` in `libraries/protocol/chain_parameters.cpp`. |
| Evaluators | `libraries/chain/transfer_evaluator.cpp`, `libraries/chain/balance_evaluator.cpp`, `libraries/chain/account_evaluator.cpp` | Existing evaluation patterns: `do_evaluate` / `do_apply`, fee via `db().balance()`, object create/modify through `db().create<>` / `db().modify<>`. `account_evaluator.cpp` scales `basic_fee <<= account_fee_scale_bitshifts` and handles special-authority extensions. |
| Constants | `libraries/protocol/include/graphene/protocol/config.hpp` | `GRAPHENE_MIN_ACCOUNT_NAME_LENGTH 1`, `GRAPHENE_MAX_ACCOUNT_NAME_LENGTH 63`, `GRAPHENE_DEFAULT_ACCOUNTS_PER_FEE_SCALE 1000`, `GRAPHENE_DEFAULT_ACCOUNT_FEE_SCALE_BITSHIFTS 4`, `GRAPHENE_COMMITTEE_ACCOUNT = account_id_type(0)`, `GRAPHENE_NULL_ACCOUNT = account_id_type(3)`. |
| Wallet | `libraries/wallet/wallet_transfer.cpp`, `wallet_account.cpp`, `wallet_builder.cpp`, `wallet_sign.cpp`; API surface in `libraries/app/` (database API impl files) | cli_wallet transfer path and account-creation path you extend in WP-K4. |
| Serializer generator | `programs/js_operation_serializer/` | Generates `operations.js` for the JS SDK; protocol changes here are linked tasks with the JS leg. |
| Tests | `tests/tests/` (chain_test binary) | Run pattern: `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=<suite>` under `nice -n 19 -j3`; only one process may use the shared `_build` tree at a time. |

### 2.2 bitshares-fc (`repos/bitshares-fc`)

- The fc PQ crypto module (ML-DSA-87 / ML-KEM-1024 / SHA-384 / AES-256-GCM, Argon2id, hybrid combiner per SP 800-56C) exists under `libraries/fc/src/crypto/` + `libraries/fc/include/fc/crypto/` per the FC-CRYPTO lane; the core repository pins fc as a submodule. **Rule:** any fc change lands in the fc repo first, then the dispatcher updates the core submodule pin in a separate core branch. No branch contains both repositories.
- Classical `fc::ecc::address` (ripemd160-of-sha512, base58check) lives in fc and must not be reused for PQ key hashes (§5 D3).

### 2.3 bitshares-js (`repos/bitsharesjs`)

- `lib/serializer/src/operations.js` — generated; regenerate, never hand-edit.
- `lib/ecc/` contains key formats, address handling, and PQ interop tests exist under `test/ecc/` and `test/serializer/` (e.g. `pq_wire_interop_test.js`, fixtures in `test/fixtures/pq_wire_interop.json`).
- `lib/chain/src/TransactionBuilder.js` builds and signs transactions; `WalletV2` PQ wallet exists under `test/wallet/`.

### 2.4 python-bitshares (`repos/python-bitshares`)

- Wire codecs: `bitsharesbase/objects.py`, `bitsharesbase/operations.py`, `bitsharesbase/operationids.py`, `bitsharesbase/signedtransactions.py`; transfer orchestration in `bitshares/transactionbuilder.py` and `bitshares/bitshares.py` (`transfer()`); PQ layer under `bitsharesbase/pq/` (memo, wallet v2, registry, variants, fees).
- Interop fixtures and suites already exist (`tests/test_pq*.py`), follow their style for the new op tests.

### 2.5 bitshares-pqc program space (`repos/bitshares-pqc`)

- BSIP drafts live in `docs/deliverable/BSIP-*.md` with the machine index at `docs/deliverable/bsip-index.json` (currently BSIP-137…153; `merged: false` only for BSIP-150). The attack tree is `docs/attack-tree.md`; the whitepaper and build specification are in the same directory. Workspace conventions: `AGENTS.md`, `PLAN.md` (file-lane ownership board), `TODO.md`, tooling validators (`check_bsip_package.py` etc.).
- The formal authority model lives in `formal/pq_authority/` (TLA+); key ops extend it (WP-K9).

---

## 3. The Feature, Stated Once

A BitShares transfer today resolves its destination to a registered account — `to: account_id_type` — so a recipient must already own a name-bearing account object (1.2.x) that someone paid to register. BTS-KA-1 introduces a parallel, receive-first primitive:

1. **`key_transfer_operation` (op 81).** Sender pays an amount of an asset to a 20-byte PQ key hash. No account is created; the chain lazily creates or credits exactly one `key_balance_object` (1.23.x) per (key hash, asset) pair. The raw PQ public key is **not** published — only its hash rides the wire. An optional memo is ML-KEM-1024-encapsulated to the recipient key (BSIP-139 `pq_ciphertext` slot).
2. **`key_claim_operation` (op 82).** The holder of the PQ private key sweeps one or more key balances into an existing account of their choice. Authorization is the PQ signature itself — the `balance_claim_operation` pattern. Fee: zero.
3. **`key_account_create_operation` (op 83).** The holder atomically *purchases the name attribute*: registers a chosen name under the existing name rules, materializes a new account (the chain-assigned `account_id` is created here — both `account_name` and `account_id` are attributes purchased at this moment), binds owner/active authority to the PQ key, sweeps **all** key balances of that key into the new account, and pays the name fee either from the swept core balance or from an optional `fee_paying_account` (registrar-style, keeps the referral economy alive as a post-hoc service).

The user-visible surface: a `bts1…` bech32m address you can generate offline and hand to anyone, funds that accumulate at that key, and an optional, fee-charged upgrade to a named account — the moment you want to trade on the DEX, vote, or use proposals.

Wallets invert their display logic: the address (key) is the default payment target; the name is a *label* with a "verify key fingerprint" affordance (§9.8). Names stop being able to impersonate what they are not, because the protocol no longer treats a name as a payment destination of record.

---

## 4. Normative Design

Everything in this section is normative. Where a struct sketch is given, field order is wire order (FC_REFLECT order) and MUST NOT be changed after merge; get the serialization right the first time.

### 4.1 New protocol type: `pq_key_hash_type`

Define in `libraries/protocol/include/graphene/protocol/pq_key.hpp` (or a sibling header included from `types.hpp` alongside the existing exact-size PQ key codec):

```cpp
/// BTS-KA-1: 20-byte truncated SHA-384 hash of the canonical
/// serialization of a pq_public_key_type (BSIP-137 variant tag +
/// key bytes, canonical encoding per BSIP-147).
/// Used as the wire-level transfer target. NOT a classical
/// fc::ecc::address; never serialize through reflected vector<char>.
struct pq_key_hash_type
{
   std::array<unsigned char,20> data{};   // exact-size, no length prefix
   bool is_null() const;                  // all-zero check
};
// fc::raw overloads + FC_REFLECT_DERIVED exact-size, mirroring the
// existing pq_public_key_type codec pattern in this header.
```

Rules:
- **R4.1.1** The hash input is the **canonical BSIP-147 serialization** of `pq_public_key_type` (variant tag byte(s) + fixed-size key bytes) — identical to the input already used by `account_to_pq_key_hash_memberships` and the SHA-384 fingerprints in `registry_object`. Hash = SHA-384, keep the **first 20 bytes**. One derivation function, one constant, defined once in fc and re-exported; JS and Python MUST produce byte-identical results (AX-K1).
- **R4.1.2** Serialization is exact-size (20 bytes) via dedicated `fc::raw` overloads in the same style as the existing PQ key codec — never a length-prefixed vector. Reflection must dispatch through the exact-size specialization (the same trap documented at the bottom of `types.hpp` for nested PQ types applies here).
- **R4.1.3** Equality and `std::hash` support (for index containers) are required.

### 4.2 New object: `key_balance_object` — protocol space 1.23.x

```cpp
// libraries/chain/include/graphene/chain/key_balance_object.hpp
class key_balance_object : public abstract_object<key_balance_object,
                                                   protocol_ids, key_balance_object_type> // 1.23.x
{
   public:
      pq_key_hash_type   owner_hash;   // the key this balance belongs to
      asset              balance;      // amount + asset_id
      time_point_sec     last_update; // last credit/claim touch
};
// Index: by_id (unique) + by_owner (unique composite on (owner_hash, balance.asset_id))
```

Rules:
- **R4.2.1** Add `(key_balance)` to `GRAPHENE_DEFINE_IDS` protocol list as `/* 1.23.x */` and add `MAP_OBJECT_ID_TO_TYPE`, `FC_REFLECT_TYPENAME`, `GRAPHENE_DECLARE_EXTERNAL_SERIALIZATION`, index registration in `db_init.cpp`, and inclusion in the BSIP-145 state hash — exactly the way `balance_object` (1.15.x) is wired.
- **R4.2.2** **Merge-on-credit invariant:** at most one live `key_balance_object` per (owner_hash, asset_id). A `key_transfer` to an existing pair MUST credit the existing object (`db().modify`), never create a second. This bounds state growth per key to one object per asset ever received (AX-K3).
- **R4.2.3** Claim consumes the object fully (non-vesting semantics mirror `balance_claim`: `total_claimed` MUST equal the full balance for each referenced object). `db().remove` on claim.
- **R4.2.4** No vesting policy fields. Key balances are liquid. Vesting needs an account — do not add it.

### 4.3 Operation 81: `key_transfer_operation`

```cpp
// libraries/protocol/include/graphene/protocol/key_transfer.hpp
struct key_transfer_operation : public base_operation
{
   struct fee_params_t {
      uint64_t fee                    = 20 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint32_t price_per_kbyte        = 10 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint64_t key_balance_create_fee = 5  * GRAPHENE_BLOCKCHAIN_PRECISION;
   };

   asset              fee;
   account_id_type    from;        // sender is an existing account
   pq_key_hash_type   to_key_hash; // 20-byte target
   asset              amount;
   optional<memo_data> memo;        // classical fields stay null; payload in pq_ciphertext
   extensions_type    extensions;

   account_id_type fee_payer() const { return from; }
   void validate() const;
   share_type calculate_fee(const fee_params_t& k) const;
};
```

Validation (protocol-level `validate()`):
- amount.amount > 0; fee.amount >= 0; to_key_hash not null; memo, if present, MUST have zeroed classical `from`/`to` public keys (the PQ-only path: payload travels in `pq_ciphertext`) — this keeps the legacy ECIES fields inert on this op.

Evaluator (`libraries/chain/key_transfer_evaluator.cpp`, registered in `evaluator.cpp` + `db_init`):
- Requires Fork 3 gate (see §7) — before activation, evaluation MUST throw.
- Debit `from` (fee + amount) through the standard balance machinery.
- Look up `by_owner` composite (to_key_hash, amount.asset_id): if absent, `db().create<key_balance_object>` (sender's fee covers `key_balance_create_fee` on creation events — the `calculate_fee` adds it when the object is new; the evaluator reports which case applied to fee calculation the same way `transfer` reports memo bytes: the operation's fee field is what the sender signed, so `calculate_fee` MUST include `key_balance_create_fee` only when the object does not exist yet; implement via a two-branch `calculate_fee` taking an existence hint from the evaluation context — mirror how vesting/withdraw patterns compute contextual fees, and record the decision in the BSIP-154 text).
- Credit the (possibly new) object; set `last_update`.
- `get_impacted_accounts`: only `from` (the recipient has no account yet — see §4.6 for history lookup by key).
- `get_required_active_authorities`: `from`.

### 4.4 Operation 82: `key_claim_operation`

```cpp
// libraries/protocol/include/graphene/protocol/key_transfer.hpp (same header)
struct key_claim_operation : public base_operation
{
   struct fee_params_t {};

   asset                       fee;                 // zero, balance_claim precedent
   account_id_type             deposit_to_account;
   pq_public_key_type          balance_owner_key;    // raw PQ key revealed at claim
   vector<key_balance_id_type> balances_to_claim;   // explicit, non-empty

   account_id_type fee_payer() const { return deposit_to_account; }
   share_type calculate_fee(const fee_params_t&) const { return 0; }
   void validate() const;
   void get_required_authorities(vector<authority>& a) const
   { a.push_back( authority(1, balance_owner_key, 1) ); }  // PQ authority entry
};
```

Evaluator:
- Requires Fork 3 gate.
- For each referenced object: verify `object.owner_hash == pq_key_hash(balance_owner_key)` (derivation per R4.1.1); total each `balance`; require claimed == full balance; `db().adjust_balance(deposit_to_account, +balance)`; `db().remove(object)`.
- The transaction signature path verifies the PQ signature under `balance_owner_key` through the existing BSIP-137/146 verification machinery — **no new verifier code**; if the authority plumbing in `transaction.cpp` / `pq_authorization.*` does not already accept a raw PQ key in a required-authority vector, that is a CORE-PROTOCOL lane task and MUST be verified first (§9.2, task 3).
- `get_impacted_accounts`: `deposit_to_account`.
- Validation: balances_to_claim non-empty, unique, and every id MUST resolve to an object owned by the hash of the supplied key (stray ids = reject, not skip).

### 4.5 Operation 83: `key_account_create_operation`

```cpp
struct key_account_create_operation : public base_operation
{
   struct fee_params_t {   // name-fee model mirrors account_create_operation
      uint64_t basic_fee       = 5    * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint64_t premium_fee     = 2000 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint32_t price_per_kbyte = GRAPHENE_BLOCKCHAIN_PRECISION;
   };

   asset                     fee;
   string                    name;              // the purchased attribute
   pq_public_key_type        key;               // raw PQ key published here, first time
   optional<account_id_type> fee_paying_account; // registrar-style fee payer; else swept core balance pays
   extensions_type           extensions;

   // fee_payer(): fee_paying_account if set, else a synthetic authority-based payer
};
```

Evaluator:
- Requires Fork 3 gate.
- Name checks: `is_valid_name(name)`, `is_cheap_name(name)` selects basic vs premium fee (the existing account_create semantics, including the `account_fee_scale_bitshifts` scaling hook used in `account_evaluator.cpp`), name free in the `by_name` index.
- Create the account: allocate the next 1.2.x id; `name`; owner AND active authority = single-key PQ authority over `key`; `registrar = referrer = lifetime_referrer = GRAPHENE_NULL_ACCOUNT` (1.2.3) when `fee_paying_account` is unset — referral percentages zero; when `fee_paying_account` is set, it is treated as the registrar for fee-split purposes (reuse the account_create fee-split block) so the referral economy survives as a paid name-retail service; statistics object created as in `account_create`; membership index updated (the existing `account_to_pq_key_hash_memberships` picks the new account up automatically through the authority visitor).
- **Sweep:** all `key_balance_object` rows with `owner_hash == hash(key)` are atomically moved into the new account's balances (all assets), objects removed. The sweep and account creation are one `do_apply` — all-or-nothing.
- **Fee:** if `fee_paying_account` set, debit it; else debit the swept core-asset balance (validation: key's core balance ≥ fee). If neither can cover the fee, evaluation fails.
- Signature authority: the PQ key itself (same authority pattern as key_claim), plus the active authority of `fee_paying_account` when set.
- `get_impacted_accounts`: the new account id is not knowable client-side pre-apply — impacted visitor returns `fee_paying_account` when set; the account_history plugin records the new account creation through the existing account-create notification path (verify against how `account_create_operation` is recorded; if the visitor requires an account id, return empty and let the object-creation notification emit history — confirm in WP-K2 task 4 and record the decision in the BSIP-155 text).

### 4.6 History and lookups (API)

- `key_transfer` history: the account_history plugin records the sender side (impacted = `from`). Recipient-side visibility is **pull, not push**: new API `get_key_balances(key_hash_or_address)` and `get_key_account(key_hash)` (returns null before name purchase, account object after). This is the same posture Bitcoin has for address-derived history and is a deliberate design property, not a gap.
- `list_key_accounts` (claimed keys with accounts) is derivable from `account_member_index::account_to_pq_key_hash_memberships` — expose read-only through the existing account-by-key lookup API family in `libraries/app/`.

### 4.7 Custom authority and HTLC interplay (documented limits)

- Custom authorities (BSIP-38 family) restrict *accounts*; pre-claim keys have no account, so custom authority restrictions do not apply to key_balances. Document in BSIP-155. Post-purchase, the account is subject to custom authorities like any account.
- HTLC (BSIP-44/64) redemption to keys: out of scope; HTLC redeems to accounts, and a key holder claims post-sweep. BSIP-158 candidate (§10).

---

## 5. Decision Record (adjudicated; do not reopen without a deviation note)

| ID | Question | Decision | Rationale |
|---|---|---|---|
| D1 | Where do unclaimed funds live: lazy account vs key balance object? | **Key balance object (1.23.x).** No account object exists pre-purchase. | The user mandate: name and account_id are *purchased attributes*. A lazy account would mint 1.2.x ids for free, contradicting the product story and inflating state (~620 B per account+stats+indexes vs ~84 B per key balance). The `balance_object` precedent already proves the pattern is consensus-safe. |
| D2 | Extend `transfer_operation` with a key target, or add a new op? | **New op (81).** | Touching `transfer_operation`'s `to` field or extensions changes consensus-critical serialization of the highest-frequency op in history; a new op id is invisible to old nodes pre-gate and leaves the legacy path byte-identical. |
| D3 | Target raw PQ key, classical address, or new 20-byte PQ key hash? | **New `pq_key_hash_type`.** | Raw ML-DSA-87 keys are ~2592 bytes — absurd on the wire per transfer. Classical `fc::ecc::address` binds to secp256k1 key types and would mix hash families (BSIP-151 separation). A SHA-384-truncated-20 hash keeps transfers compact and the raw key published exactly once (at claim/name-purchase). |
| D4 | Address encoding | **bech32m, HRP `bts`, 20-byte payload** (BIP-350 charset, checksum). | QR-friendly, error-detecting, case-insensitive, precedent from Bitcoin/Ethereum-adjacent UX; bech32m avoids the bech32 length-extension weakness. Codec lives in fc + JS + Python with shared test vectors (AX-K9). |
| D5 | Does claim need a dedicated op, or is sweeping folded into name purchase? | **Both ops (82 and 83).** | Claiming into an *existing* account (e.g., an exchange hot wallet, or a user who already has an account) is the most common flow and must not force a name purchase or new account. Name purchase is the optional upgrade. |
| D6 | Fee for key_claim | **Zero**, `balance_claim_operation` precedent. | The claim converts existing state; it relieves the chain of a key_balance_object. No new resource is consumed worth charging for; consistent with genesis-balance claims. |
| D7 | Can key_balances be spent directly (transfer from a key)? | **No.** Spend = claim first (or name-purchase). | Keeps one spending path, preserves fee/authority simplicity, prevents a second signature surface to audit. The UX libraries can bundle claim+transfer client-side. |
| D8 | One key balance per (key,asset) or append-only log? | **Merge-on-credit (R4.2.2).** | Bounds state to O(keys × assets), kills dust fragmentation as a state-growth lever; fees gate object creation. |
| D9 | What carries the memo for a key transfer? | **ML-KEM-1024 encapsulation in `memo_data::pq_ciphertext`** (BSIP-139), classical from/to left zero. | SNDL-resistant; the target key is the memo key — no account memo-key lookup needed; reuses the already-specified PQ memo format instead of inventing one. |
| D10 | Gate shape for Fork 3 | **`optional<bool> pq_key_addressing_active` one-way latch in `chain_parameters` extensions + `hardfork.d/BSIP_154.hf` time gate.** | Mirrors Fork 2 (`pq_protected_profile_active`) and the CORE_PQ_1 hardfork.d pattern; committee-controlled activation with a double gate (latch + earliest-allowed time), activated on Gate G-K readiness, not a calendar date. |
| D11 | Vanity-name namespace reservation | **Not needed in v1.** | D1 removes lazy accounts entirely; names exist only post-purchase through `is_valid_name` + the `by_name` unique index. A reserved-namespace rule (e.g. `k-` prefix ban) is only required if BSIP-158 auto-naming is ever adopted — noted as an open question (Appendix F). |
| D12 | Refund/recovery for mis-sent key transfers | **None, by design.** | Identical to Bitcoin: the hash is the destination; there is no mempool replace-by-fee or cancellation. Wallet-side address book confirmations and the bech32m checksum are the mitigations. Document loudly in UX guidelines (§9.8). |

---

## 6. Cryptographic Specification

### 6.1 Key hash derivation (normative, byte-exact)

```
key_hash := SHA384( canonical_serialization( pq_public_key_type ) )[0..19]
```

- `canonical_serialization` is the BSIP-147 canonical byte form of the variant key type: variant tag + exact-size key bytes (the same bytes already fed to the SHA-384 fingerprints in `registry_object` and `account_to_pq_key_hash_memberships`). One helper, `pq_key_hash( const pq_public_key_type& )`, defined in fc, re-used by core, JS, and Python. Golden vectors MUST be shared across the three SDKs (AX-K1).
- Truncation to 160 bits matches the classical `fc::ecc::address` security floor (BSIP-151 preimage/collision tier), with the PQ caveat quantified in §6.4 and the agility path in §6.5.

### 6.2 Address codec (normative)

- bech32m (BIP-350), HRP `bts`, payload 20 bytes, no version witness byte (the 20-byte length is the version by convention). All-uppercase addresses MUST checksum-match all-lowercase.
- API accepts both the 20-byte hex key hash and the `bts1…` form anywhere a `pq_key_hash_type` is taken.
- fc provides `to_bts_address(pq_key_hash_type) -> string` and `from_bts_address(string) -> optional<pq_key_hash_type>`; JS and Python mirror them. Shared vector set in `test/fixtures` of each repo (AX-K9).

### 6.3 Memo path (normative)

- Sender generates an ephemeral ML-KEM-1024 key pair per transfer, encapsulates against the recipient PQ key's KEM component... — **STOP — frontier boundary:** the BSIP-139 PQ memo format already defines the exact KEM-to-key construction used by the existing PQ memo path. BTS-KA-1 reuses the BSIP-139 construction verbatim, with the recipient public key being the target PQ key itself instead of an account's `pq_memo_key`. If the BSIP-139 implementation cannot target an arbitrary PQ key (i.e., it is hard-wired to account-resolved memo keys), implement the generalization as a CORE-PROTOCOL lane change with test vectors derived from the BSIP-139 vectors — and if any step of that generalization requires a new KEM construction, tag `frontier` and stop per §0.3.7.

### 6.4 Collision analysis (for BSIP-154 §Security)

- Classical collision resistance of a 160-bit truncated SHA-384 output: birthday bound 2^80.
- Quantum collision search (BHT-style) on a 160-bit range: ≈ 2^(160/3) ≈ 2^53.3 evaluations.
- **Exploit model:** a collision matters only if an attacker finds a *second* ML-DSA-87 key whose hash equals a victim key's hash **before the victim's first claim/purchase** and then claims the victim's incoming balance. The attacker must therefore win a ~2^53 hash search over ML-DSA keypairs *and* race the legitimate holder. After a `key_account_create` (name purchase) the account authority is the registered key; balance authority is always the signature, so post-purchase redirection is impossible — a collision can only ever steal *pre-claim inbound* value.
- **Cost asymmetry:** each ML-DSA-87 candidate requires a full keygen (~ms-class, and the 2^53 count is of *hash evaluations*). The fee schedule charges per created key_balance_object, so probing target hashes on-chain is not required for the attack and gains nothing. Net: residual risk is far below the classical 2^80 collision tier of the incumbent `fc::ecc::address` (160-bit ripemd160) under the same quantum accounting. This paragraph, with the arithmetic shown, goes into BSIP-154 §Security — do not paraphrase it away.

### 6.5 Hash agility

If BSIP-151 hash-family policy ever retires 160-bit truncation, `pq_key_hash_type` widens (e.g., 32 bytes) as a new *variant-tagged* hash type, with the old type valid for historical objects — the same agility slot discipline as the variant key types. Do not build any size assumption other than "opaque 20 bytes" into UI/API layers.

---

## 7. Consensus and Hardfork Plan

1. **Wire latching.** Ops 81–83 are appended to the operation enum. Their struct serialization is plain (no pq_gated fields on op headers — the PQ payload fields `pq_key_hash_type` / `pq_public_key_type` / `pq_ciphertext` already follow their own BSIP-137/139 exact-size / gated codecs). Before Fork 3, evaluation of any of the three ops MUST throw (unknown-op deserialization on old nodes is the historical protection; the explicit pre-gate check in the evaluators is belt-and-braces for upgraded-but-not-activated nodes).
2. **Gate constants.** Add to `libraries/chain/hardfork.d/` a `BSIP_154.hf` defining `HARDFORK_BTS_KA_1_TIME` (placeholder `fc::time_point_sec(1924992000 + 90*86400)` — i.e. earliest Mar 31 2031, ≥ 90 days after the Fork 1 placeholder) and `HARDFORK_BTS_KA_1_PASSED(head_block_time)`. Mirror `KA_HARDFORK_BTS_KA_1_TIME_SEC` in `libraries/protocol/chain_parameters.cpp` exactly as the CORE_PQ_1.hf comment demands. The real dates are set by governance vote, not by this spec.
3. **Latch.** `optional<bool> pq_key_addressing_active` in `chain_parameters::extensions`, one-way once true (verify latch semantics against how `pq_protected_profile_active` is enforced — copy that pattern, including the maintenance-interval guard and the get_mutable_parameters update path).
4. **Activation condition (both required):** `HARDFORK_BTS_KA_1_PASSED` **AND** `pq_key_addressing_active == true`. Rationale: Fork 3 depends on Fork 1's PQ serialization being live (key hash derivation and PQ authorities exist), so the latch may only be set by committee after `pq_serialization_active` has latched and BTS-PQ-1 has activated.
5. **Replay.** Blocks containing ops 81–83 are invalid before activation: `operation_validate` throws, so replay of any post-activation chain on a pre-activation binary fails deterministically. Verify with the AX-K7 negative test on both sides of the gate using the genesis-timestamp harness.
6. **State hash.** `key_balance_object` participates in the BSIP-145 state hash from the first block that can contain it; the hash inclusion is mechanical (index enumeration), but the AX-K8 test must assert a changed state hash when a key balance is created — this is the regression that catches "forgot to register the index" bugs.
7. **Object id allocation.** Protocol space 1.23.x is claimed by adding `(key_balance)` to `GRAPHENE_DEFINE_IDS`; core's object id counter for that space is created on demand at first object creation. Confirm no other in-flight branch has claimed 1.23 (check the ownership board before merging — the dispatcher resolves collisions by re-numbering the **later** claim).

---

## 8. Economics, Fees and State Growth

### 8.1 Fee schedule additions (BSIP-142 addendum)

| Operation | Fee component | Default (BTS, precision-scaled) | Notes |
|---|---|---|---|
| `key_transfer` | `fee` | 20 × 10<super>-5</super> precision units (i.e. 20 * GRAPHENE_BLOCKCHAIN_PRECISION) | Same base as legacy transfer |
| `key_transfer` | `price_per_kbyte` | 10 × precision | Memo/extension bytes |
| `key_transfer` | `key_balance_create_fee` | 5 × precision | Charged only when the transfer creates the first balance for (key, asset); amortizes object+index storage |
| `key_claim` | — | 0 | balance_claim precedent |
| `key_account_create` | `basic_fee` / `premium_fee` / `price_per_kbyte` | 5 / 2000 / 1 × precision | Identical to `account_create_operation` fee params, including `account_fee_scale_bitshifts` scaling — the name *is* the product being purchased |

State-bloat math (goes into BSIP-154 §Economics with the arithmetic shown): one new receiving key costs one `key_balance_object` (~48 B persisted + ~36 B composite index ≈ 84 B) per asset vs ~620 B for the account path (account_object ~310 + statistics ~220 + balance ~40 + name index ~50) — a ~7× reduction, and merge-on-credit (R4.2.2) makes it one object per (key, asset) for the key's lifetime. Dust-DoS is bounded by `key_balance_create_fee`: creating N empty balances costs the sender 5·N, and each object carries `last_update` only — no statistics fan-out, no per-object maintenance-interval work.

### 8.2 Faucet economics

Faucets stop being load-bearing infrastructure (no account = no faucet) and are repositioned as *name retailers / registrars* via `key_account_create::fee_paying_account` — the referral fee-split survives. UX and rate-limiting guidance moves to the wallet/SDK conformance doc (BSIP-157); nothing in consensus depends on faucet behavior.

---

## 9. Work Packages, Branches and Commit Series

Each WP = one feature branch = one repository (never mixed). Commit bullets inside a WP are one-or-more commits each, test-first. The dispatcher owns merges in dependency order. Branch naming: `pqr/ka-<wp-id>-<slug>` on the repo's integration base. After each WP: evidence packet, TODO update, ownership board update.

### WP-K1 — fc: key hash + address codec — repo `repos/bitshares-fc` — lane FC-CRYPTO

Files: `libraries/fc/include/fc/crypto/pq_key_hash.hpp` (new), `libraries/fc/src/crypto/pq_key_hash.cpp` (new), `libraries/fc/include/fc/crypto/bech32m.hpp` (new or extend existing codec module), `libraries/fc/src/crypto/bech32m.cpp` (new), fc CMakeLists, fc tests under `tests/` (mirror existing PQ test layout).

1. `pq_key_hash(pq_public_key_type) -> pq_key_hash_type`: SHA-384 over canonical BSIP-147 bytes, truncate to 20. Constant-time irrelevant (public data) but reuse the existing SHA-384 provider.
2. bech32m codec (BIP-350): encode/decode, HRP `bts`, 20-byte payload, case-insensitive, checksum verify. If fc already vendors a bech32 family codec, extend; else implement per BIP-350 reference and pin the test vectors.
3. Golden vectors file (≥ 16 vectors: key → hash → address round-trips, invalid-checksum, mixed-case). Shared with core/JS/Python fixtures verbatim.
4. Unit tests + valgrind-clean build (`nice -n 19 -j3`).
5. Land fc branch first; the dispatcher updates the core submodule pin in a separate core branch (WP-K2 step 0).

### WP-K2 — core protocol: types, ops, serialization — repo `repos/bitshares-core` — lane CORE-PROTOCOL

Files: `libraries/protocol/include/graphene/protocol/pq_key.hpp` (extend), new `libraries/protocol/include/graphene/protocol/key_transfer.hpp`, `libraries/protocol/src/key_transfer.cpp`, `libraries/protocol/include/graphene/protocol/operations.hpp` (append 81–83), `libraries/protocol/include/graphene/protocol/types.hpp` (claim 1.23.x in GRAPHENE_DEFINE_IDS), `libraries/protocol/chain_parameters.cpp` (KA_HARDFORK_BTS_KA_1_TIME_SEC mirror), `libraries/protocol/include/graphene/protocol/fee_schedule.hpp` (register three fee_params_t), `libraries/chain/hardfork.d/BSIP_154.hf` (new), `programs/js_operation_serializer/main.cpp` (reflection entries), protocol unit tests.

1. `pq_key_hash_type` exact-size codec per §4.1 (fc::raw overloads; reflection dispatch trap check).
2. Three op structs exactly as §4.3–§4.5 (field order = wire order = FC_REFLECT order). `validate()` bodies. Serialization golden vectors.
3. Verify (read, then test) that `get_required_authorities` accepting a PQ key authority entry works through the existing PQ authorization path (`pq_authorization.*`, `transaction.cpp`); if not, implement the missing acceptance in this lane with tests BEFORE any evaluator work — this is a hard dependency of WP-K3.
4. Impacted-accounts visitor entries in `libraries/chain/include/graphene/chain/impacted.hpp` per §4.5/§4.6 (and the `operation_get_required_authorities` plumbing in `libraries/protocol/`).
5. Regenerate `js_operation_serializer` output; record the generated diff hash as evidence (do NOT commit into core; the JS leg consumes it).
6. Unit tests: `operation_unit_tests` additions for all three ops (validate/serialize/fee).

### WP-K3 — core chain: object, evaluators, gate — repo `repos/bitshares-core` — lanes CORE-CHAIN + CORE-PROTOCOL coordination

Files: `libraries/chain/include/graphene/chain/key_balance_object.hpp` (new), `libraries/chain/key_transfer_evaluator.cpp` (new), `libraries/chain/include/graphene/chain/key_transfer_evaluator.hpp` (new), `libraries/chain/evaluator.cpp` (registration), `libraries/chain/db_init.cpp` (index registration), `libraries/chain/include/graphene/chain/chain_parameters` side if the latch enforcement lives in chain (mirror `pq_protected_profile_active` enforcement site), chain tests under `tests/tests/`.

1. `key_balance_object` + unique composite index (by_owner) + state-hash wiring per §4.2 (BSIP-145 inclusion — confirm how existing objects enroll).
2. Fork 3 gate enforcement: evaluators throw pre-activation (both latch and time gate per §7.4).
3. `key_transfer_evaluator` do_evaluate/do_apply per §4.3 — including the existence-hint fee branch.
4. `key_claim_evaluator` per §4.4 (authority via PQ signature; full-claim semantics; object removal).
5. `key_account_create_evaluator` per §4.5 (name checks incl. `is_cheap_name` + fee-scale hook; account creation reusing the account_create create-path incl. statistics; atomic sweep; fee from fee_paying_account or swept core).
6. Merge-on-credit invariant test; state-hash change test (AX-K8); pre-gate rejection test (AX-K7) using the genesis-timestamp harness.
7. `GRAPHENE_TESTING_GENESIS_TIMESTAMP=1600000000 ./_build/tests/chain_test --run_test=key_addressing_tests` green.

### WP-K4 — core wallet + API — repo `repos/bitshares-core` — lanes CORE-WALLET + CORE-APP

Files: `libraries/wallet/wallet_transfer.cpp`, `libraries/wallet/wallet_account.cpp`, `libraries/wallet/include/graphene/wallet/wallet.hpp` (API surface), `libraries/app/` database API implementation files, `libraries/wallet/operation_printer.cpp` (op rendering), wallet tests.

1. cli_wallet: `transfer_to_key <from> <bts1addr> <amount> <asset> [memo]`, `claim_key_balances <deposit_account> <key_wif/pq-scheme>`, `create_key_account <name> <key> [fee_paying_account]`.
2. API: `get_key_balances`, `get_key_account`, `list_key_accounts` (read-only, by key hash or address; see §4.6).
3. `operation_printer` entries so wallet history renders the three ops readably.
4. Wallet tests + API arity check via `tooling/check_api_arity.py`.

### WP-K5 — bitshares-js — repo `repos/bitsharesjs` — lane JS-SDK

Files: `lib/serializer/src/operations.js` (**regenerated only**), `lib/serializer/src/types.js` (new pq_key_hash_type + address type if the generator needs a registered type), `lib/ecc/src/address.js` or new `pqAddress.js`, `lib/chain/src/TransactionBuilder.js`, `lib/chain/src/TransactionHelper.js`, tests under `test/serializer/`, `test/ecc/`, `test/chain/`.

1. Regenerate `operations.js` from the WP-K2 generator output; never hand-edit.
2. JS codec for `pq_key_hash_type` + `bts1` bech32m address (port fc vectors).
3. `TransactionBuilder.transfer_to_key(from, bts1addr, amount, memo)`; claim and key-account-create builders; PQ memo to an arbitrary PQ key per §6.3 (frontier rule applies).
4. Interop test `test/serializer/ka_wire_interop_test.js` against shared fixtures (AX-K1); memo round-trip test (AX-K10); address codec tests (AX-K9).
5. Wallet v2 integration: receive-first flow helper (generate PQ key → address) per BSIP-157 UX contract.

### WP-K6 — python-bitshares — repo `repos/python-bitshares` — lane PY-CODECS + PY-WALLET

Files: `bitsharesbase/objects.py`, `bitsharesbase/operations.py`, `bitsharesbase/operationids.py`, `bitsharesbase/signedtransactions.py`, `bitshares/transactionbuilder.py`, `bitshares/bitshares.py` (`transfer()` accepting a `bts1…` address), `bitsharesbase/pq/` (key-hash helper, address codec, PQ memo-to-key generalization if needed), tests under `tests/`.

1. Wire codecs for ops 81–83 + `pq_key_hash_type` (byte-exact with core; test against shared fixtures).
2. `BitShares.transfer(to=bts1addr, ...)` route to `key_transfer`; `claim_key_balances`, `create_key_account` methods; memo via existing PQ memo module with arbitrary target key (frontier rule per §6.3).
3. Address codec + key-hash helper in `bitsharesbase/pq/` with the fc vectors.
4. Tests: `tests/test_ka_operations.py`, `tests/test_ka_interop.py`, aio variants per house test style.

### WP-K7 — docs + BSIP package — repo `repos/bitshares-pqc` (program space) — lane DOCS-BSIP

Files: `docs/deliverable/BSIP-154-key-addressed-transfers.md` (new), `BSIP-155-purchased-attributes.md`, `BSIP-156-bts1-address-format.md`, `BSIP-157-sdk-ux-conformance.md`, `docs/deliverable/bsip-index.json` (add 154–157; 158 deferred/optional), `docs/attack-tree.md` (new vectors §13), whitepaper addendum.

1. BSIP-154: motivation, the three ops, key_balance_object, §6.4 collision analysis verbatim, §8.1 economics with arithmetic, activation gates.
2. BSIP-155: claim + name purchase semantics, custom-authority non-application, fee model.
3. BSIP-156: bech32m codec normative spec + vectors reference.
4. BSIP-157: SDK/wallet/UX conformance contracts — name-display safety rules (§9.8 below), faucet re-purposing guidance, exchange deposit-address lifecycle.
5. `python3 tooling/check_bsip_package.py` passes on the four files; bsip-index.json entries with `acceptance_gates` mapped to AX-K ids.

### WP-K8 — UX conformance assets — repo `repos/bitshares-pqc` — lane DOCS-BSIP

Files: `docs/deliverable/ka-ux-guidelines.md` (new), exchange onboarding note, faucet sunset/repurpose runbook.

1. The name-display safety rules (§9.8): addresses are the default payment target; names render as *labels* with key-fingerprint verification affordance; explicit warning modal when a user resolves a name that resembles a foreign-chain entity (cross-chain lookalike heuristic list); "the name is a purchased label, not the destination" copy.
2. Cross-chain honesty explainer: real cross-chain flows are HTLC (BSIP-44/64) or DEX trades; IOU assets are issuer-bound UIA with explicit issuer identity; a name can never again assert a bridge it does not operate.
3. Faucet runbook: from account gatekeeper to optional name-retail registrar via `fee_paying_account`.

### WP-K9 — formal model + governance invariants — repos `repos/bitshares-pqc` (program space) — lanes FORMAL + DOCS-BSIP

Files: `formal/pq_authority/PQAuthority.tla` (extend), new config files, `docs/deliverable/BSIP-148-governance-invariants.md` cross-reference addendum.

1. TLA+ model: key_transfer/claim/name-purchase transitions over key balances (no unauthorized claim; merge-on-credit preserved; sweep atomicity).
2. Config cases: classical-only, pq-only, mixed (reuse the existing config matrix style: `formal/pq_authority/configs/`).
3. Governance invariant: `pq_key_addressing_active` one-way latch modeled like the Fork 2 latch.

### 9.8 Name-display safety rules (normative for BSIP-157, quoted verbatim)

1. The default send flow targets a `bts1…` address; there is no "send to name" default anymore. Name entry is an explicit, separate flow.
2. Any name displayed anywhere in a wallet MUST render as a *label* attached to a key fingerprint (first/last 8 hex of the key hash), tappable to reveal the full `bts1…` address.
3. When a user types or pastes a name that matches a foreign-chain entity pattern (heuristic list maintained in BSIP-157 appendix: known exchange names, ticker-like names, bridge-sounding names), the wallet MUST show a modal: "Account names on BitShares are purchasable labels. This name does not verify any bridge, exchange, or chain. Send to a verified key address instead." with the key fingerprint displayed.
4. Names of assets (UIA) remain issuer-scoped and are displayed with issuer identity — the UIA/IOU honesty rule.
5. These rules are library-enforced defaults (SDK-level helpers), not suggestions; the JS and Python SDKs ship a `verifyNameSafety`-class helper each (WP-K5.5 / WP-K6.5).

### 9.9 Cross-repository linked-task rules (binding)

- fc change → core submodule pin (dispatcher, separate branch) → core protocol work. No branch mixes repos.
- core protocol reflection change → js_operation_serializer regeneration (evidence: diff hash) → JS applies generated `operations.js` → JS tests. No agent hand-edits generated files.
- Shared fixtures (`ka_wire_interop.json`) are copied verbatim into core/JS/Python test dirs by the respective legs; the canonical file lives in the bitshares-pqc program space; any change to fixtures is a DOCS-BSIP lane commit first.

---

## 10. BSIP Package

| BSIP | Title | Type | Acceptance gates |
|---|---|---|---|
| 154 | Key-Addressed Transfers and the Key Balance Object | Protocol / Consensus | AX-K1, AX-K2, AX-K3, AX-K7, AX-K8 |
| 155 | Key Claim and Account Attribute Purchase (name + account_id) | Protocol | AX-K4, AX-K5, AX-K6 |
| 156 | The `bts1…` bech32m Address Format | Cryptography / Format | AX-K9 |
| 157 | SDK, Wallet and Faucet Conformance (name-display safety) | API / UX | AX-K9, AX-K10, AX-K11 |
| 158 (deferred) | Name attribute resale/rename; HTLC redeem-to-key | Protocol | — (open question, Appendix F) |

Each BSIP carries: motivation, specification, security analysis (154 MUST contain §6.4 collision analysis verbatim and §8.1 economics with arithmetic), activation, and a test index mapping to AX-K gates. `bsip-index.json` entries follow the existing schema (`number/title/file/status/type/created/merged/acceptance_gates/implemented_in`).

---

## 11. Acceptance Test Index

Every gate is a named test in the repo that owns the behavior; interop gates run the same fixture set across core, JS, and Python.

| Gate | Test body (summary) | Owner |
|---|---|---|
| AX-K1 | Wire interop: golden vectors for ops 81–83 and `pq_key_hash_type` serialize/deserialize byte-identically in core chain_test, `test/serializer/ka_wire_interop_test.js`, `tests/test_ka_interop.py` | core+JS+PY |
| AX-K2 | `key_transfer` creates exactly one `key_balance_object` on first receive; balances correct; fee charged incl. create-fee branch | core |
| AX-K3 | Merge-on-credit: second transfer to same (key,asset) credits the existing object; object count unchanged | core |
| AX-K4 | `key_claim` with correct PQ key signature sweeps full balances to deposit account; wrong key / wrong hash / partial claim rejected | core |
| AX-K5 | `key_account_create` registers name, creates account bound to the key, sweeps ALL assets atomically; fee from swept core or `fee_paying_account`; failure case: insufficient core and no fee payer → op fails, nothing created | core |
| AX-K6 | Name rules: `is_valid_name` + uniqueness + premium/cheap fee branch + `account_fee_scale_bitshifts` scaling | core |
| AX-K7 | Pre-gate rejection: ops 81–83 in a block before Fork 3 activation fail validation; post-gate pass (genesis-timestamp harness both sides of `HARDFORK_BTS_KA_1_TIME` with latch on) | core |
| AX-K8 | State hash changes when a `key_balance_object` is created/removed (BSIP-145 integration) | core |
| AX-K9 | bech32m `bts1` codec round-trip, checksum failure detection, mixed-case, and 3-language byte-equality on the shared vector set | fc+JS+PY |
| AX-K10 | PQ memo to key: sender encrypts to target PQ key per BSIP-139; only the target key's private half decrypts; classical memo fields are zero | core+JS+PY |
| AX-K11 | API: `get_key_balances` / `get_key_account` / `list_key_accounts` return correct pre/post-purchase states; wallet commands succeed end-to-end on testnet rehearsal | core |
| AX-K12 | Fee/DoS: N key_transfer dust creations cost `key_balance_create_fee`·N to the sender; custom authority does not apply pre-claim (assert in test) | core |

A gate passes only with output from the current tree (no stale binaries — PLAN.md §Build and test coordination). The regression test named by a gate MUST fail on the prior revision and pass on the repaired revision before the dispatcher closes the item.

---

## 12. Rollout Plan and Governance

1. **Phase A — build (WP-K1…WP-K6, in dependency order):** fc → core submodule pin → core protocol → core chain → wallet/API → JS → Python. Parallelizable where file locks are disjoint (WP-K7/WP-K8 docs can run alongside Phase A).
2. **Phase B — testnet rehearsal:** all AX gates on testnet; a wp-x4-style drill (extend the existing drill plan family): send-to-key from JS wallet, claim from cli_wallet, name purchase from Python SDK; replay a day of testnet blocks on a pre-activation binary and assert rejection.
3. **Phase C — Gate G-K readiness (activation requires ALL):** (a) Fork 1 (BTS-PQ-1) activated and `pq_serialization_active` latched; (b) AX-K1…K12 green on the authoritative build; (c) BSIP package validator passes; (d) exchange/exchange-tooling notice period (≥ 30 days) elapsed with published SDK releases (JS + Python) carrying the new ops; (e) faucet repurpose runbook published; (f) committee vote sets `pq_key_addressing_active` with the time gate already ≥ 90 days past Fork 1.
4. **Phase D — mainnet:** committee flips the latch in a maintenance interval; ops become valid per §7.4. Monitor: key_balance_object count, create-fee revenue, claim latency, exchange deposit-address adoption.
5. **Sunset consideration:** none — legacy account-transfer path stays forever (names remain valid payment targets for accounts that choose them; the UX layer simply defaults to keys).

---

## 13. Risk Register

| ID | Risk | L | Mitigation |
|---|---|---|---|
| RK-1 | Object-id 1.23 collision with a concurrent lane | M | Ownership board check pre-merge; dispatcher renumbers the later claim |
| RK-2 | PQ-authority plumbing does not accept raw-key authority entries (WP-K2 task 3) | M | Hard dependency surfaced before evaluator work; CORE-PROTOCOL lane owns it |
| RK-3 | BSIP-139 memo path is account-key-bound only | M | §6.3 frontier rule: generalize with derived vectors or stop |
| RK-4 | Fee-hint divergence between wallet-estimated and evaluator-charged fee for create-branch | M | The wallet queries `get_key_balances`-style existence check (WP-K4.2) before estimation; document the TOCTOU as sender risk (fee field is signed — worst case overpay by create-fee) |
| RK-5 | Exchange tooling sends to key balances then expects immediate account credit | M | BSIP-157 deposit-address lifecycle doc: exchanges must run a claim job; sample code in SDK examples |
| RK-6 | State growth from unclaimed keys (lost keys hold balances forever) | L | Same class as burned BTC; no consensus expiry — document; optional future BSIP for unclaimed-balance recycling is explicitly OUT of scope v1 |
| RK-7 | Users confuse `bts1…` address with foreign-chain bech32 addresses (cross-chain misdirection redux) | M | HRP `bts` + wallet copy ("BitShares address"); BSIP-157 modal for known foreign-HRP patterns |
| RK-8 | bech32m implementation drift across languages | L | Shared vector set + AX-K9 byte-equality gate |

Stop rules for the whole program: any consensus divergence between two nodes during testnet replay; any interop vector mismatch across languages after two fix attempts; any frontier-tagged crypto gap — stop, record in FIXME.md with sessionID + timestamp, hand off.

---

## 14. Prohibitions (Do Not Do)

1. Do NOT modify `transfer_operation` / `override_transfer_operation` serialization or fields (D2).
2. Do NOT reuse `balance_object` (classical `fc::ecc::address` owner) or `fc::ecc::address` for PQ key hashes (D3, BSIP-151 hash-family separation).
3. Do NOT lazily create account objects on `key_transfer` (D1) — that re-introduces free 1.2.x ids and the state bloat.
4. Do NOT publish the raw PQ public key in `key_transfer` — hash only; the key appears first in claim/name-purchase.
5. Do NOT hand-edit `bitshares-js/lib/serializer/src/operations.js`; regeneration only (§9.9).
6. Do NOT mix repositories in one branch; fc-first-then-pin (§9.9).
7. Do NOT add vesting, spending-from-key, refund, or cancellation semantics to key balances (D6, D7, D12).
8. Do NOT invent KEM constructions; BSIP-139 only, frontier-stop otherwise (§6.3).
9. Do NOT run parallel builds against the shared `_build` tree; `nice -n 19 -j3`, single process.
10. Do NOT merge with red AX gates; do NOT close TODO items without evidence packets; do NOT edit files outside your lock.
11. Do NOT renumber existing operation ids or object type ids, ever.
12. Do NOT ship UX that defaults to name-targeted sends; the address-first default is the anti-scam property itself (§9.8).

---

## Appendix A — Verified code anchors (for verify-before-edit)

```cpp
// libraries/protocol/include/graphene/protocol/transfer.hpp (current)
struct transfer_operation : public base_operation
{
   struct fee_params_t {
      uint64_t fee = 20 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint32_t price_per_kbyte = 10 * GRAPHENE_BLOCKCHAIN_PRECISION;
   };
   asset fee; account_id_type from; account_id_type to;
   asset amount; optional<memo_data> memo; extensions_type extensions;
   account_id_type fee_payer()const { return from; }
};

// libraries/protocol/include/graphene/protocol/balance.hpp (current)
struct balance_claim_operation : public base_operation
{
   struct fee_params_t {};
   asset fee; account_id_type deposit_to_account; balance_id_type balance_to_claim;
   public_key_type balance_owner_key; asset total_claimed;
   account_id_type fee_payer()const { return deposit_to_account; }
   share_type calculate_fee(const fee_params_t&)const { return 0; }
   void get_required_authorities(vector<authority>& a)const
   { a.push_back( authority(1, balance_owner_key, 1) ); }
};

// libraries/protocol/include/graphene/protocol/memo.hpp (current)
struct memo_data {
   public_key_type from; public_key_type to; uint64_t nonce = 0;
   vector<char> message;
   fc::raw::pq_gated< vector<char> > pq_ciphertext;
};

// operations.hpp enum tail (current)
/* 78 */ unblind_to_pq_account_operation,
/* 79 */ account_migrate_pq_operation,
/* 80 */ recovery_commitment_operation
// BTS-KA-1 appends 81 key_transfer_operation, 82 key_claim_operation,
//                       83 key_account_create_operation

// types.hpp protocol object ids (current) — BTS-KA-1 claims 1.23.x
/* 1.21.x */ (credit_offer)  /* 1.22.x */ (credit_deal)

// hardfork.d/CORE_PQ_1.hf (current pattern)
#define HARDFORK_BTS_PQ_1_TIME (fc::time_point_sec( 1924992000 )) // Jan 1 2031
// must match PQ_HARDFORK_BTS_PQ_1_TIME_SEC in libraries/protocol/chain_parameters.cpp

// protocol config.hpp (current constants)
GRAPHENE_MIN_ACCOUNT_NAME_LENGTH 1 / MAX 63; GRAPHENE_NULL_ACCOUNT = account_id_type(3)
```

## Appendix B — Wire format summary (per op, FC_REFLECT order)

| Op | Fields (wire order) |
|---|---|
| 81 key_transfer | fee, from, to_key_hash(20B exact), amount, memo(optional), extensions |
| 82 key_claim | fee, deposit_to_account, balance_owner_key(PQ exact-size), balances_to_claim(vector<key_balance_id_type>) |
| 83 key_account_create | fee, name, key(PQ exact-size), fee_paying_account(optional), extensions |

## Appendix C — Fee schedule diff (BSIP-142 addendum)

Added: `key_transfer::fee_params_t { fee, price_per_kbyte, key_balance_create_fee }`, `key_claim::fee_params_t {}` (zero), `key_account_create::fee_params_t { basic_fee, premium_fee, price_per_kbyte }` — registered in the fee schedule static variant in `fee_schedule.hpp` alongside existing entries, appended in op order (never inserted).

## Appendix D — Glossary

SNDL: store-now-decrypt-later. CRQC: cryptographically relevant quantum computer. KEM: key-encapsulation mechanism (ML-KEM-1024 here). HRP: human-readable part (bech32m `bts`). Gate G-K: BTS-KA-1 activation readiness gate. Lane: PLAN.md file-ownership lane. Evidence packet: changed files + commits + commands + outputs.

## Appendix E — One-page cheat sheet

- Hash: `SHA384(canonical PQ key)[0..19]`. Address: bech32m `bts1…`. Ops: 81 transfer-to-key (fee + create-fee), 82 claim (free, PQ-signed), 83 name purchase (account_create fee model; sweep all; key-bound authorities). Object: `key_balance_object` 1.23.x, merge-on-credit, full-claim only. Gate: Fork 3 = `pq_key_addressing_active` latch AND `HARDFORK_BTS_KA_1_TIME` passed, ≥ 90 days after Fork 1. Never: touch transfer_operation serialization, reuse classical address type, lazy accounts, spend-from-key, refunds, hand-edited operations.js, mixed-repo branches.

## Appendix F — Open questions (record in FIXME.md, do not resolve silently)

1. BSIP-158 scope: rename/re-sale of the name attribute after purchase; HTLC redeem-to-key; auto-naming (would require the reserved `k-` namespace from D11).
2. Should `get_key_account` also return accumulated-but-unclaimed balances in one call (vs. two calls)? UX-convenience decision for BSIP-157, not consensus.
3. Witness-quorum countersigning option for a *pinned* key→name binding at purchase time (analogous to the registry witness_quorum field) — deferred; only revisit if the scam-threat model shows name-label replay across wallets matters post-adoption.

---

*End of BTS-KA-1 Agent Build Specification, Revision 1.0. Execute §0.3, then §9, in that order. Gates over dates. Evidence or it did not happen.*

