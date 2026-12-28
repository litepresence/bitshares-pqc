# BTS-PQ-1 Security Target

This document enumerates eight non-guarantees: the seven declared in BTS-PQ-1 Base Specification §4.15 (A3 Repair Specification §4.15), plus Phase 1 stall risk in §8.
Each item states a property the protocol does **not** promise. Implementers and auditors must not assume these properties hold.

---

## 1. Historical Memos Eventually Public (SNDL Cannot Be Undone)

**Non-guarantee:** Memos recorded before fork activation via the PQ1 registry (or classical memos) cannot be retroactively protected. A harvest-now-decrypt-later adversary who records traffic or registry entries can decrypt them after the fork if they break ML-KEM-1024 or secp256k1 ECDH.

**Rationale:** The PQ1 registry uses `custom_operation` (consensus-neutral). No fork-gated rule rejects or rewrites pre-fork PQ memos. The registry is a best-effort mitigation deployed months before the hard fork.

**Mitigation:** Users who require forward secrecy must wait for fork activation and on-chain PQ memo enforcement, or use out-of-band key exchange.

---

## 2. Stolen Active Key Can Spend Liquid Funds

**Non-guarantee:** A compromised active private key can authorize transfers and other liquid-fund operations unless the account is enrolled in a protected profile (BSIP-150) with vault mode and guardian quorum, or the owner authority is explicitly separated with delayed owner changes.

**Rationale:** The active authority is designed for operational liquidity. The protocol does not retroactively nullify signatures from a key that was valid at signing time. Protected profiles and vault modes are opt-in governance features.

**Mitigation:** Enroll high-value accounts in protected profile (BSIP-150) with guardian multisig and vault withdrawal delays. Use cold storage for owner authority.

---

## 3. Single Broken Hash Family Survivability

**Non-guarantee:** The protocol's cryptographic security depends on hash-family separation (BSIP-151). If a single hash family (SHA-256, SHA-384, SHA-512) is broken, security survives **only where family separation was actually applied**. Uses of a single hash without domain separation inherit its full risk.

**Rationale:** BSIP-151 mandates SHA-384 for CNSA 2.0 aligned uses (key derivation, base58 checksums, state anchor, HKDF), SHA-256 for memo checksums and block digests, SHA-512 for legacy wallet compatibility. A break of SHA-384 would affect key derivation and state anchor; a break of SHA-256 would affect memo checksums and block IDs.

**Mitigation:** Domain separation is applied per BSIP-151 (prefix strings: "BTS-PQ-memo-v1", "BTS-PQ-P2P/v1", "BTS-PQ-BLOCK/v1", "BTS-PQ-HYBRID/v1"). Auditors must verify each use site uses the correct prefix.

---

## 4. Governance Can Change Fees and Limits Within Floor

**Non-guarantee:** The governance invariant floor (committee_member_evaluator.cpp) prevents disabling the last PQ scheme, re-enabling ECDSA after sunset, and stranding funds. However, fees, operation limits, maintenance intervals, and other numeric parameters **can still be changed** by committee vote within those floors.

**Rationale:** The floor is a boundary, not a freeze. Governance retains authority to adapt economic parameters (fee schedules, block size limits, witness pay) as long as the invariant floor is respected.

**Mitigation:** Stakeholders must monitor committee proposals for fee/limit changes. Exchanges and custodians should track `chain_parameters` for operational impact.

---

## 5. Pure-JS PQ Signing Not Constant-Time

**Non-guarantee:** PQ signing operations in bitshares-js (using `@noble/post-quantum`) are **not constant-time** and are limited to verification and low-value hot wallets. The browser/WASM runtime does not provide timing-attack resistance guarantees.

**Rationale:** The `@noble/post-quantum` library implements ML-DSA-87/SLH-DSA in pure JavaScript/WASM. Browser JIT compilation, garbage collection, and side channels (cache, branch prediction) prevent constant-time execution guarantees. This is a runtime limitation, not a library bug.

**Scope:** C++ `fc` layer (OpenSSL/AWS-LC backends) provides constant-time execution per FIPS 140-3. Python `cryptography` backend (AWS-LC) also provides it. The JS non-guarantee applies only to `@noble/post-quantum` in browser/Node.js.

**Mitigation:** High-value accounts must use C++ `cli_wallet` or Python `bitshares` for signing. JS should be used for transaction construction, broadcast, and verification only.

---

## 6. Hardware Security Modules and Hardware Wallets Have PQ Firmware Gap

**Non-guarantee:** No production HSM or hardware wallet (Ledger, Trezor, Coldcard, etc.) currently supports ML-DSA-87, ML-KEM-1024, or SLH-DSA firmware for BTS-PQ-1. The protocol's release signing (LMS + ML-DSA-87 dual) uses SoftHSM as a bridge; account-level PQ signing requires custom firmware.

**Rationale:** PQ algorithms (FIPS 203/204/205) are new; vendor firmware cycles are 12-24 months. The BTS-PQ-1 spec anticipates this gap and the dual LMS+ML-DSA release signing architecture works without HSMs during transition.

**Mitigation:** Use SoftHSM (software HSM) for release signing during transition. Custodians must evaluate HSM vendor roadmaps for PQ support. Account-level signing uses software keys (C++ cli_wallet, Python bitshares) until vendor firmware is available.

---

## 7. Hybrid Signature Independence Relies on Key Derivation

**Non-guarantee:** A hybrid signature (classical secp256k1 + ML-DSA-87) is only as cryptographically independent as its key derivation. If both legs derive from the same brainkey seed without independent entropy, a compromise of the seed breaks both legs simultaneously. The independent-entropy option (HKDF `extra_entropy` parameter) exists for this reason but is not mandatory.

**Rationale:** BSIP-138 derives PQ keys from brainkey via HKDF-SHA-384 with role info. Without user-supplied independent entropy, `mldsa_seed` and `mlkem_seed` are deterministically derived from the same `brainkey + chain_id`. A seed compromise exposes both classical and PQ legs.

**Mitigation:** High-value accounts should supply 32 bytes of independent entropy (CSPRNG) during key derivation via the `extra_entropy` parameter in `derive_pq_keys_from_brainkey()` (C++, JS, Python). This domain-separates the PQ seeds from the brainkey.

---

## 8. Phase 1 Stall Risk Extends Quantum-Vulnerable Window

**Non-guarantee:** If Phase 1 (wire integrity: PQ variant types, authority wire format, PQ memo format, P2P transport, hard fork gating) slips beyond its planned window, the legacy chain continues operating with secp256k1 ECDSA/ECDH, leaving the harvest-now-decrypt-later (SNDL) memo window open and providing no PQ authority migration path.

**Rationale:** Phase 0 (test build, constant-time ECDH, submodule pins, citation ledger, formal model) establishes the baseline. Phase 1 contains the wire-breaking changes that cannot be incrementally deployed. A delay in Phase 1 means:
- PQ1 interim memo registry remains the only PQ path (no fork-gated PQ memos)
- No PQ authority format exists for on-chain migration
- P2P transport remains classical-only (no bidirectional KEM handshake)
- Hard fork gate cannot activate without wire format readiness

**Measurable Exit Criteria (Task 0.7):** Phase 1 gate requires:
1. All wire tests pass byte-identical across C++, JS, Python (AX-R3/R4/R5, AX-J1)
2. PQ variant serialization round-trips for all 80 operation tags
3. P2P bidirectional KEM handshake verified against interop matrix (WP-X3)
4. Hard fork gate rejects legacy peers when `pq_required=true`
5. State hash at fork boundary computed and cross-verified (AX-R10)

**Mitigation:** Deploy PQ1 memo registry immediately (JS/Python SDKs) to close SNDL window for new memos. Accept Phase 1 timeline as gate-dependent, not calendar-dependent. Each phase gate has explicit acceptance criteria (AX-*); a slip extends the quantum-vulnerable window proportionally.

---

## Retraction Log

See `docs/retractions.md` for the complete retraction log covering all deviations from prior specifications (A1 pi314x adoption, A2 PR #2869 adoption) and the adjudications recorded in the A3 Repair Specification.

Run `python3 tooling/check_retractions.py` to verify the retraction log against the current spec.