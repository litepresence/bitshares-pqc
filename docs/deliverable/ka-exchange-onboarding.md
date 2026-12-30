# Exchange Onboarding Note: Key-Addressed Transfer Deposit-Address Lifecycle

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Created:** 2026-12-29  
**Spec Section:** BSIP-157 (SDK UX Conformance), §6.3 (PQ Memo to Arbitrary PQ Key)

## Abstract

This document describes the deposit-address lifecycle for exchanges supporting BTS-KA-1 key-addressed transfers. It covers the deposit-address lifecycle and the claim-job requirement (RK-5 mitigation).

## Deposit-Address Lifecycle

### Step 1: Generate Per-Deposit PQ Key

For each deposit, the exchange generates a fresh ML-DSA-87 key pair:

```python
from bitsharesbase.pq.brainkey import derive_pq_keys_from_brain_key
from bitsharesbase.pq.address import derive_pq_address

# Generate PQ key from brainkey
seeds = derive_pq_keys_from_brain_key(brainkey, account_index=0, role="memo")
mldsa_seed = seeds[0]["mldsa_seed_hex"]
mlkem_seed = seeds[0]["mlkem_seed_hex"]

# Derive PQ public key from seed
pq_public_key = mldsa87_public_key_from_seed(mldsa_seed)

# Derive bts1 address
deposit_address = derive_pq_address(pq_public_key)
# Result: bts1q... (20-byte PQ key hash in bech32m format)
```

### Step 2: Display Deposit Address

Show the `bts1q...` address to the user as their deposit address. Include a QR code for easy copying.

### Step 3: Monitor Key Balance

Watch the BitShares blockchain for `key_transfer` operations (op 81) to the deposit key hash:

```python
# Query key balances for the deposit key hash
balances = database.get_key_balances(pq_key_hash)

for balance in balances:
    if balance.amount > 0:
        # Deposit detected!
        claim_key_balances(...)
```

### Step 4: Sweep on Deposit

When a deposit is detected, sweep the key balance into the exchange's hot wallet:

```python
from bitshares.bitshares import BitShares

bitshares = BitShares(...)

# Claim the key balance into the exchange's hot wallet account
bitshares.claim_key_balances(
    deposit_account="exchange-hot-wallet",
    balance_owner_key=pq_public_key,  # ML-DSA-87 public key
    balances_to_claim=["1.23.1", "1.23.2", ...]  # key balance IDs
)
```

### Step 5: Optional: Purchase Name

Optionally register a user-friendly deposit name:

```python
bitshares.create_key_account(
    name="deposit.user123",
    key=pq_public_key,
    fee_paying_account="exchange-fee-payer"
)
```

## Claim-Job Requirement (RK-5 Mitigation)

RK-5 mitigation requires that key balances be claimed (swept) into an account before they can be used. Exchanges must implement a claim job that:

1. **Monitors** for new key balances at deposit key hashes
2. **Claims** balances into the exchange's hot wallet using `claim_key_balances`
3. **Reconciles** claimed balances with user deposit records
4. **Alerts** on any unclaimed balances after a configurable timeout

### Claim Job Schedule

| Event | Action |
|-------|--------|
| Deposit detected | `key_transfer` to deposit key hash observed |
| Claim job runs | `claim_key_balances` sweeps balance to hot wallet |
| Reconciliation | Match claimed balance to user deposit record |
| Credit user | Credit user's exchange account balance |
| Alert | If claim fails, alert operations team |

### Failure Modes

| Failure | Mitigation |
|---------|------------|
| Claim fails (insufficient fee) | Retry with higher fee; alert operations |
| Key balance already claimed | Ignore; balance already swept |
| PQ key compromised | Rotate deposit key; notify user |
| Exchange hot wallet compromised | Rotate hot wallet key; reissue all deposit addresses |

## Implementation Reference

- `bitshares.bitshares.BitShares.transfer_to_key()` — Create key_transfer operation
- `bitshares.bitshares.BitShares.claim_key_balances()` — Sweep key balances
- `bitshares.bitshares.BitShares.create_key_account()` — Register deposit name
- `bitsharesbase.pq.address.derive_pq_address()` — Derive bts1 address from PQ key
- `bitsharesbase.pq.address.parse_pq_address()` — Parse bts1 address to 20-byte hash

## References

- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BSIP-157: SDK UX Conformance](./BSIP-157-sdk-ux-conformance.md)
- [RK-5: Claim-Job Requirement](../specs/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md)