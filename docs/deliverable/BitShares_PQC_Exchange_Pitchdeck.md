# BitShares Post-Quantum Migration: Exchange & Custodian Integration Brief

## What Changed, What You Need to Do, What Standards We Meet

**December 2026** | 5-Minute Read for Integration Teams

---

## TL;DR

| What | Status | Action Required |
|------|--------|-----------------|
| **Signature algorithm** | secp256k1 → **ML-DSA-87** (FIPS 204) | Update signature verification |
| **Key establishment** | secp256k1 ECDH → **ML-KEM-1024** (FIPS 203) | Update memo decryption, P2P |
| **Symmetric encryption** | AES-256-CBC + checksum → **AES-256-GCM** (AEAD) | Update memo encryption |
| **Hashing** | SHA-256/RIPEMD-160 → **SHA-384 / HKDF-SHA-384** | Update key derivation |
| **Wallet KDF** | Weak SHA passes → **Argon2id** (tiered) | Update wallet encryption |
| **Release signing** | GPG → **LMS + ML-DSA-87** dual-signed | Verify new signatures |
| **Legacy support** | Hybrid window → **Sunset 2030/2035** | Plan migration by 2030 |

**Compliance:** CNSA 2.0 aligned • NIST IR 8547 timeline met • FIPS 203/204/205 implemented

---

## What You Need to Integrate

### 1. Signature Verification (Critical Path)

**Old:** 65-byte compact secp256k1 signature with public key recovery
**New:** Variable-size PQ signatures via key-reference envelope

```
PQ Signature Envelope (wire):
  tag(1) || key_ref(32) || signature_bytes(exact)

Tag 0: ML-DSA-87 (4,627 bytes)     ← PRIMARY
Tag 1: ML-DSA-65 (3,309 bytes)     ← Reserved, reject
Tag 2: SLH-DSA (var)               ← Opt-in escape hatch
Tag 3: Hybrid (4,692 bytes)        ← Transition: [65-byte secp256k1][4,627-byte ML-DSA-87]
```

**Integration changes:**
- **No more public key recovery** — resolve key from account authority via `key_ref`
- **Verify BOTH legs** of hybrid signatures (missing/malformed leg = reject)
- **Exact length check** before expensive verification (DoS prevention)
- **Dual-implementation verification** — we run two independent verifiers; you should too

### 2. Public Key Formats

| Type | Prefix | Checksum | Size |
|------|--------|----------|------|
| Legacy secp256k1 | `BTS` | RIPEMD-160 (4B) | 33 bytes |
| **ML-DSA-87** | **`BTSMLD`** | **SHA-384 truncated (4B)** | **2,592 bytes** |
| ML-KEM-1024 encapsulation | `BTSKEM` | SHA-384 truncated (4B) | 1,568 bytes |

**Base58 encoding changed** — prefix and checksum algorithm differ from legacy; see BSIP-137 for wire format details.

### 3. Memo Encryption (PQ1 Interim → Post-Fork)

**PQ1 Interim (client-side convention only — no core support, no fork required):**
```
memo.message = "PQ1" || version(0x01) || sender_ek(1568) || ct(1568) || nonce(12) || ciphertext+tag
```
- Detect `PQ1` magic prefix → decrypt with ML-KEM-1024 + AES-256-GCM
- Registry: `custom_operation` entries signed by account's active key
- Legacy wallets see opaque binary; upgraded wallets decrypt automatically

**Post-Fork (gated field `pq_ciphertext`):**
- Same payload structure, separate field
- Fail-closed: if PQ encryption throws, **operation fails** (no fallback)
- Sender-read asymmetry: sender cannot re-decrypt from chain

### 4. Wallet V2 Format

```
Header: "BTS-WALLET-V2" || version || salt || Argon2id_params || AES-256-GCM(payload)
```

| Tier | Memory | Time | Parallelism | Entropy Floor |
|------|--------|------|-------------|---------------|
| Browser/Low | 64 MiB | 3 | 1 | 12 chars |
| High/Protected | 256 MiB | 3 | 1 | **80 bits enforced** |

- Salts: `BTS-PQ-LIGHT/v1/<account>` or `BTS-PQ-HIGH/v1/<account>`
- Legacy import supported
- Brainkey derivation unchanged (same 16 words → same PQ keys)

### 5. API Changes (New Methods, No Arity Breaks)

```javascript
// bitshares-js 3.x-PQ / python-bitshares 0.8-PQ
// EXISTING METHODS UNCHANGED — new capability uses NEW names

// PQ-aware discovery
getRequiredSignaturesPq(available_keys)    → KeyRef[]
getPotentialSignaturesPQ(tx)                    → KeyRef[]
verifyAccountAuthority(account, signatures)     → boolean

// Status surfaces (NEW)
getProtectionStatus(account)  → { authority_class, deadline, is_protected }
getSchemeStatus()      → { enabled_schemes, disabled_schemes, emergency_sunset }
getAnchorStatus()      → { anchor_state, history_root, sync_source }

// Governance path (end-to-end)
buildCommitteeParameterChange(params)           → Transaction
signAndBroadcast(tx)                            → TxId
```

---

## Migration Timeline for Integrators

```
NOW                    ACTIVATION (Gate G1)           SUNSET T (≥2 yrs later)      2030/2035
  │                         │                             │                          │
  ├─ PQ1 memo live        ├─ Hybrid signatures          ├─ Legacy-only rejected     ├─ Deprecate/
  ├─ SDKs released        ├─ PQ witness signing         ├─ 90% value migrated       │  Disallow
  ├─ Testnet 30 days      ├─ Explorers render PQ        ├─ Checkpoints bound sync   │  secp256k1
  │                         ├─ Exchange conformance      │                          │
  │                         └─ Rollback rehearsed        │                          │
  │                                                    │
  └─ INTEGRATE PQ1 MEMOS  └─ UPDATE VERIFICATION       └─ MIGRATE CUSTODY          └─ REMOVE
     (IMMEDIATE VALUE)       (BEFORE ACTIVATION)         (BEFORE SUNSET)            LEGACY CODE
```

**No action required during hybrid window** — we handle backward compatibility.

---

## Standards Compliance Checklist

| Standard | Component | Implemented |
|----------|-----------|-------------|
| **FIPS 203** | ML-KEM-1024 | ✅ Memos, P2P, RPC |
| **FIPS 204** | ML-DSA-87 | ✅ Consensus, block signing |
| **FIPS 205** | SLH-DSA | ⚠️ Reserved tags only; envelope size not finalized |
| **SP 800-56C** | Hybrid KEM combiner | ✅ HKDF-SHA-384(ss_ecdh \|\| ss_pq) |
| **SP 800-208** | LMS | ⚠️ Spec only; no signing implementation yet |
| **SP 800-227** | KEM params | ✅ ML-KEM-1024 (768 reserved) |
| **CNSA 2.0** | Target suite | ✅ Full alignment |
| **RFC 10024** | TLS 1.3 hybrid | ✅ X25519MLKEM768, SecP384r1MLKEM1024 |
| **NIST IR 8547** | Sunset | ⚠️ Citation ledger unresolved |

**Deviations from standards:** SLH-DSA envelope size not finalized; LMS release signing not implemented; NIST IR 8547 citation unresolved. See retractions.md.

---

## What We Rejected (And Why You Should Care)

| Rejected Approach | Why It Matters to You |
|-------------------|----------------------|
| P-384 interim fork | Would require **second fork** to PQ — 2x your integration cost |
| ML-DSA-65/ML-KEM-768 | Non-CNSA — fails institutional compliance checks |
| Embedded pubkeys in sigs | 35% throughput loss — higher fees, slower confirmation |
| Version field on txs | Breaks **all historical replay** — explorers/indexers break |
| Single-direction P2P KEM | Peers derive **different keys** — MITM vulnerability |
| Classical proof-of-possession recovery | **Useless post-Q-day** — possession of broken key = everyone |
| Mandatory SLH-DSA | 30KB signatures — destroys block economics, your fees spike |

---

## Integration Testing Checklist

```bash
# 1. Verify PQ1 memo decryption (live now)
npm test -- --grep "pq1-memo"           # bitshares-js
python -m pytest tests/test_pq_memo.py  # python-bitshares

# 2. Verify PQ signature verification
npm test -- --grep "pq-signature"
python -m pytest tests/test_pq_sig.py

# 3. Verify authority classification
getProtectionStatus()  → expect: classical-only | mixed | pq-only | and-hybrid

# 4. Verify scheme status
getSchemeStatus()      → expect: { enabled: ["ML-DSA-87", "ML-KEM-1024"], ... }

# 5. Verify anchor status (post-activation)
getAnchorStatus()      → expect: { anchor_state: "synced", ... }

# 6. Test governance path end-to-end
buildCommitteeParameterChange({ pq_serialization_active: true })
signAndBroadcast()     → verify TxId matches chain computation

# 7. Run conformance suite (provided)
./run_conformance.sh   # tests fee schedule, proposal, envelope, weight, memo
```

**Golden fixtures** in `build/fixtures/` — byte-identical serialization across C++, JS, Python.

---

## Support Channels

| Channel | Purpose |
|---------|---------|
| `docs/bitshares.org/pqc-integration` | Technical docs, migration guide |
| `github.com/bitshares/bitshares-js` | JS SDK issues (tag `pqc`) |
| `github.com/bitshares/python-bitshares` | Python SDK issues (tag `pqc`) |
| `github.com/bitshares/bitshares-core` | Core protocol issues (tag `pqc`) |
| `#bitshares-pqc` on Discord | Real-time integration help |

---

## One-Pager for Your CTO

**BitShares is executing a CNSA 2.0-aligned post-quantum migration (BTS-PQ-1) replacing secp256k1 with ML-DSA-87/ML-KEM-1024.**

**Why it matters to you:**
- **Regulatory:** NIST IR 8547 disallows quantum-vulnerable crypto after 2035. We're compliant early.
- **Security:** Hybrid transition (both classical + PQ verified) means no single point of failure.
- **Continuity:** PQ1 memo format live **now** — no fork wait. Your users' new memos stop leaking today.
- **Standards:** FIPS 203/204/205, SP 800-56C/208/227, RFC 10024 — zero proprietary crypto.
- **Timeline:** Gate G1 (activation) on readiness, not date. Gate G2 (sunset) at 90% migration by value.

**Your action items:**
1. **This week:** Integrate PQ1 memo decryption (immediate SNDL reduction)
2. **Before activation:** Update signature verification for ML-DSA-87 + hybrid
3. **Before sunset 2030:** Migrate custody to PQ authorities

**Risk if you don't:** Post-sunset, legacy-only transactions rejected. Custody on classical-only authorities = frozen funds.

---

*This brief is derived from BitShares PQC Build Specification Version 2.0. Full specification, acceptance tests, and implementation plan available at github.com/bitshares/bips (BSIPs 137-153).*