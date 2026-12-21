# BitShares Post-Quantum Migration: Developer Whitepaper

## How the BTS-PQ-1 Hard Fork Works — Engineering Deep Dive

**Version 2.0** | December 2026 | For C++ Engineers Implementing the Migration

---

## Executive Summary

This whitepaper explains *how* the BitShares blockchain migrates from secp256k1 to a CNSA 2.0-aligned post-quantum suite (ML-DSA-87 signatures, ML-KEM-1024 key establishment, AES-256-GCM symmetric, SHA-384 hashing, LMS release signing). It is written for competent C++ developers who understand blockchain consensus but are not post-quantum cryptography specialists.

**The core engineering challenge:** Replace every consensus-facing secp256k1 primitive without breaking replay of 7+ years of mainnet history. The solution: format-gated serialization (`fc::pq_gated<T>`) that emits zero bytes in legacy mode, keeping historical wire format byte-identical while appending PQ fields.

---

## 1. The Wire Format Problem and Its Solution

### 1.1 Why In-Place Type Conversion Breaks Replay

The initial PR #2869 attempted to convert `public_key_type` and `signature_type` to `static_variant` types. This added a tag byte + varint length prefix to every historical key and signature:

```
Legacy authority (33-byte key):     01 01 <33 bytes> 01 00
Broken variant authority:           01 02 01 <33 bytes> 01 00  <-- extra tag+length bytes
```

A node built with variant types **cannot replay mainnet from genesis** — the first byte of every authority, memo, and witness operation is wrong.

### 1.2 Format Gating: The Correct Approach

The A3 repair specification mandates: **legacy types stay exactly as they are**. New PQ data goes into *separate, gated fields* appended at the end of each structure.

```cpp
// authority.hpp - BEFORE (broken)
flat_map<public_key_type, weight_type> key_auths;  // public_key_type became variant

// authority.hpp - AFTER (correct)
flat_map<public_key_type, weight_type> key_auths;           // UNCHANGED, 33 bytes exactly
fc::pq_gated<flat_map<pq_public_key_type, weight_type>> pq_key_auths;  // NEW, appended last
```

**`fc::pq_gated<T>` behavior:**
- In `legacy` format (thread-local): `pack_size() == 0`, `pack()` emits nothing, `unpack()` leaves field default-constructed
- In `current` format: normal serialization of `T`
- Always the **last field** in `FC_REFLECT` macro

### 1.3 Thread-Local Format Context

```cpp
// Setting format at every thread boundary
fc::raw::scoped_pq_format guard(fc::raw::pq_format::legacy);  // or ::current

// Block application thread
void apply_block(const signed_block& b) {
    fc::raw::scoped_pq_format fmt(fc::raw::pq_format::legacy);  // historical blocks
    // ...
}

// P2P receive thread
void on_message(const message& m) {
    fc::raw::scoped_pq_format fmt(determine_format_from_peer(m));
    // ...
}

// Witness block production
signed_block generate_block() {
    fc::raw::scoped_pq_format fmt(fc::raw::pq_format::current);  // new blocks
    // ...
}
```

**Critical rule:** Format is **never** stored in chain state. It is derived from:
1. Block timestamp vs `HARDFORK_BTS_PQ_1_TIME` (compile-time floor)
2. Committee parameter `pq_serialization_active` (latched, on-chain)
3. Peer handshake `format_fingerprint` (network-level)

---

## 2. New Types: Exact-Size Codecs, No Reflection

### 2.1 `pq_public_key_type` — Hand-Written, Not `static_variant`

```cpp
// pq_key.hpp
struct pq_public_key_type {
    uint8_t tag;                    // 0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=commitment
    std::vector<char> data;         // EXACT size per tag, no length prefix

    // Hand-written pack/unpack/pack_size ONLY
    friend void pack(fc::datastream<char*>& ds, const pq_public_key_type& k) {
        ds.write(&k.tag, 1);
        ds.write(k.data.data(), k.data.size());  // exact bytes, no varint length
    }
    friend void unpack(fc::datastream<const char*>& ds, pq_public_key_type& k) {
        ds.read(&k.tag, 1);
        k.data.resize(wire_size_for_tag(k.tag));
        ds.read(k.data.data(), k.data.size());
    }
    static size_t pack_size(const pq_public_key_type& k) { return 1 + k.data.size(); }
    
    // Total order for flat_map: by tag, then raw bytes
    bool operator<(const pq_public_key_type& other) const {
        if (tag != other.tag) return tag < other.tag;
        return data < other.data;
    }
    
    // Base58 with BTSMLD prefix, SHA-384 truncated checksum (4 bytes)
    std::string to_string() const;
    static pq_public_key_type from_string(const std::string&);
    
    // 32-byte key identifier for signature envelope references
    fc::sha256 key_id() const { return fc::sha256::hash(tag, data); }
};
```

**Why not `static_variant`?** The generic variant packer writes `tag + varint_length + data`. We need `tag + exact_data` with **no length prefix** — an attacker-controlled length is a DoS vector.

### 2.2 `pq_signature_type` — Key-Reference Envelope

```cpp
// pq_signature.hpp
struct pq_signature_type {
    uint8_t tag;                    // 0=ML-DSA-87, 1=ML-DSA-65, 2=SLH-DSA, 3=Hybrid
    fc::sha256 key_ref;             // key_id() of authority key, NOT embedded pubkey
    std::vector<char> sig;          // EXACT size: 4627, 3309, var, or 4692
    
    // Wire: tag || key_ref(32) || sig(exact) — NO length prefix
};
```

**Why key reference instead of embedded pubkey?**
- Authority already holds the key in `pq_key_auths` — embedding doubles the wire cost (~35% throughput loss)
- Verification resolves key from authority by `key_ref` (O(log n) lookup)
- Full-key embedding only in commitment mode (opt-in, Appendix F.7)

### 2.3 Hybrid Signature Layout

```cpp
// tag=3, sig_size=4692 bytes exactly
// Layout: [65-byte compact secp256k1][4627-byte ML-DSA-87]
// Domain separation: "BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id
```

Both legs **must verify**. Missing/malformed/mismatched leg = rejection.

---

## 3. Authority Classification and Migration Mechanics

### 3.1 Four Authority Classes (Normative)

| Class | Definition | Migrated? |
|-------|------------|-----------|
| `classical-only` | No PQ keys, classical keys reach threshold | No |
| `mixed` | PQ keys exist, **classical keys alone reach threshold** | **No** (alongside ≠ protection) |
| `pq-only` | PQ keys alone reach threshold | Yes |
| `and-hybrid` | Neither family alone reaches threshold; sum does (requires hybrid sig) | Yes |

**Gate G2 counts ONLY `pq-only` + `and-hybrid` by value.** `mixed` counts as unmigrated.

### 3.2 Migration Operation: `account_migrate_pq`

Single atomic operation updating all three authorities + memo key:

```cpp
// operation.hpp tag 79
struct account_migrate_pq_operation {
    account_id_type account;
    flat_map<pq_public_key_type, weight_type> owner_pq_keys;
    flat_map<pq_public_key_type, weight_type> active_pq_keys;
    flat_map<pq_public_key_type, weight_type> memo_pq_keys;
    // Proposal-compatible for multisig
};
```

- Submittable as proposal for multisig accounts
- Weights/thresholds unchanged
- Refuses to drop live `address_auths` unless explicitly requested (`migrate_address_auths=true`)

### 3.3 Brainkey-Derived PQ Keys (Cross-Repo Identical)

All four implementations (C++, JS, Python, CLI) produce identical keys:

```cpp
// Normative pseudocode
role_info = "BTS-PQ-v1" || varuint(account_index) || role  // role: "owner"|"active"|"memo"
mldsa_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=32)
mldsa_sk, mldsa_pk = ML-DSA-87.KeyGen(seed=mldsa_seed)

mlkem_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=role_info, L=64)
(ek, dk) = ML-KEM-1024.KeyGen(seed=mlkem_seed)  // dk only for memo keys
```

**Cross-repo golden fixtures** in `build/fixtures/` verified by `x/interop-matrix` CI job.

---

## 4. P2P Transport: Bidirectional Hybrid KEM

### 4.1 Handshake Flow

```
Initiator                          Responder
   |                                  |
   |--- hello (pq_version=1,         |
   |      pq_kem_ephemeral=EK_i)  --->|
   |                                  | EK_r = ML-KEM-1024.KeyGen()
   |                                  | ss_r = ML-KEM-1024.Encaps(EK_i)
   |                                  | ss_i = ML-KEM-1024.Decaps(EK_i, CT_r)
   |<-- hello (pq_version=1,         |
   |      pq_kem_ephemeral=EK_r,      |
   |      pq_transcript_sig=sig) ---|
   |                                  |
   | Both compute:                     |
   |   ss_ecdh = ECDH(priv_i, pub_r)   |
   |   ss_pq_i = ML-KEM.Decaps(EK_i, CT_r)  |
   |   ss_pq_r = ML-KEM.Decaps(EK_r, CT_i)  |
   |   master = HKDF-SHA384(ss_ecdh || ss_pq_i || ss_pq_r,  |
   |                    info="BTS-PQ-P2P/v1" || sorted(EK_i, EK_r))  |
```

**Canonical ordering:** EK_i and EK_r sorted by public key bytes before HKDF. Single-direction KEM gives different keys to each peer — a defect in base spec corrected by A3.

### 4.2 Negotiation and Downgrade Protection

- Message IDs 5000-5099 reserved for PQ extensions (unknown IDs ignored by legacy nodes)
- Transcript signed by ML-DSA-87 node identity keys
- `pq_required` config: if true, legacy peer connection refused with `pq_format_mismatch`
- If false, legacy peer stays connected (graceful upgrade)

---

## 5. Memo Encryption: Fail-Closed Hybrid AEAD

### 5.1 Post-Fork Format (Gated Field `pq_ciphertext`)

```
version(1) || sender_ek(1568) || recipient_ct(1568) || nonce(12) || ciphertext+tag(payload)
```

- Sender EK included only if not already published in registry
- Shared secret = HKDF-SHA384(ss_ecdh || ss_pq, info=context_binding_both_keys_and_ciphertexts)
- **Fail closed:** If PQ encryption throws, operation fails — NO fallback to classical

### 5.2 Sender-Read Asymmetry

ML-KEM is not commutative. Sender **cannot** re-decrypt from chain. Wallet must:
- Encapsulate to sender as well, OR
- Keep local plaintext copy
- **Plaintext never written on chain**

### 5.3 PQ1 Interim Format (No-Fork, Ships Early)

```
memo.message = "PQ1" || versioned_pq_payload  // inside existing byte field
```

- Registry: `custom_operation` entries signed by account's active key
- Legacy wallets see opaque binary; upgraded wallets detect `PQ1` magic and decrypt
- Trust model: registry authenticity rests on pre-Q-day secp256k1 signatures (documented limitation)
- Mitigations: fingerprint display, witness-quorum countersigning, re-attestation at fork

---

## 6. Consensus Verification: Dual-Implementation Mandate

### 6.1 Two Independent Verifiers Required

```cpp
// pq_verifier.hpp
struct verification_result {
    bool primary_ok;
    bool secondary_ok;
    bool agree() const { return primary_ok == secondary_ok && primary_ok; }
};

verification_result verify_mldsa87(const pq_public_key_type& pk,
                                    const std::vector<char>& msg,
                                    const pq_signature_type& sig) {
    bool primary = mldsa87_verify_primary(pk, msg, sig);      // vendored C impl
    bool secondary = mldsa87_verify_secondary(pk, msg, sig);  // OpenSSL 3.5 / AWS-LC
    
    if (primary != secondary) {
        fc::pq::verifier_disagreement_count.increment();
        elog("PQ VERIFIER DISAGREEMENT: pk=${pk}, msg=${msg}", ("pk", pk.key_id())("msg", fc::sha256::hash(msg)));
    }
    return {primary, secondary};
}
```

- Primary: vendored pinned C implementation
- Secondary: OpenSSL 3.5 or AWS-LC, statically linked, pinned version
- **Two builds of same codebase do NOT satisfy requirement**
- Disagreement counter exported via RPC, logged at error level, appears in node health

### 6.2 Cheap Rejection Before Expensive Verification

```cpp
bool check_authority(const authority& auth, const signed_transaction& tx) {
    // 1. Count cap
    if (tx.pq_signatures.size() > auth.pq_key_auths.size()) return false;
    
    // 2. Byte budget (chain parameter)
    size_t total_sig_bytes = sum(sig.sig.size() for sig in tx.pq_signatures);
    if (total_sig_bytes > chain_params.max_pq_signature_bytes_per_block) return false;
    
    // 3. Exact length per tag
    for (sig : tx.pq_signatures) {
        if (!expected_size_for_tag(sig.tag, sig.sig.size())) return false;
    }
    
    // 4. Duplicate key_ref check
    if (has_duplicate_key_refs(tx.pq_signatures)) return false;
    
    // 5. ONLY NOW: expensive cryptographic verification
    for (sig : tx.pq_signatures) {
        // NOTE: find_by_key_ref is illustrative—core implements PQ key lookup
        // via the pq_signature_store, not via authority.find_by_key_ref.
        auto pk = auth.pq_key_auths.find_by_key_ref(sig.key_ref);
        if (!pk || !verify_mldsa87(pk, tx.digest(), sig).agree()) return false;
    }
    return true;
}
```

---

## 7. State Anchor: Canonical Hash for PQ Checkpoints

### 7.1 What Gets Hashed

`state_hash` computed over exact object set at defined snapshot point:

```
Protocol space (1.x.x):    all consensus objects
Implementation space (2.x.x): implementation-specific objects
EXCLUDED (with reasons):
  - 1.11.x operation_history
  - 2.7.x transaction_history
  - 2.9.x account_history
  - All node-local configuration-dependent objects
```

### 7.2 Two Independent Serializers

- C++ implementation in `state_hash_tests.cpp`
- Python reference in `tooling/state_hash_reference.py`
- **Must agree byte-for-byte in CI**

### 7.3 History Root and Checkpoints

- `v1_history_root` = hash of pre-fork blocks
- First post-quantum block (≥10 min after activation) emits both values signed by witness PQ keys
- Hard-coded checkpoints shipped in release, updated by governance
- New node sync: snapshot + anchor → same head as full replay

---

## 8. Activation: Two-Phase with Latched Parameter

### 8.1 Compile-Time Floor

```cpp
// config.hpp
#ifndef HARDFORK_BTS_PQ_1_TIME
#define HARDFORK_BTS_PQ_1_TIME  (uint32_t)1767225600  // Example: Jan 1, 2026
#endif
```

Devnets can override without editing file: `-DHARDFORK_BTS_PQ_1_TIME=0`

### 8.2 On-Chain Latch

```cpp
// chain_parameters.extensions
optional<bool> pq_serialization_active;  // default: unset

// Committee proposal to activate:
proposal_create_operation{
    // ...
    extensions: { pq_serialization_active: true }
}

// Latch enforcement:
void evaluate(const committee_proposal_update_operation& op) {
    if (op.new_params.pq_serialization_active == false && 
        current_params.pq_serialization_active == true) {
        FC_THROW_EXCEPTION(pq_serialization_latch, "Cannot clear latched format");
    }
}
```

**Once true, can never be false.** Reverting format = new hardfork.

### 8.3 Activation Window Test

```
Block at hardfork_time but parameter unset → MUST serve legacy bytes
Block at hardfork_time with parameter=true → MUST serve current format
```

---

## 9. Governance Invariants: Consensus-Enforced Floors

These **cannot be lowered by parameter vote**:

1. **`disabled_pq_schemes`** cannot disable last approved PQ family for value-bearing authorities
2. **Post-sunset T**: No vote may re-enable ECDSA-only authorities
3. **Protected profiles**: Owner-change delay and recovery contest window immutable
4. **Scheme disable**: Must not strand funds — forced migration path required, not freeze
5. **Invariant test suite**: Attempts each forbidden change, asserts rejection under unanimous witness vote

---

## 10. Wallet V2: Argon2id Tiers and Key Derivation

### 10.1 File Format

```
header: "BTS-WALLET-V2" || version(1) || salt(32) || argon2id_params || encrypted_payload
```

- AES-256-GCM encryption
- Argon2id KDF with tiered parameters
- Legacy import path supported

### 10.2 Tiered Parameters

| Tier | Memory | Time | Parallelism | Entropy Floor |
|------|--------|------|-------------|---------------|
| Browser/Low | 64 MiB | 3 | 1 | 12 chars (unchanged) |
| High/Protected | 256 MiB | 3 | 1 | **80 bits enforced at creation** |

### 10.3 Account-Bound Salts

```
light_salt  = "BTS-PQ-LIGHT/v1/" || account_id
high_salt   = "BTS-PQ-HIGH/v1/" || account_id
```

Same password → different seeds across accounts. Cross-repo golden vectors cover both tiers.

### 10.4 Independent Entropy Option

- Brainkey derivation remains default (users keep existing backup phrase)
- Independent entropy path available for high-value accounts
- **Documented residual risk:** One seed compromise loses both families; hybrid legs not independent against seed compromise

---

## 11. Deprecations: Confidential Ops, HTLC, Balance Claim

### 11.1 Confidential Transactions (BSIP-141)

- Hard-fork disable: new `blind_transfer`, `transfer_to_blind`, `transfer_from_blind` rejected
- 12+ month exit window with on-chain notice and wallet messaging
- `secp256k1-zkp` frozen for historical replay only
- Unblind path: `unblind_to_pq_account_operation` (tag 78) with explicit `address_auths` handling

### 11.2 HTLC Hash Set (BSIP-143)

- New HTLCs: only `sha256` and `sha384` allowed
- `sha1`, `ripemd160`, `hash160` rejected (2^80 preimage under Grover < 128-bit floor)
- Existing weak-hash HTLCs expire/migrate by own timeouts

### 11.3 Balance Claim Sunset

- Governance-chosen date, ≥24 months notice
- Unclaimed genesis balances = permanently quantum-forgeable fund pool

---

## 12. Release Signing and Supply Chain

### 12.1 Dual Signing

- LMS SHA-256/192 (SP 800-208, HSM-backed, one-time counter) + ML-DSA-87
- Expired GPG keys rotated out, transition doc published
- Gitian reproducible builds extended for PQ signatures

### 12.2 SBOM + CBOM

- CycloneDX CBOM per repo enumerating cryptographic components
- npm provenance attestations, PyPI trusted publishing
- Vendor PQC readiness assessed against ASD/CISA/NSA questions

### 12.3 FIPS Posture

- FIPS builds: AWS-LC (FIPS 3.1 CMVP validated with ML-KEM, 4.x adds ML-DSA)
- Default builds: OpenSSL 3.5 native PQC, FIPS provider status tracked
- liboqs behind CMake flag for agility/testing only

---

## 13. Client Library Contracts (For UI Rebuild)

### 13.1 Required SDK Surfaces

```typescript
// bitshares-js / python-bitshares
interface PQClient {
  // Authority status
  getProtectionStatus(): {
    authority_class: 'classical-only' | 'mixed' | 'pq-only' | 'and-hybrid';
    deadline: Timestamp;
    is_protected: boolean;
  };
  
  getSchemeStatus(): {
    enabled_schemes: string[];
    disabled_schemes: string[];
    emergency_sunset: boolean;
  };
  
  getAnchorStatus(): {
    anchor_state: 'synced' | 'syncing' | 'unavailable';
    history_root: string;
    sync_source: string;
  };
  
  // PQ-aware discovery (NEW methods, no arity changes to existing)
  getRequiredSignaturesPQ(tx, available_keys): KeyRef[];
  getPotentialSignaturesPQ(tx): KeyRef[];
  verifyAccountAuthority(account, sigs): boolean;
  
  // Governance path end-to-end
  buildCommitteeParameterChange(params): Transaction;
  signAndBroadcast(tx): TxId;
  
  // Wallet V2
  createWalletV2(password): Wallet;
  importKeyV2(wif): KeyPair;
  derivePQKeysFromBrainkey(brainkey, account_index): PQKeySet;
}
```

### 13.2 Serialization Contracts

- Fee schedules and `proposal_create` serialized correctly under chain's format
- `broadcast_transaction_with_callback` registers under ID the chain will compute
- Weight accumulator uses 64-bit sum (no wrap at 65535)
- PQ1 memo import reports own key correctly

---

## 14. Testing and Evidence Requirements

### 14.1 Per-Commit Evidence Block (Mandatory)

```
<type>(<scope>): <summary>

Task: <task_id>
Command: <exact command run>
Exit: 0
Cases: <N>
Output (last 3 lines):
<verbatim test output>
```

### 14.2 Key Acceptance Gates (Appendix A)

| Gate | Test | Must Pass |
|------|------|-----------|
| AX-R0 | ECDH constant-time, 8 fixed vectors | ✓ |
| AX-R1 | Submodule pins reachable from upstream | ✓ |
| AX-R2 | PQ codecs round-trip, fuzz clean (1M iter) | ⚠️ fuzz target deferred (R8-AD-21) |
| AX-R3 | Legacy bytes unchanged with PQ data present | ✓ |
| AX-R4 | Pre-activation block serves legacy bytes | ✓ |
| AX-R5 | Activation window serves legacy before latch | ✓ |
| AX-R6 | Latch cannot be cleared; format fingerprint | ✓ |
| AX-R7 | Dual verifier agreement + fault injection | ⚠️ AWS-LC/liboqs stubs only; OpenSSL primary verified (AD-03 open) |
| AX-R8 | PQ-only transfers; hybrid rejection; cheap reject | ⚠️ implemented; runtime verification pending (RF-20261214-001/004) |
| AX-R9 | PQ witness signing; migration metric | ⚠️ signing verified; get_pq_migration_stats deferred post-G1 (AD-19) |
| AX-R10 | State hash: two serializers agree; snapshot+anchor=full replay | ⚠️ deferred to Fork 2 (R7-AD-12) |
| AX-R11 | PQ memo fail-closed; P2P bidirectional; legacy peer | ⚠️ memo tests resolved via rebuild; re-verification pending (RF-20261214-001) |
| AX-R12 | Address authority refusal/migration | ✓ |
| AX-R13 | API arity preserved; fee quoted = fee charged | ⚠️ arity check fails with 7 mismatches (AD-9-062); export_pq_memo_key and import_pq_memo_key missing in all repos |
| AX-R14 | Governance invariants enforced | ⚠️ enforced; runtime aborts resolved via rebuild (RF-20261214-002) |
| AX-R23 | Recorded mainnet replay (real block log) | ❌ no recorded mainnet block log; replay unexecuted (R8-AD-31 open) |

### 14.3 Nightly Assurance (AX-R19)

- ASan + UBSan builds
- PQ KAT suite (NIST ACVP vectors)
- Timing test (dudect/ctgrind, manual label)
- Citation check
- **Must be green for 7 consecutive days**

---

## 15. Common Pitfalls (Cheat Sheet)

| Symptom | File:Line | Fix |
|---------|-----------|-----|
| Legacy key grew by 1 byte | `types.hpp:374` | Remove `FC_REFLECT(public_key_type, (_variant))`; restore upstream |
| `pack` not found for `pq_gated` | `raw.hpp:end` | Move `#include <fc/io/pq_format.hpp>` AFTER `}} // fc::raw` |
| Operation tag shifted | `operations.hpp:98-128` | Delete inserted tag 42; append new ops at 78, 79 |
| `reference to 'optional' ambiguous` | `wallet.hpp` | Qualify as `fc::optional<...>` |
| `unsupported_pq_algorithm` | — | Reserved tag hit (1=ML-DSA-65); reject, don't implement |
| `pq_signature_size_mismatch` | — | Check exact length before verify |
| `pq_format_mismatch` | — | Don't downgrade; close connection |
| `pq_serialization_latch` | — | Reject vote; latch is one-way |

---

## 16. Build and Run Commands

```bash
# Build
cd repos/bitshares-core
mkdir -p _build && cd _build
cmake -DFC_PQ_IMPL=openssl -DCMAKE_BUILD_TYPE=RelWithDebInfo ..
make -j4

# Run wire compatibility tests
./tests/chain_test --run_test=*legacy_bytes_unchanged*
./tests/chain_test --run_test=operation_tags_are_append_only

# Run PQ verification tests
./tests/chain_test --run_test=pq_authority_*
./tests/chain_test --run_test=pq_witness_*

# Run format serving tests
./tests/chain_test --run_test=pre_activation_block_serves_legacy_bytes
./tests/chain_test --run_test=activation_window_block_serves_legacy_before_latch

# Run activation tests
./tests/chain_test --run_test=committee_cannot_clear_the_latch
./tests/chain_test --run_test=mismatched_fingerprint_is_explicit

# Run memo/P2P tests
./tests/chain_test --run_test=pq_memo_*
./tests/chain_test --run_test=p2p_pq_*

# Run state hash test
./tests/chain_test --run_test=two_serializers_agree_on_mainnet_snapshot

# Run recorded mainnet replay
python3 ../../tooling/replay_mainnet_log.py --log <path> --expect-head <id>

# JS client fidelity
cd ../../repos/bitshares-js && npm test -- --grep pq

# Python client fidelity
cd ../../repos/python-bitshares && python3 -m pytest tests/test_pq_fidelity.py -q

# BSIP package check
python3 ../../tooling/check_bsip_package.py --check
```

---

## 17. Specification Precedence (Binding)

When documents conflict, higher rank wins:

| Rank | Document | Role |
|------|----------|------|
| 1 | External Standards (FIPS 203/204/205, SP 800-56C/208/227, CNSA 2.0, IR 8547) | Binding. Conflict → deviation note in branch README. |
| 2 | Base Spec BTS-PQ-1 Rev 1.0 | Program policy, algorithm selection, economics, governance. |
| 3 | A3 Repair Spec Rev 1.2 | Merged normative repair. Adjudicates A1 vs A2. |
| 4 | Implementation Plan | Ordered task execution. Subordinate to A3 spec. |
| 5 | A2 (PR #2869) | Later guidance. Wins over A1 where they differ. |
| 6 | A1 (pi314x) | Mechanism source. Adopted where A2 silent. |

**Key principle:** Standard wins on conflict. When this spec and an external standard conflict, the standard wins; file a deviation note in the branch README.

---

## Appendix: Canonical Reference Tables

### Type Sizes (F.2)

| Object | Bytes |
|--------|-------|
| secp256k1 public key | 33 |
| secp256k1 compact signature | 65 |
| ML-DSA-87 public key | 2592 |
| ML-DSA-87 signature | 4627 |
| ML-KEM-1024 encapsulation key | 1568 |
| ML-KEM-1024 ciphertext | 1568 |
| ML-KEM-1024 shared secret | 32 |
| Hybrid signature | 4692 ([65][4627]) |
| PQ key id | 32 |

### Tags (F.3)

| Tag | Algorithm | Status |
|-----|-----------|--------|
| 0 | ML-DSA-87 | Implemented |
| 1 | ML-DSA-65 | Reserved, reject |
| 2 | SLH-DSA | Escape hatch |
| 3 | Commitment / Hybrid | Implemented |

Operation tags 0-77 frozen. New: 78=`unblind_to_pq_account`, 79=`account_migrate_pq`.

### Domain Separation Strings (F.4)

| Purpose | String |
|---------|--------|
| Hybrid sig digest | `BTS-PQ-HYBRID/v1` |
| Block PQ sig digest | `BTS-PQ-BLOCK/v1` |
| P2P key schedule | `BTS-PQ-P2P/v1` |
| Light Argon2id salt | `BTS-PQ-LIGHT/v1/` |
| High Argon2id salt | `BTS-PQ-HIGH/v1/` |
| PQ key base58 prefix | `BTSMLD`, `BTSMLD65`, `BTSLHS`, `BTSCOM` |
| KEM key base58 prefix | `BTSKEM` |

---

*This whitepaper is derived from BitShares PQC Build Specification Version 2.0. For the complete normative specification including all adjudications, defects, acceptance tests, and merge order, see the full specification document.*