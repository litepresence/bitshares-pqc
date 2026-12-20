# BTS-PQ-1 API Documentation — Post-Quantum Methods

This document describes the PQ API methods that client libraries (bitshares-js,
python-bitshares) and the core wallet API expose for post-quantum key,
signature, memo, and registry operations.

## PQ-aware discovery methods

### `get_pq_status()`

Returns the current PQ activation and configuration status.

**Implementing repos:** Core (C++ database_api), JS (ChainStore), Python (database_api)

**Returns:**
```json
{
  "activation": <chain_time>,        // HARDFORK_BTS_PQ_1_TIME
  "latch": <bool>,                  // pq_serialization_active latch
  "deadline": <chain_time | 0>,     // pq_authority_deadline (0 = disabled)
  "witness_deadline": <chain_time | 0>,  // pq_witness_deadline (0 = disabled)
  "schemes": <uint32_t>             // disabled_pq_schemes bitmask
}
```

### `get_protection_status()`

Returns the Protected Account Profile status for an account.

**Implementing repos:** JS (ChainStore), Python (database_api)

**Parameters:** `account_id_or_name`

**Returns:**
```json
{
  "active": <bool>,                 // pq_protected_profile_active chain parameter
  "profile": {                      // account's protected_profile, if set
    "owner_change_delay_sec": <uint32>,
    "recovery_contest_period_sec": <uint32>,
    "guardians": [<account_id>, ...],
    "vault_mode": <bool>,
    "light_profile": <bool>
  } | null
}
```

### `get_scheme_status()`

Returns the enabled/disabled status of each PQ scheme.

**Implementing repos:** Python (database_api)

**Returns:**
```json
{
  "mldsa87": <bool>,
  "mldsa65": <bool>,      // reserved, not implemented
  "slhdsa": <bool>,
  "sha256_commitment": <bool>,
  "disabled_bitmask": <uint32_t>
}
```

### `get_anchor_status()`

Returns the canonical state hash anchor status.

**Implementing repos:** JS (ChainStore), Python (database_api)

**Returns:**
```json
{
  "active": <bool>,               // state anchor enabled after activation
  "latest_anchor": <hex | null>,  // most recent state_anchor value
  "anchor_block": <uint32 | null> // block number of latest anchor
}
```

## PQ key and signature methods

### `get_required_signatures_pq(...)`

PQ-aware variant of `get_required_signatures`. Accepts PQ public keys and
returns the set of signatures (classical and/or PQ) required to satisfy an
authority.

**Implementing repos:** Core (database_api — planned, not yet released), JS (TransactionBuilder — local split only), Python (planned)

### `get_potential_signatures_pq(...)`

PQ-aware variant of `get_potential_signatures`. Returns the set of public keys
(classical and PQ) that could potentially sign a transaction.

**Implementing repos:** Core (database_api — planned, not yet released), JS (TransactionBuilder — calls existing RPC), Python (planned)

### `verify_account_authority(account, authority, signatures, ...)`

Verifies that the given signatures satisfy the account's authority, accepting
both classical secp256k1 signatures and PQ signatures (ML-DSA-87, hybrid).

**Implementing repos:** Core (transaction.cpp consensus), JS (partial — TransactionBuilder), Python (partial — authority.py)

## PQ memo methods

### `encode_pq_memo(from_key, to_key, message)`

Encrypts a memo using ML-KEM-1024 + AES-256-GCM (PQ memo envelope).

**Implementing repos:** Core (pq_memo.cpp), JS (pq_memo.js), Python (memo.py)

**Returns:** PQ memo envelope (version, recipient_key_id, sender_key_id,
KEM ciphertext, nonce, AEAD ciphertext)

### `decode_pq_memo(from_key, to_key, envelope)`

Decrypts a PQ memo envelope. Fail-closed: decryption errors raise an
exception, never fall back to classical memo.

**Implementing repos:** Core (pq_memo.cpp), JS (pq_memo.js), Python (memo.py)

## PQ registry methods

### `get_pq_registry(account)`

Returns the PQ key registry entry for an account (PQ memo key, fingerprint,
witness quorum counter-signature).

**Implementing repos:** Core (database_api — `get_registry_entry`), Python (registry_client — client wrapper), JS (registry-client.js — client wrapper)

### `publish_pq_registry(account, pq_memo_key, ...)`

Publishes or updates a PQ registry entry for an account. Requires account
authority.

**Implementing repos:** Core (database_api — planned), Python (registry_client — client builder), JS (registry-client.js — client builder)

## PQ memo key import

### `import_pq_memo_key(account, pq_public_key)`

Imports an account's own PQ memo key into the wallet, reporting it as the
account's own (matching classical `import_key` behavior).

**Implementing repos:** Core (wallet — `import_key`), JS (WalletV2 — `importKey`), Python (objects.py — `Permission`)

### `export_pq_memo_key(account)`

Exports an account's PQ memo key from the wallet.

**Implementing repos:** Core (wallet), JS (WalletV2), Python (objects.py)

## Weight accumulator

The wallet weight accumulator uses a 64-bit sum. Authority weights above
65535 must not wrap. PQ key weights are summed independently of classical
key weights per authority classification rules.

**Implementing repos:** Core (transaction.cpp), JS (pq-authority.js), Python (authority.py)

## Backward compatibility

- All PQ API methods are new; no existing RPC method changes arity.
- New capability uses new names (following `create_witness_pq`,
  `update_witness_pq` convention).
- Legacy clients that don't call PQ methods are unaffected.

## Implementation status by repo

| Method | Core (C++) | JS (bitshares-js) | Python (python-bitshares) |
|--------|-----------|-------------------|--------------------------|
| get_pq_status | database_api | ChainStore | database_api |
| get_protection_status | — | ChainStore | database_api |
| get_scheme_status | — | — | database_api |
| get_anchor_status | — | ChainStore | database_api |
| get_required_signatures_pq | planned | local split | planned |
| get_potential_signatures_pq | planned | existing RPC | planned |
| verify_account_authority | consensus | partial | partial |
| encode_pq_memo | pq_memo.cpp | pq_memo.js | memo.py |
| decode_pq_memo | pq_memo.cpp | pq_memo.js | memo.py |
| get_pq_registry | get_registry_entry | registry-client.js | registry_client.py |
| publish_pq_registry | planned | registry-client.js | registry_client.py |
| import_pq_memo_key | wallet | WalletV2 | objects.py |
| export_pq_memo_key | wallet | WalletV2 | objects.py |

