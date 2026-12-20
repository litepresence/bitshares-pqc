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

- **Prerequisites:** Record all PQ1 `custom_operation` registry entries before HARDFORK_BTS_PQ_1_TIME. Access to a cryptanalytically relevant quantum computer capable of attacking ML-KEM-1024. No known quantum algorithm breaks ML-KEM-1024 (NIST PQC standardization selected ML-KEM based on lattice hardness; no Shor-equivalent exists).
- **Estimated cost:** $50,000,000+ (fault-tolerant quantum computer with lattice cryptanalysis capability far beyond current state of the art; NIST PQC security categories target ML-KEM-1024 at AES-256 equivalent security) plus recording infrastructure (~$100,000 for storage of registry entries).
- **Cost basis:** NIST PQC security strength categories (ML-KEM-1024 ≈ AES-256); no known quantum speedup for lattice problems (Grover's gives at most sqrt speedup). Recording cost based on commodity storage for ~1M registry entries.
- **Mitigation:** PQ1 registry is consensus-neutral and best-effort. Users requiring forward secrecy must wait for fork activation and on-chain PQ memo enforcement, or use out-of-band key exchange. PQ1 entries are retired at sunset T.

### Attack 1.2: Passive network capture of classical memos, break secp256k1 ECDH

- **Prerequisites:** Passive network access to observe classical ECIES memos pre-fork. Cryptanalytically relevant quantum computer to break secp256k1 ECDH. Shor's algorithm breaks secp256k1 ECDH on a sufficiently large fault-tolerant quantum computer (known quantum algorithm, unlike ML-KEM-1024).
- **Estimated cost:** $5,000,000–$20,000,000 (fault-tolerant quantum computer running Shor's algorithm on secp256k1 — estimated lower than ML-KEM-1024 due to known quantum algorithm; plus passive network access infrastructure).
- **Cost basis:** NIST IR 8240 / PQC migration timelines project secp256k1 broken by CRQC before lattice-based KEMs; Shor's algorithm provides exponential speedup for discrete log (basis for ECDH). Recording cost: passive tap infrastructure (~$50,000).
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
- **Estimated cost:** $5,000,000–$100,000,000 (cryptanalytic research effort to find practical SHA-384 preimage/collision; no known attack as of 2026. Cost scales with breakthrough type: preimage ~$50M+, collision ~$5M+).
- **Mitigation:** Domain separation per BSIP-151 ("BTS-PQ-memo-v1", "BTS-PQ-P2P/v1", "BTS-PQ-BLOCK/v1", "BTS-PQ-HYBRID/v1") limits cross-protocol impact. SHA-384 is CNSA 2.0 aligned (192-bit security target).

### Attack 3.2: SHA-256 break → memo checksum / block ID / witness digest forgery

- **Prerequisites:** Practical collision/preimage attack on SHA-256. Affects memo checksums (4-byte), block IDs, witness signing digests, `pq_key_id()` (key_ref — implementation uses SHA-256(tag||data); BSIP-151 spec requires SHA-384(tag||data)[:32] — discrepancy tracked).
- **Estimated cost:** $100,000–$10,000,000 (SHA-256 is weaker than SHA-384; collision attacks feasible with large-scale resources).
- **Mitigation:** SHA-256 is only used inside AEAD-authenticated contexts (memo checksum inside GCM plaintext, block ID not consensus-critical for PQ). Witness digests use ML-DSA over SHA-256. A SHA-256 break does not directly break ML-DSA or ML-KEM. Spec/implementation alignment for `pq_key_id()` is tracked separately.

### Attack 3.3: SHA-512 break → legacy wallet compatibility / brainkey derivation

- **Prerequisites:** Practical attack on SHA-512. Affects legacy wallet `password_checksum` (SHA-512), brainkey → secp256k1 derivation (SHA-512 → SHA-256 chain).
- **Estimated cost:** $10,000,000–$200,000,000 (SHA-512 is stronger than SHA-384/256; no practical preimage attack exists. Cost scales with cryptanalytic breakthrough equivalent to SHA-384 or better).
- **Mitigation:** Legacy wallet import path (`kdf_identifier=0`) uses SHA-512. New wallets use Argon2id + AES-256-GCM. Brainkey derivation for PQ keys uses HKDF-SHA-384, not SHA-512.

---

## Non-Guarantee 4: Governance Can Change Fees and Limits Within Floor

**Source:** security-target.md §4  
**Property not promised:** The governance invariant floor prevents disabling the last PQ scheme, re-enabling ECDSA after sunset, and stranding funds. However, fees, operation limits, maintenance intervals, and other numeric parameters **can still be changed** by committee vote within those floors.

### Attack 4.1: Fee schedule manipulation → economic disruption

- **Prerequisites:** Committee proposal to change `price_per_kbyte`, `fee_parameters` for PQ operations (account_migrate_pq, unblind_to_pq_account, recovery_commitment), or witness pay. Requires supermajority (80%+) of witnesses/committee.
- **Estimated cost:** $1,000,000–$50,000,000 (coordination of 80%+ of witnesses/committee members; requires controlling supermajority stake or coercing witnesses; cost scales with BTS token acquisition and legal/operational overhead).
- **Mitigation:** Committee votes are public and require 12-month review for parameter changes. Exchanges and custodians track `chain_parameters` for operational impact. Floor prevents disabling PQ schemes or re-enabling ECDSA.

### Attack 4.2: Block size / operation limit reduction → DoS via congestion

- **Prerequisites:** Committee vote to reduce `maximum_block_size`, `maximum_transaction_size`, or increase PQ signature byte cost to make large PQ transactions uneconomical.
- **Estimated cost:** $500,000–$25,000,000 (supermajority committee vote required; cost scales with witness stake acquisition and coordination).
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
- **Estimated cost:** $100,000–$5,000,000 (custodian operational cost: software key security downgrade, market opportunity loss during 12-24 month vendor delay, or HSM PQ firmware procurement).
- **Mitigation:** Release signing uses SoftHSM (software HSM) with LMS + ML-DSA-87 dual signatures during transition. Account-level signing uses software keys (C++ cli_wallet, Python bitshares). Custodians must evaluate HSM vendor roadmaps and negotiate PQ support SLAs.

### Attack 6.2: Hardware wallet vendor never supports PQ → user locked out

- **Prerequisites:** User holds high-value BTS in hardware wallet. Vendor discontinues support or never releases PQ firmware.
- **Estimated cost:** User-dependent — value of funds locked in unsupported hardware wallet; cost of migration to software wallet includes key export, re-derivation, and potential downtime.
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

## Non-Guarantee 8: PQ Protocol Implementation Gaps

**Source:** security-target.md §4.15 / A3 Repair Specification §4.15  
**Property not promised:** PQ-specific implementation gaps (canary bypass, hybrid downgrade, agility abuse, supply-chain compromise, PQ signature forgery, witness capture/collusion) are not covered by the seven non-guarantees in the security target but represent real attack surface.

### Attack 8.1: ECDSA canary bypass → false confidence in classical curve break

- **Prerequisites:** Attacker forges or bypasses the ECDSA canary published at HARDFORK_BTS_PQ_1_TIME. Canary uses checksum-first RIPEMD-160 layout (Python decoder accepts checksum-last layout; core expects checksum-first). Mismatched parsers across repos create canary validation gaps.
- **Estimated cost:** $50,000–$500,000 (canary key generation, signature forgery, parser mismatch exploitation across C++/JS/Python).
- **Mitigation:** Canary values are deterministic and reproducible via RFC 6979. All three repos must use identical checksum-last parsing. Canary verification is part of wallet startup and hardfork gate checks.

### Attack 8.2: Hybrid downgrade → classical-only authority accepted as PQ

- **Prerequisites:** Attacker submits a hybrid transaction (tag 3) with corrupted or absent classical leg where the verifier only checks the PQ leg. Hybrid signature's classical leg is not independently verified against authority classical keys.
- **Estimated cost:** $100,000–$1,000,000 (requires understanding of hybrid signature construction, access to submit transactions, ability to craft malformed hybrid envelopes).
- **Mitigation:** `verify_authority()` checks both legs of hybrid signatures (tag 3). PQ leg digest uses `hybrid_leg_digest` (SHA-384 of domain || chain_id || tx_digest || classical_sig || key_id). Classical leg recovered from compact signature and matched against authority keys.

### Attack 8.3: Crypto-agility abuse → disabled all PQ schemes

- **Prerequisites:** Committee proposal disables all PQ signature schemes (tags 0-3) via `disabled_pq_schemes` cumulative OR. Tag 1 (ML-DSA-65 reserved) and tag 3 (commitment) count toward the disabled mask even though they're not usable for signatures, creating a false sense of coverage.
- **Estimated cost:** $1,000,000–$10,000,000 (supermajority committee control required to pass proposal disabling all PQ schemes).
- **Mitigation:** `validate()` rejects when all 4 tags (0x0F) disabled. Value-bearing scheme is tag 0 (ML-DSA-87) only; disabling tags 0,1,2 rejects. Governance floor prevents disabling last remaining scheme.

### Attack 8.4: 51% witness capture/collusion → chain halt or fork

- **Prerequisites:** Attacker controls or coerces 51%+ of active witnesses. Witnesses can refuse to produce blocks, censor transactions, or produce conflicting forks.
- **Estimated cost:** $10,000,000–$100,000,000 (witness vote acquisition, stake consolidation, legal/operational coercion).
- **Mitigation:** DPOS voting is public and stake-weighted. Witness rotation and removal mechanisms exist. Chain can recover via new witness election. PQ-signed checkpoints bound new-node sync.

### Attack 8.5: Supply chain compromise → malicious node/wallet binaries

- **Prerequisites:** Attacker compromises build infrastructure, GitHub release artifacts, or npm/PyPI publishing. Malicious binaries distributed to users exfiltrate keys or submit unauthorized transactions.
- **Estimated cost:** $1,000,000–$50,000,000 (build infrastructure compromise, signing key theft, supply chain infiltration).
- **Mitigation:** Dual LMS + ML-DSA-87 release signing, SBOM + CBOM per repo, npm provenance and PyPI trusted publishing, reproducible builds (3-builder Gitian-equivalent matrix), cosign keyless signatures.

### Attack 8.6: PQ signature forgery → unauthorized transaction acceptance

- **Prerequisites:** Attacker forges ML-DSA-87 signature (tag 0) or SLH-DSA signature (tag 2) that verifies against authority PQ key. Requires cryptanalytic break of FIPS 204/205 or implementation bug in signature verification.
- **Estimated cost:** $10,000,000–$500,000,000+ (no known practical attack on FIPS 204/205 as of 2026; cost scales with cryptanalytic breakthrough).
- **Mitigation:** Dual verification (ML-DSA-87 only; SLH-DSA deferred to Fork 2). NIST ACVP known-answer tests pin implementation. Exact-size signature validation rejects malformed envelopes.

---

## Cost Summary

| Attack ID | Targets Non-Guarantee | Estimated Cost | Feasibility (2026) |
|-----------|----------------------|----------------|---------------------|
| 1.1 | NG-1 (PQ1 memo HNDL) | $10,000,000+ | Not feasible (no CRQC) |
| 1.2 | NG-1 (classical memo HNDL) | $10,000,000+ | Not feasible (no CRQC) |
| 2.1 | NG-2 (active key theft) | $1,000–$100,000 | Feasible (malware/phishing common) |
| 2.2 | NG-2 (active+owner theft) | $10,000–$1,000,000 | Harder but feasible |
| 3.1 | NG-3 (SHA-384 break) | $5,000,000–$100,000,000 | No practical attack (cryptanalytic breakthrough required) |
| 3.2 | NG-3 (SHA-256 break) | $100,000–$10,000,000 | Plausible with large resources |
| 3.3 | NG-3 (SHA-512 break) | $10,000,000–$200,000,000 | No practical attack |
| 4.1 | NG-4 (fee manipulation) | $1,000,000–$50,000,000 | Governance risk, not technical |
| 4.2 | NG-4 (congestion DoS) | $500,000–$25,000,000 | Governance risk |
| 5.1 | NG-5 (JS timing attack) | $10,000–$100,000 | Feasible for browser JS |
| 5.2 | NG-5 (Node.js cache attack) | $50,000–$500,000 | Feasible with co-residency |
| 6.1 | NG-6 (HSM delay) | $100,000–$5,000,000 | Vendor-dependent |
| 6.2 | NG-6 (no HW wallet PQ) | User-dependent | Protocol does not gate on HW |
| 7.1 | NG-7 (brainkey compromise) | $1,000–$100,000 | Feasible if no extra_entropy |
| 7.2 | NG-7 (entropy reuse) | $10,000–$100,000 | Feasible if entropy reused |
| 8.1 | NG-8 (canary bypass) | $50,000–$500,000 | Feasible (parser mismatch across repos) |
| 8.2 | NG-8 (hybrid downgrade) | $100,000–$1,000,000 | Feasible (hybrid leg verification gap) |
| 8.3 | NG-8 (agility abuse) | $1,000,000–$10,000,000 | Governance risk (supermajority) |
| 8.4 | NG-8 (witness capture) | $10,000,000–$100,000,000 | Feasible (stake consolidation) |
| 8.5 | NG-8 (supply chain) | $1,000,000–$50,000,000 | Feasible (build/publish infrastructure) |
| 8.6 | NG-8 (PQ signature forgery) | $10,000,000–$500,000,000+ | No practical attack (FIPS 204/205 unbroken) |

---

## Relationship to Security Target

Each attack above maps one-to-one to a non-guarantee in
`docs/deliverable/security-target.md` (BTS-PQ-1 A3 §4.15). Implementers and auditors must not
assume any of the listed properties hold. Where a mitigation exists, it is
noted; where none exists (e.g., NG-5 JS non-constant-time, NG-6 HSM gap),
the limitation is intentional by design or runtime-bound.