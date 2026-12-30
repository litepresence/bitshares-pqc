# Faucet Repurpose Runbook: Key-Addressed Transfer Name Registrar

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Created:** 2026-12-29  
**Spec Section:** BSIP-157 (SDK UX Conformance), §6.3 (PQ Memo to Arbitrary PQ Key)

## Abstract

This runbook describes how to repurpose a BitShares faucet from a classical account gatekeeper to an optional name registrar for PQ key holders under BTS-KA-1 Fork 3. The faucet pays the name fee on behalf of PQ key holders using the `fee_paying_account` field in `key_account_create_operation` (op 83).

## Motivation

Before Fork 3, faucets create classical accounts for new users (classical secp256k1 authority). After Fork 3, users can hold funds at PQ key hashes without creating an account. Faucets can be re-purposed to register names on behalf of PQ key holders, giving them user-friendly names bound to their PQ keys.

## Before Fork 3: Faucet as Account Gatekeeper

```
User → Faucet → Faucet creates classical account → User gets account_id
```

The faucet pays the account creation fee and the user gets a classical account with secp256k1 authority.

## After Fork 3: Faucet as Optional Name Registrar

```
User → Faucet → Faucet calls key_account_create(name, pq_key, fee_paying_account=faucet)
              → User gets account bound to PQ key
              → User sweeps key balances into the new account
```

The faucet pays the name fee; the PQ key holder gets an account bound to their PQ key.

## Runbook Steps

### Step 1: User Requests Name Registration

The user provides:
- Desired account name
- PQ public key (BTSMLD base58 or [tag, data] pair)
- Optional: key balances to sweep (key balance IDs)

### Step 2: Validate Name

Validate the name using `is_valid_name(name)`:
- Name must not be empty
- Name must not already exist
- Name must follow BitShares naming rules

### Step 3: Create Key Account

Call `create_key_account(name, key, fee_paying_account=faucet_account)`:

```python
from bitshares.bitshares import BitShares

faucet = BitShares(...)

op = faucet.create_key_account(
    name="alice-pq",
    key="BTSMLD...",  # User's PQ public key
    fee_paying_account="faucet-account"  # Faucet pays the fee
)
```

### Step 4: User Sweeps Key Balances

The user calls `claim_key_balances(deposit_account=new_account, key_wif=user_pq_wif, balances_to_claim=[...])` to sweep their key balances into the new account.

### Step 5: Verify

Verify the account was created and the PQ key is bound as owner/active authority:
- Account name is registered
- Owner authority = `pq_key_auths[user_pq_key] = 1`
- Active authority = `pq_key_auths[user_pq_key] = 1`
- Key balances were swept into the new account

## Fee Payment

The faucet pays the name fee using its own account:
- `fee_paying_account` = faucet account ID
- Fee = basic_fee or premium_fee (based on name length)
- Fee is paid from faucet's CORE balance

If the faucet's balance is insufficient, the operation fails and nothing is created.

## Fee Schedule

| Fee Component | Value | Description |
|-------------|-------|-------------|
| basic_fee | 5 × GRAPHENE_BLOCKCHAIN_PRECISION | Cheap name fee |
| premium_fee | 2000 × GRAPHENE_BLOCKCHAIN_PRECISION | Premium name fee |
| price_per_kbyte | 1 × GRAPHENE_BLOCKCHAIN_PRECISION | Per-kbyte data fee |

## Security Considerations

- **Faucet key security:** The faucet's account key must be securely stored; compromise allows fee drainage
- **Name squatting:** Faucets should rate-limit name registrations per IP/user to prevent squatting
- **User key verification:** Users must verify their PQ key fingerprint before the faucet registers the name
- **Refund policy:** Faucets should not offer refunds; name fees are burned on registration

## Rate Limiting

Faucets should implement rate limiting:
- Max 10 name registrations per IP per day
- Max 5 name registrations per PQ key per day
- Max 1 name registration per username per day

## Monitoring

Faucets should monitor:
- Successful name registrations per day
- Failed registrations (insufficient fee, name taken, invalid name)
- Key balance sweeps after registration
- Faucet account balance

## Rollback

Faucet name registrations cannot be rolled back (name fees are burned). If a user makes an error:
- Wrong name: User must purchase a new name
- Wrong PQ key: User cannot change the key; must purchase a new name with the correct key
- Insufficient fee: Operation fails; no state is mutated

## References

- [BSIP-154: Key-Addressed Transfers](./BSIP-154-key-addressed-transfers.md)
- [BSIP-155: Purchased Attributes](./BSIP-155-purchased-attributes.md)
- [BSIP-157: SDK UX Conformance](./BSIP-157-sdk-ux-conformance.md)
- [BTS-KA-1 Agent Build Specification](../specs/BTS-KA-1_Nemotron_3.5_120B_A12_Agent_Build_Spec.md)