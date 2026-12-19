# BTS-PQ-1 Priced Attack Tree

This document cross-references the seven non-guarantees declared in
`docs/deliverable/security-target.md` (BTS-PQ-1 Base Specification §4.15 / A3 Repair Specification §4.15).
Each attack vector lists the non-guarantee it targets, the prerequisite
conditions, the estimated cost to execute, and the mitigation in place.

Cost estimates are order-of-magnitude in USD and reflect the attacker's
resource requirement (hardware, time, expertise) at the time of writing
(2026). They are not security guarantees.

---

## Non-Guarantee 1: Historical Memos Eventually Public (SNDL Cannot Be Undone)

**Source:** security-target.md §1  
**Property not promised:** Memos recorded before fork activation via the PQ1 registry (or classical memos) cannot be retroactively protected. A harvest-now-decrypt-later adversary who records traffic or registry entries can decrypt them after the fork if they break ML-KEM-1024 or secp256k1 ECDH.

### Attack 1.1: Harvest PQ1 registry entries, break ML-KEM-1024 post-fork

- **Prerequisites:** Record all PQ1 `custom_operation` registry entries before HARDFORK_BTS_PQ_1_TIME. Access to a cryptanalytically relevant quantum computer capable of attacking ML-KEM-1024.
- **Estimated cost:** $10,000,000+ (fault-tolerant quantum computer capable of ML-KEM-1024 key recovery) plus recording infrastructure.
- **Mitigation:** PQ1 registry is consensus-neutral and best-effort. Users requiring forward secrecy must wait for fork activation and on-chain PQ memo enforcement, or use out-of-band key exchange. PQ1 entries are retired at sunset T.

### Attack 1.2: Passive network capture of classical memos, break secp256k1 ECDH

- **Prerequisites:** Passive network access to observe classical ECIES memos pre-fork. Cryptanalytically relevant quantum computer to break secp256k1 ECDH.
- **Estimated cost:** $10,000,000+ (quantum computer capable of secp256k1 ECDH key recovery) plus passive network access.
- **Mitigation:** Classical memos have no forward secrecy. SNDL is inherent to the legacy design. Users requiring forward secrecy must migrate to on-chain PQ memos post-fork.

---

## Non-Guarantee 2: Stolen Active Key Can Spend Liquid Funds

**Source:** security-target.md §2  
**Property not promised:** A compromised active private key can authorize transfers and other liquid-fund operations unless the account is enrolled in a protected profile (BSIP-150) with vault mode and guardian quorum, or the owner authority is explicitly separated with delayed owner changes.

### Attack 2.1: Active key theft → unauthorized transfer

- **Prerequisites:** Compromise of an account's active private key (malware, phishing, insider, backup leak). Target account holds liquid BTS/assets without protected profile or vault mode.
- **Estimated cost:** $1,000–$100,000 (malware development, phishing campaign, or insider access) depending on target value.
- **Mitigation:** Enroll high-value accounts in protected profile (BSIP-150) with guardian multisig and vault withdrawal delays. Use cold storage for owner authority. Active key compromise alone cannot change owner authority.

### Attack 2.2: Active key theft → owner change (if no protected profile)

- **Prerequisites:** Compromise of both active and owner keys (or owner key only). No protected profile / vault mode on target account.
- **Estimated cost:** $10,000–$1,000,000 (full key compromise is harder).
- **Mitigation:** Protected profile with guardian quorum requires guardian signatures for owner changes. Vault mode adds withdrawal delay. Owner authority changes are subject to delay and recovery contest window.

---

## Non-Guarantee 3: Single Broken Hash Family Survivability

**Source:** security-target.md §3  
**Property not promised:** The protocol's cryptographic security depends on hash-family separation (BSIP-151). If a single hash family (SHA-256, SHA-384, SHA-512) is broken, security survives **only where family separation was actually applied**. Uses of a single hash without domain separation inherit its full risk.

### Attack 3.1: SHA-384 break → key derivation / state anchor compromise

- **Prerequisites:** Practical collision or preimage attack on SHA-384. Affects HKDF-SHA-384 key derivation (ML-DSA, ML-KEM seeds from brainkey), base58 checksums (PQ keys), state anchor, PQ memo KDF, P2P session key derivation.
- **Estimated cost:** Theoretical — no practical SHA-384 attack exists. If SHA-384 falls, cost drops to break-specific ($1,000,000–$100,000,000 depending on attack type).
- **Mitigation:** Domain separation per BSIP-151 ("BTS-PQ-memo-v1", "BTS-PQ-P2P/v1", "BTS-PQ-BLOCK/v1", "BTS-PQ-HYBRID/v1") limits cross-protocol impact. SHA-384 is CNSA 2.0 aligned (192-bit security target).

### Attack 3.2: SHA-256 break → memo checksum / block ID / witness digest forgery

- **Prerequisites:** Practical collision/preimage attack on SHA-256. Affects memo checksums (4-byte), block IDs, witness signing digests, `pq_key_id()` (key_ref — implementation uses SHA-256(tag||data); BSIP-151 spec requires SHA-384(tag||data)[:32] — discrepancy tracked).
- **Estimated cost:** $100,000–$10,000,000 (SHA-256 is weaker than SHA-384; collision attacks feasible with large-scale resources).
- **Mitigation:** SHA-256 is only used inside AEAD-authenticated contexts (memo checksum inside GCM plaintext, block ID not consensus-critical for PQ). Witness digests use ML-DSA over SHA-256. A SHA-256 break does not directly break ML-DSA or ML-KEM. Spec/implementation alignment for `pq_key_id()` is tracked separately.

### Attack 3.3: SHA-512 break → legacy wallet compatibility / brainkey derivation

- **Prerequisites:** Practical attack on SHA-512. Affects legacy wallet `password_checksum` (SHA-512), brainkey → secp256k1 derivation (SHA-512 → SHA-256 chain).
- **Estimated cost:** Theoretical — SHA-512 is stronger than SHA-384/256.
- **Mitigation:** Legacy wallet import path (`kdf_identifier=0`) uses SHA-512. New wallets use Argon2id + AES-256-GCM. Brainkey derivation for PQ keys uses HKDF-SHA-384, not SHA-512.

---

## Non-Guarantee 4: Governance Can Change Fees and Limits Within Floor

**Source:** security-target.md §4  
**Property not promised:** The governance invariant floor prevents disabling the last PQ scheme, re-enabling ECDSA after sunset, and stranding funds. However, fees, operation limits, maintenance intervals, and other numeric parameters **can still be changed** by committee vote within those floors.

### Attack 4.1: Fee schedule manipulation → economic disruption

- **Prerequisites:** Committee proposal to change `price_per_kbyte`, `fee_parameters` for PQ operations (account_migrate_pq, unblind_to_pq_account, recovery_commitment), or witness pay. Requires supermajority (80%+) of witnesses/committee.
- **Estimated cost:** High — coordination of 80%+ of witnesses/committee members. Attacker must control or coerce supermajority.
- **Mitigation:** Committee votes are public and require 12-month review for parameter changes. Exchanges and custodians track `chain_parameters` for operational impact. Floor prevents disabling PQ schemes or re-enabling ECDSA.

### Attack 4.2: Block size / operation limit reduction → DoS via congestion

- **Prerequisites:** Committee vote to reduce `maximum_block_size`, `maximum_transaction_size`, or increase PQ signature byte cost to make large PQ transactions uneconomical.
- **Estimated cost:** High (supermajority required).
- **Mitigation:** Parameter changes require maintenance interval and public review. PQ signature byte budget (`maximum_signature_data_size`) is a separate chain parameter with its own floor.

---

## Non-Guarantee 5: Pure-JS PQ Signing Not Constant-Time

**Source:** security-target.md §5  
**Property not promised:** PQ signing operations in bitshares-js (using `@noble/post-quantum`) are **not constant-time** and are limited to verification and low-value hot wallets. The browser/WASM runtime does not provide timing-attack resistance guarantees.

### Attack 5.1: Timing side-channel on ML-DSA-87 signing in browser

- **Prerequisites:** Victim uses bitshares-js in browser to sign high-value transaction with ML-DSA-87. Attacker can measure JavaScript execution time (same-origin policy bypass, cross-origin timing, or malicious extension).
- **Estimated cost:** $10,000–$100,000 (browser timing attack expertise, target access via phishing/malicious site).
- **Mitigation:** High-value accounts must use C++ `cli_wallet` or Python `bitshares` (pyca/cryptography backend, typically OpenSSL or AWS-LC depending on build) for signing. JS should be used for transaction construction, broadcast, and verification only. `@noble/post-quantum` ML-DSA signing is not constant-time in WASM/JS.

### Attack 5.2: Cache side-channel on ML-KEM-1024 encapsulation in Node.js

- **Prerequisites:** Co-resident Node.js process or container on same hardware as victim's bitshares-js service. Attacker measures cache behavior during `mlkem1024_encapsulate`.
- **Estimated cost:** $50,000–$500,000 (cache attack setup, co-residency via cloud scheduling).
- **Mitigation:** Do not use JS for high-value PQ encapsulation. Use C++/Python backends (pyca/cryptography with OpenSSL/AWS-LC depending on build) for ML-KEM operations.

---

## Non-Guarantee 6: Hardware Security Modules and Hardware Wallets Have PQ Firmware Gap

**Source:** security-target.md §6  
**Property not promised:** No production HSM or hardware wallet (Ledger, Trezor, Coldcard, etc.) currently supports ML-DSA-87, ML-KEM-1024, or SLH-DSA firmware for BTS-PQ-1. The protocol's release signing (LMS + ML-DSA-87 dual) uses SoftHSM as a bridge; account-level PQ signing requires custom firmware.

### Attack 6.1: HSM vendor delay → forced software key use for custodians

- **Prerequisites:** Custodian requires HSM-backed PQ signing for compliance. Vendor firmware release is delayed 12-24 months after BTS-PQ-1 activation.
- **Estimated cost:** Operational risk — custodian must choose between software keys (lower security) or waiting (missed market).
- **Mitigation:** Release signing uses SoftHSM (software HSM) with LMS + ML-DSA-87 dual signatures during transition. Account-level signing uses software keys (C++ cli_wallet, Python bitshares). Custodians must evaluate HSM vendor roadmaps and negotiate PQ support SLAs.

### Attack 6.2: Hardware wallet vendor never supports PQ → user locked out

- **Prerequisites:** User holds high-value BTS in hardware wallet. Vendor discontinues support or never releases PQ firmware.
- **Estimated cost:** User loss — funds become inaccessible without software key export.
- **Mitigation:** BTS-PQ-1 does not require hardware wallet support for on-chain operations. Users can migrate to software wallets (C++/Python) for PQ signing. Protocol design anticipates firmware gap and does not gate PQ activation on hardware support.

---

## Non-Guarantee 7: Hybrid Signature Independence Relies on Key Derivation

**Source:** security-target.md §7  
**Property not promised:** A hybrid signature (classical secp256k1 + ML-DSA-87) is only as cryptographically independent as its key derivation. If both legs derive from the same brainkey seed without independent entropy, a compromise of the seed breaks both legs simultaneously. The independent-entropy option (HKDF `extra_entropy` parameter) exists for this reason but is not mandatory.

### Attack 7.1: Brainkey compromise → both classical and PQ legs broken

- **Prerequisites:** Attacker obtains user's brainkey (phishing, keylogger, backup leak). User derived PQ keys deterministically from brainkey without `extra_entropy`. Both secp256k1 key and ML-DSA-87 key are compromised.
- **Estimated cost:** $1,000–$100,000 (phishing, keylogger, backup leak depending on target).
- **Mitigation:** High-value accounts should supply 32 bytes of independent entropy (CSPRNG) during key derivation via the `extra_entropy` parameter in `derive_pq_keys_from_brainkey()` (C++, JS, Python). This domain-separates the PQ seeds from the brainkey: `mldsa_seed = HKDF-SHA384(ikm=brainkey, salt=chain_id, info="BTS-PQ-v1" || role || extra_entropy)`.

### Attack 7.2: Independent entropy reuse across accounts → cross-account PQ key compromise

- **Prerequisites:** User reuses the same `extra_entropy` value for multiple accounts. Attacker compromises one account's PQ key and derives the shared entropy, then derives other accounts' PQ keys.
- **Estimated cost:** $10,000–$100,000 (requires access to one account's PQ key + entropy value).
- **Mitigation:** `extra_entropy` MUST be unique per account derivation. Generate fresh 32-byte CSPRNG entropy for each account's `derive_pq_keys_from_brainkey()` call. C++/JS/Python implementations document this requirement.

---

## Cost Summary

| Attack ID | Targets Non-Guarantee | Estimated Cost | Feasibility (2026) |
|-----------|----------------------|----------------|---------------------|
| 1.1 | NG-1 (PQ1 memo HNDL) | $10,000,000+ | Not feasible (no CRQC) |
| 1.2 | NG-1 (classical memo HNDL) | $10,000,000+ | Not feasible (no CRQC) |
| 2.1 | NG-2 (active key theft) | $1,000–$100,000 | Feasible (malware/phishing common) |
| 2.2 | NG-2 (active+owner theft) | $10,000–$1,000,000 | Harder but feasible |
| 3.1 | NG-3 (SHA-384 break) | Theoretical | No practical attack |
| 3.2 | NG-3 (SHA-256 break) | $100,000–$10,000,000 | Plausible with large resources |
| 3.3 | NG-3 (SHA-512 break) | Theoretical | No practical attack |
| 4.1 | NG-4 (fee manipulation) | High (supermajority) | Governance risk, not technical |
| 4.2 | NG-4 (congestion DoS) | High (supermajority) | Governance risk |
| 5.1 | NG-5 (JS timing attack) | $10,000–$100,000 | Feasible for browser JS |
| 5.2 | NG-5 (Node.js cache attack) | $50,000–$500,000 | Feasible with co-residency |
| 6.1 | NG-6 (HSM delay) | Operational risk | Vendor-dependent |
| 6.2 | NG-6 (no HW wallet PQ) | User loss | Protocol does not gate on HW |
| 7.1 | NG-7 (brainkey compromise) | $1,000–$100,000 | Feasible if no extra_entropy |
| 7.2 | NG-7 (entropy reuse) | $10,000–$100,000 | Feasible if entropy reused |

---

## Relationship to Security Target

Each attack above maps one-to-one to a non-guarantee in
`docs/deliverable/security-target.md` (BTS-PQ-1 A3 §4.15). Implementers and auditors must not
assume any of the listed properties hold. Where a mitigation exists, it is
noted; where none exists (e.g., NG-5 JS non-constant-time, NG-6 HSM gap),
the limitation is intentional by design or runtime-bound.