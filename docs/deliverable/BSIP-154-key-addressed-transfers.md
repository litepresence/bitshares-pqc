# BSIP-154: Key-Addressed Transfers (BTS-KA-1 / Fork 3)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Consensus  
**Created:** 2026-12-29  
**Spec Section:** 7.4 (Fork 3 Key-Addressed Transfers), Appendix K

## Abstract

This BSIP defines three new operations (tags 81–83) that enable key-addressed transfers on the BitShares blockchain: `key_transfer` pays an asset to a post-quantum key hash without creating an account; `key_claim` sweeps key balances into an existing account using PQ signature authority; `key_account_create` atomically purchases a name attribute bound to a PQ key. A new `key_balance_object` (protocol object 1.23.x) holds liquid balances at PQ key hashes with merge-on-credit semantics. All operations are gated behind the Fork 3 `pq_key_addressing_active` one-way governance latch.

## Motivation

BitShares accounts today require a classical account_id for every balance. Users who hold only post-quantum keys cannot receive funds without first registering an account. Key-addressed transfers decouple balance holding from account ownership: anyone can send funds to a PQ key hash, and the holder sweeps them later using PQ signature authority. This enables:

- **PQ-native users** to hold funds without creating a classical account
- **Cross-chain deposits** to be sent to a PQ key hash without knowing the recipient's BitShares account
- **Gradual migration** where users can claim PQ balances into new accounts when ready
- **Fee-paying delegation** where a registrar pays the name fee on behalf of a PQ key holder

## Rationale

### Key balance object (key_balance_object, 1.23.x)

A `key_balance_object` holds a liquid balance of one asset at a PQ key hash. It is created lazily on first `key_transfer` to a `(key_hash, asset_id)` pair and follows merge-on-credit semantics: at most one object exists per `(owner_hash, asset_id)` pair. Credits to an existing pair modify the object in place; no second object is ever created.

The composite index `by_owner` orders by `(owner_hash, asset_id)`, enabling efficient lookup of all balances for a given PQ key hash.

### key_transfer (op 81)

Sender pays an amount of an asset to a 20-byte PQ key hash. The sender must be an existing account (classical authority). No account is created for the recipient. The chain lazily creates or credits exactly one `key_balance_object` per `(key_hash, asset_id)` pair.

The raw PQ public key is NOT published on this operation — only its hash rides the wire. An optional memo uses classical fields set to zero (33 bytes each); the PQ payload travels in `pq_ciphertext` (BSIP-139).

### key_claim (op 82)

The holder of the PQ private key sweeps one or more key balances into an existing account of their choice. Authorization is the PQ signature itself: the operation carries `authority(1, balance_owner_key, 1)` as its required other authority. Fee is zero (balance_claim precedent). All claimed balances must exist, belong to the claiming PQ key, and be unique.

### key_account_create (op 83)

The holder atomically purchases a name attribute: registers a chosen name under existing name rules, materializes a new account bound to the PQ key (owner and active authority both set to `pq_key_auths[op.key] = 1`), sweeps all key balances of that key into the new account, and pays the name fee either from the swept core balance or from an optional `fee_paying_account`.

## Specification

### K-1: key_balance_object (1.23.x)

```
class key_balance_object : public abstract_object<key_balance_object, protocol_ids, key_balance_object_type>
{
   pq_key_hash_type   owner_hash;
   asset              balance;
   time_point_sec     last_update;
};
```

Composite index `by_owner` on `(owner_hash, asset_id)`. Object type 23, space 1.

### K-2: key_transfer_operation (op 81)

| Field | Type | Description |
|-------|------|-------------|
| fee | asset | Operation fee |
| from | account_id_type | Sender (existing account) |
| to_key_hash | pq_key_hash_type (20 bytes) | Recipient PQ key hash |
| amount | asset | Amount to transfer |
| memo | optional<memo_data) | Classical fields zeroed; PQ payload in pq_ciphertext |
| extensions | extensions_type | Future extensions |

### K-3: key_claim_operation (op 82)

| Field | Type | Description |
|-------|------|-------------|
| fee | asset | Zero (balance_claim precedent) |
| deposit_to_account | account_id_type | Account to receive swept balances |
| balance_owner_key | pq_public_key_type | Raw PQ key revealed at claim |
| balances_to_claim | vector<key_balance_id_type> | Explicit, non-empty list of balance IDs |

Authorization: `authority(1, balance_owner_key, 1)` — PQ key authority entry.

### K-4: key_account_create_operation (op 83)

| Field | Type | Description |
|-------|------|-------------|
| fee | asset | Name fee (basic or premium tier) |
| name | string | Purchased account name |
| key | pq_public_key_type | Raw PQ key bound to owner/active authority |
| fee_paying_account | optional<account_id_type> | Optional registrar paying the fee |

### K-5: Fork 3 gate

All three operations are gated by the `pq_key_addressing_active` one-way governance latch and `HARDFORK_BTS_KA_1_TIME` (Apr 1 2031, midnight). The latch is set by committee vote and cannot be cleared (one-way latch per A3 §4.5). Operations are rejected before the latch is set.

## Security Considerations

- **Key hash collision:** PQ key hash is SHA-384([tag][data])[:20], 160 bits. Collision resistance is 80 bits (birthday bound), consistent with the 80-bit entropy floor for high-security operations.
- **PQ key exposure:** The raw PQ public key is not published on `key_transfer`; it is revealed only at claim time (`key_claim`) or account creation (`key_account_create`). This limits exposure to harvest-now-decrypt-later attacks.
- **Fee grinding:** `key_account_create` requires a valid name and fee; name squatting is mitigated by the premium fee model for short names.
- **Replay protection:** All operations include standard transaction expiration and signature verification.

## Implementation

Implemented in `repos/bitshares-core`:
- `libraries/chain/include/graphene/chain/key_balance_object.hpp` — key_balance_object class + index
- `libraries/chain/include/graphene/chain/key_transfer_evaluator.hpp/cpp` — Operation 81 evaluator
- `libraries/chain/include/graphene/chain/key_claim_evaluator.hpp/cpp` — Operation 82 evaluator
- `libraries/chain/include/graphene/chain/key_account_create_evaluator.hpp/cpp` — Operation 83 evaluator
- `libraries/chain/db_init.cpp` — Register evaluators and key_balance_index
- `libraries/chain/CMakeLists.txt` — Add source files
- `libraries/chain/tests/tests/key_addressing_tests.cpp` — Chain tests (merge-on-credit, pre-gate rejection, state hash change)

Implemented in `repos/bitshares-js`:
- `lib/serializer/src/operations.js` — Regenerated from core js_operation_serializer (ops 81–83)
- `lib/serializer/src/types.js` — pq_key_hash_type codec (Bytes(20))
- `lib/chain/src/ChainTypes.js` — Operation IDs 81–83
- `lib/chain/src/TransactionBuilder.js` — create_key_transfer, create_key_claim, create_key_account builders

Implemented in `repos/python-bitshares`:
- `bitsharesbase/operationids.py` — Operation IDs 81–83
- `bitsharesbase/operations.py` — Key_transfer_operation, Key_claim_operation, Key_account_create_operation classes
- `bitsharesbase/objecttypes.py` — key_balance object type (type 23)
- `bitshares/bitshares.py` — transfer_to_key, claim_key_balances, create_key_account methods

## Acceptance Criteria

- [x] Fork 3 gate: key_transfer/key_claim/key_account_create rejected before `pq_key_addressing_active` latch
- [x] Merge-on-credit: at most one key_balance_object per (key_hash, asset_id); second credit modifies in place
- [x] State hash changes on key_balance_object create/remove (AX-K8)
- [x] Pre-gate ops rejected with clear error messages (AX-K7)
- [x] key_claim requires PQ signature authority (authority(1, balance_owner_key, 1))
- [x] key_account_create binds owner/active authority to PQ key
- [x] key_account_create sweeps all key balances for the PQ key hash into the new account

## References

- [BTS-KA-1 Agent Build Specification](../deliverable/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md)
- [BSIP-139: PQ Memo Format](./BSIP-139-pq-memo-format.md)
- [BSIP-137: Variant Public Key and Signature Types](./BSIP-137-variant-types.md)
- [BSIP-141: Confidential Operations Deprecation](./BSIP-141-confidential-ops-deprecation.md)