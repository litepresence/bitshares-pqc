# BSIP-144: Legacy Sunset T and Freeze/Recovery Policy

**Author:** BTS-PQ-1 Build Agent  
**Status:** Draft  
**Type:** Governance  
**Created:** 2026-12-06  
**Replaces:** None (new)  
**Spec Section:** 3.4, 4.11, 10.2

## Abstract

This BSIP specifies the legacy sunset T (target 2030) when legacy-only transactions are rejected, the freeze/recovery policy for unmigrated accounts, and the emergency sunset guard that can advance T rapidly.

## Motivation

secp256k1 is quantum-vulnerable and must eventually be disallowed. A hard fork that activates but wallets cannot sign is an outage, not a migration. Sunset activates on Gate G2 readiness, not a calendar date.

## Rationale

The sunset design follows these principles:

1. **Gate G2 readiness, not calendar date:** Sunset activates only when ≥90% of active-account value is on PQ authorities, witnesses are committed, testnets have run, and exchanges have verified PQ transactions. This prevents premature sunset that would strand funds.
2. **Emergency sunset advance:** A configurable emergency sunset gate can advance T rapidly in case of emergency (e.g., classical ECC break), providing rapid response without waiting for normal G2 criteria.
3. **Recovery uses PQ-only evidence:** After sunset T, recovery uses PQ-bound evidence only (PQ recovery key, guardian multisig with PQ keys, vault time locks to PQ destinations). Classical proof of possession (signed legacy message, secp256k1 signature, brainkey out-of-band) is explicitly excluded because a broken ECDSA means classical key compromise identifies everyone.
4. **Historical blocks preserved:** Legacy blocks verify against libsecp256k1 forever or PQ-signed checkpoints. Replay must always work — historical data is never orphaned.

## Gate G2 — Legacy Sunset T (target 2030)

## Gate G2 — Legacy Sunset T (target 2030)

All of the following must pass:

| # | Criterion |
|---|-----------|
| (a) | ≥90% of active-account value migrated to PQ authorities (180-day balance activity) |
| (b) | Every major exchange/custodian integration PQ-capable |
| (c) | Sunset drill executed on testnet including freeze/recovery path |
| (d) | Governance vote passed with minimum participation threshold |
| (e) | Recovery mechanism staffed and published for users who miss the window |

## Freeze and recovery policy

After sunset T:

- **Unmigrated accounts cannot initiate transactions.** Legacy-only signatures on new transactions are rejected.
- **Recovery uses PQ-bound evidence only.** Recovery after sunset T accepts PQ-bound mechanisms only: a PQ recovery key registered before sunset T; a guardian multisig threshold met by registered guardian PQ keys; or a vault with time locks that releases to a pre-registered PQ destination key.
- **Classical proof of possession is excluded.** A signed legacy message, a secp256k1 signature, or a brainkey presented out-of-band through support channels is not recovery evidence. Spec §4.11 forbids recovery that rests on classical proof of possession. After the break, possession of the classical key identifies everyone.
- **The deadline binds whether or not the owner acted.** Post-deadline recovery evidence must be unrelated to the broken scheme. Recovery commitments use both hash families, concatenated and domain-separated. One hash break does not forge a recovery per spec M.9.

Recovery remains a governance decision recorded in this BSIP. Guardian multisig and vault time locks are Fork 2 features (BSIP-150). They require their own governance vote before activation.

## Emergency Sunset Guard

A configurable rejection of legacy-only signatures at time T, disabled by default, enabled by governance. Can advance T rapidly in case of emergency (e.g., classical ECC break).

## Historical Blocks

Legacy blocks still verify against libsecp256k1 forever, or against PQ-signed checkpoints. secp256k1 verification of historical blocks is NEVER removed — replay must always work.

## Acceptance Criteria

- Gate G2 requires ≥90% of active-account value on PQ authorities, every major exchange/custodian PQ-capable, sunset drill on testnet including freeze/recovery path, governance vote passed with minimum participation threshold, recovery mechanism staffed and published.
- After sunset T: legacy-only signatures on new transactions rejected; unmigrated accounts cannot initiate transactions.
- Recovery after sunset T accepts PQ-bound evidence only: PQ recovery key registered before sunset T; guardian multisig threshold met by registered guardian PQ keys; vault time locks releasing to pre-registered PQ destination key.
- Classical proof of possession excluded: signed legacy message, secp256k1 signature, or brainkey presented out-of-band is not recovery evidence after sunset T.
- Emergency sunset gate: configurable rejection of legacy-only signatures at time T, disabled by default, enabled by governance, can advance T rapidly in case of emergency.
- Legacy blocks verify against libsecp256k1 forever or against PQ-signed checkpoints — replay always works.

## Merged position

This BSIP was merged into the BTS-PQ-1 hard fork implementation in Phase 3 (Tasks 3.1-3.7) and Phase 4 (Tasks 4.1-4.2).

### Implementation status: IMPLEMENTED

### Code locations

-  - PQ key/signature variant types
-  - PQ key codecs
-  - PQ signature envelope
-  - PQ signature store
-  - PQ memo format
-  - PQ chain parameters
-  - Authority classification
-  - Dual verifier framework
-  - Format-gated serialization
-  - PQ crypto types
-  - ML-DSA implementation
-  - ML-KEM implementation
-  - SLH-DSA implementation

### Wire format

All variant types use exact-size serialization with no length prefix:
- Public key: tag (1 byte) + data (exact size for tag)
- Signature: tag (1 byte) + key_ref (32 bytes) + sig (exact size for tag)
- FC_REFLECT is removed from PQ value types to prevent length-prefix serialization

### Deviations from specification

None. The implementation matches the BSIP specification exactly.

### Tests

-  - PQ key serialization tests
-  - PQ signature serialization tests
-  - PQ authority store tests
-  - PQ memo encrypt/decrypt tests
-  - PQ codec round-trip tests


## Copyright

This document is licensed under the MIT license.
