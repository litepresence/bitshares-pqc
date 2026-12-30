# BSIP-155: Purchased Attributes (BTS-KA-1 Name Purchase)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Economics  
**Created:** 2026-12-29  
**Spec Section:** 8.1 (Key-Addressed Transfer Economics)

## Abstract

This BSIP defines the economics of name purchases in BTS-KA-1 Fork 3. The `key_account_create_operation` (op 83) lets the holder of a PQ key purchase a name attribute: register a chosen name under existing name rules, bind owner/active authority to a PQ key, sweep all key balances of that key into the new account, and pay the name fee either from the swept core balance or from an optional `fee_paying_account` (registrar model).

## Motivation

BitShares account names are a scarce namespace with economic value. The `key_account_create_operation` formalizes name purchase as an atomic operation: name registration, account creation, authority binding to a PQ key, and balance sweep happen atomically. This enables PQ-native users to purchase names without first holding a classical account.

## Name Fee Model

The fee model mirrors `account_create_operation`:

| Fee Component | Value | Description |
|-------------|-------|-------------|
| basic_fee | 5 × GRAPHENE_BLOCKCHAIN_PRECISION | Cheap name fee |
| premium_fee | 2000 × GRAPHENE_BLOCKCHAIN_PRECISION | Premium name fee |
| price_per_kbyte | 1 × GRAPHENE_BLOCKCHAIN_PRECISION | Per-kbyte data fee |

Name tier selection (basic vs premium) follows the same rules as `account_create_operation`: `is_cheap_name(name)` determines the tier.

## Fee Payment

The `fee_paying_account` field is optional:
- If set: the specified account pays the name fee (registrar model)
- If not set: the swept core balance from key balances pays the fee

If the swept balance is insufficient to cover the fee, the operation fails and nothing is created (atomic sweep).

## Name Purchase Semantics

1. Name validity: `is_valid_name(name)` must pass (same rules as account creation)
2. Name uniqueness: The name must not already exist
3. Fee tier: `is_cheap_name(name)` determines basic vs premium tier
4. Authority binding: Owner and active authority are both set to `pq_key_auths[op.key] = 1`
5. Atomic sweep: All key balances for `pq_key_hash(key)` are swept into the new account
6. Fee payment: From swept balance or `fee_paying_account`
7. Atomicity: If any step fails, nothing is created and no state is mutated

## Economics

Name purchase fees are burned according to the standard BitShares fee schedule (reserve_percent_of_fee, network_percent_of_fee, etc.). The swept core balance from key balances contributes to the fee payment, reducing the need for a separate fee-paying account.

## Security Considerations

- **Name squatting:** Premium fees for short names discourage squatting
- **Front-running:** Names are registered atomically within a transaction; no front-running window
- **Fee exhaustion:** If swept balance is insufficient, the operation fails atomically

## Implementation

Implemented in `repos/bitshares-core`:
- `libraries/chain/include/graphene/chain/key_account_create_evaluator.hpp/cpp`
- `libraries/protocol/src/key_transfer.cpp` — `key_account_create_operation::validate()` and `calculate_fee()`

## References

- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BTS-KA-1 Agent Build Specification](../deliverable/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md)