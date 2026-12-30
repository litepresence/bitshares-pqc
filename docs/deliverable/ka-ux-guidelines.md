# KA-UX Guidelines: Key-Addressed Transfers UX Conformance (BTS-KA-1 / Fork 3)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Created:** 2026-12-29  
**Spec Section:** §9.8 (Name-Display Safety Rules), BSIP-157 (SDK UX Conformance)

## Abstract

This document defines user experience conformance rules for BTS-KA-1 key-addressed transfers. It covers name-display safety rules, address-first defaults, key-fingerprint verification, cross-chain lookalike modals, and UIA/IOU honesty rules. These rules ensure users can safely interact with post-quantum key hashes without confusing them with classical account names or other chain address formats.

## Name-Display Safety Rules

### Rule 1: Address-First Default

When displaying a recipient for a key-addressed transfer, the bts1 bech32m address must be shown first and prominently. The account name (if any) is shown only as a secondary label.

```
✅ CORRECT:
Send to: bts1q... (20-byte PQ key hash)
         Account: alice (optional label)

❌ INCORRECT:
Send to: alice
         Address: bts1q...
```

**Rationale:** The bts1 address is the actual destination. The account name (if any) is just a label and may not exist yet (key_balance_object is created lazily). Showing the address first prevents users from confusing a PQ key hash with a classical account name.

### Rule 2: Key-Fingerprint Verification

Before confirming a key-addressed transfer, the UI must show the full key fingerprint:

```
Key fingerprint: abcd1234... (SHA-384([tag][data])[:20])
```

Users should verify this fingerprint matches the fingerprint displayed by the recipient's wallet. The full 20-byte hash should be shown, not truncated.

### Rule 3: Cross-Chain Lookalike Modal

When a bts1 address resembles another chain's address format (e.g., Bitcoin `bc1...`), the UI must show a confirmation modal:

```
⚠️ Cross-Chain Address Warning

This address looks like a Bitcoin bech32 address (bc1...).
Confirm you intend to send to a BitShares PQ key hash (bts1...).

[ ] I understand this is a BitShares address, not Bitcoin.
[Cancel] [Confirm]
```

**Rationale:** bech32m addresses share visual similarities across chains. Users may mistakenly send BitShares funds to a Bitcoin address or vice versa. The modal prevents accidental cross-chain sends.

### Rule 4: UIA/IOU Honesty Rule

PQ key balances are distinct from UIA/IOU token balances. The UI must show them separately:

```
Account: alice
─────────────────────────
PQ Key Balances:
  bts1q...: 100.00000000 CORE

UIA Balances:
  MYUIA: 50.00000000
```

PQ key balances must never be mixed with account balances or UIA balances in the same display line. Users must clearly understand that key balances are held at a PQ key hash, not at an account.

## Receive-First Flow

The recommended UX flow for receiving funds via key-addressed transfer:

1. **Generate PQ key:** User generates an ML-DSA-87 key pair via brainkey derivation or random generation
2. **Derive address:** SDK computes `bts1` address from the PQ public key
3. **Display address:** Show `bts1q...` with QR code for copying
4. **Sender transfers:** Sender uses `transfer_to_key(from, bts1addr, amount, asset, memo)`
5. **Holder claims:** Holder uses `claim_key_balances(deposit_account, key_wif, balances_to_claim)` to sweep into an account
6. **Optional: Purchase name:** `create_key_account(name, key, fee_paying_account)` to register a user-friendly name

## Exchange Deposit-Address Lifecycle

Exchanges should follow this lifecycle for PQ key-addressed deposits:

1. **Generate per-deposit PQ key:** Each deposit gets a unique ML-DSA-87 key pair
2. **Display bts1 address:** Show `bts1q...` as the deposit address on the deposit page
3. **Monitor key balance:** Watch for `key_transfer` operations (op 81) to the deposit key hash
4. **Sweep on deposit:** Use `claim_key_balances(deposit_account, key_wif, balances_to_claim)` to sweep deposited funds into the exchange's hot wallet
5. **Optional: Purchase name:** `create_key_account(name, key, fee_paying_account=exchange_account)` to register a user-friendly deposit name

## Faucet Repurposing

Faucets should be re-purposed from classical account gatekeepers to optional name registrars:

**Before Fork 3:** Faucets create classical accounts for new users (classical secp256k1 authority)

**After Fork 3:** Faucets can register names on behalf of PQ key holders:
1. User provides a PQ public key and desired name
2. Faucet calls `create_key_account(name, key, fee_paying_account=faucet_account)`
3. Faucet pays the name fee; user gets an account bound to their PQ key
4. User can then claim swept key balances into the new account

## Cross-Chain Lookalike Examples

| Chain | Address Prefix | Example | Lookalike Risk |
|-------|---------------|---------|----------------|
| BitShares PQ | `bts1` | `bts1q...` | High with Bitcoin `bc1` |
| Bitcoin | `bc1` | `bc1q...` | High with BitShares `bts1` |
| Ethereum | `0x` | `0x...` | Low (different prefix) |

## References

- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BSIP-156: BTS-1 Address Format](./BSIP-156-bts1-address-format.md)
- [BSIP-157: SDK UX Conformance](./BSIP-157-sdk-ux-conformance.md)