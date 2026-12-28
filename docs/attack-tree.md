# BTS-PQ-1 Priced Attack Tree

This document prices attacks against the **eight** non-guarantees declared in
`docs/deliverable/security-target.md`. Sections 1-7 are the seven non-guarantees
in BTS-PQ-1 Base Specification §4.15 / A3 Repair Specification §4.15. Section 8
covers the eighth non-guarantee, Phase 1 stall risk. Section 9 covers
implementation gaps beyond the security target (canary, hybrid downgrade,
agility, witness capture, supply chain, signature forgery).

Each row states the prerequisite, order-of-magnitude cost in USD, as-built
mitigation, and the enforcing source location. Costs reflect attacker resource
requirements (hardware, time, expertise) in 2026. They are not guarantees.

## As-built configuration used for pricing

- Dual PQ verification is **on by default** in the core build:
  `repos/bitshares-core/CMakeLists.txt:253` sets
  `FC_PQ_REQUIRE_DUAL_VERIFIER=ON`. The fc library option defaults to OFF at
  `repos/bitshares-core/libraries/fc/CMakeLists.txt:308`; a build that
  overrides the core default to OFF runs the single OpenSSL verifier.
- With dual verification required and unavailable at runtime, PQ authority
  weight is skipped (fail closed): `repos/bitshares-core/libraries/protocol/transaction.cpp:233-236`.
- Hybrid tag 3 verifies both the ML-DSA-87 leg and the recovered classical
  secp256k1 leg against the authority: `repos/bitshares-core/libraries/protocol/transaction.cpp:290-334`.
  The hybrid PQ digest is
  `SHA-384("BTS-PQ-HYBRID/v1" || chain_id || tx_digest || classical_sig || key_id)`:
  `repos/bitshares-core/libraries/protocol/include/graphene/protocol/pq_authorization.hpp:24-84`
  and `repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp:155-158`.
- PQ key identity is `SHA-384(tag || data)[:32]`:
  `repos/bitshares-core/libraries/protocol/pq_key.cpp:117-125`.
- The ECDSA canary is an off-chain verification tool
  (`tooling/pq_canary.py:50-82`, `repos/bitshares-js/lib/ecc/src/pq_canary.js`,
  `repos/python-bitshares/bitsharesbase/pq/canary.py`). `chain_parameters`
  reserves optional canary fields
  (`repos/bitshares-core/libraries/protocol/include/graphene/protocol/chain_parameters.hpp:110-111`),
  but no consensus evaluator reads them. Emergency sunset is a committee
  one-way latch (`repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:114-140`,
  `repos/bitshares-core/libraries/chain/db_block.cpp:1123-1160`).

---

## Non-Guarantee 1: Historical Memos Eventually Public (SNDL Cannot Be Undone)

**Source:** security-target.md §1
**Property not promised:** Memos recorded before fork activation via the PQ1 registry (or classical memos) cannot be retroactively protected. A harvest-now-decrypt-later adversary who records traffic or registry entries can decrypt them after the fork if they break ML-KEM-1024 or secp256k1 ECDH.

### Attack 1.1: Harvest PQ1 registry entries, break ML-KEM-1024 post-fork

- **Prerequisites:** Record all PQ1 `custom_operation` registry entries before HARDFORK_BTS_PQ_1_TIME. Access to a cryptanalytically relevant quantum computer capable of attacking ML-KEM-1024.
- **Estimated cost:** $50,000,000+ (fault-tolerant quantum computer with lattice cryptanalysis capability beyond current state of the art; ML-KEM-1024 targets AES-256 equivalent security) plus recording infrastructure (~$100,000).
- **Cost basis:** NIST PQC security strength categories; no known quantum speedup for lattice problems beyond Grover's square-root factor.
- **Mitigation:** PQ1 registry is consensus-neutral and best-effort; users requiring forward secrecy wait for fork activation and on-chain PQ memo enforcement or use out-of-band key exchange. PQ memo context is domain-separated (`repos/bitshares-core/libraries/protocol/pq_memo.cpp:22-47`). Registry custom ops are gated behind PQ serialization activation (`repos/bitshares-core/libraries/chain/include/graphene/chain/custom_evaluator.hpp:44-47`).

### Attack 1.2: Passive network capture of classical memos, break secp256k1 ECDH

- **Prerequisites:** Passive network access to observe classical ECIES memos pre-fork. Cryptanalytically relevant quantum computer to run Shor's algorithm on secp256k1.
- **Estimated cost:** $5,000,000-$20,000,000 (fault-tolerant quantum computer for Shor on secp256k1, lower than lattice attack on ML-KEM-1024; plus passive tap infrastructure ~$50,000).
- **Cost basis:** NIST IR 8240 / PQC migration timelines; Shor's algorithm gives exponential speedup for discrete log.
- **Mitigation:** Classical memos have no forward secrecy. SNDL is inherent to the legacy design; users requiring forward secrecy migrate to on-chain PQ memos post-fork (`repos/bitshares-core/libraries/protocol/pq_memo.cpp:169-191`).

### Attack 1.3: Memo-registry hijack or impersonation

- **Prerequisites:** Attacker tries to publish or rotate a `registry_object` memo key for an account they do not control, or a client resolves a registry entry without checking the out-of-band fingerprint.
- **Estimated cost:** $1,000-$100,000 (requires victim active/owner key compromise, or a client that ignores the fingerprint). Direct registry impersonation without victim authorization is blocked.
- **Cost basis:** Same phishing/malware/insider costs as active-key theft; no zero-cost on-chain impersonation path found.
- **Mitigation:** Registry custom operations require PQ serialization activation (`repos/bitshares-core/libraries/chain/include/graphene/chain/custom_evaluator.hpp:44-47`). The payload account must equal the custom-operation payer or be in `required_auths` (`custom_evaluator.hpp:128-133`). `account_update` cannot set, clear, or rotate `pq_memo_key` (`repos/bitshares-core/libraries/chain/account_evaluator.cpp:401-423`). Rotation goes through owner-authorized `account_migrate_pq`, which updates the account and registry in one nested transaction (`account_evaluator.cpp:700-750`). Residual risk: `witness_quorum` is stored as opaque bytes without signature verification (`custom_evaluator.hpp:96-107,139-149`); clients must verify the fingerprint out of band (`repos/bitshares-js/lib/chain/registry-client.js`, `repos/python-bitshares/bitsharesbase/pq/registry_client.py`).

---

## Non-Guarantee 2: Stolen Active Key Can Spend Liquid Funds

**Source:** security-target.md §2
**Property not promised:** A compromised active private key can authorize transfers and other liquid-fund operations unless the account is enrolled in a protected profile (BSIP-150) with vault mode and guardian quorum, or the owner authority is separated with delayed owner changes.

### Attack 2.1: Active key theft -> unauthorized transfer

- **Prerequisites:** Compromise of an account's active private key (malware, phishing, insider, backup leak). Target account holds liquid BTS/assets without protected profile or vault mode.
- **Estimated cost:** $1,000-$100,000 depending on target value.
- **Mitigation:** Enroll high-value accounts in protected profile (BSIP-150) with guardian multisig and vault withdrawal delays; use cold storage for owner authority. As built, protected profile requires the committee one-way latch (`repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:115-150`); vault-mode outgoing transfers are rejected while guardian quorum infrastructure is absent (`repos/bitshares-core/libraries/chain/transfer_evaluator.cpp:105-117`). Outside protected profile, active-key compromise spends liquid funds by design.

### Attack 2.2: Active key theft -> owner change (if no protected profile)

- **Prerequisites:** Compromise of both active and owner keys (or owner key only). No protected profile on target account.
- **Estimated cost:** $10,000-$1,000,000 (full key compromise is harder).
- **Mitigation:** With `pq_protected_profile_active` and an account profile, immediate owner authority changes are rejected (`repos/bitshares-core/libraries/chain/account_evaluator.cpp:425-436`). Without that latch/profile, owner-key compromise controls the account.

---

## Non-Guarantee 3: Single Broken Hash Family Survivability

**Source:** security-target.md §3
**Property not promised:** Cryptographic security depends on hash-family separation (BSIP-151). If a single hash family (SHA-256, SHA-384, SHA-512) is broken, security survives only where family separation was applied.

### Attack 3.1: SHA-384 break -> key derivation / state anchor compromise

- **Prerequisites:** Practical collision or preimage attack on SHA-384. Affects HKDF-SHA-384 key derivation (ML-DSA, ML-KEM seeds from brainkey), base58 PQ key checksums, PQ memo KDF, P2P session key derivation, hybrid digest.
- **Estimated cost:** $5,000,000-$100,000,000 (cryptanalytic breakthrough; no practical attack as of 2026).
- **Mitigation:** Domain separation per BSIP-151: memo context `"BTS-PQ-memo-v1"` (`repos/bitshares-core/libraries/protocol/pq_memo.cpp:22-47`), P2P `"BTS-PQ-P2P/v1"` (`repos/bitshares-core/libraries/fc/src/crypto/hybrid.cpp:194-202`), brainkey `"BTS-PQ-v1"` (`hybrid.cpp:214-216`), block `"BTS-PQ-BLOCK/v1"` (`repos/bitshares-core/libraries/protocol/block.cpp:102-106`), hybrid `"BTS-PQ-HYBRID/v1"` (`repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp:155-158`), PQ key identity `SHA-384(tag || data)[:32]` (`repos/bitshares-core/libraries/protocol/pq_key.cpp:117-125`).

### Attack 3.2: SHA-256 break -> memo checksum / block ID / witness digest forgery

- **Prerequisites:** Practical collision/preimage attack on SHA-256. Affects 4-byte memo checksums (authenticated inside AES-256-GCM), block IDs, classical witness signing digests, `pq_leg_digest` base hash.
- **Estimated cost:** $100,000-$10,000,000 (large-scale resources for practical collision/preimage).
- **Mitigation:** Memo checksum is inside the AES-256-GCM plaintext, so forgery also requires breaking GCM (`repos/bitshares-core/libraries/protocol/pq_memo.cpp:179-191,282-291`). PQ key identity and PQ signatures do not use SHA-256 alone: `key_id()` is SHA-384 (see 3.1) and ML-DSA-87 signs the per-key digest (`repos/bitshares-core/libraries/protocol/transaction.cpp:242-254`). Block PQ digest is domain-separated (`repos/bitshares-core/libraries/protocol/block.cpp:102-106`).

### Attack 3.3: SHA-512 break -> legacy wallet compatibility / brainkey derivation

- **Prerequisites:** Practical attack on SHA-512. Affects legacy wallet `password_checksum` and classical brainkey -> secp256k1 derivation.
- **Estimated cost:** $10,000,000-$200,000,000 (no practical preimage attack as of 2026).
- **Mitigation:** Legacy wallet import path (`kdf_identifier=0`) uses SHA-512; new wallets use Argon2id + AES-256-GCM (`repos/bitshares-core/libraries/wallet/wallet.cpp:764-765,852-853`). PQ brainkey derivation uses HKDF-SHA-384 (`repos/bitshares-core/libraries/fc/src/crypto/hybrid.cpp:214-216`).

---

## Non-Guarantee 4: Governance Can Change Fees and Limits Within Floor

**Source:** security-target.md §4
**Property not promised:** The governance invariant floor prevents disabling the last approved PQ scheme, re-enabling ECDSA after sunset, and stranding funds. Fees, operation limits, maintenance intervals, and other numeric parameters can still change by committee vote within those floors.

### Attack 4.1: Fee schedule manipulation -> economic disruption

- **Prerequisites:** Committee proposal changing `price_per_kbyte`, PQ operation fee parameters, or witness pay. Requires committee/witness supermajority.
- **Estimated cost:** $1,000,000-$50,000,000 (stake acquisition and coordination).
- **Mitigation:** Committee votes are public. Parameter validation enforces floors and bounds (`repos/bitshares-core/libraries/protocol/chain_parameters.cpp:82-170`). Disabling the approved ML-DSA-87 scheme (tag 0) is rejected (`repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:179-200`; `chain_parameters.cpp:120-128`).

### Attack 4.2: Block size / operation limit reduction -> DoS via congestion

- **Prerequisites:** Committee vote to reduce `maximum_block_size` or `maximum_transaction_size`, or to set the PQ signature byte budget to a value that makes large PQ transactions uneconomical.
- **Estimated cost:** $500,000-$25,000,000 (supermajority committee vote).
- **Mitigation:** Parameter changes require maintenance interval and public review. `maximum_signature_data_size` must be 0 (unlimited) or at least 4660 bytes (one ML-DSA-87 signature) (`repos/bitshares-core/libraries/protocol/chain_parameters.cpp:158-167`), enforced per block (`repos/bitshares-core/libraries/chain/db_block.cpp:950-960` region; block-level byte budget in `db_block.cpp`).

---

## Non-Guarantee 5: Pure-JS PQ Signing Not Constant-Time

**Source:** security-target.md §5
**Property not promised:** PQ operations in bitshares-js (using `@noble/post-quantum`) are not constant-time and are limited to verification and low-value hot wallets. Browser/WASM timing resistance is not guaranteed.

### Attack 5.1: Timing side-channel on ML-DSA-87 signing in browser

- **Prerequisites:** Victim uses bitshares-js in a browser to sign a high-value transaction with ML-DSA-87. Attacker measures JavaScript execution time.
- **Estimated cost:** $10,000-$100,000 (browser timing attack expertise, target access).
- **Mitigation:** JS defaults to the `high-value` policy tier, which blocks `@noble/post-quantum` signing (`repos/bitshares-js/lib/ecc/src/pq.js:58-92`). High-value accounts must use C++ `cli_wallet` or Python `bitshares`; JS is for construction, broadcast, and verification.

### Attack 5.2: Cache side-channel on ML-KEM-1024 encapsulation in Node.js

- **Prerequisites:** Co-resident Node.js process or container on the same hardware as the victim's bitshares-js service.
- **Estimated cost:** $50,000-$500,000 (cache attack setup, co-residency via cloud scheduling).
- **Mitigation:** Do not use JS for high-value PQ encapsulation. Use C++ or Python backends (`repos/python-bitshares/bitsharesbase/pq/cryptography.py:1-12`).

---

## Non-Guarantee 6: Hardware Security Modules and Hardware Wallets Have PQ Firmware Gap

**Source:** security-target.md §6
**Property not promised:** No production HSM or hardware wallet currently supports ML-DSA-87, ML-KEM-1024, or SLH-DSA firmware for BTS-PQ-1. Release signing uses SoftHSM as a bridge; account-level PQ signing requires software keys or custom firmware.

### Attack 6.1: HSM vendor delay -> forced software key use for custodians

- **Prerequisites:** Custodian requires HSM-backed PQ signing for compliance. Vendor firmware release is delayed 12-24 months after activation.
- **Estimated cost:** $100,000-$5,000,000 (custodian operational cost, software key downgrade, vendor delay).
- **Mitigation:** Release signing uses SoftHSM (software PKCS#11 token) with dual LMS + ML-DSA-87 signatures during transition; deviation is documented in `docs/release-signing-softhsm-deviation.md:1-55`. Account-level signing uses software keys in C++/Python. Custodians must evaluate vendor roadmaps and SLAs.

### Attack 6.2: Hardware wallet vendor never supports PQ -> user locked out

- **Prerequisites:** User holds high-value BTS in a hardware wallet. Vendor discontinues support or never releases PQ firmware.
- **Estimated cost:** User-dependent (value of funds locked; migration downtime).
- **Mitigation:** Protocol does not require hardware wallet support for on-chain operations. Users can migrate to software wallets (C++/Python) for PQ signing; activation is not gated on hardware support.

---

## Non-Guarantee 7: Hybrid Signature Independence Relies on Key Derivation

**Source:** security-target.md §7
**Property not promised:** A hybrid signature (classical secp256k1 + ML-DSA-87) is only as independent as its key derivation. If both legs derive from the same brainkey seed without independent entropy, compromising the seed breaks both legs. The independent-entropy option exists but is not mandatory.

### Attack 7.1: Brainkey compromise -> both classical and PQ legs broken

- **Prerequisites:** Attacker obtains the user's brainkey (phishing, keylogger, backup leak). User derived PQ keys deterministically from brainkey without `extra_entropy`.
- **Estimated cost:** $1,000-$100,000 (phishing, keylogger, backup leak).
- **Mitigation:** High-value accounts should supply 32 bytes of independent CSPRNG entropy via `extra_entropy` in `derive_pq_keys_from_brainkey()` (C++, JS, Python). PQ seeds use HKDF-SHA-384 with `role_info = "BTS-PQ-v1" || varuint(account_index) || role` (`repos/bitshares-core/libraries/fc/src/crypto/hybrid.cpp:214-216`; `repos/bitshares-core/libraries/wallet/wallet.cpp:182`).

### Attack 7.2: Independent entropy reuse across accounts -> cross-account PQ key compromise

- **Prerequisites:** User reuses the same `extra_entropy` value for multiple accounts. Attacker compromises one account's PQ key and derives the shared entropy, then derives other accounts' PQ keys.
- **Estimated cost:** $10,000-$100,000 (requires access to one account's PQ key plus entropy value).
- **Mitigation:** `extra_entropy` must be unique per account derivation; generate fresh 32-byte CSPRNG entropy per call. C++/JS/Python implementations document this requirement (`repos/bitshares-core/libraries/wallet/include/graphene/wallet/wallet_structs.hpp:367`, `repos/bitshares-core/libraries/fc/include/fc/crypto/hybrid.hpp:89`).

---

## Non-Guarantee 8: Phase 1 Stall Risk Extends Quantum-Vulnerable Window

**Source:** security-target.md §8
**Property not promised:** The protocol does not promise a fixed calendar deadline for Phase 1. If Phase 1 slips, the live chain continues with secp256k1 ECDSA/ECDH and an open harvest-now-decrypt-later memo window.

### Attack 8.1: Extended SNDL capture window during Phase 1 slip

- **Prerequisites:** Phase 1 readiness gates slip while users continue sending classical memos or publish PQ1 registry entries. Adversary records traffic/registry entries and later runs Shor against secp256k1 or a lattice attack against ML-KEM-1024.
- **Estimated cost:** $5,000,000-$50,000,000+ (cryptanalytic computer plus recording infrastructure, same basis as Attacks 1.1 and 1.2); the incremental cost of the slip is the additional recorded memo volume over the delay.
- **Mitigation:** PQ1 interim memo registry in JS/Python SDKs closes the window for new memos without waiting for the fork (`docs/deliverable/BSIP-139-pq-memo-format.md`; `repos/bitshares-js/lib/ecc/src/pq_memo.js`, `repos/python-bitshares/bitsharesbase/pq/memo.py`). Gate G1 activates on readiness, not calendar dates (`AGENTS.md`, "Urgency and Constraints"); each phase gate has explicit AX acceptance criteria.

### Attack 8.2: Migration path absent while Phase 1 is incomplete

- **Prerequisites:** Phase 1 does not ship PQ variant types, PQ authority wire format, or the state anchor. Users cannot migrate authorities on chain and remain on classical keys.
- **Estimated cost:** Not directly priced in USD; the exposure is the value held under classical-only authorities for the duration of the slip.
- **Mitigation:** Phase 1 items are gated by AX-R3/R4/R5/R10 and AX-J1; state hash at the fork boundary is regenerated and compared by `wire_corpus_tests/gov18_state_hash_at_hardfork_boundary` (`repos/bitshares-core/build/evidence/state-hash-at-hf.json`).

---

## Implementation Gaps Beyond the Security Target

**Source:** implementation review; gaps not listed in security-target.md
**Property not promised:** PQ-specific implementation gaps (canary response, hybrid downgrade, agility abuse, supply-chain compromise, signature forgery, witness capture) represent real attack surface beyond the eight non-guarantees in the security target.

### Attack 9.1: ECDSA canary bypass -> false confidence in classical curve break

- **Prerequisites:** Attacker tampers with the off-chain canary verifier or prevents it from running. The canary is advisory: no consensus evaluator reads `pq_canary_*` chain parameters.
- **Estimated cost:** $1,000-$50,000 (local/CI tamper or monitoring suppression). Forging the canary signature itself requires breaking secp256k1 (see Attack 1.2).
- **Mitigation:** Canary verification is reproducible via RFC 6979 in `tooling/pq_canary.py:50-82`, `repos/bitshares-js/lib/ecc/src/pq_canary.js`, and `repos/python-bitshares/bitsharesbase/pq/canary.py`; `tooling/pq_canary.py --fail` is a CI self-test. Emergency sunset is a one-way committee latch (`repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:114-140`) and sunset guard runs regardless of skip flags (`repos/bitshares-core/libraries/chain/db_block.cpp:1123-1160`). Because the canary is not a consensus gate, operators must run it; do not price it as automatic chain protection.

### Attack 9.2: Hybrid downgrade -> classical-only authority accepted as PQ

- **Prerequisites:** Attacker submits a tag-3 hybrid transaction with a corrupted or absent classical leg, or relies on a build that disabled the dual verifier and a bug in one verifier.
- **Estimated cost:** $100,000-$1,000,000 (implementation-bug search against a single verifier or dual-verifier wiring), or $10,000,000-$500,000,000+ for cryptanalytic ML-DSA-87 forgery.
- **Cost basis:** At default core configuration, both legs are checked (`transaction.cpp:290-334`): the ML-DSA-87 leg verifies `hybrid_leg_digest` and the recovered classical public key must be in `auth.key_auths`. Dual verification is default ON in core (`CMakeLists.txt:253`) and fails closed when unavailable (`transaction.cpp:233-236`). If a build overrides `FC_PQ_REQUIRE_DUAL_VERIFIER=OFF` (fc default at `libraries/fc/CMakeLists.txt:308`), only the OpenSSL verifier runs, so a single-backend implementation bug becomes the cheap path.
- **Mitigation:** Both-leg verification and hybrid digest binding in `repos/bitshares-core/libraries/protocol/transaction.cpp:290-334` and `repos/bitshares-core/libraries/protocol/src/pq_authorization.cpp:155-158`; dual-verifier option ON at `repos/bitshares-core/CMakeLists.txt:253`; disagreement handling in `repos/bitshares-core/libraries/fc/src/crypto/pq_verifier.cpp:188-210`.

### Attack 9.3: Crypto-agility abuse -> disabled all PQ schemes

- **Prerequisites:** Committee proposal disables PQ signature schemes via `disabled_pq_schemes`.
- **Estimated cost:** $1,000,000-$10,000,000 (supermajority committee control).
- **Mitigation:** Unknown bits rejected; disabling is monotonic; the approved ML-DSA-87 scheme (tag 0) cannot be disabled (`repos/bitshares-core/libraries/chain/committee_member_evaluator.cpp:179-200`; `repos/bitshares-core/libraries/protocol/chain_parameters.cpp:120-128`). Disabling a scheme also scans active accounts for stranded authorities (`committee_member_evaluator.cpp:201-230` region).

### Attack 9.4: 51% witness capture/collusion -> chain halt or fork

- **Prerequisites:** Attacker controls or coerces 51%+ of active witnesses.
- **Estimated cost:** $10,000,000-$100,000,000 (stake acquisition, coordination, legal/operational cost).
- **Mitigation:** DPOS voting is public and stake-weighted; witness rotation and removal exist. Post-activation witnesses must register a PQ signing key (`repos/bitshares-core/libraries/chain/witness_evaluator.cpp:38-55`; `repos/bitshares-core/libraries/chain/db_block.cpp:554,1318-1334`), and blocks carry a PQ witness signature (`db_block.cpp:795-805,1330-1334`). PQ-signed checkpoints bound new-node sync.

### Attack 9.5: Supply chain compromise -> malicious node/wallet binaries

- **Prerequisites:** Attacker compromises build infrastructure, GitHub release artifacts, or npm/PyPI publishing.
- **Estimated cost:** $1,000,000-$50,000,000 (build infrastructure compromise, signing key theft, supply chain infiltration).
- **Mitigation:** Dual LMS + ML-DSA-87 release signing (`tooling/release_sign.py`, `repos/bitshares-core/.github/workflows/release-sign.yml`), SBOM + CBOM per repo, npm provenance and PyPI trusted publishing, reproducible-build CI job. Residual: release-signing keys are held in SoftHSM, not a hardware HSM (`docs/release-signing-softhsm-deviation.md`).

### Attack 9.6: PQ signature forgery -> unauthorized transaction acceptance

- **Prerequisites:** Attacker forges an ML-DSA-87 signature that verifies against an authority PQ key, or exploits an implementation bug in signature verification.
- **Estimated cost:** $10,000,000-$500,000,000+ (no practical attack on FIPS 204/205 as of 2026; cost scales with cryptanalytic breakthrough).
- **Mitigation:** ML-DSA-87 verification through `pq_codec_registry` with exact signature size checks (`repos/bitshares-core/libraries/protocol/transaction.cpp:257-260,335-341`); authority PQ key type must be tag 0 (`transaction.cpp:258`); NIST ACVP KATs pin the implementation; dual verification with disagreement detection (`repos/bitshares-core/libraries/fc/src/crypto/pq_verifier.cpp:188-210`).

---

## Cost Summary

| Attack ID | Targets Non-Guarantee | Estimated Cost | Feasibility (2026) |
|-----------|----------------------|----------------|---------------------|
| 1.1 | NG-1 (PQ1 memo HNDL) | $50,000,000+ | Not feasible (no CRQC) |
| 1.2 | NG-1 (classical memo HNDL) | $5,000,000-$20,000,000 | Not feasible (no CRQC) |
| 1.3 | NG-1 (memo-registry hijack) | $1,000-$100,000 | Requires victim key compromise or client ignoring fingerprint; direct impersonation blocked |
| 2.1 | NG-2 (active key theft) | $1,000-$100,000 | Feasible (malware/phishing) |
| 2.2 | NG-2 (active+owner theft) | $10,000-$1,000,000 | Harder but feasible without protected profile |
| 3.1 | NG-3 (SHA-384 break) | $5,000,000-$100,000,000 | No practical attack |
| 3.2 | NG-3 (SHA-256 break) | $100,000-$10,000,000 | Plausible with large resources; memo checksum also inside GCM |
| 3.3 | NG-3 (SHA-512 break) | $10,000,000-$200,000,000 | No practical attack |
| 4.1 | NG-4 (fee manipulation) | $1,000,000-$50,000,000 | Governance risk |
| 4.2 | NG-4 (congestion DoS) | $500,000-$25,000,000 | Governance risk |
| 5.1 | NG-5 (JS timing attack) | $10,000-$100,000 | Blocked by default high-value tier; feasible only if tier enabled |
| 5.2 | NG-5 (Node.js cache attack) | $50,000-$500,000 | Feasible with co-residency |
| 6.1 | NG-6 (HSM delay) | $100,000-$5,000,000 | Vendor-dependent |
| 6.2 | NG-6 (no HW wallet PQ) | User-dependent | Protocol does not gate on hardware |
| 7.1 | NG-7 (brainkey compromise) | $1,000-$100,000 | Feasible if no `extra_entropy` |
| 7.2 | NG-7 (entropy reuse) | $10,000-$100,000 | Feasible if entropy reused |
| 8.1 | NG-8 (Phase 1 stall SNDL) | $5,000,000-$50,000,000+ | Feasible only after CRQC; exposure grows with slip |
| 8.2 | NG-8 (no migration path during slip) | User-value dependent | Gate-dependent timeline; no fixed date |
| 9.1 | Gap (canary bypass) | $1,000-$50,000 | Off-chain tooling tamper; not consensus-enforced |
| 9.2 | Gap (hybrid downgrade) | $100,000-$1,000,000 (bug) / $10M-$500M+ (forgery) | Low at default dual-verifier ON; medium if build disables dual verifier |
| 9.3 | Gap (agility abuse) | $1,000,000-$10,000,000 | Governance risk; tag 0 cannot be disabled |
| 9.4 | Gap (witness capture) | $10,000,000-$100,000,000 | Feasible (stake consolidation) |
| 9.5 | Gap (supply chain) | $1,000,000-$50,000,000 | Feasible (build/publish infrastructure); SoftHSM residual |
| 9.6 | Gap (PQ signature forgery) | $10,000,000-$500,000,000+ | No practical attack (FIPS 204/205 unbroken) |

---

## Relationship to Security Target

Sections 1-8 map one-to-one to the eight non-guarantees in
`docs/deliverable/security-target.md` (seven from BTS-PQ-1 A3 §4.15 plus
Phase 1 stall risk). Section 9 maps to implementation gaps beyond that list.
Implementers and auditors must not assume any listed property holds. Where a
mitigation exists, the enforcing source location is cited; where none exists
(NG-5 JS non-constant-time, NG-6 HSM/hardware gap), the limitation is
intentional by design or runtime-bound.
