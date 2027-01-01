BSIP: 158 (draft designation; canonical number assigned at filing)
Title: PQ Key Sidepath — PQ-to-PQ, PQ-to-blind, blind-to-PQ, PQ-to-account transfers
Authors: litepresence (HONEST)
Status: Draft
Type: Protocol
Created: 2027-01-01
Pre-filing: BSIP number assignment, author identity, and Discussion thread URL pending.

# Abstract

BTS-KA-1 (BSIP-154) introduced `key_balance_object` (1.23.x) — a balance held at a 20-byte PQ key hash — and three operations (`key_transfer`, `key_claim`, `key_account_create`) that move value between named accounts and key balances. However, there is no operation to move value directly between two PQ key hashes, between a PQ key hash and a stealth blind balance, or from a stealth blind balance to a PQ key hash — without first creating a named `account_id`.

This BSIP adds four operations that complete the PQ self-custody matrix:

- `key_to_key_transfer` (tag 91): PQ key hash → PQ key hash
- `key_to_blind_transfer` (tag 92): PQ key hash → stealth blind output
- `blind_to_key_transfer` (tag 93): stealth blind input → PQ key hash
- `key_to_account_transfer` (tag 94): PQ key hash → named account

All four are authorized solely by ML-DSA-87 signature over the sender's PQ public key. The protocol fee is deducted from the sender's key balance alongside the transferred amount — no `account_id` fee payer, no custodian, no named account prerequisite. All other chain operations (DEX, market, governance, vesting) remain `account_id`-based exactly as today.

# Motivation

A user who withdraws BTS from an exchange to a `bts1...` address (PQ key hash) currently cannot move that value without first creating a named `account_id`. This recreates the faucet problem: no account → no fees → no transaction → no account. The four operations in this BSIP close the loop, allowing a bare PQ key to be a first-class economic actor: hold value, send value, receive value, enter stealth, exit stealth, and pay fees — all without an `account_id`.

# What changes for you

- If you hold BTS at a `bts1...` address: you can send it to another `bts1...` address, into stealth, out of stealth, or to a named account — all signed with your ML-DSA-87 key, no `account_id` needed.
- If you trade on the DEX: nothing changes. DEX operations still require a named `account_id`.
- If you run a witness node: four new operation types are appended (never inserted) at tags 91-94, gated behind the existing `pq_key_addressing_active` latch.
- If you develop against the chain: four new operation types serialize like all others; `pq_key_hash_type` and `pq_public_key_type` codecs already exist.

# Specifications

## 1. Operation tags

Appended (never inserted) at tags 91-94:

| Tag | Operation | Direction | Gate |
|-----|-----------|-----------|------|
| 91 | `key_to_key_transfer_operation` | PQ key → PQ key | `pq_key_addressing_active` |
| 92 | `key_to_blind_transfer_operation` | PQ key → stealth blind | `pq_key_addressing_active` |
| 93 | `blind_to_key_transfer_operation` | stealth blind → PQ key | `pq_key_addressing_active` |
| 94 | `key_to_account_transfer_operation` | PQ key → named account | `pq_key_addressing_active` |

## 2. Common mechanics

### 2.1 Authorization

Every operation is authorized solely by an ML-DSA-87 signature over a canonical hash. The sender's full `pq_public_key_type` (2,592 bytes) rides the wire so the verifier can check the signature. The `pq_key_hash_type` (20-byte SHA-384[:20] of the canonical PQ key serialization) identifies the balance.

Signature message: `SHA-256("BTS-PQ-K2X/v1" || from || to || amount || fee || nonce)` where `from`/`to` are the relevant key hashes or account ID, and `nonce` is the sender's current key nonce.

### 2.2 Replay protection

`key_balance_object` gains a `uint64_t kdf_nonce` field, initialized to 0 on creation and incremented on every debit. Each operation carries `from_nonce` (or `to_nonce` for blind→key, where the receiver's nonce prevents front-running). The evaluator rejects any operation whose nonce does not match the stored value, then increments it.

### 2.3 Fee payment

The protocol fee is deducted from the sender's key balance alongside the transferred amount. There is no `account_id` fee payer. `fee_payer()` returns `GRAPHENE_TEMP_ACCOUNT` (threshold-0, no signature required) as a nominal placeholder; the actual fee is debited inside the evaluator.

### 2.4 Conservation

Each evaluator ends with an explicit conservation assertion:
- `key_to_key`: `from_balance_before - from_balance_after == amount + fee` AND `to_balance_after - to_balance_before == amount`
- `key_to_blind`: `from_balance_before - from_balance_after == sum(output.amounts) + fee`
- `blind_to_key`: stealth conservation kernel proves `sum(input commitment values) == amount + fee`
- `key_to_account`: `from_balance_before - from_balance_after == amount + fee` AND `to_balance_after - to_balance_before == amount`

If any assertion fails, `FC_ASSERT` throws before `do_apply` mutates state.

## 3. Operation definitions

### 3.1 `key_to_key_transfer_operation` (tag 91)

PQ key → PQ key. Debit sender's key balance, credit receiver's key balance.

```cpp
struct key_to_key_transfer_operation : public base_operation {
   struct fee_params_t {
      uint64_t fee = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
   };
   asset                 fee;
   pq_key_hash_type      from;
   pq_public_key_type    from_key;
   pq_key_hash_type      to;
   share_type            amount;
   uint64_t              from_nonce;
   vector<char>          signature;
   account_id_type fee_payer() const { return GRAPHENE_TEMP_ACCOUNT; }
   void validate() const;
   share_type calculate_fee(const fee_params_t&) const;
};
```

### 3.2 `key_to_blind_transfer_operation` (tag 92)

PQ key → stealth blind output. Debit sender's key balance, create stealth blind outputs whose `owner.authority` may carry `pq_key_auths`.

```cpp
struct key_to_blind_transfer_operation : public base_operation {
   struct fee_params_t {
      uint64_t fee              = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint32_t price_per_output = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
   };
   asset                          fee;
   pq_key_hash_type               from;
   pq_public_key_type             from_key;
   vector<stealth_blind_output>   outputs;
   uint64_t                       from_nonce;
   vector<char>                   signature;
   account_id_type fee_payer() const { return GRAPHENE_TEMP_ACCOUNT; }
   void validate() const;
   share_type calculate_fee(const fee_params_t&) const;
};
```

### 3.3 `blind_to_key_transfer_operation` (tag 93)

Stealth blind input → PQ key hash. Consume stealth blind inputs (via existing `stealth_spend_input` structure with recovery proofs), credit receiver's key balance.

```cpp
struct blind_to_key_transfer_operation : public base_operation {
   struct fee_params_t {
      uint64_t fee              = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
      uint32_t price_per_input  = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
   };
   asset                          fee;
   vector<stealth_spend_input>    inputs;
   pq_public_key_type             to_key;
   pq_key_hash_type               to;
   share_type                     amount;
   uint64_t                       to_nonce;
   account_id_type fee_payer() const { return GRAPHENE_TEMP_ACCOUNT; }
   void validate() const;
   share_type calculate_fee(const fee_params_t&) const;
};
```

### 3.4 `key_to_account_transfer_operation` (tag 94)

PQ key → named account. Debit sender's key balance, credit a named account's balance.

```cpp
struct key_to_account_transfer_operation : public base_operation {
   struct fee_params_t {
      uint64_t fee = 5 * GRAPHENE_BLOCKCHAIN_PRECISION;
   };
   asset                 fee;
   pq_key_hash_type      from;
   pq_public_key_type    from_key;
   account_id_type       to;
   share_type            amount;
   uint64_t              from_nonce;
   vector<char>          signature;
   account_id_type fee_payer() const { return GRAPHENE_TEMP_ACCOUNT; }
   void validate() const;
   share_type calculate_fee(const fee_params_t&) const;
};
```

## 4. Gate

All four operations are gated by the existing `pq_key_addressing_active` latch (Fork 3, BTS-KA-1). They are added to the `pq_ops` typelist in `hardfork_visitor.hpp`, so they are fail-closed until `pq_serialization_active` AND `pq_key_addressing_active` are both true.

## 5. Backwards compatibility

- Tags 91-94 are appended (never inserted). No existing tag moves.
- `key_balance_object` gains `kdf_nonce` appended-last in FC_REFLECT. Existing serialized objects deserialize with `kdf_nonce == 0`.
- All other operations are byte-identical with and without the hardfork flag.
- JS/Python serializers must regenerate from `js_operation_serializer` output; never hand-edit.

## 6. Test cases

- PQ key → PQ key: valid signature accepted, wrong nonce rejected, insufficient balance rejected, tampered signature rejected.
- PQ key → blind: valid signature + conservation kernel accepted, mismatched hash/key rejected.
- Blind → PQ: valid ring signature/recovery proof accepted, double-spend (nullifier reuse) rejected.
- PQ key → named account: valid signature accepted, named account credited correctly.
- Pre-activation: all four ops rejected at `push_transaction` when `pq_key_addressing_active` is false.
- Cross-version: nonce increments on every debit; replay with stale nonce rejected.

# Discussion

These four operations complete the PQ self-custody matrix without touching the existing `account_id` economy. They are intentionally minimal: no new zero-knowledge constructions, no new ring math, no new nullifier semantics. `blind_to_key_transfer` reuses `stealth_spend_input` from `stealth_explicit_spend_operation` (op 116).

The only new chain state is `kdf_nonce` on `key_balance_object`. All other changes are additive: four new ops, four new evaluators, four new fee entries.

# Copyright

This document is placed in the public domain.