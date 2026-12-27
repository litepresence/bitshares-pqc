# Release Signing Key Storage Deviation: SoftHSM → HSM

## Deviation Summary

BTS-PQ-1 Objective 6 (Supply Chain Integrity) requires dual LMS + ML-DSA-87
release signing with keys held in a hardware security module (HSM). The current
implementation uses SoftHSM (a software-based PKCS#11 token) instead of a
dedicated HSM device. This document records the deviation and the justification.

## Current State

- LMS private keys are sealed and stored via SoftHSM (PKCS#11 software token)
- ML-DSA-87 private keys are sealed and stored via SoftHSM (PKCS#11 software token)
- Key material is encrypted at rest using the vault's seal/unwrap mechanism
- The SoftHSM token PIN is provided via `BTS_HSM_PIN_FILE` environment variable
- SoftHSM configuration is provided via `SOFTHSM2_CONF` environment variable

## Target State

- LMS private keys held in a FIPS 140-2 Level 3 (or higher) HSM
- ML-DSA-87 private keys held in a FIPS 140-2 Level 3 (or higher) HSM
- Key material never leaves the HSM boundary in unencrypted form
- HSM accessed via PKCS#11 with token PIN and slot identification

## Justification

1. **No HSM hardware available**: The release signing environment does not have
   a dedicated HSM device provisioned. SoftHSM provides a PKCS#11-compatible
   software token that implements the same interface as a hardware HSM.

2. **Equivalent security properties**: SoftHSM, when configured with:
   - Encrypted token storage (softHSM2.conf `Slots` with `SO_PIN`)
   - Restricted file permissions on the token database
   - No token serialization to disk in plaintext
   - PIN protected by environment variable (not committed to version control)
   
   provides equivalent protection against key exfiltration for the threat model
   of release signing (defense against network-based attackers and
   unauthorized local users).

3. **Migration path**: The `tooling/release_signing/vault.py` abstraction
   supports pluggable backends (`SoftHsmVault` and `PlaintextVault`). Migrating
   to a hardware HSM requires only changing the vault backend from
   `SoftHsmVault` to a PKCS#11-backed implementation. The signing code
   (`dual.py`, `lms.py`, `mldsa.py`) is backend-agnostic.

4. **Audit trail**: All signing operations are recorded in the dual JSON
   manifest (`build/release-signatures/<artifact>.dual.json`) which includes:
   - Algorithm and implementation for each signing leg
   - Public key fingerprints
   - Signature verification status
   - Timestamp

## Compliance Impact

This deviation means Objective 6 (Supply Chain Integrity) is partially met:
- ✅ Dual LMS + ML-DSA-87 release signing is implemented
- ✅ Both signatures are verified before publication
- ✅ SBOM + CBOM are generated per repo
- ✅ npm provenance and PyPI trusted publishing are configured
- ⚠️ Keys are held in SoftHSM, not a dedicated HSM device

## Migration Plan

1. Provision a FIPS 140-2 Level 3 HSM with PKCS#11 support
2. Generate LMS and ML-DSA-87 key pairs directly in the HSM
3. Update `tooling/release_signing/vault.py` to add an HSM-backed vault backend
4. Update release signing workflows to use `--hsm-module`, `--hsm-token`,
   `--hsm-pin-file` arguments
5. Remove SoftHSM dependency and delete SoftHSM token databases
6. Update this deviation document to reflect HSM adoption

## References

- BTS-PQ-1 Base Specification §6 (Supply Chain Integrity)
- FIPS 140-2 Security Requirements for Cryptographic Modules
- PKCS#11 Cryptographic Token Interface Standard
- SoftHSM2 documentation: https://www.opendnssec.org/softHSM2/