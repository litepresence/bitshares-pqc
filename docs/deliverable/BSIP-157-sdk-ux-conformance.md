# BSIP-157: SDK UX Conformance (BTS-KA-1 SDK Integration)

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Informational  
**Created:** 2026-12-29  
**Spec Section:** 9.8 (Name-Display Safety Rules), §6.3 (PQ Memo to Arbitrary PQ Key)

## Abstract

This BSIP defines SDK user experience conformance rules for BTS-KA-1 Fork 3 key-addressed transfers. It covers name-display safety rules, address-first defaults, key-fingerprint verification, cross-chain lookalike modals, faucet re-purposing, and exchange deposit-address lifecycle.

## Motivation

Post-quantum key hashes are 20-byte binary values that users cannot verify by eye. SDKs must provide:

- **Address-first default:** Show the bts1 address, not the account name, as the primary identifier
- **Key fingerprint verification:** Show key fingerprint for verification before sending
- **Cross-chain lookalike modal:** Warn when a bts1 address looks similar to another chain's address format
- **UIA/IOU honesty:** Clearly distinguish PQ key balances from IOU balances

## Name-Display Safety Rules

### Rule 1: Address-First Default

When displaying a recipient for a key-addressed transfer, show the bts1 address first, not the account name:

```
✅ Send to: bts1q... (key hash)
❌ Send to: alice (account name)
```

The account name is shown only as a secondary label, not the primary identifier.

### Rule 2: Key Fingerprint Verification

Before sending to a PQ key hash, show the key fingerprint:

```
Key fingerprint: SHA-384([tag][data])[:20] = abcd1234...
```

Users should verify this fingerprint matches the recipient's displayed fingerprint.

### Rule 3: Cross-Chain Lookalike Modal

When a bts1 address resembles another chain's address format (e.g., Bitcoin `bc1...`), show a modal warning:

```
⚠️ This address looks like a Bitcoin address. Confirm you intend to send to a BitShares PQ key hash.
```

### Rule 4: UIA/IOU Honesty

PQ key balances are distinct from UIA/IOU balances. Show them separately:

```
PQ key balance: 100.00000000 CORE (at bts1q...)
UIA balance: 50.000 MYUIA
```

Do not mix PQ key balances with account balances in the same display.

## Receive-First Flow

The receive-first flow helps users generate PQ keys and addresses before receiving funds:

1. **Generate PQ key:** `derive_pq_keys_from_brain_key(brain_key, account_index, role="owner")`
2. **Derive address:** `derive_pq_address(mldsa_pk)` → bts1 address
3. **Display address:** Show address with QR code for copying
4. **Receive funds:** Sender uses `transfer_to_key(from, bts1addr, amount, asset, memo)`
5. **Claim funds:** Holder uses `claim_key_balances(deposit_account, key_wif, balances_to_claim)`
6. **Optional: Purchase name:** `create_key_account(name, key, fee_paying_account)` to register a name bound to the PQ key

## Faucet Re-Purposing

Faucets should be re-purposed from account gatekeepers to optional name registrars:

1. **Before Fork 3:** Faucets create classical accounts for new users
2. **After Fork 3:** Faucets can register names on behalf of PQ key holders (`fee_paying_account` in `key_account_create_operation`)
3. **Fee payment:** The faucet pays the name fee; the PQ key holder gets the account bound to their PQ key

## Exchange Deposit-Address Lifecycle

Exchanges should:

1. **Generate per-deposit PQ key:** Each deposit gets a unique PQ key hash
2. **Display bts1 address:** Show `bts1q...` as the deposit address
3. **Monitor key balance:** Watch for `key_transfer` operations to the deposit key hash
4. **Sweep on deposit:** Use `claim_key_balances` to sweep deposited funds into the exchange's hot wallet
5. **Optional: Purchase name:** `create_key_account` to register a user-friendly deposit name

## Implementation

Implemented in `repos/bitshares-js`:
- `lib/ecc/src/pqAddress.js` — `derivePqAddress`, `parsePqAddress`
- `lib/chain/src/TransactionBuilder.js` — `create_key_transfer`, `create_key_claim`, `create_key_account`
- `lib/ecc/src/pq_memo.js` — `encodePQMemo`, `decodePQMemo` for PQ memo encryption

Implemented in `repos/python-bitshares`:
- `bitsharesbase/pq/address.py` — `derive_pq_address`, `parse_pq_address`
- `bitshares/bitshares.py` — `transfer_to_key`, `claim_key_balances`, `create_key_account`
- `bitsharesbase/pq/memo.py` — `encode_memo`, `decode_memo_payload` for PQ memo encryption

## References

- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BSIP-156: BTS-1 Address Format](./BSIP-156-bts1-address-format.md)
- [BSIP-139: PQ Memo Format](./BSIP-139-pq-memo-format.md)