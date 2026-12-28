# BSIP-138: PQ Key Derivation from Brainkeys

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Informational  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.3, Appendix D

## Abstract

This BSIP specifies deterministic post-quantum key derivation from the existing 16-word brainkey via HKDF-SHA-384 (PQ seeds) plus tiered Argon2id (wallet KEK). Users keep their existing backup phrase — wallets derive PQ keys, not re-back-up. Wallet encryption keys use tiered Argon2id with an 80-bit entropy floor for high-value accounts. This is the single most important UX decision in the BTS-PQ-1 migration.

## Motivation

Most migration campaigns fail because users lose keys during migration. By deriving PQ keys from the existing brainkey, any user who can restore their wallet today can migrate tomorrow without creating a new backup. FIPS 204 key generation is deterministic from a 32-byte seed; FIPS 203 from a 64-byte seed — both can be derived from the brainkey via HKDF-SHA-384. Wallet encryption is hardened with tiered Argon2id (64 MiB light / 256 MiB high) and an 80-bit entropy floor for high-value accounts.

## Rationale

The brainkey-derived PQ key design was chosen over alternatives because:

1. **No new backup phrase:** Users keep their existing 16-word brainkey. Deriving PQ keys deterministically from it means no new backup is required — the single biggest migration barrier is eliminated.
2. **HKDF-SHA-384 is CNSA 2.0 aligned:** Provides 192-bit security, appropriate for CNSA 2.0 post-quantum migration.
3. **Role separation:** Deriving separate seeds for owner, active, and memo roles prevents cross-role key reuse. A compromised memo key cannot be used for owner or active operations.
4. **Chain binding:** Using chain_id as salt prevents cross-chain key reuse. Keys derived on BitShares mainnet cannot be used on a testnet or fork.
5. **Deterministic:** Same inputs always produce identical keys, enabling offline key generation and cross-repo verification.
6. **No extra_entropy by default:** The independent entropy path exists for high-value accounts but is optional. This balances usability (no new entropy to manage) with security (independent entropy available when needed).
7. **Single-seed risk:** A single brainkey derives both classical secp256k1 keys and PQ keys (ML-DSA-87, ML-KEM-1024). If the brainkey is compromised, all key material across all algorithms is compromised. Users with high-value accounts should use the independent-entropy path (extra_entropy mixed via HKDF) to add unrecoverable entropy that is not derivable from the brainkey alone.

## Tiered Argon2id Wallet KEK

Wallet encryption keys are derived from the user passphrase via tiered Argon2id:

| Tier | Memory | Time | Parallelism | Output | Entropy floor | Use |
|------|--------|------|-------------|--------|---------------|-----|
| Light | 64 MiB | 3 | 1 | 32 bytes | 0 bits | Low-value accounts |
| High | 256 MiB | 3 | 1 | 32 bytes | 80 bits | High-value accounts |

The salt is account-bound: `SHA-384("BTS-PQ-<TIER>/v1/" || account)` for the prefix, then the literal string `BTS-PQ-<TIER>/v1/<account>` is used as the Argon2id salt directly (matching core's `fc::argon2_salt_prefix(tier) + account`).

The Argon2id output is further processed through HKDF-SHA-384 (info=`BTS-PQ-WALLET-KEK/v1`) to produce the 32-byte AES-256-GCM KEK.

## Independent Entropy Path

For high-value accounts, an `extra_entropy` parameter (32 bytes from CSPRNG) can be supplied at brainkey derivation. It is mixed into the HKDF info as `role_info || b"extra" || extra_entropy`, making the derived PQ keys not reproducible from the brainkey alone. This mitigates single-seed risk: even if the brainkey is compromised, an attacker cannot derive the PQ keys without the extra entropy.

## Specification

### Normative Pseudocode (all repos implement identically)

```
# EVID-4 / AX-R16: brainkeys are Unicode NFC-normalized, then UTF-8 encoded.
# NFC and NFD forms of the same phrase derive identical seeds.
brainkey_bytes = UTF8(NFC(brainkey))

role_info = 'BTS-PQ-v1' || varuint(account_index) || role
# role: 'owner' | 'active' | 'memo'

# Per-algorithm labels provide domain separation (R9-005).
mldsa_info = role_info || "mldsa"
mlkem_info = role_info || "mlkem"

# With independent entropy (optional):
role_info_with_entropy = role_info || b"extra" || extra_entropy
mldsa_info_with_entropy = role_info_with_entropy || "mldsa"
mlkem_info_with_entropy = role_info_with_entropy || "mlkem"

# [ML-DSA-87] seed derivation
mldsa87_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=mldsa_info, L=32)
mldsa87_sk, mldsa87_pk = ML-DSA-87.KeyGen(seed=mldsa87_seed)  # deterministic (FIPS 204)

# [ML-KEM-1024] seed derivation
mlkem1024_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=mlkem_info, L=64)
mlkem1024_ek, mlkem1024_dk = ML-KEM-1024.KeyGen(seed=mlkem1024_seed)  # dk only for memo keys

# With independent entropy (optional), replace info with the *_with_entropy form:
mldsa87_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=mldsa_info_with_entropy, L=32)
mlkem1024_seed = HKDF-SHA384(ikm=brainkey_bytes, salt=chain_id, info=mlkem_info_with_entropy, L=64)
```

### Wallet KEK (Argon2id)
```
salt_prefix = SHA-384("BTS-PQ-<TIER>/v1/" || account)[:48]  # domain prefix
salt = "BTS-PQ-<TIER>/v1/" || account  # literal string as Argon2id salt
argon2_output = Argon2id(pass=passphrase, salt=salt, t=3, p=1, m=<tier_memory>, L=32)
kek = HKDF-SHA384(ikm=argon2_output, salt="", info="BTS-PQ-WALLET-KEK/v1", L=32)
```

### Parameters

| Parameter | Value | Purpose |
|-----------|-------|---------|
| [ML-DSA-87] PQ KDF | HKDF-SHA-384 | Key derivation function for ML-DSA-87 PQ seeds |
| [ML-KEM-1024] PQ KDF | HKDF-SHA-384 | Key derivation function for ML-KEM-1024 PQ seeds |
| PQ Salt | chain_id | Binds keys to specific BitShares chain |
| Wallet Salt | `BTS-PQ-<TIER>/v1/<account>` | Account-bound, domain-separated salt |
| Info prefix | `BTS-PQ-v1` | Domain separation for PQ seeds |
| Wallet KEK info | `BTS-PQ-WALLET-KEK/v1` | Domain separation for wallet KEK |
| account_index | varuint | Multiple accounts per brainkey |
| Role | `owner` \| `active` \| `memo` | Role separation |
| [ML-DSA-87] seed length | L=32 | FIPS 204 requirement |
| [ML-KEM-1024] seed length | L=64 | FIPS 203 requirement |
| Brainkey Unicode normalization | NFC before UTF-8 encoding | EVID-4 / AX-R16 cross-device recovery |
| [ML-DSA-87] HKDF info suffix | `"mldsa"` | Per-algorithm domain separation |
| [ML-KEM-1024] HKDF info suffix | `"mlkem"` | Per-algorithm domain separation |
| Argon2id light memory | 64 MiB (65536 KiB) | Light tier |
| Argon2id high memory | 256 MiB (262144 KiB) | High tier |
| Argon2id time cost | 3 | Iterations |
| Argon2id parallelism | 1 | Parallelism |
| Light tier entropy floor | 0 bits | Low-value accounts |
| High tier entropy floor | 80 bits | High-value accounts |

### Key Properties

1. **Deterministic:** Same brainkey + chain_id + account_index + role always yields identical keys
2. **Role-separated:** owner, active, and memo derive distinct keys — no role shares a seed
3. **Chain-bound:** chain_id as salt prevents cross-chain key reuse
4. **No re-backup:** Users keep existing 16-word brainkey — no new backup phrase required
5. **Cross-repo identical:** Core C++, bitshares-js, python-bitshares produce identical derived keys from identical inputs (verified by x/interop-matrix CI job)
6. **Entropy floor:** High-tier wallets require 80-bit passphrase entropy; light tier requires 12-char minimum
7. **Independent entropy:** extra_entropy makes PQ keys non-derivable from brainkey alone
8. **Unicode-normalized:** Brainkeys are NFC-normalized before UTF-8 encoding, so NFC and NFD forms of the same phrase derive identical keys on every device

## Acceptance Criteria

- `derive_pq_keys_from_brainkey(brainkey, chain_id, account_index, role)` produces identical ML-DSA-87 (32-byte seed) and ML-KEM-1024 (64-byte seed) outputs across C++ core, bitshares-js, python-bitshares from identical inputs.
- Same brainkey + chain_id + account_index + role always yields identical PQ keys (deterministic derivation).
- Different roles (owner, active, memo) derive different keys from the same brainkey.
- Same brainkey + chain_id + account_index but different role produces different keys.
- Chain separation: same brainkey on different chains (different chain_id) derives different keys.
- Unicode normalization: NFC and NFD forms of an equivalent brainkey derive identical seeds in C++, JS, and Python.
- Brainkey with 16 words and account_index=0, role=owner produces the published golden vectors in build/fixtures/.
- `extra_entropy` parameter, when supplied, changes the derived keys (independent entropy path).
- All four repos pass cross-repo KDF vector verification via the x/interop-matrix CI job.
- Wallet KEK: Argon2id light tier uses 64 MiB memory, high tier uses 256 MiB memory.
- Wallet KEK: Salt is `BTS-PQ-<TIER>/v1/<account>` (literal string, matching core).
- Wallet KEK: High tier enforces 80-bit entropy floor; creation rejects passphrases below floor.
- Wallet KEK: KEK = HKDF-SHA384(Argon2id output, "", "BTS-PQ-WALLET-KEK/v1", 32).
- Cross-language KDF vectors in docs/working/fixtures/kdf/argon2id_vectors.json reproduce identically in C++/JS/Python.

## Backward Compatibility

- Users keep their existing 16-word brainkey — no migration of backup phrase needed
- Legacy secp256k1 keys derived from the same brainkey continue to work during transition
- PQ keys are derived in addition to, not replacing, legacy keys until migration
- Wallet v1 format continues to work; wallet v2 uses tiered Argon2id + AES-256-GCM

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

- Core PQ key derivation: `repos/bitshares-core/libraries/fc/src/crypto/hybrid.cpp` (`derive_pq_keys_from_brainkey`, `extra_entropy` parameter)
- JS PQ key derivation: `repos/bitshares-js/lib/ecc/src/brainkey_pq.js` (`derivePqSeeds`, `extra_entropy`)
- Python PQ key derivation: `repos/python-bitshares/bitsharesbase/pq/brainkey.py` (`derive_pq_seeds`, `entropy_floor_bits` default 80)
- Core Argon2id: `repos/bitshares-core/libraries/fc/src/crypto/argon2id.cpp` (`argon2id_derive`, tiered memory floors)
- JS Argon2id: `repos/bitshares-js/lib/ecc/src/argon2id.js` (`deriveWalletKey`, `newSalt`, `Argon2idParams`)
- Python Argon2id: `repos/python-bitshares/bitsharesbase/pq/kdf.py` (`new_salt`, `Argon2idParams`, `for_tier`)
- Wallet v2: `repos/bitshares-js/lib/wallet/WalletV2.js`, `repos/python-bitshares/bitsharesbase/pq/wallet.py`
- KDF vectors: `docs/working/fixtures/kdf/argon2id_vectors.json`

### Wire format

N/A — key derivation is off-chain; no wire format impact.

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

- Core: `tests/tests/pq_brainkey_tests.cpp` — brainkey derivation cross-language vectors
- Core: `tests/tests/pq_kdf_tests.cpp` — Argon2id tier tests (light 64 MiB, high 256 MiB)
- JS: `test/ecc/PQBrainkey.js` — PQ brainkey derivation tests
- JS: `test/ecc/PQKDFVectors.js` — Argon2id KDF vector reproduction tests
- JS: `test/wallet/WalletV2.js` — wallet v2 Argon2id/AES-GCM tests
- Python: `tests/test_pq.py` — brainkey derivation, KDF vector tests
- Python: `tests/test_pq.py` — wallet v2 entropy floor, tier tests
